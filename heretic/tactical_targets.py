"""
Heretic Version C - Xu ly muc tieu: box YOLO -> telemetry + payload + don vi minimap

Tach rieng khoi heretic_phase4_hud.py: HUD chi con vong lap chay + flag + hien thi,
con toan bo ham thuan tuy (khong doi trang thai ngoai tru SOLDIER_GPS) nam o day.
Test goi truc tiep module nay — giu nguyen ten symbol khi them tinh nang moi.

SOLDIER_GPS la dict dung chung (HUD ghi de lat/lon tu GPS that cua lich): goi by
reference, khong copy — muon cap nhat vi tri thi phai thay gia tri trong dict.
"""

import math

from heretic.tactical_geolocation import (NOMINAL_ALT_M, NOMINAL_FOV_DEG, NOMINAL_PITCH_DEG,
                                  CameraPose, nadir_exact_distance, telemetry_from_pixel,
                                  uav_heading_deg)
from heretic.tactical_height_anchor import FALLBACK_SCALE, height_anchor_scale

PIXEL_TO_METER = FALLBACK_SCALE  # fallback m/px; moi box dung object-height anchor
SOLDIER_GPS = {"lat": 21.0333, "lon": 105.7333, "location": "Tu Liem, Ha Noi"}

# Cua so thoi gian giu lai diem GPS cu nhac de tinh heading. Vi sao khong du 2 diem:
# node gui 1Hz (mac dinh cua udp_position_sender), nen 2 diem ke nhau chi cach 1s —
# UAV 5 m/s duoc 5m, 2 m/s duoc 2m, deu duoi CA nguong 20m lan 4s cua uav_heading_deg,
# nen nhanh heading khong bao gio giai duoc (chet code, khong bao loi). Giu diem CU
# nhat trong cua so nay doi voi diem moi nhat: 5 m/s du 20m trong 4s, 2 m/s du trong 10s.
# Gioi han: heading la huong BAY (chord 2 diem GPS), khong phai huong camera — UAV
# xoay minh doc lap voi huong bay thi so nay sai; khi do dung --uav-heading thu cong.
HEADING_WINDOW_S = 10.0
HEADING_MAX_POINTS = 32  # chan von khi --interval dat rat nho (1Hz -> chi 10 diem)


def is_friendly(t):
    """HOOK nhan biet dong doi (che do ko telemetry): luon False.
    Khi --telemetry, main() dung is_friendly_by_gps() thay the (dong doi =
    nguoi co module GPS NEO-6M, tin hieu con moi trong ban kinh) - dong doi
    se duoc ve xanh tren HUD/minimap va KHONG bat canh bao SLM."""
    return False


def calculate_tactical_telemetry(box, center_x, center_y, scale):
    """Khoang cach (m) + huong 4 phuong + goc that (do) tu tam khung den tam box.
    goc: 0=Dong (phai), 90=Bac (len), 180=Tay (trai), 270=Nam (xuoi duoi) — de minimap dat diem."""
    x1, y1, x2, y2 = box.xyxy[0].tolist()
    dx = (x1 + x2) / 2 - center_x
    dy = center_y - (y1 + y2) / 2
    distance = round(math.sqrt(dx**2 + dy**2) * scale, 1)
    angle_deg = math.degrees(math.atan2(dy, dx))
    if -45 <= angle_deg <= 45:
        direction = "Đông"
    elif 45 < angle_deg < 135:
        direction = "Bắc"
    elif 135 <= abs(angle_deg) <= 180:
        direction = "Tây"
    else:
        direction = "Nam"
    return distance, direction, angle_deg


