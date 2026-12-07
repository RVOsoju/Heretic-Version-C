"""Test radar blip (tactical_radar_blips + duong blip cua tactical_hud_renderer).

EMA doc lap voi FPS, afterglow live -> fading -> het, loai dan thuong khoi radar,
key bounded, va pixel that su cua renderer.

Rang buoc ket (gate): duong goi cu `render_hud(...)` khong truyen blips phai ra
DUNG cong thuc polar cua ham truoc khi co blip store — kiem bang cach viet lai cong
thuc cu doc lap trong file nay, khong goi lai code moi. Voi don vi vuot 100m, chi
duong DONG MINH (GPS) la khong con "0 pixel khac nhau": vong Cartesian cu khong
clamp ban kinh ma chi clamp pixel, con vong polar cu cua dich thi da clamp san nen
gop hai vong khong doi hanh vi cua dich. Do lech ra thanh so o cuoi.

Chay: test_radar_blips.py
"""
import math
import random
import sys

import numpy as np

from tactical_hud_renderer import (BLUE, BLUE_DIM, CIVILIAN, MINIMAP_SIZE, RED, RED_DIM,
                                   WARN_RANGE_M, _rot_xy, draw_minimap, render_hud)
from tactical_radar_blips import (AFTERGLOW_S, BEARING_ANGLE, EMA_TAU_S, STALE_LIVE_S,
                                  STATE_FADING, STATE_LIVE, BlipStore, blips_from_legacy,
                                  enemy_blips, frame_blips, polar_to_enu)
from tactical_slm import DANGEROUS_TARGETS

W, H = 1280, 720
S = MINIMAP_SIZE
OX, OY = W - S - 12, 12
CX, CY = OX + S // 2, OY + S // 2
PPM = (S / 2 - 12) / WARN_RANGE_M


def full_red(frame):
    """So pixel do dam exact (blip live: cham dan R5 + ring R8)."""
    return int(np.count_nonzero(np.all(frame == np.array(RED, np.uint8), axis=-1)))


def blip_near(frame, base, x, y, tol=9):
    """Blip co ton tai gan (x,y) khong? Diff voi baseline, KHONG loc theo mau.

    Loc mau bao dong gia: mui ten N + vong khoang cach duoc ve SAU blip, nen khi
    blip nam dung tuyen mui ten (vi du heading 180 va target ~90 do) thi mui ten
    che het pixel do tai do — khong con pixel red exact nao de doc. Helper cu
    (`is_blip_pixel`) duoc viet theo cach loc mau va THAT BAI o dung to hop do;
    gate 40 mau tung PASS chi vi seed khi do khong sinh ra no.
    `tol` = ban kinh R8 cua ring blip live, de net 2px cua mui ten cat qua tam
    blip thi van con ring quanh do."""
    ys, xs = np.nonzero(np.any(frame != base, axis=-1))
    return len(xs) > 0 and bool(np.any((np.abs(xs - x) <= tol) & (np.abs(ys - y) <= tol)))


def dim_red(frame):
    """So pixel do dim (blip fading: vien R6, AA tron voi nen DARK nen chi exact
    match it hon 1) — loai tru RED dam (R=255) va vong xanh la (R=0)."""
    a = frame.astype(int)
    r, g, b = a[..., 2], a[..., 1], a[..., 0]
    return int(np.count_nonzero((r >= 40) & (r <= 170) & (g < 60) & (b < 60)))


def clamp_x(v):
    return max(OX + 4, min(OX + S - 4, v))


def old_polar_px(dist, angle_deg, heading_deg):
    """Vong blip polar cua ham CU, viet lai doc lap de lay lam chuan."""
    phi = math.radians(90.0 - heading_deg) if heading_deg is not None else 0.0
    a = math.radians(angle_deg) + phi
    d = min(dist, WARN_RANGE_M)
    x = clamp_x(int(CX + math.cos(a) * d * PPM))
    y = max(OY + 4, min(OY + S - 4, int(CY - math.sin(a) * d * PPM)))
    return x, y


