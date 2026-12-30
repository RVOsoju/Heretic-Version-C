"""Heretic Version C — 1-Click Local Desktop App (Full-Screen Launcher).

Tự động hóa toàn bộ khởi động hệ thống trên laptop cá nhân (không cần mở terminal):
  1. Mở lên khớp toàn màn hình thiết bị (maximized, F11 bật/tắt không viền).
  2. Tự khởi động MediaMTX (:1935) và Ollama (qwen2.5:3b), dò IP Mobile Hotspot (192.168.137.1).
  3. Hiển thị rõ đường link RTMP để dán vào DJI Fly (Transmission -> Live Streaming -> RTMP).
  4. Tự phát hiện khi DJI Fly bắt đầu phát stream lên `live/stream` -> tự chuyển sang HUD
     toàn màn hình chạy đồng bộ YOLO26s + Tracking + Radar + Cố vấn CQB tiếng Việt.
  5. Khi đóng HUD (q / Esc) -> tự quay lại màn hình Launcher; khi thoát app -> dọn sạch tiến trình.

Chạy trực tiếp:
    .venv\\Scripts\\pythonw.exe -m tools.heretic_launcher
"""
import atexit
import ctypes
import json
import os
import queue
import re
import socket
import statistics
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.request

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TOOLS_DIR)
VENV_PY = os.path.join(REPO_ROOT, ".venv", "Scripts", "python.exe")
PYTHON_EXE = VENV_PY if os.path.isfile(VENV_PY) else sys.executable
MEDIAMTX_EXE = os.path.join(REPO_ROOT, "mediamtx", "mediamtx_v1.22.1_windows_amd64", "mediamtx.exe")
PREFS_FILE = os.path.join(TOOLS_DIR, ".launcher_prefs.json")
DEFAULT_DEMO_VIDEO = os.path.join(REPO_ROOT, "assets", "k2_4_combat.mp4")

RTMP_PORT = 1935
RTMP_PATH = "live/stream"
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"

# Regex bắt trạng thái từ stdout MediaMTX và HUD
MTX_PUB_RE = re.compile(r"is publishing to path ['\"]?live/stream['\"]?", re.IGNORECASE)
MTX_UNPUB_RE = re.compile(r"(stopped publishing|closed|destroyed).*live/stream", re.IGNORECASE)
FPS_RE = re.compile(r"\[FPS\]\s+([\d.]+)")
MODE_RE = re.compile(r"\[MODE\]\s+(.+?\s*->\s*\S+)")
GEO_RE = re.compile(r"\[GEO\]\s+(ON|OFF)(.*)")
ADV_RE = re.compile(r"\[ADVISOR\s+#(\d+)\]\s+(\S+).*?act=(\S+).*?plan=(.*)")

