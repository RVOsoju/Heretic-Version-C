"""Tạo icon radar `tools/heretic_icon.ico` và shortcut `Heretic C.lnk` trên Desktop Windows.

Shortcut gọi thẳng `.venv\\Scripts\\pythonw.exe -m tools.heretic_launcher` (không hiện
cửa sổ terminal đen, tự động mở toàn màn hình thiết bị).
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TOOLS_DIR)
ICON_PATH = os.path.join(TOOLS_DIR, "heretic_icon.ico")
PYTHONW = os.path.join(REPO_ROOT, ".venv", "Scripts", "pythonw.exe")


def build_icon(path=ICON_PATH):
    """Vẽ icon radar chiến thuật sắc nét nhiều kích thước (.ico)."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Nền tròn tối + viền xanh quân sự
    d.rounded_rectangle([8, 8, size - 8, size - 8], radius=44, fill=(13, 22, 17, 255),
                        outline=(0, 214, 125, 255), width=8)
    cx = cy = size // 2
    for r in (90, 60, 30):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 145, 85, 210), width=4)
    # Chữ thập tâm
    d.line([(cx - 98, cy), (cx + 98, cy)], fill=(0, 145, 85, 190), width=3)
    d.line([(cx, cy - 98), (cx, cy + 98)], fill=(0, 145, 85, 190), width=3)
    # Quét radar + điểm địch đỏ + tâm lính xanh
    d.pieslice([cx - 90, cy - 90, cx + 90, cy + 90], start=230, end=295, fill=(0, 214, 125, 75))
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(82, 229, 255, 255))
    d.ellipse([cx + 26, cy - 58, cx + 48, cy - 36], fill=(255, 70, 85, 255),
              outline=(255, 235, 0, 255), width=3)
    img.save(path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    return path


def create_desktop_shortcut():
    if sys.platform != "win32":
        print("[SKIP] Shortcut Desktop chỉ áp dụng trên Windows.")
        return None
    if not os.path.isfile(PYTHONW):
        raise FileNotFoundError(f"Không tìm thấy {PYTHONW}")
    build_icon(ICON_PATH)

    ps = (
        "$desk = [Environment]::GetFolderPath('Desktop'); "
        "$lnk = Join-Path $desk 'Heretic C.lnk'; "
        "$ws = New-Object -ComObject WScript.Shell; "
        "$sc = $ws.CreateShortcut($lnk); "
        f"$sc.TargetPath = '{PYTHONW}'; "
        "$sc.Arguments = '-m tools.heretic_launcher'; "
        f"$sc.WorkingDirectory = '{REPO_ROOT}'; "
        f"$sc.IconLocation = '{ICON_PATH},0'; "
        "$sc.Description = 'Heretic Version C - He thong HUD chien thuat UAV'; "
        "$sc.WindowStyle = 1; "
        "$sc.Save(); "
        "Write-Output $lnk"
    )
    out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True).strip()
    print(f"[SHORTCUT] Đã tạo thành công: {out}")
    return out


if __name__ == "__main__":
    create_desktop_shortcut()
