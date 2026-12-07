"""Test tam giac phan GPS (tactical_geolocation) — doc lap, khong can phan cuong.
Golden vector tuyet doi (chong doi dau) + round-trip exact + noise theo nguon + orbit
+ guard ray sai/pose rac + bang bearing + badge + telemetry.  Chay: test_geolocation.py
"""
import math
import random
import sys

from tactical_geolocation import (CameraPose, NOMINAL_ALT_M, NOMINAL_FOV_DEG,
                                  angle_from_compass, bearing_label, focal_px,
                                  ground_to_pixel, offset_latlon, pixel_to_ground,
                                  point_in_camera_view, range_bearing,
                                  telemetry_from_pixel, uav_heading_deg)
from tactical_height_anchor import SIM_FOV_DEG, SIM_UAV_ALT_M
from tactical_telemetry_feed import EARTH_M_PER_DEG_LAT

W, H = 1280, 720
SOLDIER = (21.0333, 105.7333)


def m_to_latlon(lat0, lon0, dx_east, dy_north):
    """ENU (met) -> (lat, lon) quanh (lat0, lon0); dx = Dong, dy = Bac."""
    return (lat0 + dy_north / EARTH_M_PER_DEG_LAT,
            lon0 + dx_east / (EARTH_M_PER_DEG_LAT * math.cos(math.radians(lat0))))