# Bảng màu Tactical Dark UI
BG = "#0D1310"
CARD = "#141D18"
CARD_ALT = "#1A2620"
BORDER = "#294134"
ACCENT = "#00D67D"
ACCENT_DARK = "#009958"
CYAN = "#52E5FF"
AMBER = "#F5B82E"
RED = "#FF5464"
TEXT = "#ECF5EE"
MUTED = "#8EA898"
BTN_BG = "#1F3027"

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _enable_dpi_awareness():
    """Giữ chữ sắc nét trên màn hình Windows scale 125%/150%."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def kill_process_tree(proc):
    """Diệt sạch CẢ CÂY tiến trình (quan trọng trên Windows vì .venv\\python.exe tạo child process)."""
    if proc is None:
        return
    pid = getattr(proc, "pid", None)
    if pid is None:
        return
    if sys.platform == "win32":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW, timeout=3,
            )
            return
        except Exception:
            pass
    try:
        proc.terminate()
        proc.wait(timeout=1.5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def is_port_open(host, port, timeout=0.4):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def detect_local_ips():
    """Tìm danh sách IPv4 cục bộ, ưu tiên 192.168.137.1 (Windows Mobile Hotspot)."""
    ips = []
    try:
        out = subprocess.check_output(
            ["ipconfig"], text=True, errors="ignore",
            creationflags=CREATE_NO_WINDOW, timeout=3,
        )
        for m in re.finditer(r"IPv4[^:]*:\s*(\d+\.\d+\.\d+\.\d+)", out):
            ip = m.group(1)
            if not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    ips.sort(key=lambda x: (0 if x == "192.168.137.1" else (1 if x.startswith("192.168.") else 2), x))
    return ips


def check_ollama():
    """Trả (running: bool, has_qwen: bool)."""
    try:
        with urllib.request.urlopen(OLLAMA_TAGS_URL, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            names = [m.get("name", "") for m in data.get("models", [])]
            return True, any("qwen2.5:3b" in n for n in names)
    except Exception:
        return False, False


def load_prefs():
    defaults = {
        "fp16": True,
        "advisor": True,
        "telemetry": True,
        "geo": False,
        "follow": False,
        "fullscreen": True,
        "auto_launch": True,
        "gps_port": "",
        "cam_alt": "",
        "cam_fov": "",
        "cam_pitch": "",
        "demo_video": DEFAULT_DEMO_VIDEO if os.path.isfile(DEFAULT_DEMO_VIDEO) else "",
    }
    if os.path.isfile(PREFS_FILE):
        try:
            with open(PREFS_FILE, encoding="utf-8") as f:
                defaults.update(json.load(f))
        except Exception:
            pass
    return defaults


def save_prefs(data):
    try:
        with open(PREFS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class HereticLauncher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HERETIC VERSION C — Trạm Điều Khiển Chiến Thuật UAV")
        self.configure(bg=BG)
        self.minsize(1024, 640)

        # Khớp toàn màn hình thiết bị ngay khi mở
        self._borderless = False
        try:
            self.state("zoomed")
        except Exception:
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            self.geometry(f"{sw}x{sh}+0+0")

        self.bind("<F11>", self.toggle_borderless)
        self.bind("<Escape>", self._exit_borderless)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.prefs = load_prefs()
        self.mtx_proc = None
        self.mtx_owned = False
        self.ollama_proc = None
        self.hud_proc = None
        self.stream_live = False
        self.auto_triggered = False

        self.log_q = queue.Queue()
        self.event_q = queue.Queue()
        self.fps_vals = []
        self.cur_mode = "CHỜ KHỞI CHẠY"
        self.cur_geo = "TẮT"
        self.cur_advisor = "Chưa có đề xuất"

        self._setup_styles()
        self._build_ui()
        atexit.register(self._cleanup_processes)

        self.after(150, self._poll_queues)
        self.after(300, self._start_preflight)
        self.after(5000, self._periodic_status_refresh)

    # ---------------- Styles & Layout ----------------
    def _setup_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TCombobox", fieldbackground=CARD_ALT, background=BTN_BG,
                        foreground=TEXT, arrowcolor=CYAN, bordercolor=BORDER)
        style.map("TCombobox", fieldbackground=[("readonly", CARD_ALT)],
                  foreground=[("readonly", TEXT)])

    def _make_card(self, parent, title=None):
        box = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        if title:
            hdr = tk.Label(box, text=title, bg=CARD, fg=ACCENT,
                           font=("Segoe UI", 11, "bold"), anchor="w")
            hdr.pack(fill="x", padx=14, pady=(10, 4))
            tk.Frame(box, bg=BORDER, height=1).pack(fill="x", padx=12, pady=(0, 8))
        return box

    def _build_ui(self):
        # ===== HEADER BAR =====
        header = tk.Frame(self, bg="#0A0F0C", height=58, highlightbackground=BORDER, highlightthickness=1)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        tk.Label(header, text="HERETIC VERSION C", bg="#0A0F0C", fg=ACCENT,
                 font=("Segoe UI", 16, "bold")).pack(side="left", padx=(18, 10))
        tk.Label(header, text="HỆ THỐNG HUD CHIẾN THUẬT UAV + CỐ VẤN CQB TIẾNG VIỆT",
                 bg="#0A0F0C", fg=MUTED, font=("Segoe UI", 10)).pack(side="left")

        tk.Button(header, text="Thoát hệ thống", command=self.on_close,
                  bg="#3A181D", fg="#FF8A95", activebackground="#55222A", activeforeground=TEXT,
                  relief="flat", font=("Segoe UI", 10, "bold"), padx=14, pady=5,
                  cursor="hand2").pack(side="right", padx=(6, 16), pady=10)
        self.btn_fs = tk.Button(header, text="Toàn màn hình (F11)", command=self.toggle_borderless,
                                bg=BTN_BG, fg=TEXT, activebackground="#2B4236", activeforeground=TEXT,
                                relief="flat", font=("Segoe UI", 10), padx=12, pady=5,
                                cursor="hand2")
        self.btn_fs.pack(side="right", padx=6, pady=10)

        # ===== STATUS STRIP (5 ĐÈN HỆ THỐNG) =====
        strip = tk.Frame(self, bg=BG)
        strip.pack(fill="x", padx=16, pady=(12, 8))
        self.pills = {}
        pill_defs = [
            ("mtx", "MediaMTX (:1935)"),
            ("ollama", "Ollama LLM"),
            ("hotspot", "Hotspot IP"),
            ("models", "YOLO + VLM + RAG"),
            ("stream", "Stream DJI Fly"),
        ]
        for idx, (key, label) in enumerate(pill_defs):
            strip.columnconfigure(idx, weight=1)
            f = tk.Frame(strip, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            f.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 8, 0))
            tk.Label(f, text=label, bg=CARD, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(6, 0))
            lbl = tk.Label(f, text="Đang kiểm tra...", bg=CARD, fg=AMBER, font=("Segoe UI", 10, "bold"))
            lbl.pack(anchor="w", padx=12, pady=(2, 8))
            self.pills[key] = lbl

        # ===== MAIN CONTENT (2 CỘT TRÊN + MONITOR DƯỚI) =====
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(4, 14))
        body.columnconfigure(0, weight=13)
        body.columnconfigure(1, weight=10)
        body.rowconfigure(0, weight=11)
        body.rowconfigure(1, weight=10)

        # --- CỘT TRÁI: KẾT NỐI DJI FLY ---
        left = self._make_card(body, "1. KẾT NỐI STREAM DJI FLY (TỰ ĐỘNG CHUYỂN SANG HUD)")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))

        ip_row = tk.Frame(left, bg=CARD)
        ip_row.pack(fill="x", padx=14, pady=(2, 6))
        tk.Label(ip_row, text="IP Laptop (ưu tiên Hotspot 192.168.137.1):", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 10)).pack(side="left")
        self.ip_var = tk.StringVar(value="192.168.137.1")
        self.ip_combo = ttk.Combobox(ip_row, textvariable=self.ip_var, width=18, state="readonly",
                                     font=("Consolas", 11))
        self.ip_combo.pack(side="left", padx=10)
        self.ip_combo.bind("<<ComboboxSelected>>", lambda _e: self._refresh_url_display())
        tk.Button(ip_row, text="Quét lại IP", command=self._refresh_ips,
                  bg=BTN_BG, fg=TEXT, relief="flat", font=("Segoe UI", 9), padx=10, pady=3,
                  cursor="hand2").pack(side="left", padx=4)
        tk.Button(ip_row, text="Mở cài đặt Hotspot", command=self._open_hotspot_settings,
                  bg="#2C2B18", fg=AMBER, relief="flat", font=("Segoe UI", 9, "bold"), padx=10, pady=3,
                  cursor="hand2").pack(side="right")

        self.hotspot_warn = tk.Label(left, text="", bg=CARD, fg=AMBER,
                                     font=("Segoe UI", 9), anchor="w")
        self.hotspot_warn.pack(fill="x", padx=14, pady=(0, 4))

        # Hộp đường link lớn
        url_box = tk.Frame(left, bg="#0A100D", highlightbackground=CYAN, highlightthickness=1)
        url_box.pack(fill="x", padx=14, pady=(4, 10))
        tk.Label(url_box, text="ĐƯỜNG LINK DÁN VÀO DJI FLY (Transmission → Live Streaming Platforms → RTMP):",
                 bg="#0A100D", fg=MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(8, 2))

        url_inner = tk.Frame(url_box, bg="#0A100D")
        url_inner.pack(fill="x", padx=12, pady=(0, 10))
        self.url_var = tk.StringVar(value=f"rtmp://192.168.137.1:{RTMP_PORT}/{RTMP_PATH}")
        url_entry = tk.Entry(url_inner, textvariable=self.url_var, readonlybackground="#0A100D",
                             fg=CYAN, font=("Consolas", 18, "bold"), bd=0, state="readonly",
                             highlightthickness=0)
        url_entry.pack(side="left", fill="x", expand=True)
        self.btn_copy = tk.Button(url_inner, text="COPY LINK", command=self._copy_url,
                                  bg=ACCENT, fg="#06120B", activebackground="#2CF09B",
                                  relief="flat", font=("Segoe UI", 11, "bold"), padx=18, pady=7,
                                  cursor="hand2")
        self.btn_copy.pack(side="right", padx=(10, 0))

        # Trạng thái chờ stream nổi bật
        self.stream_banner = tk.Label(
            left,
            text="● ĐANG CHỜ TÍN HIỆU STREAM TỪ DJI FLY...",
            bg="#1F2617", fg=AMBER, font=("Segoe UI", 12, "bold"),
            anchor="w", padx=14, pady=10,
        )
        self.stream_banner.pack(fill="x", padx=14, pady=(2, 8))

        self.var_auto = tk.BooleanVar(value=self.prefs["auto_launch"])
        tk.Checkbutton(
            left,
            text="Tự động mở HUD toàn màn hình ngay khi DJI Fly kết nối thành công",
            variable=self.var_auto, command=self._save_current_prefs,
            bg=CARD, fg=TEXT, selectcolor=CARD_ALT, activebackground=CARD, activeforeground=TEXT,
            font=("Segoe UI", 10),
        ).pack(anchor="w", padx=14, pady=(0, 6))

        guide = (
            "Hướng dẫn nhanh:  (1) Bật Mobile Hotspot laptop (heretic) & nối iPhone vào Wi-Fi này  "
            "→  (2) Mở DJI Fly → Transmission → Live Streaming Platforms → RTMP  "
            "→  (3) Dán đường link trên và bấm Start (HUD sẽ tự động mở)."
        )
        tk.Label(left, text=guide, bg=CARD, fg=MUTED, font=("Segoe UI", 9),
                 wraplength=680, justify="left").pack(fill="x", padx=14, pady=(0, 10))

        # --- CỘT PHẢI: CẤU HÌNH & KHỞI CHẠY ---
        right = self._make_card(body, "2. CẤU HÌNH CHẠY & ĐIỀU KHIỂN HUD")
        right.grid(row=0, column=1, sticky="nsew", pady=(0, 10))

        opts = tk.Frame(right, bg=CARD)
        opts.pack(fill="x", padx=14, pady=(2, 8))
        opts.columnconfigure(0, weight=1)
        opts.columnconfigure(1, weight=1)

        self.var_fp16 = tk.BooleanVar(value=self.prefs["fp16"])
        self.var_advisor = tk.BooleanVar(value=self.prefs["advisor"])
        self.var_telemetry = tk.BooleanVar(value=self.prefs["telemetry"])
        self.var_geo = tk.BooleanVar(value=self.prefs["geo"])
        self.var_follow = tk.BooleanVar(value=self.prefs["follow"])
        self.var_hud_fs = tk.BooleanVar(value=self.prefs["fullscreen"])

        checks = [
            (self.var_fp16, "Tăng tốc GPU FP16 (--fp16)"),
            (self.var_advisor, "Cố vấn CQB tiếng Việt (--advisor)"),
            (self.var_telemetry, "Nhận GPS đồng đội/UAV (--telemetry)"),
            (self.var_geo, "Tam giác phân GPS (--geo)"),
            (self.var_follow, "Chỉ hướng bay theo (--follow)"),
            (self.var_hud_fs, "HUD toàn màn hình (--fullscreen)"),
        ]
        for idx, (var, text) in enumerate(checks):
            tk.Checkbutton(
                opts, text=text, variable=var, command=self._save_current_prefs,
                bg=CARD, fg=TEXT, selectcolor=CARD_ALT, activebackground=CARD, activeforeground=TEXT,
                font=("Segoe UI", 10), anchor="w",
            ).grid(row=idx // 2, column=idx % 2, sticky="w", pady=3, padx=(0, 8))

        # Tham số nâng cao gọn trên 1 hàng
        adv = tk.Frame(right, bg=CARD)
        adv.pack(fill="x", padx=14, pady=(4, 10))
        self.ent_gps = self._mini_field(adv, 0, "GPS COM:", self.prefs["gps_port"], 9)
        self.ent_alt = self._mini_field(adv, 1, "Alt (m):", self.prefs["cam_alt"], 7)
        self.ent_fov = self._mini_field(adv, 2, "FOV (°):", self.prefs["cam_fov"], 7)
        self.ent_pitch = self._mini_field(adv, 3, "Pitch (°):", self.prefs["cam_pitch"], 7)

        # Các nút điều khiển lớn
        btns = tk.Frame(right, bg=CARD)
        btns.pack(fill="x", padx=14, pady=(4, 8))
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)

        self.btn_live = tk.Button(
            btns, text="▶  MỞ HUD LIVE (RTMP)", command=self.launch_hud_rtmp,
            bg=ACCENT, fg="#06120B", activebackground="#2CF09B",
            relief="flat", font=("Segoe UI", 11, "bold"), pady=11, cursor="hand2",
        )
        self.btn_live.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        self.btn_demo = tk.Button(
            btns, text="🎬  CHẠY DEMO VIDEO OFFLINE", command=self.launch_hud_demo,
            bg="#1D3545", fg=CYAN, activebackground="#27475C", activeforeground=TEXT,
            relief="flat", font=("Segoe UI", 10, "bold"), pady=9, cursor="hand2",
        )
        self.btn_demo.grid(row=1, column=0, sticky="ew", padx=(0, 6))

        self.btn_stop = tk.Button(
            btns, text="■  DỪNG HUD", command=self.stop_hud, state="disabled",
            bg="#3A181D", fg="#FF8A95", disabledforeground="#664045",
            activebackground="#55222A", activeforeground=TEXT,
            relief="flat", font=("Segoe UI", 10, "bold"), pady=9, cursor="hand2",
        )
        self.btn_stop.grid(row=1, column=1, sticky="ew", padx=(6, 0))

        tk.Label(
            right,
            text="Phím tắt trong cửa sổ HUD:   [F] Bật/tắt toàn màn hình   ·   [Q] hoặc [Esc] Đóng HUD quay lại đây",
            bg=CARD, fg=MUTED, font=("Segoe UI", 9),
        ).pack(anchor="w", padx=14, pady=(4, 10))

        # --- KHUNG DƯỚI: GIÁM SÁT LIVE & CONSOLE LOG ---
        bottom = self._make_card(body, "3. GIÁM SÁT TRỰC TIẾP & NHẬT KÝ HỆ THỐNG")
        bottom.grid(row=1, column=0, columnspan=2, sticky="nsew")

        stats_bar = tk.Frame(bottom, bg=CARD_ALT, highlightbackground=BORDER, highlightthickness=1)
        stats_bar.pack(fill="x", padx=14, pady=(0, 8))
        self.lbl_stats = tk.Label(
            stats_bar,
            text="FPS: —   |   LINK: CHỜ KHỞI CHẠY   |   GEO: TẮT   |   CỐ VẤN CQB: Chưa có đề xuất",
            bg=CARD_ALT, fg=CYAN, font=("Consolas", 10, "bold"), anchor="w", padx=10, pady=7,
        )
        self.lbl_stats.pack(side="left", fill="x", expand=True)
        tk.Button(stats_bar, text="Xóa log", command=self._clear_log,
                  bg=BTN_BG, fg=MUTED, relief="flat", font=("Segoe UI", 9), padx=10, pady=3,
                  cursor="hand2").pack(side="right", padx=8, pady=4)

        log_wrap = tk.Frame(bottom, bg="#080D0A")
        log_wrap.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.log_text = tk.Text(
            log_wrap, bg="#080D0A", fg="#CFE6D6", insertbackground=TEXT,
            font=("Consolas", 9), relief="flat", wrap="word", state="disabled",
        )
        scroll = ttk.Scrollbar(log_wrap, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)

    def _mini_field(self, parent, col, label, default, width):
        parent.columnconfigure(col, weight=1)
        f = tk.Frame(parent, bg=CARD)
        f.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
        tk.Label(f, text=label, bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        e = tk.Entry(f, width=width, bg=CARD_ALT, fg=TEXT, insertbackground=TEXT,
                     relief="flat", font=("Consolas", 10), highlightbackground=BORDER, highlightthickness=1)
        e.insert(0, default)
        e.pack(fill="x", pady=(2, 0))
        return e

    # ---------------- Window & Preferences ----------------
    def toggle_borderless(self, _event=None):
        self._borderless = not self._borderless
        self.attributes("-fullscreen", self._borderless)
        self.btn_fs.config(text="Thoát toàn màn hình (Esc)" if self._borderless else "Toàn màn hình (F11)")

    def _exit_borderless(self, _event=None):
        if self._borderless:
            self.toggle_borderless()

    def _save_current_prefs(self):
        save_prefs({
            "fp16": self.var_fp16.get(),
            "advisor": self.var_advisor.get(),
            "telemetry": self.var_telemetry.get(),
            "geo": self.var_geo.get(),
            "follow": self.var_follow.get(),
            "fullscreen": self.var_hud_fs.get(),
            "auto_launch": self.var_auto.get(),
            "gps_port": self.ent_gps.get().strip(),
            "cam_alt": self.ent_alt.get().strip(),
            "cam_fov": self.ent_fov.get().strip(),
            "cam_pitch": self.ent_pitch.get().strip(),
            "demo_video": self.prefs.get("demo_video", ""),
        })

    def _set_pill(self, key, text, color):
        self.pills[key].config(text=text, fg=color)

    def _log(self, msg):
        self.log_q.put(f"[{time.strftime('%H:%M:%S')}] {msg}\n")

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    # ---------------- Preflight & Auto Services ----------------
    def _start_preflight(self):
        self._check_local_models()
        self._refresh_ips_async()
        threading.Thread(target=self._boot_services_worker, daemon=True).start()

    def _check_local_models(self):
        has_yolo = os.path.isfile(os.path.join(REPO_ROOT, "weights", "yolo26s-military-6c-1280.pt"))
        has_vlm = os.path.isfile(os.path.join(REPO_ROOT, "advisor", "models", "qwen2.5-vl-3b-q4km.gguf"))
        has_rag = os.path.isfile(os.path.join(REPO_ROOT, "advisor", "rag_index.faiss"))
        if has_yolo and has_vlm and has_rag:
            self._set_pill("models", "● Đủ YOLO + VLM + RAG", ACCENT)
        elif has_yolo:
            miss = [n for n, ok in (("VLM", has_vlm), ("RAG", has_rag)) if not ok]
            self._set_pill("models", f"▲ YOLO OK (thiếu {','.join(miss)})", AMBER)
        else:
            self._set_pill("models", "✖ Thiếu weight YOLO", RED)

    def _refresh_ips_async(self):
        """Quét IP ở thread nền để KHÔNG BAO GIỜ làm đơ giao diện Tkinter."""
        threading.Thread(target=lambda: self.event_q.put(("ips", detect_local_ips())), daemon=True).start()

    def _apply_ips(self, ips):
        prev = self.ip_var.get()
        if not ips:
            ips = ["192.168.137.1"]
        self.ip_combo["values"] = ips
        if "192.168.137.1" in ips:
            self.ip_var.set("192.168.137.1")
            self._set_pill("hotspot", "● 192.168.137.1 (Hotspot)", ACCENT)
            self.hotspot_warn.config(text="")
            if prev != "192.168.137.1":
                self._log("[LAUNCHER] Phát hiện Mobile Hotspot 192.168.137.1 — đã tự cập nhật link!")
        else:
            if prev not in ips:
                self.ip_var.set(ips[0])
            self._set_pill("hotspot", f"▲ {self.ip_var.get()} (chưa bật Hotspot)", AMBER)
            self.hotspot_warn.config(
                text="Lưu ý: Chưa thấy IP Mobile Hotspot 192.168.137.1 — bấm 'Mở cài đặt Hotspot' để bật Wi-Fi phát từ laptop."
            )
        self._refresh_url_display()

    def _refresh_ips(self):
        self._refresh_ips_async()

    def _refresh_url_display(self):
        ip = self.ip_var.get().strip() or "192.168.137.1"
        self.url_var.set(f"rtmp://{ip}:{RTMP_PORT}/{RTMP_PATH}")

    def _copy_url(self):
        url = self.url_var.get()
        self.clipboard_clear()
        self.clipboard_append(url)
        self.btn_copy.config(text="ĐÃ COPY!", bg="#2CF09B")
        self._log(f"[LAUNCHER] Đã copy URL DJI Fly: {url}")
        self.after(1500, lambda: self.btn_copy.config(text="COPY LINK", bg=ACCENT))

    def _open_hotspot_settings(self):
        try:
            os.startfile("ms-settings:network-mobilehotspot")
        except Exception as e:
            self._log(f"[WARN] Không mở được cài đặt Hotspot: {e}")

    def _boot_services_worker(self):
        # 1. MediaMTX
        if is_port_open("127.0.0.1", RTMP_PORT):
            self._log("[MEDIAMTX] Đã thấy MediaMTX đang lắng nghe cổng 1935.")
            self.event_q.put(("pill", "mtx", "● Đang chạy (:1935)", ACCENT))
            self.event_q.put(("pill", "stream", "● Chờ DJI Fly...", AMBER))
        elif os.path.isfile(MEDIAMTX_EXE):
            try:
                self.mtx_proc = subprocess.Popen(
                    [MEDIAMTX_EXE],
                    cwd=os.path.dirname(MEDIAMTX_EXE),
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace",
                    creationflags=CREATE_NO_WINDOW,
                )
                self.mtx_owned = True
                threading.Thread(target=self._read_mtx_stdout, daemon=True).start()
                time.sleep(0.8)
                if is_port_open("127.0.0.1", RTMP_PORT):
                    self._log("[MEDIAMTX] Tự động khởi động thành công (:1935).")
                    self.event_q.put(("pill", "mtx", "● Đang chạy (:1935)", ACCENT))
                    self.event_q.put(("pill", "stream", "● Chờ DJI Fly...", AMBER))
                else:
                    self._log("[MEDIAMTX] Đã gọi tiến trình nhưng cổng 1935 chưa mở.")
                    self.event_q.put(("pill", "mtx", "▲ Khởi động chậm", AMBER))
            except Exception as e:
                self._log(f"[MEDIAMTX] Lỗi khởi động: {e}")
                self.event_q.put(("pill", "mtx", "✖ Lỗi khởi động", RED))
        else:
            self._log(f"[MEDIAMTX] Không tìm thấy: {MEDIAMTX_EXE}")
            self.event_q.put(("pill", "mtx", "✖ Không thấy mediamtx.exe", RED))

        # 2. Ollama
        running, has_qwen = check_ollama()
        if not running:
            self._log("[OLLAMA] Chưa thấy dịch vụ Ollama — đang tự khởi động ngầm...")
            try:
                self.ollama_proc = subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW,
                )
                for _ in range(10):
                    time.sleep(0.6)
                    running, has_qwen = check_ollama()
                    if running:
                        break
            except Exception as e:
                self._log(f"[OLLAMA] Không tự bật được Ollama: {e}")
        if running and has_qwen:
            self._log("[OLLAMA] Sẵn sàng (qwen2.5:3b).")
            self.event_q.put(("pill", "ollama", "● Sẵn sàng (qwen2.5:3b)", ACCENT))
        elif running:
            self._log("[OLLAMA] Đang chạy nhưng thiếu model qwen2.5:3b.")
            self.event_q.put(("pill", "ollama", "▲ Thiếu qwen2.5:3b", AMBER))
        else:
            self._log("[OLLAMA] Chưa kết nối được cổng 11434 (Cố vấn LLM sẽ tạm tắt).")
            self.event_q.put(("pill", "ollama", "✖ Chưa chạy", RED))

    def _read_mtx_stdout(self):
        proc = self.mtx_proc
        if not proc or not proc.stdout:
            return
        for raw in proc.stdout:
            line = raw.strip()
            if not line:
                continue
            self._log(f"[MTX] {line}")
            if MTX_PUB_RE.search(line):
                self.event_q.put(("stream_live", True))
            elif MTX_UNPUB_RE.search(line):
                self.event_q.put(("stream_live", False))

    def _periodic_status_refresh(self):
        # Quét lại IP ở thread nền mỗi 6s nếu chưa thấy Mobile Hotspot 192.168.137.1
        if self.ip_var.get() != "192.168.137.1":
            self._refresh_ips_async()
        self.after(6000, self._periodic_status_refresh)

    # ---------------- HUD Launch & Monitor ----------------
    def _build_hud_cmd(self, video_file=None):
        cmd = [PYTHON_EXE, "-m", "heretic.heretic_phase4_hud"]
        if video_file:
            cmd += ["--video", video_file]
        else:
            cmd += ["--source", "rtsp", "--source-url", f"rtmp://127.0.0.1:{RTMP_PORT}/{RTMP_PATH}"]
        if self.var_fp16.get():
            cmd.append("--fp16")
        if self.var_advisor.get():
            cmd.append("--advisor")
        if self.var_telemetry.get():
            cmd.append("--telemetry")
        if self.var_geo.get():
            cmd.append("--geo")
        if self.var_follow.get():
            cmd.append("--follow")
        if self.var_hud_fs.get():
            cmd.append("--fullscreen")
        for flag, ent in (
            ("--gps-port", self.ent_gps),
            ("--cam-alt", self.ent_alt),
            ("--cam-fov", self.ent_fov),
            ("--cam-pitch", self.ent_pitch),
        ):
            val = ent.get().strip()
            if val:
                cmd += [flag, val]
        return cmd

    def launch_hud_rtmp(self):
        self._launch_hud(video_file=None)

    def launch_hud_demo(self):
        init_dir = os.path.dirname(self.prefs.get("demo_video") or DEFAULT_DEMO_VIDEO)
        if not os.path.isdir(init_dir):
            init_dir = os.path.join(REPO_ROOT, "assets")
        chosen = filedialog.askopenfilename(
            title="Chọn video UAV để chạy Demo Offline",
            initialdir=init_dir,
            filetypes=[("Video MP4/AVI/MKV", "*.mp4 *.avi *.mkv *.mov"), ("All files", "*.*")],
        )
        if not chosen:
            return
        self.prefs["demo_video"] = chosen
        self._save_current_prefs()
        self._launch_hud(video_file=chosen)

    def _launch_hud(self, video_file=None):
        if self.hud_proc is not None and self.hud_proc.poll() is None:
            self._log("[LAUNCHER] HUD đang chạy sẵn rồi.")
            return
        self._save_current_prefs()
        cmd = self._build_hud_cmd(video_file=video_file)
        env = {
            **os.environ,
            "PYTHONUNBUFFERED": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONUTF8": "1",
            "HF_HUB_OFFLINE": "1",
        }
        self.fps_vals.clear()
        self.cur_mode = "ĐANG NẠP MODEL..."
        self._update_stats_bar()
        self._log(f"[LAUNCHER] Khởi chạy HUD: {' '.join(cmd)}")
        try:
            self.hud_proc = subprocess.Popen(
                cmd, cwd=REPO_ROOT, env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=CREATE_NO_WINDOW,
            )
        except Exception as e:
            messagebox.showerror("Lỗi khởi chạy HUD", str(e))
            return

        self.btn_live.config(state="disabled")
        self.btn_demo.config(state="disabled")
        self.btn_stop.config(state="normal")
        threading.Thread(target=self._read_hud_stdout, args=(self.hud_proc,), daemon=True).start()

    def _read_hud_stdout(self, proc):
        if proc.stdout:
            for raw in proc.stdout:
                line = raw.strip()
                if not line:
                    continue
                self._log(f"[HUD] {line}")
                self.event_q.put(("hud_line", line))
        rc = proc.wait()
        self.event_q.put(("hud_exit", rc))

    def stop_hud(self):
        proc = self.hud_proc
        if proc is not None and proc.poll() is None:
            self._log("[LAUNCHER] Đang dừng HUD (diệt cả cây tiến trình)...")
            self.btn_stop.config(state="disabled")
            threading.Thread(target=kill_process_tree, args=(proc,), daemon=True).start()

    def _update_stats_bar(self):
        if self.fps_vals:
            med = statistics.median(self.fps_vals[-60:])
            fps_s = f"{self.fps_vals[-1]:.1f} (median {med:.1f})"
        else:
            fps_s = "—"
        self.lbl_stats.config(
            text=f"FPS: {fps_s}   |   LINK: {self.cur_mode}   |   GEO: {self.cur_geo}   |   CỐ VẤN CQB: {self.cur_advisor[:70]}"
        )

    # ---------------- Queue Polling ----------------
    def _poll_queues(self):
        # Đổ log vào Text widget (giữ tối đa 800 dòng)
        lines = []
        while not self.log_q.empty():
            lines.append(self.log_q.get_nowait())
        if lines:
            self.log_text.configure(state="normal")
            self.log_text.insert("end", "".join(lines))
            line_count = int(self.log_text.index("end-1c").split(".")[0])
            if line_count > 800:
                self.log_text.delete("1.0", f"{line_count - 800}.0")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        # Xử lý sự kiện trạng thái
        while not self.event_q.empty():
            ev = self.event_q.get_nowait()
            kind = ev[0]
            if kind == "ips":
                self._apply_ips(ev[1])
            elif kind == "pill":
                _, key, text, color = ev
                self._set_pill(key, text, color)
            elif kind == "stream_live":
                live = ev[1]
                self.stream_live = live
                if live:
                    self._set_pill("stream", "● ĐANG PHÁT LIVE", ACCENT)
                    self.stream_banner.config(
                        text="● ĐÃ KẾT NỐI STREAM DJI FLY — ĐANG CHUYỂN SANG HUD...",
                        bg="#103622", fg=ACCENT,
                    )
                    if self.var_auto.get() and (self.hud_proc is None or self.hud_proc.poll() is not None):
                        self.after(600, self.launch_hud_rtmp)
                else:
                    self._set_pill("stream", "● Mất / Dừng stream", AMBER)
                    self.stream_banner.config(
                        text="● ĐANG CHỜ TÍN HIỆU STREAM TỪ DJI FLY...",
                        bg="#1F2617", fg=AMBER,
                    )
            elif kind == "hud_line":
                line = ev[1]
                dirty = False
                if m := FPS_RE.search(line):
                    self.fps_vals.append(float(m.group(1)))
                    dirty = True
                if m := MODE_RE.search(line):
                    self.cur_mode = m.group(1).strip()
                    dirty = True
                if m := GEO_RE.search(line):
                    self.cur_geo = f"{m.group(1)}{m.group(2)[:28]}"
                    dirty = True
                if m := ADV_RE.search(line):
                    self.cur_advisor = f"#{m.group(1)} [{m.group(3).upper()}] {m.group(4).strip()}"
                    dirty = True
                if dirty:
                    self._update_stats_bar()
            elif kind == "hud_exit":
                rc = ev[1]
                self.hud_proc = None
                self.cur_mode = f"ĐÃ DỪNG (exit {rc})"
                self._update_stats_bar()
                self.btn_live.config(state="normal")
                self.btn_demo.config(state="normal")
                self.btn_stop.config(state="disabled")
                self._log(f"[LAUNCHER] HUD đã đóng (exit={rc}). Sẵn sàng phiên tiếp theo.")
                try:
                    self.lift()
                    self.focus_force()
                except Exception:
                    pass

        self.after(150, self._poll_queues)

    # ---------------- Shutdown ----------------
    def _cleanup_processes(self):
        kill_process_tree(self.hud_proc)
        if self.mtx_owned:
            kill_process_tree(self.mtx_proc)

    def on_close(self):
        self._save_current_prefs()
        try:
            self.withdraw()
        except Exception:
            pass
        self._cleanup_processes()
        try:
            self.destroy()
        except Exception:
            pass
        os._exit(0)


def main():
    _enable_dpi_awareness()
    app = HereticLauncher()
    app.mainloop()


if __name__ == "__main__":
    main()