def build_tactical_data(results, center_x, center_y, scale, model_names, friendly_fn=None,
                        tracker=None, ts=None, pose=None, soldier_latlon=None, frame_wh=None):
    """List box YOLO -> list {target, track_id, distance_m, bearing, approach_mps, box,
    side, geo}.
    friendly_fn: ham nhan biet dong doi (None -> het thuc la dich).
    tracker+ts: TrackStore (Phase 1) — neu co, mo tung track + tinh approach_mps.
    scale: fallback m/px; moi box tu do dung object-height anchor (class/box_h).

    pose + soldier_latlon + frame_wh: ca 3 khac None thi moi box lai tam giac phan GPS
    thay anchor (t['geo'] = True). Fallback theo TUNG box, khong all-or-nothing: mot
    muc tieu nam o ria anh (ray sai, qua xa) khong lam mat phan xu ly cua cac box khac.
    pose = None (mac dinh, --geo OFF) -> hanh vi cu nguyen ven 100%.
    tracker.update nhan khoang cach HIEU LUC (GPS neu co, khong thi anchor) de van toc
    tiep can khong nhay gia khi doi nguon giua cac khung — gater doc approach_mps."""
    geo_ready = pose is not None and soldier_latlon is not None and frame_wh is not None
    tactical = []
    for r in results:
        for box in r.boxes:
            class_name = model_names[int(box.cls[0])]
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            box_scale = height_anchor_scale(class_name, y2 - y1, scale)
            distance, direction, angle_deg = calculate_tactical_telemetry(box, center_x, center_y, box_scale)
            geo = False
            if geo_ready:
                # Diem CHAM DAT (bottom-center), khong phai tam block: tam block cao hon mat
                # dat nua chieu cao vat nen ray chot qua chan -> khoang cach lech he thong
                # +2.9% (nguoi 1.7m) den +4.3% (xe 2.5m) o cao bay 30m (len +9.1% o cao bay
                # 15m). LUON duong va khong tu huy. Cong thuc + so do o hop dong
                # telemetry_from_pixel.
                tel = telemetry_from_pixel(pose, ((x1 + x2) / 2, y2), soldier_latlon,
                                           frame_wh[0], frame_wh[1])
                if tel is not None:
                    distance, direction, angle_deg = tel
                    geo = True
            # Khoang cach DU DOAN (tam giac phan / anchor) — mac dinh
            distance_pred, direction_pred, angle_pred = distance, direction, angle_deg
            distance_exact = None
            if geo_ready:
                exact = nadir_exact_distance(pose, (x1, y1, x2, y2), soldier_latlon,
                                             frame_wh[0], frame_wh[1])
                if exact is not None:
                    distance_exact = exact
            # Khoang cach CHINH (nadir) khi khoi khung; mat khoi khung -> quay ve DU DOAN
            if distance_exact is not None:
                distance, direction, angle_deg = distance_exact
                distance_source = "exact"
            else:
                distance, direction, angle_deg = distance_pred, direction_pred, angle_pred
                distance_source = "pred"
            track_id = int(box.id[0]) if box.id is not None else None
            t = {
                "target": class_name,
                "track_id": track_id,
                "distance_m": distance,
                "distance_source": distance_source,
                "bearing": direction,
                "angle_deg": angle_deg,
                "box": (x1, y1, x2, y2),
                "geo": geo,
            }
            if tracker is not None and track_id is not None and ts is not None:
                tracker.update(track_id, ts, (x1 + x2) / 2, (y1 + y2) / 2, distance, box_scale)
                t["approach_mps"] = round(tracker.approach(track_id), 2)
            t["side"] = "friendly" if friendly_fn and friendly_fn(t) else "enemy"
            tactical.append(t)
    return tactical


def enemies_payload(tactical):
    """Payload SLM tu cac unit DIC duy nhat (dong doi khong duoc bat canh bao).
    Mang theo track_id + approach_mps de gater ngat ngan theo track, khong lap."""
    return {"soldier_gps": SOLDIER_GPS,
            "detected_threats": [
                {"target": t["target"], "distance_m": t["distance_m"],
                 "bearing": t["bearing"], "track_id": t.get("track_id"),
                 "approach_mps": t.get("approach_mps")}
                for t in tactical if t.get("side", "enemy") == "enemy"]}


