"""
Heretic Version C - Phase 4: Tactical HUD + Minimap

Giao dien HUD: video trung tam + khung dich kieu quan su + minimap 2D
(UAV/Lich/Dich) + thanh canh bao SLM nhap chop o day man hinh.

Chay:
  python heretic_phase4_hud.py            # webcam thuc + YOLO
  python heretic_phase4_hud.py --sim      # ko webcam: khung hinh hop thanh
                                           # + tinh binh tiep can 95m->1m
                                           # (de test HUD headless, luu anh)

LCD 7-inch: render_hud() la ham thanh -> chi can doi phan hien thi
(cv2.imshow) sang phan xuat anh ra man hinh LCD.
"""

import argparse
import signal
import time

import cv2
import numpy as np
import torch

from heretic.tactical_height_anchor import (MIN_ANCHOR_BOX_H_PX, SIM_FOV_DEG, SIM_UAV_ALT_M,
                                    sim_frame_scale)
from heretic.tactical_hud_renderer import render_hud
from heretic.tactical_radar_blips import BlipStore, frame_blips
from heretic.tactical_slm import (DANGEROUS_TARGETS, TacticalAlertGater, call_ollama,
                          evaluate_alert, template_alert)
from heretic.tactical_targets import (PIXEL_TO_METER, SOLDIER_GPS, build_tactical_data, build_uav_pose,
                              enemies_payload, minimap_units_from_feed)
from heretic.tactical_geolocation import (pixel_to_ground, point_in_camera_view,
                                  range_bearing)
from heretic.tactical_telemetry_feed import TelemetryFeed, is_friendly_by_gps, read_soldier_gps
from heretic.tactical_tracker import TrackStore
from heretic.tactical_video_source import open_video_source

FRAME_WIDTH = 1280
FRAME_HEIGHT = 720

# Dong ho AO cho --sim, KHONG phai wall clock. Mot vong 16 khung that su chi mat ~1.6s
# nen EMA blip (tau 0.4s) tre ~v*tau ≈ 24m voi van toc 59 m/s → blip trong PNG sai
# khoang cach ma ten file dang ghi. Buoc 1.0s cho a = 1-exp(-1/0.4) = 0.918, do tre
# con duoi 1m. Base 0.0: buoc 1.0s la boi so cua chu ky nhap chop 2Hz nen phase bi
# alias thanh hang so; base 0 dat phase do dung luc BAT de banner hien chu trong moi
# PNG. Clock ao cung lam PNG tai lap hieng byte → chay lai --sim khong lam bien 16
# anh dang track (wall clock thi lan chay sau cho phase nhap khac, anh doi cho).
SIM_FRAME_DT_S = 1.0
SIM_T0_S = 0.0