def old_cartesian_px(dx, dy, heading_deg):
    """Vong blip Cartesian (gps_units) cua ham CU — khong clamp khoang cach."""
    phi = math.radians(90.0 - heading_deg) if heading_deg is not None else 0.0
    if phi:
        dx, dy = _rot_xy(dx, dy, phi)
    x = clamp_x(int(CX + dx * PPM))
    y = max(OY + 4, min(OY + S - 4, int(CY - dy * PPM)))
    return x, y


def settle(fps, seconds):
    """EMA cua mot buoc nhay 0 -> 30m, chay that suec `seconds` o `fps` khung/giay."""
    st = BlipStore()
    n = int(fps * seconds)
    dt = seconds / n
    st.update("k", 0.0, 0.0, 0.0, "enemy")
    for i in range(1, n + 1):
        st.update("k", 30.0, 0.0, i * dt, "enemy")
    return st.items(seconds)[0][0]


def main():
    fails = []
    rng = random.Random(20261207)

    def check(name, cond, detail=""):
        print(f"  [{'PASS' if cond else 'FAIL'}] {name} {detail}")
        if not cond:
            fails.append(name)

    # --- EMA: snap lan dau, sau do theo thoi gian chu khong theo so khung ---
    st = BlipStore()
    st.update("k", 30.0, 0.0, 100.0, "enemy")
    dx0 = st.items(100.0)[0][0]
    check("lan update dau = SNAP, khong truot tu tam map vao", abs(dx0 - 30.0) < 1e-12)
    dt15 = 1.0 / 15.0
    st.update("k", 60.0, 0.0, 100.0 + dt15, "enemy")
    a15 = 1.0 - math.exp(-dt15 / EMA_TAU_S)
    dx1 = st.items(100.0 + dt15)[0][0]
    check("buoc thu 2 = EMA mot buoc (60 -> 30 + 30*a)", abs(dx1 - (30.0 + 30.0 * a15)) < 1e-9,
          f"(a={a15:.4f}, dx={dx1:.3f})")

    r15, r35 = settle(15, 2.0), settle(35, 2.0)
    exact = 30.0 * (1.0 - math.exp(-2.0 / EMA_TAU_S))
    check("EMA doc lap voi FPS: 2.0s o 15 FPS == 35 FPS == cong thuc lien tuc",
          abs(r15 - r35) < 1e-9 and abs(r15 - exact) < 1e-9,
          f"(15fps={r15:.6f} 35fps={r35:.6f} exact={exact:.6f})")
    check("sau 5 tau (2.0s) con so du < 1m", 30.0 - r15 < 1.0, f"(so du {30.0 - r15:.3f}m)")

    st.update("k", 99.0, 99.0, 9.0, "enemy")   # timestamp lui -> dt < 0
    check("timestamp lui (dt<=0) giu nguyen vi tri, khong EMA nguoc",
          abs(st.items(9.0)[0][0] - dx1) < 1e-9)

    # --- Afterglow: live -> fading -> het, va fading dung vi tri cuoi ---
    st = BlipStore()
    st.update("k", 5.0, 7.0, 100.0, "enemy")
    check(f"age <= {STALE_LIVE_S}s -> live",
          st.items(100.0 + STALE_LIVE_S)[0][3] == STATE_LIVE)
    check(f"{STALE_LIVE_S}s < age <= {AFTERGLOW_S}s -> fading",
          st.items(100.0 + STALE_LIVE_S + 0.1)[0][3] == STATE_FADING)
    check("fading dung vi tri CUOI, khong tiep tuc chay theo du lieu cu",
          st.items(101.0)[0][:2] == st.items(102.0)[0][:2] == (5.0, 7.0))
    check(f"age > {AFTERGLOW_S}s -> mat khoi items()", st.items(100.0 + AFTERGLOW_S + .01) == [])
    check("prune() xoa key qua afterglow", st.prune(100.0 + AFTERGLOW_S + .01) == 1 and len(st) == 0)

    st = BlipStore()
    for i in range(500):
        st.update(f"trk:{i}", float(i), 0.0, 1000.0 + i, "enemy")
        st.prune(1000.0 + i)
    check("store bounded khi prune moi khung (500 track lien tieu)", len(st) <= 3,
          f"(len={len(st)}, con song {AFTERGLOW_S}s / dt khung)")

    # --- Loc + keying + polar -> Cartesian ---
    tac = [{"target": "person", "distance_m": 50.0, "angle_deg": 0.0, "track_id": 1},
           {"target": "soldier", "distance_m": 40.0, "angle_deg": 90.0, "track_id": 2},
           {"target": "car", "distance_m": 30.0, "angle_deg": 180.0, "track_id": 3,
            "side": "friendly"},
           {"target": "truck", "distance_m": 20.0, "bearing": "Đông"}]
    eb = enemy_blips(tac, DANGEROUS_TARGETS, 100.0)
    keys = [b[0] for b in eb]
    check("person (dan thuong) khong len radar", "trk:1" not in keys and len(eb) == 2,
          f"(keys={keys})")
    check("side=friendly khong vao danh sach blip dich", "trk:3" not in keys)
    check("co track_id -> key 'trk:<id>'", keys[0] == "trk:2")
    check("khong track_id -> key 'det:<class>' (bounded theo so class)", keys[1] == "det:truck")
    truck = eb[1]
    check("thieu angle_deg -> fallback theo bearing ('Đông' = 0 = Dong)",
          abs(truck[1] - 20.0) < 1e-9 and abs(truck[2]) < 1e-9,
          f"({truck[1]:.4f}, {truck[2]:.4f})")
    check("BEARING_ANGLE du 4 phuong vi", BEARING_ANGLE == {"Đông": 0, "Bắc": 90,
                                                            "Tây": 180, "Nam": 270})
    ex_, ey_ = polar_to_enu(40.0, 90.0)
    check("polar_to_enu(40m, 90=Bac) = (0, 40)", abs(ex_) < 1e-12 and abs(ey_ - 40.0) < 1e-12)
    ex2, ey2 = polar_to_enu(40.0, 0.0)
    check("polar_to_enu(40m, 0=Dong) = (40, 0)", abs(ex2 - 40.0) < 1e-12 and abs(ey2) < 1e-12)
    worst_rt = 0.0
    for _ in range(500):
        d = rng.uniform(0.5, 300.0)
        rx, ry = polar_to_enu(d, rng.uniform(0.0, 360.0))
        worst_rt = max(worst_rt, abs(math.hypot(rx, ry) - d))
    check("polar_to_enu bao toan khoang cach (500 diem, 0.5-300m)", worst_rt < 1e-9,
          f"(max {worst_rt:.2e}m)")

    # --- Renderer: pixel that su ---
    f = np.zeros((H, W, 3), np.uint8)
    draw_minimap(f, [(0.0, 40.0, "enemy", STATE_LIVE)])
    ex, ey = int(CX), int(CY - 40.0 * PPM)
    check("blip 40m Bac -> cham dan dung pixel", tuple(int(v) for v in f[ey, ex]) == RED,
          f"(pixel={tuple(int(v) for v in f[ey, ex])})")
    check("blip live = cham dan + ring (nhieu pixel do dam)", full_red(f) > 20,
          f"({full_red(f)} px)")

    f = np.zeros((H, W, 3), np.uint8)
    draw_minimap(f, [(0.0, 40.0, "enemy", STATE_FADING)])
    check("fading = RONG (khong con cham dan)", full_red(f) == 0, f"({full_red(f)} px)")
    check("fading = vien do dim o ban kinh 6", dim_red(f) > 5, f"({dim_red(f)} px)")
    check("ma fading khac ma live (phan biet duoc 'vo hinh' vs 'that su rut lui')",
          RED_DIM != RED)

    # --- Heading-up: dich o huong bay phai nam len tren map ---
    f = np.zeros((H, W, 3), np.uint8)
    draw_minimap(f, [(100.0, 0.0, "enemy", STATE_LIVE)], heading_deg=0.0)
    check("heading 0 (nhin ve Dong): target Dong nam len tren map",
          tuple(int(v) for v in f[int(CY - 100.0 * PPM), int(CX)]) == RED)
    f = np.zeros((H, W, 3), np.uint8)
    draw_minimap(f, [(100.0, 0.0, "enemy", STATE_LIVE)], heading_deg=None)
    check("North-up: target Dong nam ben phai (khong xoay)",
          tuple(int(v) for v in f[int(CY), int(CX + 100.0 * PPM)]) == RED)

    # --- GATE: duong goi cu == cong thuc polar cu ---
    bad = []
    for _ in range(40):
        dist = rng.uniform(15.0, 90.0)     # > 15m de khong trung cham lich o tam
        ang = rng.uniform(0.0, 360.0)
        hdg = rng.choice([None, 0.0, 37.0, 90.0, 180.0, 270.0])
        ddx, ddy = polar_to_enu(dist, ang)
        fr = np.zeros((H, W, 3), np.uint8)
        draw_minimap(fr, [(ddx, ddy, "enemy", STATE_LIVE)], heading_deg=hdg)
        base = np.zeros((H, W, 3), np.uint8)
        draw_minimap(base, [], heading_deg=hdg)
        ox_, oy_ = old_polar_px(dist, ang, hdg)
        if not blip_near(fr, base, ox_, oy_):
            bad.append((round(dist, 1), round(ang, 1), hdg))
    check("40 cau ngau nhien (15-90m x 6 heading): blip nam dung pixel vong polar cu",
          not bad, f"(le {len(bad)}/40) {bad[:3]}")

    # --- GATE: clamp ban kinh don vi vuot 100m (CHI anh huong duong GPS/dong minh) ---
    # Vong polar cu cua dich DA clamp san (`d = min(dist, WARN_RANGE_M)`), nen gop
    # hai vong thanh mot vong khong doi hanh vi cua dich. Chi vong Cartesian cu
    # (gps_units) la khong clamp ban kinh, ma chi clamp pixel -> don vi dong minh
    # vuot 100m moi bi anh huong. Do radius tu pixel thay vi hardcode so de INFO
    # khong lech khi hinh hoc map doi.
    f = np.zeros((H, W, 3), np.uint8)
    draw_minimap(f, [(0.0, 140.0, "friendly", STATE_LIVE)])
    new_px = (int(CX), int(CY - WARN_RANGE_M * PPM))
    old_px = old_cartesian_px(0.0, 140.0, None)
    check("don vi 140m duoc clamp ve dung vong 100m (khong bi day ra goc map)",
          tuple(int(v) for v in f[new_px[1], new_px[0]]) == BLUE,
          f"(pixel={tuple(int(v) for v in f[new_px[1], new_px[0]])}, mong {BLUE})")
    f = np.zeros((H, W, 3), np.uint8)
    draw_minimap(f, [(0.0, 140.0, "enemy", STATE_LIVE)])
    check("cung do 140m voi side=enemy cho dung pixel nhu side=friendly (clamp khong phan biet side)",
          tuple(int(v) for v in f[new_px[1], new_px[0]]) == RED)
    r_old = (CY - old_px[1]) / PPM
    r_new = (CY - new_px[1]) / PPM
    print(f"    [INFO] don vi DONG MINH 140m Bac, North-up: cu {old_px} (ban kin {r_old:.1f}m, "
          f"lech {140.0 - r_old:.1f}m) -> moi {new_px} (ban kin {r_new:.1f}m, "
          f"lech {140.0 - r_new:.1f}m). Duong DICH khong doi (vong cu da clamp san).")
    print(f"    [INFO] o map: nua chieu sau clamp pixel = {S // 2 - 4}px = "
          f"{(S // 2 - 4) / PPM:.1f}m truc, {(S // 2 - 4) * math.sqrt(2) / PPM:.1f}m duong cheo"
          f" -> vong cu exact den {int((S // 2 - 4) * math.sqrt(2) / PPM)}m o huong cheo")

    # --- Adapter legacy + render_hud end-to-end ---
    leg = blips_from_legacy([{"distance_m": 25.0, "bearing": "Nam", "side": "enemy"}],
                            [(3.0, 4.0, "friendly")])
    check("blips_from_legacy: 1 dich + 1 dong doi, tat ca 'live'",
          len(leg) == 2 and all(b[3] == STATE_LIVE for b in leg) and leg[1][:3] == (3.0, 4.0, "friendly"),
          f"({leg})")
    check("blips_from_legacy dung BEARING_ANGLE khi thieu angle_deg ('Nam' = 270)",
          abs(leg[0][0]) < 1e-9 and abs(leg[0][1] + 25.0) < 1e-9, f"({leg[0][:2]})")

    hud_tac = [{"target": "soldier", "distance_m": 30.0, "bearing": "Tây", "angle_deg": 180.0,
                "box": (100, 100, 200, 300), "side": "enemy"}]
    f = np.zeros((H, W, 3), np.uint8)
    out = render_hud(f, hud_tac, "CANH BAO", 0.5, [(0.0, 30.0, "friendly")])
    check("render_hud duong cu (khong truyen blips) van chay + dung kich thuoc",
          out.shape == (H, W, 3))
    f = np.zeros((H, W, 3), np.uint8)
    out = render_hud(f, [], None, 0.5, blips=[(0.0, 40.0, "enemy", STATE_FADING)])
    check("render_hud nhan blips tu store (duong moi)", out.shape == (H, W, 3))

    # --- Nguoi dan thuong: co mat tren video nhung KHONG duoc goi la "DICH" ---
    # Box do ma khong canh bao + khong blip = nguoi lau hieu he thong bi loi.
    # Do bang diff hai render chi khac nhau o `dangerous_targets`, khong doi mau
    # bang so sanh pixel exact (LINE_AA + bong chu la khong sinh ra mau exact).
    civ_tac = [{"target": "person", "distance_m": 30.0, "bearing": "Tây", "angle_deg": 180.0,
                "box": (100, 100, 300, 300), "side": "enemy"}]
    blips_khong = []  # tran blips_from_legacy: adapter cu khong loc dan thuong
    f_civ = render_hud(np.zeros((H, W, 3), np.uint8), civ_tac, None, 0.5,
                       blips=blips_khong, dangerous_targets=DANGEROUS_TARGETS)
    f_red = render_hud(np.zeros((H, W, 3), np.uint8), civ_tac, None, 0.5, blips=blips_khong)

    def dem_do(fr):
        b, g, r = (fr[:, :, i].astype(int) for i in range(3))
        return int(np.count_nonzero((r > 120) & (g * 2 < r) & (b * 2 < r)))

    def gan_mau(fr, mau):
        return int(np.count_nonzero(np.all(np.abs(fr.astype(int) - np.array(mau)) <= 12,
                                           axis=-1)))

    check("person khong con pixel do nao khi da truyen dangerous_targets",
          dem_do(f_civ) == 0, f"({dem_do(f_civ)} px do)")
    check("cung person do lai khi KHONG truyen dangerous_targets (duong cu khong doi)",
          dem_do(f_red) > 50, f"({dem_do(f_red)} px do)")
    check("person duoc ve bang mau trung tinh DAN THUONG",
          gan_mau(f_civ, CIVILIAN) > 50 and gan_mau(f_red, CIVILIAN) == 0,
          f"({gan_mau(f_civ, CIVILIAN)} px vs {gan_mau(f_red, CIVILIAN)} px)")
    check("person van khong len radar (khong phu thuoc nhanh render)",
          enemy_blips(civ_tac, DANGEROUS_TARGETS, 0.5) == [])

    # --- GATE pixel qua render_hud, khong chi goi truc tiep draw_minimap ---
    # Duong goi that su la render_hud. Kiem o cap do do moi bat duoc loi o lop tren
    # (thuat ngu don vi, thu tu ve, don vi GPS bi bo khi da truyen blips).
    # Diff giua `blips=None` (adapter legacy) va `blips=[]` (khong blip) voi cung mot
    # tactical_data: pixel khac nhau CHINH la dong gop cua blip, moi thu khac giong
    # het nen khong can loc theo mau (xem `blip_near`).
    bad_rh = []
    for _ in range(12):
        d_m = rng.uniform(15.0, 90.0)
        ang = rng.uniform(0.0, 360.0)
        hdg = rng.choice([None, 0.0, 90.0, 180.0])
        tac_rh = [{"target": "soldier", "distance_m": d_m, "angle_deg": ang,
                   "bearing": "North", "box": (100, 100, 200, 300), "side": "enemy"}]
        fr = render_hud(np.zeros((H, W, 3), np.uint8), tac_rh, None, 0.5, [],
                        heading_deg=hdg)
        base_rh = render_hud(np.zeros((H, W, 3), np.uint8), tac_rh, None, 0.5, [],
                             heading_deg=hdg, blips=[])
        ox_, oy_ = old_polar_px(d_m, ang, hdg)
        if not blip_near(fr, base_rh, ox_, oy_):
            bad_rh.append((round(d_m, 1), round(ang, 1), hdg))
    check("render_hud duong cu: blip dung vi tri vong polar cu (12 mau ngau nhien)",
          not bad_rh, f"(le {len(bad_rh)}/12) {bad_rh[:3]}")

    # --- frame_blips: driver per-frame ma ca hai nhanh HUD that su dung ---
    # Cac check tren kiem tung mang roi tay gop. Ham nay noi store + loc class +
    # don vi GPS thanh mot list; loi khi gop (thu tu, tham so, don vi GPS bi roi
    # khoi ket qua) khong bi bat o bat ki check nao khac.
    st = BlipStore()
    fr_tac = [{"target": "person", "distance_m": 50.0, "angle_deg": 0.0, "track_id": 1},
              {"target": "soldier", "distance_m": 40.0, "angle_deg": 90.0, "track_id": 2},
              {"target": "truck", "distance_m": 30.0, "angle_deg": 180.0}]
    got = frame_blips(st, fr_tac, DANGEROUS_TARGETS, [(3.0, 4.0, "friendly")], 100.0)
    check("frame_blips: dich co track_id -> 'trk:<id>', khong track_id -> 'det:<class>'",
          sorted(st._blips) == ["det:truck", "trk:2"], f"(keys={sorted(st._blips)})")
    check("frame_blips: person (dan thuong) khong vao store", "trk:1" not in st._blips)
    check("frame_blips: don vi GPS di thang ra ket qua, KHONG bi store nuot",
          any(b[:3] == (3.0, 4.0, "friendly") for b in got) and len(st) == 2,
          f"(len store={len(st)}, got={got})")
    check("frame_blips: don vi GPS luon state live (khong EMA, khong afterglow)",
          [b for b in got if b[2] == "friendly"][0][3] == STATE_LIVE)

    st2 = BlipStore()
    for i in range(30):
        frame_blips(st2, [{"target": "soldier", "distance_m": 40.0, "angle_deg": 90.0,
                           "track_id": i}], DANGEROUS_TARGETS, [], 100.0 + i * 0.5)
    check("frame_blips prune moi khung -> track cu roi bo, store khong phinh",
          len(st2) <= 7, f"(len={len(st2)} sau 30 track, afterglow {AFTERGLOW_S}s / dt 0.5s)")

    # --- Nhanh blip dong doi fading: co check thi no duoc cover, khong phai chet ---
    # Duong goi hien tai khong bao sinh ra state nay (feed GPS 1Hz di thang, state
    # live), nen no chi song khi Phase 05 cho don vi dong doi qua store.
    base = np.zeros((H, W, 3), np.uint8)
    draw_minimap(base, [])
    f = np.zeros((H, W, 3), np.uint8)
    draw_minimap(f, [(0.0, 40.0, "friendly", STATE_FADING)])
    changed = f[np.any(f != base, axis=-1)].astype(int)
    # Khong so sanh exact mau: vien R6 thickness=1 ve bang LINE_AA tron voi nen DARK
    # nen khong bao gio sinh pixel bang dung BLUE_DIM (cung ly do ma `dim_red` dung
    # khoang mau). Phan biet live/fading nam o kenh xanh: BLUE dam B=255, BLUE_DIM
    # B=120, blend voi DARK chi tu 25..120.
    b_max = int(changed[:, 0].max()) if len(changed) else -1
    dim_blue = int(np.count_nonzero((changed[:, 0] >= 40) & (changed[:, 0] <= 170)
                                    & (changed[:, 1] < 110) & (changed[:, 2] < 60)))
    check("blip dong doi fading = chi vien, khong cham dan (khong pixel BLUE dam, B<=170)",
          len(changed) > 0 and not np.any(np.all(changed == np.array(BLUE, int), axis=-1))
          and b_max < 170,
          f"({len(changed)} px thay doi, B max {b_max}; blip live se la 255)")
    check("blip dong doi fading co pixel gan BLUE_DIM (khac mau live)", dim_blue > 5,
          f"({dim_blue} px)")

    if fails:
        print(f"\n{len(fails)} check THAT BAI: {fails}")
        sys.exit(1)
    print("\nTOAN BO CHECK PASS")


if __name__ == "__main__":
    main()