"""Extract clean, deduplicated UAV frames and generate YOLO 6-class pre-labels for CVAT/Roboflow.

Workflow for rapidly expanding real-world `soldier` + `military_vehicle` data from UAV videos
(e.g. YouTube @k2army or self-captured DJI 30-50m clips) without manual drawing from scratch:
  1. Optional 1080p H.264 download via yt-dlp -> assets/k2-<tag>.mp4 (gitignored by assets/k2-*.mp4).
  2. Sparse frame sampling (default every 2.5s = 0.4 fps) skipping intro/outro logos.
  3. Automatic quality filtering: rejects dark/blank frames, motion-blurred frames (Laplacian
     variance), and near-duplicate frames (64-bit dHash Hamming distance).
  4. Semi-auto pre-labeling with `weights/yolo26s-military-6c-1280.pt` at imgsz=1280, conf=0.20
     (with optional `--combat-remap-person-to-soldier` ONLY for pure-frontline combat footage
     confirmed to contain zero civilians, speeding up human review by 5-8x).
  5. Outputs unique clip-prefixed frames (`<tag>_00120s_0048.jpg` — prevents Roboflow stem
     collisions), YOLO `.txt` labels, `classes.txt`, `data.yaml`, `preview/` overlays,
     `summary.json`, and an optional `.zip` ready to drag-and-drop into Roboflow or CVAT.

IMPORTANT: Pre-labels MUST be reviewed/corrected in CVAT or Roboflow before training — never
train blindly on raw unreviewed model predictions (risks amplifying person<->soldier errors).

Examples:
  # Local video (already downloaded)
  .venv/Scripts/python dataset_prep/extract_and_prelabel_uav.py \
      --video assets/demo_3PbBoEYCQM0_1080p_h264.mp4 --tag k2-3PbBoEYCQM0 \
      --combat-remap-person-to-soldier --zip

  # Direct from YouTube URL (downloads 1080p H.264 to assets/k2-<id>.mp4 first)
  .venv/Scripts/python dataset_prep/extract_and_prelabel_uav.py \
      --url "https://youtu.be/JYyW5kYatIE" --combat-remap-person-to-soldier --zip
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_WEIGHT = ROOT / "weights" / "yolo26s-military-6c-1280.pt"
CLASSES = ["person", "soldier", "car", "motorcycle", "truck", "military_vehicle"]
COLORS = {
    0: (210, 210, 210),  # person (gray)
    1: (0, 0, 255),      # soldier (red)
    2: (255, 220, 0),    # car (cyan)
    3: (255, 160, 0),    # motorcycle
    4: (0, 200, 255),    # truck (yellow)
    5: (0, 90, 255),     # military_vehicle (orange-red)
}


def compute_dhash(bgr_img, hash_size=8):
    """64-bit difference hash (fast perceptual dedup against static/slow UAV hovering)."""
    gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = 0
    for b in diff.flatten():
        bits = (bits << 1) | int(b)
    return bits


def hamming_dist(a, b):
    return (a ^ b).bit_count()


def laplacian_sharpness(bgr_img):
    """Focus/sharpness score on downscaled 640px frame (fast & resolution-normalized)."""
    h, w = bgr_img.shape[:2]
    if w > 640:
        s = 640.0 / w
        small = cv2.resize(bgr_img, (640, max(1, int(h * s))), interpolation=cv2.INTER_AREA)
    else:
        small = bgr_img
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def sanitize_tag(raw):
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", raw).strip("-") or "uav-clip"


def extract_yt_id(url):
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else sanitize_tag(url[-16:])


def download_youtube_1080p_h264(url, out_dir):
    """Download YouTube video at <=1080p preferring native H.264 (avc1) + AAC -> .mp4."""
    vid = extract_yt_id(url)
    out_mp4 = Path(out_dir) / f"k2-{vid}.mp4"
    if out_mp4.is_file() and out_mp4.stat().st_size > 100_000:
        print(f"[DL] Using cached {out_mp4}")
        return out_mp4, f"k2-{vid}"

    ffmpeg_loc = None
    try:
        import imageio_ffmpeg
        ffmpeg_loc = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ffmpeg_loc = shutil.which("ffmpeg")

    cmd = [
        sys.executable, "-m", "yt_dlp", "--no-playlist",
        "-f", "bestvideo[height<=1080][vcodec^=avc1]+bestaudio[ext=m4a]/bestvideo[height<=1080]+bestaudio/best[height<=1080]",
        "--merge-output-format", "mp4",
        "-o", str(Path(out_dir) / f"k2-{vid}.%(ext)s"),
    ]
    if shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    if ffmpeg_loc:
        cmd += ["--ffmpeg-location", str(ffmpeg_loc)]
    cmd.append(url)
    print(f"[DL] Downloading {url} -> {out_mp4}")
    subprocess.run(cmd, check=True)
    if not out_mp4.is_file():
        raise FileNotFoundError(f"Expected downloaded file not found: {out_mp4}")
    return out_mp4, f"k2-{vid}"


def draw_preview(frame, boxes_cls_conf):
    canvas = frame.copy()
    h, w = canvas.shape[:2]
    for cid, conf, cx, cy, bw, bh in boxes_cls_conf:
        x1 = max(0, int((cx - bw / 2) * w))
        y1 = max(0, int((cy - bh / 2) * h))
        x2 = min(w - 1, int((cx + bw / 2) * w))
        y2 = min(h - 1, int((cy + bh / 2) * h))
        color = COLORS.get(cid, (0, 255, 0))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
        cv2.putText(canvas, f"{CLASSES[cid]} {conf:.2f}", (x1, max(16, y1 - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, color, 2, cv2.LINE_AA)
    return canvas


def process_video(video_path, tag, args, model, device, quantize):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration_s = total_frames / fps if fps > 0 else 0.0
    step_frames = max(1, int(round(args.interval_s * fps)))
    start_f = int(round(args.skip_start * fps))
    end_f = max(start_f + 1, total_frames - int(round(args.skip_end * fps)))

    out_root = Path(args.out_dir) / f"{tag}-frames"
    img_dir = out_root / "images"
    lbl_dir = out_root / "labels"
    prv_dir = out_root / "preview"
    for d in (img_dir, lbl_dir, prv_dir):
        d.mkdir(parents=True, exist_ok=True)

    stats = Counter()
    class_boxes = Counter()
    remapped_count = 0
    recent_hashes = []
    saved_positive = 0
    saved_empty = 0

    print(f"[EXTRACT] {video_path.name} ({duration_s:.1f}s @ {fps:.2f}fps) -> {out_root}")
    cur = start_f
    seq = 0
    while cur < end_f:
        if args.max_frames and (saved_positive + saved_empty) >= args.max_frames:
            break
        cap.set(cv2.CAP_PROP_POS_FRAMES, cur)
        ok, frame = cap.read()
        cur += step_frames
        if not ok or frame is None:
            continue
        stats["sampled"] += 1

        # 1. Reject dark / flat intro/transition frames
        gray_mean = float(frame.mean())
        gray_std = float(frame.std())
        if gray_mean < 18.0 or gray_std < 12.0:
            stats["drop_blank"] += 1
            continue

        # 2. Reject motion-blurred frames
        sharp = laplacian_sharpness(frame)
        if sharp < args.min_blur:
            stats["drop_blur"] += 1
            continue

        # 3. Reject near-duplicate frames (compare against last 12 kept frames)
        dh = compute_dhash(frame)
        if any(hamming_dist(dh, prev) < args.min_dhash_dist for prev in recent_hashes[-12:]):
            stats["drop_dup"] += 1
            continue

        # 4. Run YOLO pre-labeling at imgsz=1280
        res = model.predict(
            frame,
            imgsz=args.imgsz,
            conf=args.conf,
            device=device,
            quantize=quantize,
            verbose=False,
        )[0]

        boxes_out = []
        if res.boxes is not None and len(res.boxes) > 0:
            xywhn = res.boxes.xywhn.cpu().numpy()
            clss = res.boxes.cls.cpu().numpy().astype(int)
            confs = res.boxes.conf.cpu().numpy()
            for cid, cf, (cx, cy, bw, bh) in zip(clss, confs, xywhn):
                if bw < 0.004 or bh < 0.004:
                    continue
                if args.combat_remap_person_to_soldier and cid == 0:
                    cid = 1
                    remapped_count += 1
                boxes_out.append((int(cid), float(cf), float(cx), float(cy), float(bw), float(bh)))

        is_empty = len(boxes_out) == 0
        if is_empty and not args.keep_all_empty:
            # Cap empty background frames so labeling batches stay dense with targets
            max_empty = max(3, int(round((saved_positive + 1) * args.keep_empty_ratio)))
            if saved_empty >= max_empty:
                stats["drop_excess_empty"] += 1
                continue

        seq += 1
        sec = int(round((cur - step_frames) / fps))
        stem = f"{tag}_{sec:05d}s_{seq:04d}"
        cv2.imwrite(str(img_dir / f"{stem}.jpg"), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
        with open(lbl_dir / f"{stem}.txt", "w", encoding="utf-8") as lf:
            for cid, _, cx, cy, bw, bh in boxes_out:
                lf.write(f"{cid} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}\n")
                class_boxes[CLASSES[cid]] += 1

        if not is_empty and (args.save_all_previews or seq <= 30):
            prev_img = draw_preview(frame, boxes_out)
            cv2.imwrite(str(prv_dir / f"{stem}.jpg"), prev_img, [int(cv2.IMWRITE_JPEG_QUALITY), 85])

        recent_hashes.append(dh)
        if is_empty:
            saved_empty += 1
        else:
            saved_positive += 1

    cap.release()

    # Write classes.txt + data.yaml + summary.json for direct CVAT / Roboflow import
    (out_root / "classes.txt").write_text("\n".join(CLASSES) + "\n", encoding="utf-8")
    yaml_txt = (
        f"path: {out_root.as_posix()}\n"
        "train: images\nval: images\n"
        f"names:\n" + "\n".join(f"  {i}: {n}" for i, n in enumerate(CLASSES)) + "\n"
    )
    (out_root / "data.yaml").write_text(yaml_txt, encoding="utf-8")

    summary = {
        "tag": tag,
        "video": str(video_path),
        "duration_s": round(duration_s, 1),
        "interval_s": args.interval_s,
        "combat_remap_person_to_soldier": bool(args.combat_remap_person_to_soldier),
        "remapped_person_to_soldier_boxes": remapped_count,
        "frames_kept_total": saved_positive + saved_empty,
        "frames_with_boxes": saved_positive,
        "frames_empty_negative": saved_empty,
        "filter_stats": dict(stats),
        "prelabel_boxes_by_class": dict(class_boxes),
        "output_dir": str(out_root),
    }
    (out_root / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    zip_path = None
    if args.zip:
        zip_path = Path(args.out_dir) / f"{tag}-roboflow.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(out_root / "classes.txt", "classes.txt")
            zf.write(out_root / "data.yaml", "data.yaml")
            for p in sorted(img_dir.glob("*.jpg")):
                zf.write(p, f"images/{p.name}")
            for p in sorted(lbl_dir.glob("*.txt")):
                zf.write(p, f"labels/{p.name}")
        summary["zip_path"] = str(zip_path)
        (out_root / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"[DONE] {tag}: kept={saved_positive + saved_empty} frames "
        f"(pos={saved_positive}, neg={saved_empty}, drop_blur={stats['drop_blur']}, drop_dup={stats['drop_dup']})\n"
        f"       boxes={dict(class_boxes)} (remapped_p2s={remapped_count})"
        + (f"\n       zip -> {zip_path}" if zip_path else "")
    )
    return summary


def main():
    ap = argparse.ArgumentParser(description="Extract deduplicated UAV frames and YOLO 6-class pre-labels.")
    ap.add_argument("--video", action="append", default=[], help="Local video path (repeatable)")
    ap.add_argument("--url", action="append", default=[], help="YouTube URL to download 1080p H.264 (repeatable)")
    ap.add_argument("--tag", default=None, help="Prefix tag for single --video (default: stem)")
    ap.add_argument("--out-dir", default=str(ROOT / "assets"), help="Output directory (default: assets/)")
    ap.add_argument("--model", default=str(DEFAULT_WEIGHT), help="YOLO 6c weight for pre-labeling")
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--conf", type=float, default=0.20, help="Low conf threshold to maximize recall for human review")
    ap.add_argument("--interval-s", type=float, default=2.5, help="Seconds between sampled frames (default 2.5s)")
    ap.add_argument("--skip-start", type=float, default=8.0, help="Skip intro seconds")
    ap.add_argument("--skip-end", type=float, default=8.0, help="Skip outro seconds")
    ap.add_argument("--min-blur", type=float, default=55.0, help="Min Laplacian sharpness variance")
    ap.add_argument("--min-dhash-dist", type=int, default=10, help="Min 64-bit dHash Hamming distance")
    ap.add_argument("--keep-empty-ratio", type=float, default=0.15, help="Max empty negative frames ratio")
    ap.add_argument("--keep-all-empty", action="store_true", help="Keep all non-blurry/non-dup empty frames")
    ap.add_argument("--max-frames", type=int, default=0, help="Optional cap per video (0 = unlimited)")
    ap.add_argument("--combat-remap-person-to-soldier", action="store_true",
                    help="ONLY for confirmed pure-frontline combat clips (0 civilians): remap person->soldier in pre-labels")
    ap.add_argument("--save-all-previews", action="store_true", help="Save preview overlay for every positive frame")
    ap.add_argument("--zip", action="store_true", help="Bundle images+labels+classes.txt into <tag>-roboflow.zip")
    ap.add_argument("--cpu", action="store_true", help="Force CPU inference")
    args = ap.parse_args()

    if not args.video and not args.url:
        ap.error("Provide at least one --video or --url")

    import torch
    from ultralytics import YOLO

    device = "cpu" if args.cpu else (0 if torch.cuda.is_available() else "cpu")
    quantize = 16 if (device != "cpu" and torch.cuda.is_available()) else None
    print(f"[MODEL] Loading {args.model} on device={device} quantize={quantize}")
    model = YOLO(args.model)

    jobs = []
    for vp in args.video:
        p = Path(vp)
        t = sanitize_tag(args.tag) if (args.tag and len(args.video) == 1 and not args.url) else sanitize_tag(p.stem)
        jobs.append((p, t))
    for u in args.url:
        p, t = download_youtube_1080p_h264(u, args.out_dir)
        jobs.append((p, t))

    all_summaries = [process_video(p, t, args, model, device, quantize) for p, t in jobs]
    tot_frames = sum(s["frames_kept_total"] for s in all_summaries)
    tot_boxes = Counter()
    for s in all_summaries:
        tot_boxes.update(s["prelabel_boxes_by_class"])
    print(f"\n=== TOTAL ({len(all_summaries)} clip(s)): {tot_frames} frames | boxes={dict(tot_boxes)} ===")


if __name__ == "__main__":
    main()
