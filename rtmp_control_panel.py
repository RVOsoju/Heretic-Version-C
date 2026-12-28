"""RTMP Control Panel — dieu khien MediaMTX + HUD + do thong so tu dong.

Mot app thay the cho viec chay tung dong lenh terminal:
  1. MediaMTX tab: bat/tat mediamtx.exe, console song
  2. DJI Fly tab: nhap IP laptop -> sinh URL rtmp://IP:1935/live/stream de dan vao DJI Fly
  3. HUD tab: chon URL pull + co HUD, bat HUD subprocess, parse [FPS]/[MODE]/[GEO]
     -> FPS median/min/max + trang thai hien tai (khong can YOLO de doc)
  4. Probe tab: mo RTMP bang Cv2Source, do FPS/res/bitrate + preview (nhe hon HUD)

Chay: python rtmp_control_panel.py   (Windows, Tkinter stdlib)
"""
import os
import queue
import re
import statistics
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
HUD_PY = os.path.join(HERE, "heretic_phase4_hud.py")

FPS_RE = re.compile(r"\[FPS\] ([\d.]+)")
MODE_RE = re.compile(r"\[MODE\] (.+ -> .+)")
GEO_RE = re.compile(r"\[GEO\] (ON|OFF)(.*)")


class Panel(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Heretic — RTMP Control Panel")
        self.geometry("900x620")
        self.hud_proc = None
        self.mtx_proc = None
        self.hud_lines = queue.Queue()
        self.fps_vals = []
        self.geo_state = "—"
        self.build()
        self.after(200, self.poll_hud)

    # ---------------- UI ----------------
    def build(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab_mtx = ttk.Frame(nb); nb.add(self.tab_mtx, text="1. MediaMTX")
        self.tab_dji = ttk.Frame(nb); nb.add(self.tab_dji, text="2. DJI Fly")
        self.tab_hud = ttk.Frame(nb); nb.add(self.tab_hud, text="3. HUD")
        self.tab_probe = ttk.Frame(nb); nb.add(self.tab_probe, text="4. Probe")
        self.build_mtx(); self.build_dji(); self.build_hud(); self.build_probe()

    def label_entry(self, parent, row, label, default, width=60):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=3)
        e = ttk.Entry(parent, width=width); e.insert(0, default)
        e.grid(row=row, column=1, sticky="ew", pady=3)
        return e

    def build_mtx(self):
        f = ttk.Frame(self.tab_mtx, padding=8); f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)
        self.mtx_path = self.label_entry(f, 0, "mediamtx.exe:", "mediamtx/mediamtx_v1.22.1_windows_amd64/mediamtx.exe")
        ttk.Button(f, text="Chon file...", command=lambda: self.mtx_path.delete(0, "end") or self.mtx_path.insert(0, filedialog.askopenfilename())).grid(row=1, column=1, sticky="w")
        ttk.Button(f, text="START MediaMTX", command=self.start_mtx).grid(row=2, column=0, pady=6)
        ttk.Button(f, text="STOP", command=self.stop_mtx).grid(row=2, column=1, sticky="w", pady=6)
        self.mtx_log = tk.Text(f, height=20); self.mtx_log.grid(row=3, column=0, columnspan=2, sticky="nsew")

    def build_dji(self):
        f = ttk.Frame(self.tab_dji, padding=8); f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)
        self.dji_ip = self.label_entry(f, 0, "IP laptop (hotspot):", "192.168.137.1")
        self.dji_url = ttk.Entry(f, width=60); self.dji_url.grid(row=1, column=1, sticky="ew")
        ttk.Button(f, text="Sinh URL DJI Fly", command=self.make_dji_url).grid(row=2, column=0, pady=6)
        ttk.Button(f, text="Copy URL", command=lambda: (self.clipboard_clear(), self.clipboard_append(self.dji_url.get()))).grid(row=2, column=1, sticky="w", pady=6)
        ttk.Label(f, text="DJI Fly: Transmission -> Live Streaming Platforms -> RTMP -> dan URL nay.").grid(row=3, column=0, columnspan=2, pady=6)

    def build_hud(self):
        f = ttk.Frame(self.tab_hud, padding=8); f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)
        self.hud_url = self.label_entry(f, 0, "HUD pull URL:", "rtmp://127.0.0.1:1935/live/stream")
        self.hud_fp16 = tk.BooleanVar(value=True); ttk.Checkbutton(f, text="--fp16", variable=self.hud_fp16).grid(row=1, column=0, sticky="w")
        self.hud_geo = tk.BooleanVar(value=False); ttk.Checkbutton(f, text="--geo", variable=self.hud_geo).grid(row=1, column=1, sticky="w")
        self.cam_alt = self.label_entry(f, 2, "--cam-alt (m):", "")
        self.cam_fov = self.label_entry(f, 3, "--cam-fov (deg):", "")
        self.cam_pitch = self.label_entry(f, 4, "--cam-pitch (deg):", "")
        ttk.Button(f, text="START HUD", command=self.start_hud).grid(row=5, column=0, pady=6)
        ttk.Button(f, text="STOP HUD", command=self.stop_hud).grid(row=5, column=1, sticky="w", pady=6)
        self.hud_stats = ttk.Label(f, text="FPS: —   MODE: —   GEO: —", font=("Consolas", 11))
        self.hud_stats.grid(row=6, column=0, columnspan=2, sticky="w", pady=4)
        self.hud_log = tk.Text(f, height=14); self.hud_log.grid(row=7, column=0, columnspan=2, sticky="nsew")

    def build_probe(self):
        f = ttk.Frame(self.tab_probe, padding=8); f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)
        self.probe_url = self.label_entry(f, 0, "RTMP URL:", "rtmp://127.0.0.1:1935/live/stream")
        ttk.Button(f, text="PROBE (FPS/res/bitrate)", command=self.probe).grid(row=1, column=0, pady=6)
        self.probe_out = tk.Text(f, height=20); self.probe_out.grid(row=2, column=0, columnspan=2, sticky="nsew")

    # ---------------- MediaMTX ----------------
    def start_mtx(self):
        p = self.mtx_path.get()
        if not os.path.isfile(p):
            self.mtx_log.insert("end", f"[ERR] khong tim thay: {p}\n"); return
        self.mtx_proc = subprocess.Popen([p], cwd=os.path.dirname(p),
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.mtx_log.insert("end", f"[OK] MediaMTX chay: {p}\n")

    def stop_mtx(self):
        if self.mtx_proc:
            self.mtx_proc.terminate(); self.mtx_proc = None
            self.mtx_log.insert("end", "[OK] MediaMTX dung\n")

    # ---------------- DJI Fly ----------------
    def make_dji_url(self):
        self.dji_url.delete(0, "end")
        self.dji_url.insert(0, f"rtmp://{self.dji_ip.get()}:1935/live/stream")

    # ---------------- HUD ----------------
    def hud_cmd(self):
        cmd = [os.path.join(HERE, ".venv", "Scripts", "python.exe"), HUD_PY,
               "--source", "rtsp", "--source-url", self.hud_url.get()]
        if self.hud_fp16.get(): cmd.append("--fp16")
        if self.hud_geo.get(): cmd.append("--geo")
        for flag, ent in (("--cam-alt", self.cam_alt), ("--cam-fov", self.cam_fov), ("--cam-pitch", self.cam_pitch)):
            if ent.get().strip(): cmd += [flag, ent.get().strip()]
        return cmd

    def start_hud(self):
        env = {**os.environ, "PYTHONUNBUFFERED": "1"}
        self.hud_proc = subprocess.Popen(self.hud_cmd(), cwd=HERE, env=env,
                                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        threading.Thread(target=self.read_hud, daemon=True).start()
        self.hud_log.insert("end", f"[OK] HUD chay: {' '.join(self.hud_cmd())}\n")

    def read_hud(self):
        for line in self.hud_proc.stdout:
            self.hud_lines.put(line)

    def stop_hud(self):
        if self.hud_proc:
            self.hud_proc.terminate(); self.hud_proc = None

    def poll_hud(self):
        while not self.hud_lines.empty():
            line = self.hud_lines.get()
            self.hud_log.insert("end", line)
            self.hud_log.see("end")
            if m := FPS_RE.search(line):
                self.fps_vals.append(float(m.group(1)))
            if m := MODE_RE.search(line):
                self.hud_stats.config(text=f"FPS: {self.fps_summary()}   MODE: {m.group(1)}   GEO: {self.geo_state}")
            if m := GEO_RE.search(line):
                self.geo_state = f"{m.group(1)} {m.group(2).strip()}"
        self.after(200, self.poll_hud)

    def fps_summary(self):
        if not self.fps_vals: return "—"
        return f"median {statistics.median(self.fps_vals):.1f} / min {min(self.fps_vals):.1f} / max {max(self.fps_vals):.1f} (n={len(self.fps_vals)})"

    # ---------------- Probe ----------------
    def probe(self):
        from tactical_video_source import open_video_source
        try:
            src = open_video_source("rtsp", self.probe_url.get())
        except Exception as e:
            self.probe_out.insert("end", f"[ERR] mo stream: {e}\n"); return
        n, t0, sizes = 100, time.time(), []
        while n:
            ok, frame = src.read()
            if not ok: break
            sizes.append(frame.nbytes); n -= 1
        dt = time.time() - t0
        h, w = frame.shape[:2]
        fps = (100 - n) / dt
        bitrate = (sum(sizes) / (100 - n) * 8 * fps) / 1e6 if sizes else 0
        self.probe_out.insert("end", f"[PROBE] {w}x{h} @ {fps:.1f} FPS, bitrate ~{bitrate:.1f} Mbps\n")
        src.release()


if __name__ == "__main__":
    Panel().mainloop()
