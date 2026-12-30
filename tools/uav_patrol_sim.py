"""UAV patrol sim — bay vòng 5 waypoint quanh lính, phát UDP 8888 1Hz có alt.
Môi trường UDP cho HUD (không MAVLink). --follow-est: nghe estimate từ HUD (UDP 8889)
-> follow closed-loop, hết tín hiệu -> về route.
"""
import argparse
import json
import socket
import threading
import time
from collections import deque

from heretic.uav_route import (advance, follow_waypoint, leg_guidance, patrol_route)


def est_listener(port, ests, timeout=3.0):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", port))
    sock.settimeout(1.0)
    while True:
        try:
            data, _ = sock.recvfrom(512)
            pkt = json.loads(data)
            if pkt.get("id") == "est-target":
                ests.append((pkt["lat"], pkt["lon"], time.time()))
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8888)
    ap.add_argument("--lat", type=float, default=21.0333)
    ap.add_argument("--lon", type=float, default=105.7333)
    ap.add_argument("--radius", type=float, default=60.0)
    ap.add_argument("--speed", type=float, default=5.0)
    ap.add_argument("--alt", type=float, default=30.0)
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--duration", type=float, default=0)
    ap.add_argument("--follow-est", action="store_true")
    ap.add_argument("--est-port", type=int, default=8889)
    ap.add_argument("--smooth-window", type=int, default=5)
    ap.add_argument("--est-timeout", type=float, default=3.0)
    ap.add_argument("--point-at-target", action="store_true")
    args = ap.parse_args()

    route = patrol_route((args.lat, args.lon), args.radius)
    pos = route[0]
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ests = deque(maxlen=args.smooth_window)
    if args.follow_est:
        threading.Thread(target=est_listener, args=(args.est_port, ests), daemon=True).start()

    t0 = time.time()
    leg = 0
    while args.duration <= 0 or time.time() - t0 < args.duration:
        target = None
        if args.follow_est and ests and time.time() - ests[-1][2] < args.est_timeout:
            target = (sum(e[0] for e in ests) / len(ests), sum(e[1] for e in ests) / len(ests))
        if target:
            wp = follow_waypoint(pos, target)
            mode = f"FOLLOW est ({len(ests)} mau)"
        else:
            wp = route[leg % len(route)]
            mode = f"route leg {leg % len(route) + 1}/{len(route)}"
        bearing, dist = leg_guidance(pos, wp)
        pos, arrived = advance(pos, wp, args.speed, args.interval)
        if arrived:
            leg += 1
        pkt = {"id": "uav", "lat": pos[0], "lon": pos[1], "t": time.time(), "alt": args.alt}
        sock.sendto(json.dumps(pkt).encode(), (args.target, args.port))
        print(f"[{time.time() - t0:6.1f}s] {mode} bearing {bearing:.0f} dist {dist:.0f}m", flush=True)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
