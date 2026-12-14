"""
AC5/AC8 test: 3 che do degradation FULL -> POS-ONLY -> LOCAL

HUD chay that duoi subprocess (--headless --cpu) voi source file video ngan
(tu sinh bang cv2.VideoWriter) + sender UDP node "uav" 0.5Hz trong process
(PositionSim, giong huong dan test_link_loss). Chi doc log [MODE] cua HUD —
khong can man hinh, khong can GPU:
  A) video song → mode dau FULL
  B) het file video → POS-ONLY (freeze frame cuoi — freeze KHONG phai exit)
  C) dung sender → LOCAL sau <= STALE_AFTER_S + dung sai (TTL 5s la co che
     degradation co san cua TelemetryFeed, khong doi)
  D) process HUD song xuyen suot (khong crash), ket thuc bang terminate()

Chuyen FULL→POS-ONLY la tuc thi (cung mot vong lap khi read() fail); chuyen
POS-ONLY→LOCAL bi gioi boi TTL 5s cua feed — do la yeu cau "<=5s" cua spec.
Port 8888: chay test nay khi khong co HUD/instance nao khac dang nghe port do.
Chay: .venv/bin/python test_degradation_modes.py
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

import cv2
import numpy as np

from tactical_telemetry_feed import (EARTH_M_PER_DEG_LAT, STALE_AFTER_S,
                                     TELEMETRY_PORT)
from udp_position_sender import PositionSim

VIDEO_FRAMES = 30
VIDEO_FPS = 10            # ~3s video
SENDER_INTERVAL = 0.5
STARTUP_TIMEOUT = 150     # lan dau nap model YOLO co the cham (CPU)
LOCAL_TIMEOUT = STALE_AFTER_S + 1.5  # TTL 5s + packet cuoi chua het tuoi + do tre vong lap


def make_test_video(path_base):
    """Video xam 320x240 ngan. YOLO khong can nhan dien gi cu: che do link do
    cap.read() thanh/cong quyet dinh, khong phai chat luong detection."""
    frame = np.full((240, 320, 3), 40, dtype=np.uint8)
    for fourcc, ext in (("mp4v", ".mp4"), ("MJPG", ".avi")):
        path = path_base + ext
        writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*fourcc),
                                 VIDEO_FPS, (320, 240))
        if writer.isOpened():
            for _ in range(VIDEO_FRAMES):
                writer.write(frame)
            writer.release()
            return path
        writer.release()
    raise RuntimeError("khong tao duoc video test (VideoWriter tu choi codec)")


class HudLog:
    """Doc stdout cua HUD process bang thread (tranh chan pipe) + cho mot dong
    chua needle nhan sau moc thoi gian `since`."""

    def __init__(self, proc):
        self.proc = proc
        self.lines = []
        self.lock = threading.Lock()
        self.eof = False
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        for raw in self.proc.stdout:
            with self.lock:
                self.lines.append((time.time(), raw.rstrip()))
        with self.lock:
            self.eof = True

    def wait(self, needle, timeout, since=0.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self.lock:
                for t, line in self.lines:
                    if needle in line and t >= since:
                        return t, line
                eof = self.eof
            if eof:
                return None  # process chet som — khong co dong nao nua
            time.sleep(0.05)
        return None


def main():
    failures = []

    def check(name, cond, detail=""):
        print(f"  [{'PASS' if cond else 'FAIL'}] {name} {detail}")
        if not cond:
            failures.append(name)

    tmp = tempfile.mkdtemp(prefix="degrad_modes_")
    video = make_test_video(os.path.join(tmp, "src"))
    here = os.path.dirname(os.path.abspath(__file__))
    cmd = [sys.executable, os.path.join(here, "heretic_phase4_hud.py"),
           "--video", video, "--telemetry", "--headless", "--cpu"]
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    t_start = time.time()
    hud = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, bufsize=1, env=env, cwd=here)
    hud_log = HudLog(hud)

    stop = threading.Event()
    sent = [0]

    def run_sender():
        tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        lat0 = 21.0333 + 20 / EARTH_M_PER_DEG_LAT
        sim = PositionSim(lat0, 105.7333, bearing_deg=90.0, speed_mps=1.4)
        while not stop.is_set():
            now = time.time()
            lat, lon = sim.position_at(now)
            tx.sendto(json.dumps({"id": "uav", "lat": lat, "lon": lon,
                                  "t": now}).encode(), ("127.0.0.1", TELEMETRY_PORT))
            sent[0] += 1
            time.sleep(SENDER_INTERVAL)
        tx.close()

    sender_th = threading.Thread(target=run_sender, daemon=True)
    sender_th.start()

    try:
        # --- A) video song → FULL ---
        print("[A] Cho HUD vao vong lap (nap model YOLO co the mat va lay)...")
        hit = hud_log.wait("[MODE]", STARTUP_TIMEOUT, since=t_start)
        check("A: HUD log [MODE] dau tien", hit is not None)
        if hit:
            check("A: mode dau = FULL (video con song)", "FULL" in hit[1], f"| {hit[1]}")
        check("A: process HUD song", hud.poll() is None)

        # --- B) het video → POS-ONLY (freeze, khong exit) ---
        print("[B] Cho het file video (30 khung ~3s sau khi vao vong lap)...")
        hit = hud_log.wait("POS-ONLY", STARTUP_TIMEOUT)
        check("B: mat video chuyen sang POS-ONLY", hit is not None)
        check("B: process HUD song khi POS-ONLY (freeze khong crash)",
              hud.poll() is None)

        # --- C) dung sender → LOCAL trong vong TTL ---
        print("[C] Cat link telemetry (dung sender)...")
        t_kill = time.time()
        stop.set()
        sender_th.join(timeout=3)
        hit = hud_log.wait("LOCAL", LOCAL_TIMEOUT + 5, since=t_kill)
        if hit:
            dt = hit[0] - t_kill
            check("C: mat link telemetry chuyen sang LOCAL", True, f"| sau {dt:.1f}s")
            check(f"C: LOCAL trong vong STALE_AFTER_S + dung sai ({LOCAL_TIMEOUT:.1f}s)",
                  dt <= LOCAL_TIMEOUT, f"({dt:.1f}s)")
        else:
            check("C: mat link telemetry chuyen sang LOCAL", False,
                  f"(khong thay trong {LOCAL_TIMEOUT + 5:.0f}s)")
        check("C: process HUD song o LOCAL", hud.poll() is None)
        check("C: sender da gui du goi truoc khi cat", sent[0] >= 3, f"({sent[0]} goi)")
    finally:
        stop.set()
        hud.terminate()
        try:
            hud.wait(timeout=5)
        except subprocess.TimeoutExpired:
            hud.kill()
        err = hud.stderr.read()
        shutil.rmtree(tmp, ignore_errors=True)
        if failures and err.strip():
            print("\n--- stderr HUD (500 chuoi cuoi) ---")
            print(err.strip()[-500:])

    if failures:
        print(f"\n{len(failures)} check THAT BAI: {failures}")
        sys.exit(1)
    print("\nTOAN BO CHECK PASS — FULL -> POS-ONLY -> LOCAL, khong crash")


if __name__ == "__main__":
    main()