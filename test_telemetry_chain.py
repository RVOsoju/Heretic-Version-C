"""
Test xich thac noi telemetry (ko can phan cuong that):
  UDP goi mo phong -> TelemetryFeed -> relative_positions
  -> is_friendly_by_gps -> minimap_units_from_feed -> render_hud

Chay: .venv/bin/python test_telemetry_chain.py
"""
import json
import math
import socket
import sys
import time
import types

import cv2
import numpy as np

from heretic_phase4_hud import make_sim_frame
from tactical_hud_renderer import render_hud
from tactical_slm import TacticalAlertGater, evaluate_alert, template_alert
from tactical_targets import (build_uav_pose, enemies_payload,
                              minimap_units_from_feed)
from tactical_telemetry_feed import (EARTH_M_PER_DEG_LAT, TelemetryFeed,
                                     is_friendly_by_gps)

TEST_PORT = 8899  # tranh xung dot port 8888 san xuat
SOLDIER = (21.0333, 105.7333)


def send_pos(sock, nid, lat, lon):
    sock.sendto(json.dumps({"id": nid, "lat": lat, "lon": lon,
                            "t": time.time()}).encode(), ("127.0.0.1", TEST_PORT))


def main():
    failures = []

    def check(name, cond, detail=""):
        print(f"  [{'PASS' if cond else 'FAIL'}] {name} {detail}")
        if not cond:
            failures.append(name)

    feed = TelemetryFeed(port=TEST_PORT, host="127.0.0.1").start()
    time.sleep(0.3)

    slat, slon = SOLDIER
    coslat = math.cos(math.radians(slat))
    # UAV: +30m Dong, +20m Bac; ally-1: -5m (Dong) - chinh xac 5m huong Tay
    uav = (slat + 20 / EARTH_M_PER_DEG_LAT,
           slon + 30 / (EARTH_M_PER_DEG_LAT * coslat))
    ally = (slat, slon - 5 / (EARTH_M_PER_DEG_LAT * coslat))
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    send_pos(tx, "uav", *uav)
    send_pos(tx, "ally-1", *ally)
    time.sleep(0.6)  # cho thread listen nhan het 2 goi

    rel = feed.relative_positions(SOLDIER)
    check("uau hien thu trong feed", "uav" in rel)
    if "uav" in rel:
        dx, dy = rel["uav"]
        check("UAV dx ~ +30m", abs(dx - 30) < 1.0, f"(dx={dx:.1f})")
        check("UAV dy ~ +20m", abs(dy - 20) < 1.0, f"(dy={dy:.1f})")
    check("ally-1 hien thu trong feed", "ally-1" in rel)
    if "ally-1" in rel:
        dx, _ = rel["ally-1"]
        check("ally dx ~ -5m", abs(dx + 5) < 1.0, f"(dx={dx:.1f})")

    # Dong doi: muc tieu nam chinh xac vi tri ally-1 (5m huong Tay)
    t_friendly = {"bearing": "Tây", "distance_m": 5.0}
    check("muc tieu o vi tri ally -> dong doi",
          is_friendly_by_gps(t_friendly, feed, SOLDIER))
    # Dich: 50m huong Dong, khong ally nao gan
    t_enemy = {"bearing": "Đông", "distance_m": 50.0}
    check("muc tieu 50m Dong -> dich", not is_friendly_by_gps(t_enemy, feed, SOLDIER))

    gps_units = minimap_units_from_feed(feed, SOLDIER)
    # Feed co ca 'uav' (+30m Dong, +20m Bac) lan 'ally-1' (-5m). Node UAV phai bi loai:
    # neu khong, may bay cua chinh minh thanh mot blip "dong doi" xanh tren radar.
    check("node UAV (+30m) bi loai khoi don vi minimap",
          len(gps_units) == 1 and abs(gps_units[0][0] + 5.0) < 1.0, f"{gps_units}")
    check("1 dot dong doi tren minimap, gan nhan 'friendly'",
          len(gps_units) == 1 and gps_units[0][2] == "friendly", f"{gps_units}")

    # Khung HUD: box sim o vi tri ally -> ve xanh (friendly), SLM im lang
    frame, box = make_sim_frame(5, "Tây")
    t = {"target": "person", "distance_m": 5.0, "bearing": "Tây", "box": box,
         "side": "friendly" if is_friendly_by_gps(t_friendly, feed, SOLDIER)
         else "enemy"}
    check("HUD phan loai friendly", t["side"] == "friendly")
    check("friendly khong vao payload SLM",
          enemies_payload([t])["detected_threats"] == [])
    path = "test_telemetry_chain_out.png"
    cv2.imwrite(path, render_hud(frame, [t], None, time.time(), gps_units))
    print(f"  [INFO] Anh kieu thuc -> {path}")

    # Kenh cau canh bao: template (mac dinh, khong Ollama) + gater ngat ngan
    check("template cau hinh dung",
          template_alert({"target": "soldier", "distance_m": 95, "bearing": "Đông"})
          == "CẢNH BÁO: Kẻ địch cách 95m hướng Đông!")
    g = TacticalAlertGater()
    payload = {"soldier_gps": {"lat": 21.0333, "lon": 105.7333},
               "detected_threats": [{"target": "soldier", "distance_m": 95.0,
                                     "bearing": "Tây", "track_id": 42}]}
    a1 = evaluate_alert(payload, g)
    check("template 95m lan 1 -> co canh bao",
          a1 is not None and a1.startswith("CẢNH BÁO:"))
    a2 = evaluate_alert(payload, g)
    check("template 95m lan 2 (chua giam 10m) -> im lang", a2 is None)

    # AC3: gater theo track_id — cut nguong 100m mot lan = dung 1 canh bao
    g3 = TacticalAlertGater()
    p3 = {"soldier_gps": {"lat": slat, "lon": slon},
          "detected_threats": [{"target": "soldier", "distance_m": 105.0,
                                "bearing": "Tây", "track_id": 7}]}
    check("AC3 105m (chua qua nguong 100m) -> im lang", evaluate_alert(p3, g3) is None)
    p3["detected_threats"][0]["distance_m"] = 95.0
    a3 = evaluate_alert(p3, g3)
    check("AC3 95m cung track (cut nguong 1 lan) -> 1 canh bao",
          a3 is not None and "95m" in a3, f"({a3})")
    check("AC3 95m lap (chua giam 10m) -> im lang", evaluate_alert(p3, g3) is None)
    # 3 target -> chon gan nhat
    g4 = TacticalAlertGater()
    p_multi = {"soldier_gps": {"lat": slat, "lon": slon},
               "detected_threats": [
                   {"target": "soldier", "distance_m": 95.0,
                    "bearing": "Tây", "track_id": 1},
                   {"target": "soldier", "distance_m": 42.0,
                    "bearing": "Đông", "track_id": 2},
                   {"target": "car", "distance_m": 60.0,
                    "bearing": "Bắc", "track_id": 3}]}
    a4 = evaluate_alert(p_multi, g4)
    check("AC3 3 target -> chon gan nhat (42m)", a4 is not None and "42m" in a4,
          f"({a4})")

    # AC4: canh bao im lang — flash overlay toan man hinh, khong am thanh
    f0, _b0 = make_sim_frame(5, "Tây")
    base = render_hud(f0, [t], "CẢNH BÁO: test", 1.0, gps_units,
                      flash=False)
    f1, _b1 = make_sim_frame(5, "Tây")
    flashed = render_hud(f1, [t], "CẢNH BÁO: test", 1.0, gps_units,
                         flash=True)
    # ~100ms = 3 khung @30fps (flash_left = 3 trong heretic_phase4_hud.py)
    check("AC4 flash overlay thay doi frame", not np.array_equal(base, flashed))

    # --- Truong optional "alt" trong payload UDP (additive: payload cu khong gui van chay) ---
    rel_before = feed.relative_positions(SOLDIER)
    tx.sendto(json.dumps({"id": "uav", "lat": uav[0], "lon": uav[1],
                          "t": time.time(), "alt": 30.0, "hdg": "rac"}).encode(),
              ("127.0.0.1", TEST_PORT))
    time.sleep(0.4)
    check("payload co alt -> extra('uav','alt') == 30.0", feed.extra("uav", "alt") == 30.0,
          f"({feed.extra('uav', 'alt')})")
    check("payload cu (ally-1, khong gui alt) -> extra None", feed.extra("ally-1", "alt") is None)
    check("field rac (hdg='rac') -> bo truong do, giu alt + vi tri khong doi",
          feed.extra("uav", "hdg") is None and feed.extra("uav", "alt") == 30.0
          and feed.fresh("uav") is not None and feed.relative_positions(SOLDIER) == rel_before)

    # --- Heading tu chuyen dong UAV: history ghi 1 diem MOI PACKET, khong phai moi frame ---
    # build_uav_pose goi moi khung; neu append theo frame, cap 32 diem cat history
    # xuong <1s tai 60 FPS -> nguong 20m/4s (uav_heading_deg) khong bao gio dat.
    args_geo = types.SimpleNamespace(uav_heading=None, cam_alt=None,
                                    cam_fov=None, cam_pitch=None)
    hist_mv = []
    # Node rieng "uav-probe": node "uav" o tren da duoc gui alt=30 (packet rac) ->
    # dung node do thi nguon cao bay la 'udp', khong test duoc nhanh 'nominal'.
    send_pos(tx, "uav-probe", slat, slon)  # packet A: dung tai vi tri lich
    t_mv0 = time.time()
    while time.time() - t_mv0 < 4.5:  # ~4.5s o toc do frame 60fps (~270 khung)
        time.sleep(1 / 60)
        build_uav_pose(feed, args_geo, "uav-probe", hist_mv, time.time())
    send_pos(tx, "uav-probe", slat,
             slon + 25 / (EARTH_M_PER_DEG_LAT * coslat))  # packet B: +25m Dong
    time.sleep(0.3)
    t_mv1 = time.time()
    pose_mv, note_mv = None, None
    while time.time() - t_mv1 < 0.6:
        time.sleep(1 / 60)
        pose_mv, note_mv = build_uav_pose(feed, args_geo, "uav-probe", hist_mv, time.time())
    check("heading tu chuyen dong: 2 packet cach 25m/~4.8s -> resolve",
          pose_mv is not None, f"(note={note_mv!r})")
    check("payload thieu alt -> nguon cao bay la nominal", note_mv == "nominal")
    hist_stat = []
    pose_st = None
    for _ in range(30):  # UAV dung yen: vi tri trung nhau moi frame -> None
        pose_st, _note_st = build_uav_pose(feed, args_geo, "uav-probe", hist_stat, time.time())
    check("UAV dung yen -> heading None (fallback anchor)", pose_st is None)

    tx.close()
    feed.stop()

    if failures:
        print(f"\n{len(failures)} check THAT BAI: {failures}")
        sys.exit(1)
    print("\nTOAN BO CHECK PASS")


if __name__ == "__main__":
    main()
