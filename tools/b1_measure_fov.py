"""B1 — Đo FOV ngang + alt + gimbal pitch that cua Mini 2 (theo roadmap B1).

Chay khi bay: 2 marker cach nhau dung 10m (theo truc ngang), bay o 30m.
Nhap: do rong khung (px) cua 2 marker + doc alt + gimbal pitch tu DJI Fly.
In: focal_px, FOV ngang, FOV cheo, + lenh --cam-alt/--cam-fov/--cam-pitch de gan vao HUD.

focal_px = (W/2) / tan(FOV/2)  <->  FOV_ngang = 2*atan((W/2)/focal_px)
Hai marker 10m o 30m: goc = 2*atan(5/30) = 18.92 do -> focal_px = (W/2)/tan(9.46 do)
Do pix cua marker (px_m) -> focal_px = (W/2) * (pix_m / 10m) * (30m / 5m) ... chi can:
   focal_px = W/2 / tan(atan(5/30)) * (pix_m / W) * (W/2) ... dung cong thuc don gian:
   FOV_ngang = 2 * atan( (W/2) / ( (pix_m/2) * (30/5) ) )
"""
import argparse
import math

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=1920, help="do rong khung (px)")
    ap.add_argument("--marker-px", type=float, required=True, help="do rong 2 marker 10m tren khung (px)")
    ap.add_argument("--alt", type=float, default=30.0, help="cao bay thuc te (m)")
    ap.add_argument("--pitch", type=float, default=-30.0, help="gimbal pitch (do, 0=ngang, am=chui xuong)")
    args = ap.parse_args()

    half_w = args.width / 2.0
    # Marker 10m o alt m: goc nang duoc = 2*atan(5/alt) (nua goc = atan(5/alt)).
    # Do rong marker tren khung = marker_px -> focal_px = (marker_px/2) / tan(nua goc)
    focal_px = (args.marker_px / 2.0) / math.tan(math.atan(5.0 / args.alt))
    fov_h = 2 * math.degrees(math.atan(half_w / focal_px))
    print(f"[B1] khung {args.width}px, marker {args.marker_px}px @ alt {args.alt}m")
    print(f"[B1] focal_px = {focal_px:.1f}  ->  FOV NGANG = {fov_h:.2f} do")
    print(f"[B1] (FOV cheo ~ {fov_h * 1.3:.1f} do — CHI DUNG NGANG cho --cam-fov)")
    print(f"[B1] pitch = {args.pitch:.0f} do")
    print(f"[B1] HUD: --cam-alt {args.alt:.0f} --cam-fov {fov_h:.1f} --cam-pitch {args.pitch:.0f} --geo --follow")

if __name__ == "__main__":
    main()
