"""
Test toan hoc tam giac phan GPS (tactical_geolocation) — doc lap, khong can phan cuong.
Xac minh: round-trip exact, ngan sach noise (sai so duong <15%), vung phu orbit, 5 guard
ray sai, bang bearing giong HUD, badge trong/ngoai tam nhinh, telemetry end-to-end, heading GPS.
Chay: .venv/bin/python test_geolocation.py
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
    lat = lat0 + dy_north / EARTH_M_PER_DEG_LAT
    lon = lon0 + dx_east / (EARTH_M_PER_DEG_LAT * math.cos(math.radians(lat0)))
    return lat, lon


def main():
    failures = []

    def check(name, cond, detail=""):
        print(f"  [{'PASS' if cond else 'FAIL'}] {name} {detail}")
        if not cond:
            failures.append(name)

    # --- Hang so nominal dong bo voi sim (chong drift) ---
    check("NOMINAL_ALT_M == SIM_UAV_ALT_M", NOMINAL_ALT_M == SIM_UAV_ALT_M)
    check("NOMINAL_FOV_DEG == SIM_FOV_DEG", NOMINAL_FOV_DEG == SIM_FOV_DEG)

    # --- Co so hoc ---
    f = focal_px(W, NOMINAL_FOV_DEG)
    check("focal_px(1280, 60) ~ 1108.5", abs(f - 1108.5) < 0.5, f"(f={f:.1f})")

    n = offset_latlon(SOLDIER[0], SOLDIER[1], 0.0, 100.0)     # Bac 100m
    check("offset_latlon Bac 100m -> dy+100",
          abs(range_bearing(SOLDIER, n)[0] - 100.0) < 0.5 and abs(range_bearing(SOLDIER, n)[1]) < 0.5)
    e = offset_latlon(SOLDIER[0], SOLDIER[1], 90.0, 100.0)    # Dong 100m
    check("offset_latlon Dong 100m -> dx+100",
          abs(range_bearing(SOLDIER, e)[0] - 100.0) < 0.5
          and abs(range_bearing(SOLDIER, e)[1] - 90.0) < 0.5)

    # --- bearing_label: 8 goc bien trung khop calculate_tactical_telemetry ---
    expected = {0: "Bắc", 45: "Đông", 90: "Đông", 135: "Đông",
                180: "Nam", 225: "Tây", 270: "Tây", 315: "Tây"}
    check("bearing_label 8 goc bien",
          all(bearing_label(c) == lab for c, lab in expected.items()),
          f"({ {c: bearing_label(c) for c in expected} })")
    check("angle_from_compass 0/90/180/270 -> 90/0/270/180",
          all(abs(angle_from_compass(c) - a) < 1e-9
              for c, a in [(0, 90), (90, 0), (180, 270), (270, 180)]))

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
        if g is None:
            n_none += 1
            continue
        back = ground_to_pixel(pose, g[0], g[1], W, H)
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
    #   calibrated (alt o1m, pitch o1, px o3px): he sau hieu chuan — phai dat
    #     median<10% VA p90<15% (sai so duong).
    #   nominal (alt o2m, pitch o3, px o5px): truoc hieu chuan — median<10%; rieng p90
    #     chi BAO CAO. Ly do: muc tieu o rìa xa vung phu (cach UAV 100-141m, alpha
    #     73-78 deg) rat nhay cam pitch — d(tan)/d(alpha) vut ngoc sat duong chan, nen
    #     sigma3 pitch mot minh da ~34% tai rìa xa -> p90 ~30%. Muon ép p90<15 thi
    #     phai do gimbal pitch on dinh (sigma < ~1.5 deg) truoc.
    def noise_run(seed, s_alt, s_pitch, s_px):
        random.seed(seed)
        e = []
        for _ in range(4000):
            uc = random.uniform(0, 360)
            uav = m_to_latlon(SOLDIER[0], SOLDIER[1], 60 * math.sin(math.radians(uc)),
                              60 * math.cos(math.radians(uc)))
            tc = random.uniform(0, 360)
            target = m_to_latlon(SOLDIER[0], SOLDIER[1], 100 * math.sin(math.radians(tc)),
                                 100 * math.cos(math.radians(tc)))
            hdg = range_bearing(uav, target)[1]
            px = ground_to_pixel(CameraPose(uav[0], uav[1], 30.0, -30.0, 60.0, hdg),
                                 target[0], target[1], W, H)
            if px is None:
                continue
            pose_n = CameraPose(uav[0], uav[1], 30.0 + random.gauss(0, s_alt),
                                -30.0 + random.gauss(0, s_pitch), 60.0, hdg)
            est = pixel_to_ground(pose_n, px[0] + random.gauss(0, s_px),
                                  px[1] + random.gauss(0, s_px), W, H)
            if est is None:
                continue
            e.append(abs(range_bearing(SOLDIER, est)[0] - 100.0) / 100.0)
        e.sort()
        return (e[len(e) // 2] if e else 1.0, e[int(0.9 * len(e))] if e else 1.0,
                len(e) / 4000)

    c_med, c_p90, c_rate = noise_run(1234, 1.0, 1.0, 3.0)
    check("noise(calibrated) valid_rate > 0.5", c_rate > 0.5, f"({c_rate:.1%})")
    check("noise(calibrated) median < 10%", c_med < 0.10, f"({c_med:.1%})")
    check("noise(calibrated) p90 < 15%", c_p90 < 0.15, f"({c_p90:.1%})")

    n_med, n_p90, n_rate = noise_run(1234, 2.0, 3.0, 5.0)
    check("noise(nominal) median < 10%", n_med < 0.10, f"({n_med:.1%})")
    print(f"  [INFO] noise(nominal pitch o3) p90={n_p90:.1%} valid={n_rate:.1%}"
          f" — duoi far-edge nhay cam pitch; can do pitch on dinh (sigma<1.5deg) de ép p90<15%")

    # --- Orbit: UAV vong R=70m quanh linh, target 40m Bac, nose huong target ---
    target = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 40.0)
    n_valid = d_err_max = c_err_max = 0.0
    for i in range(360):
        phi = float(i)
        uav = m_to_latlon(SOLDIER[0], SOLDIER[1], 70 * math.sin(math.radians(phi)),
                          70 * math.cos(math.radians(phi)))
        pose = CameraPose(uav[0], uav[1], 30.0, -30.0, 60.0, range_bearing(uav, target)[1])
        px = ground_to_pixel(pose, target[0], target[1], W, H)
        if px is None:
            continue
        est = pixel_to_ground(pose, px[0], px[1], W, H)
        if est is None:
            continue
        n_valid += 1
        d_est, c_est = range_bearing(SOLDIER, est)
        d_err_max = max(d_err_max, abs(d_est - 40.0) / 40.0)
        c_err_max = max(c_err_max, min(abs(c_est), 360 - abs(c_est)))
    check("orbit valid >= 200/360", n_valid >= 200, f"({int(n_valid)}/360)")
    check("orbit max distance err < 15%", d_err_max < 0.15, f"({d_err_max:.2%})")
    check("orbit max compass err < 2deg", c_err_max < 2.0, f"({c_err_max:.3f}deg)")

    # --- 5 guard ray sai -> None + 1 control -> khong None ---
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, -85.0, 60.0, 0.0)   # tilt 5 (gan nadir)
    check("guard alpha<=1 -> None", pixel_to_ground(p, 640, 719, W, H) is None)
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, 5.0, 60.0, 0.0)     # tilt 95 (chui len)
    check("guard alpha>=89 -> None", pixel_to_ground(p, 640, 0, W, H) is None)
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, -30.0, 60.0, 0.0)
    check("guard u<0 (ngoai frame) -> None", pixel_to_ground(p, -1, 360, W, H) is None)
    check("guard v>=H (ngoai frame) -> None", pixel_to_ground(p, 640, 720, W, H) is None)
    p = CameraPose(SOLDIER[0], SOLDIER[1], 30.0, -10.0, 60.0, 0.0)   # tilt 80
    check("guard d>300m -> None", pixel_to_ground(p, 640, 243, W, H) is None)
    check("control d~176m -> khong None", pixel_to_ground(p, 640, 354, W, H) is not None)

    # --- FOV badge: UAV 60m Bac cua linh, heading 180 (chui xuong phi linh) ---
    uav = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 60.0)
    pose = CameraPose(uav[0], uav[1], 30.0, -30.0, 60.0, 180.0)
    check("badge target 40m Nam (truoc camera) -> True",
          point_in_camera_view(pose, m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, -40.0), W, H))
    check("badge target 100m Bac (sau UAV) -> False",
          not point_in_camera_view(pose, m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 100.0), W, H))
    check("badge target 160m Nam (qua xa, ngoai frame) -> False",
          not point_in_camera_view(pose, m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, -160.0), W, H))

    # --- telemetry_from_pixel end-to-end: target 40m Nam -> (40, "Nam", 270) ---
    tgt = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, -40.0)
    px = ground_to_pixel(pose, tgt[0], tgt[1], W, H)
    tele = telemetry_from_pixel(pose, px, SOLDIER, W, H)
    check("telemetry dist ~40m", tele is not None and abs(tele[0] - 40.0) < 1.0, f"({tele})")
    check("telemetry label == Nam", tele is not None and tele[1] == "Nam")
    check("telemetry angle ~270", tele is not None and abs(tele[2] - 270.0) < 0.01)

    # --- uav_heading_deg tu 2 diem GPS ---
    cur_n = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 10.0)   # 10m Bac
    h = uav_heading_deg(SOLDIER, 100.0, cur_n, 103.0)
    check("heading 10m Bac dt3s -> 0 (Bac)", h is not None and abs(h) < 0.01, f"({h})")
    check("heading dt1s (<2s) -> None",
          uav_heading_deg(SOLDIER, 100.0, cur_n, 101.0) is None)
    cur_small = m_to_latlon(SOLDIER[0], SOLDIER[1], 0.0, 0.5)  # di 0.5m (<2m)
    check("heading di 0.5m (<2m) -> None",
          uav_heading_deg(SOLDIER, 100.0, cur_small, 103.0) is None)

    if failures:
        print(f"\n{len(failures)} check THAT BAI: {failures}")
        sys.exit(1)
    print("\nTOAN BO CHECK PASS")


if __name__ == "__main__":
    main()