def minimap_units_from_feed(feed, soldier_latlon, uav_node="uav"):
    """Tin hieu GPS -> [(dx_m, dy_m, 'friendly')] cho minimap.
    Khong feed / khong tin hieu: khong dot dong doi.

    Node UAV bi loai khoi danh sach: no khong phai don vi can bao va minimap khong
    con ve cham UAV nua (vi tri Mini 2 da hien tren dieu khien bay). Neu khong loai,
    node UAV se thanh mot blip 'dong doi' xanh duong tren radar."""
    if feed is None or not soldier_latlon:
        return []
    rel = feed.relative_positions(soldier_latlon)
    rel.pop(uav_node, None)
    return [(dx, dy, "friendly") for dx, dy in rel.values()]


def resolve_uav_heading(args, feed, node_id, hist):
    """La ban UAV (compass deg, 0 = Bac) theo uu tien: CLI thu cong > node UDP gui
    > 2 diem GPS trong cua so `hist`. Tra None khi ca 3 nguon deu biec.

    Vi sao None tot hon mot gia tri gia dinh: heading sai quay **moi** muc tieu trong
    khung hinh cung mot goc — loi he thong khong tu huy va khong co cach nao phat hien
    no tu du lieu con lai, nen tot hon khong geolocation (fallback ve anchor).
    `hist` la list (pos, t) thu tu cu -> moi, do HUD giu qua cac khung (khong class moi);
    lay diem CU nhat doi voi diem moi nhat de khoang cach lon nhat co du nguong 20m."""
    if args.uav_heading is not None:
        return args.uav_heading % 360.0
    hdg = feed.extra(node_id, "hdg") if feed is not None else None
    if hdg is not None:
        return hdg % 360.0
    if len(hist) >= 2:
        (plat, plon), pt = hist[0]
        (clat, clon), ct = hist[-1]
        return uav_heading_deg((plat, plon), pt, (clat, clon), ct)
    return None


def build_uav_pose(feed, args, node_id, hist, now):
    """Gom pose UAV cho tam giac phan GPS -> (pose, note).

    Khi geolocation chay duoc: pose la CameraPose, note = ten nguon cao bay
    ('cli' | 'udp' | 'nominal'). 'nominal' = chua do that — sai alt nham ra sai
    khoang cach tren MOI muc tieu cung mot he so, nen phai noi len log.
    Khi khong: pose la None, note = ly do (khong feed / node mat tin hieu / chua
    giai duoc heading) — ba ly do nay sua ba cach khac nhau tren hien truong.

    Alt 3 tang: --cam-alt > node UDP gui > NOMINAL_ALT_M. `hist` duoc cap nhat tai
    day (giu lai cac diem GPS trong cua so HEADING_WINDOW_S) nen goi ham nay dung
    mot lan moi khung."""
    if feed is None:
        return None, "khong co feed GPS (--telemetry)"
    pos = feed.fresh(node_id)
    if pos is None:
        return None, f"node '{node_id}' mat tin hieu"
    # 1 packet = 1 history point: fresh() tra trung vi tri toi packet ke den;
    # append theo moi frame bao hist bi HEADING_MAX_POINTS cat xuong <1s tai
    # 60 FPS, nen nguong 20m/4s khong bao gio duoc dat (heading tu chuyen
    # dong thanh dead code). Dedupe: bo qua frame trung vi tri voi diem cuoi.
    if not hist or hist[-1][0] != pos:
        hist.append((pos, now))
    del hist[:-HEADING_MAX_POINTS]
    while hist and now - hist[0][1] > HEADING_WINDOW_S:
        del hist[0]
    heading = resolve_uav_heading(args, feed, node_id, hist)
    if heading is None:
        return None, ("chua giai duoc heading UAV (can --uav-heading, node gui hdg, "
                      f"hoac UAV di >= 20m trong cua so {HEADING_WINDOW_S:.0f}s)")
    udp_alt = feed.extra(node_id, "alt")
    if args.cam_alt is not None:
        alt, src = args.cam_alt, "cli"
    elif udp_alt is not None:
        alt, src = udp_alt, "udp"
    else:
        alt, src = NOMINAL_ALT_M, "nominal"
    return (CameraPose(pos[0], pos[1], alt,
                       NOMINAL_PITCH_DEG if args.cam_pitch is None else args.cam_pitch,
                       NOMINAL_FOV_DEG if args.cam_fov is None else args.cam_fov,
                       heading), src)