def main():
    failures = []

    def check(name, cond, detail=""):
        print(f"  [{'PASS' if cond else 'FAIL'}] {name} {detail}")
        if not cond:
            failures.append(name)

    check("NOMINAL_ALT/FOV == SIM_*", NOMINAL_ALT_M == SIM_UAV_ALT_M and NOMINAL_FOV_DEG == SIM_FOV_DEG)
    check("focal_px(1280, 60) ~ 1108.5", abs(focal_px(W, NOMINAL_FOV_DEG) - 1108.5) < 0.5)
    north = offset_latlon(SOLDIER[0], SOLDIER[1], 0.0, 100.0)
    east = offset_latlon(SOLDIER[0], SOLDIER[1], 90.0, 100.0)
    check("offset_latlon Bac/Dong 100m",
          abs(range_bearing(SOLDIER, north)[0] - 100) < .5 and abs(range_bearing(SOLDIER, north)[1]) < .5
          and abs(range_bearing(SOLDIER, east)[0] - 100) < .5 and abs(range_bearing(SOLDIER, east)[1] - 90) < .5)
    check("bearing_label 8 goc bien",
          all(bearing_label(c) == lab for c, lab in
              {0: "Bắc", 45: "Đông", 90: "Đông", 135: "Đông",
               180: "Nam", 225: "Tây", 270: "Tây", 315: "Tây"}.items()),
          f"({ {c: bearing_label(c) for c in range(0, 360, 45)} })")
    check("angle_from_compass 0/90/180/270 -> 90/0/270/180",
          all(abs(angle_from_compass(c) - a) < 1e-9 for c, a in [(0, 90), (90, 0), (180, 270), (270, 180)]))

    # --- GOLDEN VECTOR TUYET DOI (bao ve huong, chong loi doi dau) ---
    #   Hard-code tinh tay bang vector, KHONG sinh tu module. Round-trip va orbit deu
    #   tu nhat qua hai chieu (hai chieu cung sai dau van exact nen khong bat duoc doi
    #   dau) — bo nay moi bao huong. Tay: UAV 60m Bac linh, alt 30, pitch -45 (tilt 45),
    #   target 40m Bac cua UAV -> alpha = atan(40/30) = 53.13; beta = 45 - 53.13 = -8.13;
    #   v = 360 + 1108.5*tan(-8.13) = 201.6; u = 640 (cung truc).
    uav_n = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 60.0)
    gp = CameraPose(uav_n[0], uav_n[1], 30.0, -45.0, 60.0, 0.0)
    gu, gv = ground_to_pixel(gp, *m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 100.0), W, H)
    check("golden: target 40m Bac -> (640, 201.6)",
          abs(gu - 640.0) < 1.0 and abs(gv - 201.6) < 1.0, f"({gu:.1f},{gv:.1f})")
    check("golden: lech +10.7m Dong -> u > cx (phai)",
          ground_to_pixel(gp, *m_to_latlon(uav_n[0], uav_n[1], 10.7, 40.0), W, H)[0] > W / 2)
    check("golden: lech -10.7m -> u < cx (trai)",
          ground_to_pixel(gp, *m_to_latlon(uav_n[0], uav_n[1], -10.7, 40.0), W, H)[0] < W / 2)
    check("golden: nose 180, target phia sau -> None",
          ground_to_pixel(CameraPose(uav_n[0], uav_n[1], 30.0, -45.0, 60.0, 180.0),
                          *m_to_latlon(uav_n[0], uav_n[1], 0.0, 40.0), W, H) is None)

    # --- Round-trip exact: pixel -> ground -> pixel (20 mau, seed co dinh) ---
    random.seed(7)
    n_none = px_max = m_max = 0.0
    for _ in range(20):
        lat0 = SOLDIER[0] + random.uniform(-0.002, 0.002)
        lon0 = SOLDIER[1] + random.uniform(-0.002, 0.002)
        pose = CameraPose(lat0, lon0, random.uniform(25, 32), random.uniform(-60, -35),
                          random.uniform(50, 70), random.uniform(0, 360))
        u, v = random.uniform(1, W - 1), random.uniform(1, H - 1)
        g = pixel_to_ground(pose, u, v, W, H)
        back = ground_to_pixel(pose, *g, W, H) if g is not None else None
        if back is None:
            n_none += 1
            continue
        px_max = max(px_max, abs(back[0] - u), abs(back[1] - v))
        g2 = pixel_to_ground(pose, back[0], back[1], W, H)
        m_max = max(m_max, range_bearing(g, g2)[0] if g2 else 1e9)
    check("round-trip khong guard (n_none == 0)", n_none == 0, f"(n_none={n_none})")
    check("round-trip pixel err < 1e-6", px_max < 1e-6, f"(max={px_max:.2e}px)")
    check("round-trip ground err < 1e-6 m", m_max < 1e-6, f"(max={m_max:.2e}m)")

    # --- Ngan sach noise (Monte-Carlo, GT 100m, UAV 60m quanh linh) ---
    #   Gate 2 nguon noise ma code thuc su control (pixel, alt): on dinh va bat duoc
    #   regression hinh hoc. Pitch gimbal + heading UAV chua do thuc te nen CHI BAO CAO:
    #   o ria xa vung phu (alpha > 70 deg ~ 54% mau) rieng pitch da ~14% — median thap
    #   la thong ke hoa che diu mat bang luong do.
    def noise_run(seed, s_alt, s_pitch, s_px, s_hdg=0.0, n=2000):
        random.seed(seed)
        er, ec = [], []
        for _ in range(n):
            uc, tc = random.uniform(0, 360), random.uniform(0, 360)
            uav = m_to_latlon(SOLDIER[0], SOLDIER[1], 60 * math.sin(math.radians(uc)),
                              60 * math.cos(math.radians(uc)))
            tgt = m_to_latlon(SOLDIER[0], SOLDIER[1], 100 * math.sin(math.radians(tc)),
                              100 * math.cos(math.radians(tc)))
            hdg = range_bearing(uav, tgt)[1]
            px = ground_to_pixel(CameraPose(uav[0], uav[1], 30.0, -30.0, 60.0, hdg),
                                 tgt[0], tgt[1], W, H)
            est = pixel_to_ground(
                CameraPose(uav[0], uav[1], 30.0 + random.gauss(0, s_alt),
                           -30.0 + random.gauss(0, s_pitch), 60.0,
                           hdg + random.gauss(0, s_hdg)),
                px[0] + random.gauss(0, s_px), px[1] + random.gauss(0, s_px), W, H
            ) if px is not None else None
            if est is None:
                continue
            d, c = range_bearing(SOLDIER, est)
            er.append(abs(d - 100.0) / 100.0)
            ec.append(min(abs(c - tc), 360 - abs(c - tc)))
        er, ec = sorted(er), sorted(ec)
        return (er[len(er) // 2] if er else 1.0, er[int(.9 * len(er))] if er else 1.0,
                ec[len(ec) // 2] if ec else 1.0, ec[int(.9 * len(ec))] if ec else 1.0, len(er) / n)

    _, px_p90, _, _, px_rate = noise_run(1234, 0.0, 0.0, 3.0)
    check("noise pixel-only p90 < 5%", px_p90 < 0.05, f"({px_p90:.1%})")
    _, alt_p90, _, _, alt_rate = noise_run(1234, 2.0, 0.0, 0.0)
    check("noise alt-only p90 < 12%", alt_p90 < 0.12, f"({alt_p90:.1%})")
    # p90 chi do nhieu CUA cac mau song sot — siet guard loai mau kho nen p90 DI XUONG.
    # Khong gate rate thi "ca thien" duoc nguong bang cach mat mau, khong phai chinh xac hon.
    check("noise valid_rate > 0.5 ca hai cau hinh (p90 khong duoc dep bang cach mat mau)",
          px_rate > 0.5 and alt_rate > 0.5, f"(pixel {px_rate:.1%} | alt {alt_rate:.1%})")
    rmed, rp90, cmed, cp90, rate = noise_run(1234, 2.0, 3.0, 5.0, 10.0)
    print(f"  [INFO] noise(alt o2, pitch o3, px o5, hdg o10): range med/p90 = {rmed:.1%}/{rp90:.1%} "
          f"| compass med/p90 = {cmed:.1f}/{cp90:.1f} deg | valid {rate:.0%} — chua hieu chuan thu te")

    # --- Orbit: UAV vong R=70m quanh linh, target 40m Bac, nose huong target ---
    tgt40 = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 40.0)
    n_valid = d_err_max = c_err_max = 0.0
    for i in range(360):
        uav = m_to_latlon(SOLDIER[0], SOLDIER[1], 70 * math.sin(math.radians(i)),
                          70 * math.cos(math.radians(i)))
        pose = CameraPose(uav[0], uav[1], 30.0, -30.0, 60.0, range_bearing(uav, tgt40)[1])
        px = ground_to_pixel(pose, tgt40[0], tgt40[1], W, H)
        est = pixel_to_ground(pose, *px, W, H) if px is not None else None
        if est is None:
            continue
        n_valid += 1
        d_est, c_est = range_bearing(SOLDIER, est)
        d_err_max = max(d_err_max, abs(d_est - 40.0) / 40.0)
        c_err_max = max(c_err_max, min(abs(c_est), 360 - abs(c_est)))
    check("orbit valid >= 200/360", n_valid >= 200, f"({int(n_valid)}/360)")
    check("orbit max distance err < 15%", d_err_max < 0.15, f"({d_err_max:.2%})")
    check("orbit max compass err < 2deg", c_err_max < 2.0, f"({c_err_max:.3f}deg)")

    # --- Guard: ray sai + control + pose rac tu node untrusted ---
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, -85.0, 60.0, 0.0)   # tilt 5 (gan nadir)
    check("guard alpha<=1 -> None", pixel_to_ground(p, 640, 719, W, H) is None)
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, 5.0, 60.0, 0.0)     # tilt 95 (chui len)
    check("guard alpha>=89 -> None", pixel_to_ground(p, 640, 0, W, H) is None)
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, -30.0, 60.0, 0.0)
    check("guard u<0 / v>=H (ngoai frame) -> None",
          pixel_to_ground(p, -1, 360, W, H) is None and pixel_to_ground(p, 640, 720, W, H) is None)
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, -10.0, 60.0, 0.0)   # tilt 80
    check("guard d>300m -> None", pixel_to_ground(p, 640, 243, W, H) is None)
    check("control d~176m -> khong None", pixel_to_ground(p, 640, 354, W, H) is not None)

    # Vi tri/alt/heading tu node UDP (JSON untrusted) hoac CLI — rac o day nham ra MOI muc tieu.
    def pose_with(alt=30.0, pitch=-30.0, fov=60.0, hdg=0.0):
        return CameraPose(SOLDIER[0], SOLDIER[1], alt, pitch, fov, hdg)

    check("guard alt <= 0 hoac < 5m -> None (0 ep ve vi tri UAV; <5m thi sai so tuyet doi "
          "cua cao 1-2m thanh >20% tren MOI khoang cach trong khung)",
          pixel_to_ground(pose_with(alt=-5.0), 640, 360, W, H) is None
          and pixel_to_ground(pose_with(alt=1.0), 640, 360, W, H) is None
          and pixel_to_ground(pose_with(alt=5.0), 640, 360, W, H) is not None)
    check("guard NaN/inf lat lon -> None (fresh() khong loc NaN khac extra())",
          pixel_to_ground(CameraPose(float("nan"), SOLDIER[1], 30.0, -30.0, 60.0, 0.0),
                          640, 360, W, H) is None
          and pixel_to_ground(CameraPose(SOLDIER[0], float("inf"), 30.0, -30.0, 60.0, 0.0),
                              640, 360, W, H) is None)
    check("guard NaN alt / NaN heading -> None (so sanh False luon qua guard)",
          pixel_to_ground(pose_with(alt=float("nan")), 640, 360, W, H) is None
          and pixel_to_ground(pose_with(hdg=float("nan")), 640, 360, W, H) is None)
    check("guard fov = 0 / rad thay do (1.0472) / > 178 -> None (am tham cat cao khung anh)",
          pixel_to_ground(pose_with(fov=0.0), 640, 360, W, H) is None
          and pixel_to_ground(pose_with(fov=1.0472), 640, 360, W, H) is None
          and pixel_to_ground(pose_with(fov=179.0), 640, 360, W, H) is None)
    check("guard pose rac -> badge False", point_in_camera_view(pose_with(alt=0.0), tgt40, W, H) is False)

    # --- FOV badge + telemetry end-to-end: UAV 60m Bac linh, heading 180 ( quay xuong phi) ---
    pose = CameraPose(uav_n[0], uav_n[1], 30.0, -30.0, 60.0, 180.0)
    b_in = point_in_camera_view(pose, m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, -40.0), W, H)
    b_behind = point_in_camera_view(pose, m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 100.0), W, H)
    b_far = point_in_camera_view(pose, m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, -160.0), W, H)
    check("badge: truoc camera True | sau UAV False | qua xa False",
          b_in and not b_behind and not b_far, f"(in={b_in} sau={b_behind} xa={b_far})")
    tgt_s = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, -40.0)
    tele = telemetry_from_pixel(pose, ground_to_pixel(pose, tgt_s[0], tgt_s[1], W, H), SOLDIER, W, H)
    check("telemetry (40m, Nam, 270)", tele is not None and abs(tele[0] - 40.0) < 1.0
          and tele[1] == "Nam" and abs(tele[2] - 270.0) < 0.01, f"({tele})")

    # --- uav_heading_deg tu 2 diem GPS (nguong 20m / 4s — xem hang so trong module) ---
    cur = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 25.0)   # 25m Bac
    h = uav_heading_deg(SOLDIER, 100.0, cur, 105.0)        # dt 5s, di 25m
    check("heading 25m Bac dt5s -> 0 (Bac)", h is not None and abs(h) < 0.01, f"({h})")
    check("heading dt3s (<4s) -> None", uav_heading_deg(SOLDIER, 100.0, cur, 103.0) is None)
    check("heading UAV dung yen (0.5m, dt100s) -> None",
          uav_heading_deg(SOLDIER, 100.0, m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 0.5), 200.0) is None)

    if failures:
        print(f"\n{len(failures)} check THAT BAI: {failures}")
        sys.exit(1)
    print("\nTOAN BO CHECK PASS")


if __name__ == "__main__":
    main()