def make_sim_frame(distance_m, direction, alt_m=SIM_UAV_ALT_M, fov_deg=SIM_FOV_DEG):
    """Khung hinh hop thanh 1280x720 + mot 'dich' (person) di den gan theo khoang cach.
    Vat ly sim: UAV bay h=alt_m, FOV ngang fov_deg → scale = 2h.tan(FOV/2)/W;
    chieu cao box nguoi = 1.7m/scale (object-height anchor doc duoc lai tu do).
    Target xa hon bien khung → gap ve bien khung (kich thuoc box van dung)."""
    frame = np.full((FRAME_HEIGHT, FRAME_WIDTH, 3), (15, 18, 15), dtype=np.uint8)
    for i in range(1, 10):  # luoi nen
        x = FRAME_WIDTH * i // 10
        y = FRAME_HEIGHT * i // 10
        cv2.line(frame, (x, 0), (x, FRAME_HEIGHT), (30, 35, 30), 1)
        cv2.line(frame, (0, y), (FRAME_WIDTH, y), (30, 35, 30), 1)
    scale = sim_frame_scale(FRAME_WIDTH, alt_m, fov_deg)
    person_h = max(MIN_ANCHOR_BOX_H_PX, int(1.7 / scale))
    person_w = max(8, int(0.5 / scale))
    cx, cy = FRAME_WIDTH // 2, FRAME_HEIGHT // 2
    px = {"Đông": (1, 0), "Bắc": (0, -1), "Tây": (-1, 0), "Nam": (0, 1)}[direction]
    tx = cx + px[0] * int(distance_m / scale)
    ty = cy + px[1] * int(distance_m / scale)
    tx = max(person_w, min(FRAME_WIDTH - person_w, tx))
    ty = max(person_h, min(FRAME_HEIGHT - person_h, ty))
    r_head = max(4, person_w // 3)
    cv2.circle(frame, (tx, ty - person_h // 2), r_head, (60, 60, 60), -1)
    cv2.rectangle(frame, (tx - person_w // 2, ty - person_h // 2 + r_head),
                  (tx + person_w // 2, ty + person_h // 2), (60, 60, 60), -1)
    return frame, (tx - person_w // 2, ty - person_h // 2, tx + person_w // 2, ty + person_h // 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sim", action="store_true",
                        help="Chế độ hợp thành: không cần webcam, lưu screenshot")
    parser.add_argument("--telemetry", action="store_true",
                        help="Bật feed GPS UDP (port 8888): nhan bien dong doi + vi tri UAV/ally")
    parser.add_argument("--soldier-gps", metavar="LAT,LON",
                        help="Toa do lich thu cong, vi du: 21.0333,105.7333")
    parser.add_argument("--gps-port", metavar="PORT",
                        help="Doc NEO-6M cua lich qua USB TTL, vi du: /dev/ttyUSB0 (Windows: COM5)")
    parser.add_argument("--cpu", action="store_true",
                        help="Chay YOLO tren CPU - de nguyen VRAM cho SLM (laptop 4GB VRAM)")
    parser.add_argument("--fp16", action="store_true",
                        help="Chay YOLO FP16 (half precision) - tang FPS tren GPU (chi CUDA, khong CPU)")
    parser.add_argument("--slm", action="store_true",
                        help="Bat SLM Ollama cho cau canh bao (mac dinh: template, khong can Ollama)")
    parser.add_argument("--model", metavar="WEIGHT",
                        default="weights/yolo26s-military-6c-1280.pt",
                        help="Duong dan weight YOLO .pt hoac .engine. Mac dinh la weight 6-class "
                             "tot nhat da train (mAP50 0.763, soldier recall 0.908, 30-35 FPS tren "
                             "laptop voi --fp16). KHONG dung yolo26n.pt (COCO-80): COCO khong co "
                             "lop soldier cung khong co military_vehicle nen hai lop alert chinh "
                             "cua HUD khong bao gio fire, lai con co bus/boat khong thuoc bat ki "
                             "danh sach loc nao -> ve box 'DICH' ma im lang tren minimap")
    parser.add_argument("--video", metavar="PATH",
                        help="Test voi video file thay vi webcam (vd: assets/bus-360p.mp4, clip UAV thuc)")
    parser.add_argument("--source", choices=["webcam", "rtsp", "uvc", "file", "window"],
                        default="webcam",
                        help="Loai nguon video (mac dinh webcam; window = capture window mirror "
                             "UxPlay/scrcp theo title — Windows only)")
    parser.add_argument("--source-url", default="0",
                        help="URL cua nguon video: index webcam / RTSP / duong dan / title window "
                             "(mac dinh '0'; vi du: --source window --source-url UxPlay)")
    parser.add_argument("--heading", type=float, metavar="DEG",
                        help="Heading cua lich, do la ban (0=Bac, 90=Dong, dong chieu kim dong ho) — "
                             "minimap xoay theo huong + ve mũi tên N (mac dinh: North-up)")
    # --- Geolocation: khoang cach/tu huong tinh tu pose UAV thay vi object-height anchor ---
    parser.add_argument("--geo", action="store_true",
                        help="Bat tam giac phan GPS: khoang cach + tu huong tu pose UAV "
                             "(GPS, cao bay, gimbal pitch, FOV, heading) thay cho object-height "
                             "anchor. Mac dinh TAT — hanh vi cu nguyen ven")
    parser.add_argument("--uav-node", default="uav", metavar="ID",
                        help="node id cua UAV trong feed GPS (mac dinh 'uav')")
    parser.add_argument("--cam-alt", type=float, metavar="M",
                        help="Cao bay UAV (m) nhap tay — uu tien hon alt do node gui. Khong dat "
                             "thi dung alt tu node, cuoi cung la gia tri nominal (khong do that)")
    parser.add_argument("--cam-fov", type=float, metavar="DEG",
                        help="FOV ngang camera UAV (do, 2-178) — mac dinh nominal 60. Do theo "
                             "NGANG, khong phai chuan; nhap rad se bi tu choi")
    parser.add_argument("--cam-pitch", type=float, metavar="DEG",
                        help="Gimbal pitch UAV (do; 0 = ngang, am = chui xuong) — mac dinh nominal -30")
    parser.add_argument("--uav-heading", type=float, metavar="DEG",
                        help="La ban MUI CAMERA UAV (0=Bac, 90=Dong) nhap tay. KHAC --heading o tren "
                             "(do la heading cua lich, chi de xoay minimap). Dat khi node khong gui "
                             "hdg va UAV bay cham khong du 20m/10s de tu tinh tu 2 diem GPS")
    parser.add_argument("--advisor", action="store_true",
                        help="Tab CQB ADVISOR (VLM+LLM+RAG, CPU, ~30s) — mac dinh TAT")
    parser.add_argument("--follow", action="store_true",
                        help="Badge FOV + follow guidance variant B: huong + khoang cach "
                             "tu UAV den target gan nhat cho phi cong bay tay")
    parser.add_argument("--sim-seconds", type=float, default=0.0, metavar="S",
                        help="Scenario AC6: target GT di chuyen, ground_to_pixel -> box")
    parser.add_argument("--sim-out", default="sim_w7", metavar="PREFIX")
    parser.add_argument("--sim-save-every", type=float, default=5.0, metavar="S")
    parser.add_argument("--publish-est", action="store_true", help="Gui estimate 2Hz cho patrol sim")
    parser.add_argument("--sim-point-at-target", action="store_true", help="UAV nose huong target")
    parser.add_argument("--sim-min-seconds", type=float, default=0.0, metavar="S",
                        help="Chay --sim IT NHAT S giay (lap lai vong 16 khung); 0 = mot vong. "
                             "Mot vong chi ~2s nen mac dinh khong du de node GPS gui du 20m")
    parser.add_argument("--headless", action="store_true",
                        help="Khong mo cua so OpenCV (server khong GUI: bench/test degradation "
                             "link-loss). Vong lap chay den khi dung process (Ctrl+C/kill)")
    parser.add_argument("--fullscreen", action="store_true",
                        help="Mo cua so HUD khop toan man hinh (bam 'f' bat/tat, 'q'/Esc de thoat)")
    args = parser.parse_args()

    # Toa do lich: --gps-port (phan cuong) > --soldier-gps (thua tay) > muc dinh
    soldier_latlon = None
    if args.gps_port:
        soldier_latlon = read_soldier_gps(args.gps_port)
        print(f"[GPS] Doc NEO-6M tu {args.gps_port}: {soldier_latlon}")
    if args.soldier_gps:
        lat, lon = (float(v) for v in args.soldier_gps.split(","))
        soldier_latlon = (lat, lon)
    if not soldier_latlon:
        soldier_latlon = (SOLDIER_GPS["lat"], SOLDIER_GPS["lon"])
    SOLDIER_GPS["lat"], SOLDIER_GPS["lon"] = soldier_latlon

    feed = TelemetryFeed().start() if args.telemetry else None
    if feed:
        print("[TELEMETRY] Dang nghe tin hieu GPS UDP port 8888")

    # DONG DOI = nguoi co GPS con moi; khong feed -> het thuc la dich
    friendly_fn = (lambda t: is_friendly_by_gps(t, feed, soldier_latlon)) if feed else None

    # Heading lich: do la ban (0=Bac, 90=Dong) → goc that (0=Dong, 90=Bac) cho minimap.
    # Sim ma khong --heading: huong Tay — binh mo phong di tu phia do.
    if args.heading is not None:
        heading_deg = 90.0 - args.heading
    elif args.sim:
        heading_deg = 90.0 - 270.0
    else:
        heading_deg = None

    gater = TacticalAlertGater()
    tracker = TrackStore()
    last_frame = None
    tactical = []
    advisor = None
    if args.advisor:
        from advisor.advisor import Advisor
        advisor = Advisor(lambda: last_frame, lambda: tactical).start()
    blip_store = BlipStore()  # minimap: EMA vi tri + afterglow cho blip dich

    # Pose UAV tinh lai moi khung (GPS cap nhat 1Hz). Chi log khi TRANG THAI DOI: log moi
    # khung = ~30 dong/giay, con log mot lan luc vao thi khong bao gio thay duoc OFF -> ON
    # vi heading can UAV bay >= 20m truoc khi giai duoc tu 2 diem GPS.
    geo_hist = []
    geo_state = None
    follow_route_printed = False

    def closest_danger_target(tactical):
        """Target nguy hiem gan nhat (giong lua chon cua gater/SLM)."""
        cands = [t for t in tactical
                 if t.get("target") in DANGEROUS_TARGETS and t.get("side", "enemy") == "enemy"]
        return min(cands, key=lambda t: t.get("distance_m", 1e9)) if cands else None

    def fov_state(pose, tactical, frame_wh):
        """(fov_in_view, follow_guidance) cho khung hien tai; None khi khong --follow."""
        if not args.follow:
            return None, None
        if pose is None or not tactical or frame_wh is None:
            return None, None
        target = closest_danger_target(tactical)
        if not target:
            return None, None
        x1, y1, x2, y2 = target["box"]
        ground = pixel_to_ground(pose, (x1 + x2) / 2, y2, frame_wh[0], frame_wh[1])
        if ground is None:
            return None, None
        in_view = point_in_camera_view(pose, ground, frame_wh[0], frame_wh[1])
        follow = None
        if args.follow:
            d_uav, bearing = range_bearing((pose.lat, pose.lon), ground)
            if d_uav <= 100.0:
                follow = (d_uav, bearing, target.get("target", ""))
        return in_view, follow

    def log_geo(pose, note):
        """In 1 dong khi geolocation chuyen trang thai. `note` la nguon cao bay
        (cli/udp/nominal) khi ON, ly do khi OFF — 'nominal' = cao chua do that."""
        nonlocal geo_state
        if not args.geo:
            return
        on = pose is not None
        if on == geo_state:
            return
        geo_state = on
        if on:
            print(f"[GEO] ON alt={pose.alt_m:.1f}m (nguon {note}) "
                  f"pitch={pose.pitch_deg:.0f} fov={pose.fov_deg:.0f} "
                  f"heading={pose.heading_deg:.0f} do — bo qua object-height anchor")
        else:
            print(f"[GEO] OFF — dung object-height anchor: {note}")

    if args.sim_seconds > 0:
        from heretic.tactical_sim_scene import SimScene
        from heretic.tactical_geolocation import (CameraPose, pixel_to_ground,
                                                  range_bearing)
        scene = SimScene()
        pose = CameraPose(soldier_latlon[0], soldier_latlon[1], 30.0, -30.0, 60.0, 270.0)
        t0 = time.time()
        last_save = 0.0
        while time.time() - t0 < args.sim_seconds:
            # Pose that tu feed (uav_patrol_sim); fallback pose co dinh neu khong feed
            if args.telemetry:
                uav_pose, _ = build_uav_pose(feed, args, args.uav_node, geo_hist, time.time())
                if uav_pose is not None:
                    pose = uav_pose
            frame, box, gt = scene.frame_and_box(time.time(), pose)
            if frame is None or box is None:
                time.sleep(0.1)
                continue
            tel = pixel_to_ground(pose, (box[0] + box[2]) / 2, box[3], 1280, 720)
            dist, bearing = range_bearing(soldier_latlon, tel) if tel else (999.0, 0.0)
            t = {"target": "soldier", "distance_m": round(dist, 1), "bearing": "Tây",
                 "angle_deg": bearing, "box": box, "side": "enemy"}
            alert = evaluate_alert(enemies_payload([t]), gater, use_slm=args.slm)
            if time.time() - last_save >= args.sim_save_every:
                last_save = time.time()
                render_hud(frame, [t], alert, time.time(),
                           dangerous_targets=DANGEROUS_TARGETS)
                cv2.imwrite(f"{args.sim_out}_{int(time.time())}.png", frame)
            if args.publish_est and tel:
                from heretic.tactical_sim_scene import publish_estimate
                publish_estimate(tel)
            time.sleep(0.1)
        return

    if args.sim:
        sim_box = None
        flash_left = 0
        sim_wall_t0 = time.time()  # wall clock: chi de do --sim-seconds, khong lien quan render
        sim_frame_i = 0            # index khung -> dong ho ao SIM_T0_S + i*SIM_FRAME_DT_S
        print("[SIM] HUD hop thanh: binh lanh tiep can huong Tay 95m -> 1m")
        # --sim-seconds la thoi luong TOI THIEU, khong phai canhhon: mot vong 16 khung chi
        # mat ~2s, khong du de node GPS gui du 20m nen heading chua giai duoc. 0 = mot vong.
        while True:
            for distance in [95, 90, 85, 75, 65, 55, 45, 35, 25, 15, 9, 8, 7, 5, 3, 1]:
                # Chi de chung minh vong goi khong crash + log trang thai: o --sim khong co
                # UAV that bay tren dau nen ap tam giac phan GPS vao khung hop thanh vo nghia.
                uav_pose, geo_note = (build_uav_pose(feed, args, args.uav_node, geo_hist, time.time())
                                      if args.geo else (None, ""))
                log_geo(uav_pose, geo_note)
                frame, sim_box = make_sim_frame(distance, "Tây")
                last_frame = frame.copy()
                t = {"target": "soldier", "distance_m": distance,
                     "bearing": "Tây", "angle_deg": 180, "box": sim_box}
                t["side"] = "friendly" if friendly_fn and friendly_fn(t) else "enemy"
                tactical = [t]
                alert = evaluate_alert(enemies_payload(tactical), gater, use_slm=args.slm)
                flash_left = 3 if alert else max(0, flash_left - 1)  # flash 3 khung
                gps_units = minimap_units_from_feed(feed, soldier_latlon, args.uav_node)
                now = SIM_T0_S + sim_frame_i * SIM_FRAME_DT_S
                sim_frame_i += 1
                blips = frame_blips(blip_store, tactical, DANGEROUS_TARGETS, gps_units, now)
                fov_in_view, follow_guidance = fov_state(uav_pose, tactical, (1280, 720))
                out = render_hud(frame, tactical, alert, now, gps_units,
                                 flash=flash_left > 0, heading_deg=heading_deg,
                                 blips=blips, dangerous_targets=DANGEROUS_TARGETS,
                                 fov_in_view=fov_in_view, follow_guidance=follow_guidance)
                if args.advisor and advisor is not None and advisor.current_plan:
                    from advisor.advisor_panel import draw_advisor_panel
                    out = draw_advisor_panel(out, advisor.current_plan)
                tag = "alert" if alert else "quiet"
                path = f"sim_hud_{distance}m_{tag}.png"
                cv2.imwrite(path, out)
                print(f"[{distance}m] {tag}: {alert or '-'} -> {path}")
                time.sleep(0.1)
            if args.sim_min_seconds <= 0 or time.time() - sim_wall_t0 >= args.sim_min_seconds:
                break
        if advisor:
            advisor.stop()
        if feed:
            feed.stop()
        return

    print("[INFO] Dang nap mo hinh YOLO...")
    from ultralytics import YOLO
    model = YOLO(args.model)

    # Warmup SLM chi khi --slm (mac dinh: template 0ms, khong can Ollama)
    if args.slm:
        try:
            call_ollama("Tra ve dung 1 tu: An toan", timeout=120)
            print("[INFO] SLM da nong, san sang canh bao.")
        except Exception as exc:
            print(f"[CANH CAO] SLM chua san sang (Ollama chua chay?) — de duoc cai template: {exc}")

    # Nguon video: --video (tuong thoi file) > --source/--source-url > webcam 0
    if args.video:
        cap = open_video_source("file", args.video)
        print(f"[VIDEO] Nguon: file {args.video}")
    elif args.source == "webcam" and args.source_url == "0":
        # chi set resolution voi webcam; cac nguon khac giu kich thuoc goc
        cap = open_video_source("webcam", "0", FRAME_WIDTH, FRAME_HEIGHT)
        print(f"[VIDEO] Nguon: webcam 0 ({FRAME_WIDTH}x{FRAME_HEIGHT})")
    else:
        cap = open_video_source(args.source, args.source_url)
        print(f"[VIDEO] Nguon: {args.source} '{args.source_url}'")
    if args.headless:
        print("[HERETIC C - PHASE 4] HUD headless: khong mo cua so — dung bang Ctrl+C/kill")
    else:
        print("[HERETIC C - PHASE 4] HUD san sang. Bam 'q' hoac Esc de thoat, 'f' de bat/tat khong vien.")

    yolo_device = "cpu" if args.cpu else (0 if torch.cuda.is_available() else "cpu")
    # FP16 chi chay tren GPU - bat khi --fp16 + co CUDA (CPU thi vo nghia)
    yolo_quantize = 16 if (args.fp16 and not args.cpu and torch.cuda.is_available()) else None
    if yolo_quantize == 16:
        print("[INFO] FP16 (half precision) da bat - tang FPS tren GPU")
    flash_left = 0
    cx = cy = None   # lay tu khung dau tien → hoat dong voi moi resolution
    frame_wh = None  # kich thuoc that cua khung anh — pixel -> duong ray can chinh no nay
    uav_pose = None  # pose UAV khung truoc (badge dung khi freeze)
    geo_used = geo_fallback = 0
    fps_n, fps_t0 = 0, time.time()
    last_frame = None  # frame cuoi cung — freeze khi mat video (POS-ONLY/LOCAL)
    link_mode = None   # FULL / POS-ONLY / LOCAL — chi log khi doi trang thai
    def _on_term(signum, stack):
        raise KeyboardInterrupt  # SIGTERM (timeout/kill) -> cung duong Ctrl+C

    win_name = "Heretic Tactical HUD - Phase 4"
    is_borderless = False
    disp_wh = None
    if not args.headless:
        cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
        if args.fullscreen:
            # Khớp toàn màn hình nhưng GIỮ thanh tiêu đề + nút X (không khóa cứng màn hình);
            # đồng thời render chữ HUD ở độ phân giải gốc 1:1 của màn hình (vd 1920x1080) để chữ sắc nét.
            try:
                import ctypes
                user32 = ctypes.windll.user32
                sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
                disp_wh = (sw, max(720, sh - 40))
                cv2.resizeWindow(win_name, disp_wh[0], disp_wh[1])
                cv2.moveWindow(win_name, 0, 0)
                hwnd = user32.FindWindowW(None, win_name)
                if hwnd:
                    user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
            except Exception:
                cv2.setWindowProperty(win_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
                is_borderless = True

    signal.signal(signal.SIGTERM, _on_term)
    try:
        while cap.isOpened():
            success, frame = cap.read()
            if success:
                # copy: render_hud ve TRONG len frame o cuoi vong — khong copy thi
                # last_frame mang nguyen HUD cua frame song (badge + box cu in lung
                # xuong nen anh freeze).
                last_frame = frame.copy()
            else:
                # Mat video (het file / rtsp chet): KHONG break nua — freeze frame cuoi
                # va tiep tuc vong lap de telemetry + minimap con song (degradation AC5).
                if last_frame is None:
                    break  # nguon chet tu khung dau tien — khong co gi de freeze
                # Moi vong freeze render tren ban copy moi -> idempotent (badge/bar
                # cu khong tich dau qua cac vong).
                frame = last_frame.copy()
            # Che do link (2 boolean re): video song = FULL (telemetry chet thi canh bao
            # NOMINAL cu loai ri); video chet con GPS moi = POS-ONLY; mat het = LOCAL.
            # Khong --telemetry thi link coi xong → mat video = POS-ONLY.
            link_ok = feed is None or feed.fresh(args.uav_node) is not None
            new_mode = "FULL" if success else ("POS-ONLY" if link_ok else "LOCAL")
            if new_mode != link_mode:
                print(f"[MODE] {link_mode or '-'} -> {new_mode}", flush=True)
                link_mode = new_mode
            if success:
                if cx is None:  # khung dau tien: doc kich thuoc thuc te
                    h, w = frame.shape[:2]
                    cx, cy = w // 2, h // 2
                    frame_wh = (w, h)
                results = model.track(frame, persist=True, tracker="bytetrack.yaml",
                                      stream=False, verbose=False, device=yolo_device,
                                      quantize=yolo_quantize)
                uav_pose, geo_note = (build_uav_pose(feed, args, args.uav_node, geo_hist, time.time())
                                      if args.geo else (None, ""))
                log_geo(uav_pose, geo_note)
                tactical = build_tactical_data(results, cx, cy, PIXEL_TO_METER, model.names,
                                               friendly_fn, tracker=tracker, ts=time.time(),
                                               pose=uav_pose, soldier_latlon=soldier_latlon,
                                               frame_wh=frame_wh)
                if args.geo:
                    for t in tactical:
                        if t["geo"]:
                            geo_used += 1
                        else:
                            geo_fallback += 1
                tracker.prune()
                alert = evaluate_alert(enemies_payload(tactical), gater, use_slm=args.slm)
                # Gater chi ban 1 khung khi cat nguong (tranh spam SLM), nhung hop canh bao goc
                # trai duoi PHAI giu trang thai DO lien tuc khi van con dich nguy hiem trong khung!
                if alert is None:
                    closest = closest_danger_target(tactical)
                    if closest is not None:
                        alert = template_alert(closest)
                fps_n += 1
                if fps_n % 30 == 0:  # bao FPS moi 30 khung de do realtime
                    fps = fps_n / (time.time() - fps_t0)
                    fps_n, fps_t0 = 0, time.time()
                    print(f"[FPS] {fps:.1f}")
            else:
                # Freeze: frame cu nen khong suy ra muc tieu moi — blip dich cu tu
                # fading/afterglow BlipStore; alert bar thay bang thong diep mat link
                # (khong con giam sat gi nen "AN TOAN" la sai su that).
                tactical = []
                alert = None
                time.sleep(0.033)  # freeze ~30fps; nhap nhay tinh theo dong ho (now)
            gps_units = minimap_units_from_feed(feed, soldier_latlon, args.uav_node)
            now = time.time()
            blips = frame_blips(blip_store, tactical, DANGEROUS_TARGETS, gps_units, now)
            bar = alert
            if link_mode == "POS-ONLY":
                # "TELETEMETRY VAN CON" chi dung khi co feed — khong --telemetry thi
                # link_ok tu dong true (feed is None) nhung khong co gi de "con".
                bar = ("MAT LIEN KET VIDEO - ANH CUOI, TELETEMETRY VAN CON" if feed
                       else "MAT LIEN KET VIDEO - ANH CUOI")
            elif link_mode == "LOCAL":
                # Telemetry chet -> build_uav_pose tra (None, "mat tin hieu") -> geo
                # OFF ve anchor; "nominal" chi la ten nguon alt khi geo dang ON.
                bar = "MAT LIEN KET - TELETEMETRY DA CUOI"
            fov_in_view, follow_guidance = fov_state(uav_pose, tactical, frame_wh) if success else (None, None)

            # Render HUD o do phan giai goc man hinh (1:1 pixel) de chu tieng Viet khong bi mo khi phong to
            render_frame = frame
            render_tac = tactical
            if disp_wh is not None and (frame.shape[1] != disp_wh[0] or frame.shape[0] != disp_wh[1]):
                sx = disp_wh[0] / float(frame.shape[1])
                sy = disp_wh[1] / float(frame.shape[0])
                render_frame = cv2.resize(frame, disp_wh, interpolation=cv2.INTER_LINEAR)
                render_tac = [
                    {**t, "box": (int(t["box"][0] * sx), int(t["box"][1] * sy),
                                  int(t["box"][2] * sx), int(t["box"][3] * sy))}
                    for t in tactical
                ]
            # Bo nhap nhay do toan man hinh (flash=False): chi chuyen do hop canh bao goc trai duoi
            hud = render_hud(render_frame, render_tac, bar, now, gps_units,
                             flash=False, heading_deg=heading_deg,
                             blips=blips, dangerous_targets=DANGEROUS_TARGETS,
                             mode_text=link_mode, fov_in_view=fov_in_view,
                             follow_guidance=follow_guidance)
            if args.advisor and advisor is not None and advisor.current_plan:
                from advisor.advisor_panel import draw_advisor_panel
                hud = draw_advisor_panel(hud, advisor.current_plan)
            if args.headless:
                continue  # khong GUI — vong lap chay den khi kill (bench/test server)
            cv2.imshow(win_name, hud)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), 27):  # 'q' hoac Esc de thoat
                break
            if key == ord('f'):  # 'f' de bat/tat toan man hinh khong vien
                is_borderless = not is_borderless
                cv2.setWindowProperty(
                    win_name,
                    cv2.WND_PROP_FULLSCREEN,
                    cv2.WINDOW_FULLSCREEN if is_borderless else cv2.WINDOW_NORMAL,
                )
            if cv2.getWindowProperty(win_name, cv2.WND_PROP_VISIBLE) < 1:
                break

    except KeyboardInterrupt:
        pass  # Ctrl+C/SIGTERM -> di xuong duoi: release + [GEO] Tong ket + feed.stop
    cap.release()
    if not args.headless:
        cv2.destroyAllWindows()
    if args.geo:
        print(f"[GEO] Tong ket: {geo_used} muc tieu tinh bang tam giac phan GPS / "
              f"{geo_fallback} fallback ve object-height anchor")
    if advisor:
        advisor.stop()
    if feed:
        feed.stop()


if __name__ == "__main__":
    main()