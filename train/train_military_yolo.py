"""Fine-tune a YOLO base to the 6-class heretic schema on the server, then validate.

Dataset = dataset/heretic-6c (built by prepare_heretic_6c_dataset.py): person,
soldier, car, motorcycle, truck, military_vehicle. Trains on the server, copies
the best weight to weights/<base>-military-6c.pt, then prints overall +
per-class mAP.

The older 8-class set (dataset/heretic-8c) survives only as an academic
comparison baseline. Pass --data dataset/heretic-8c/heretic-8c.yaml explicitly
to train or validate against it; nothing defaults to it any more.

Class imbalance (car far more boxes than soldier) is NOT pre-weighted: YOLO's
per-box loss is robust to moderate imbalance, so we train as-is and read the
per-class mAP below, raising epochs or oversampling soldier only if soldier
actually lags behind the other classes.

Usage (server):
  python train_military_yolo.py --base yolo26s.pt --epochs 100 --device 0,3
  python train_military_yolo.py --epochs 50 --batch 32
  python train_military_yolo.py --val-only          # validate an existing weight
"""
import argparse
import shutil
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
DATA_YAML = ROOT / "dataset" / "heretic-6c" / "heretic-6c.yaml"
OUT_DIR = ROOT / "weights"


def run_name_for(base: str) -> str:
    # yolo26n.pt -> yolo26n-military-6c, yolo26s.pt -> yolo26s-military-6c
    return f"{Path(base).stem}-military-6c"


def train(args, base_path: Path, run_name: str, final_weight: Path) -> Path:
    if args.resume:
        # continue from last.pt (restores epoch + optimizer + lr) — use after a crash/kill
        last = OUT_DIR / run_name / "weights" / "last.pt"
        model = YOLO(str(last))
        model.train(resume=True, device=args.device, batch=args.batch, workers=args.workers)
    else:
        model = YOLO(str(base_path))
        model.train(
            data=str(args.data),  # --data picks the dataset (default: heretic-6c)
            epochs=args.epochs,
            batch=args.batch,
            imgsz=args.imgsz,
            device=args.device,
            workers=args.workers,
            project=str(OUT_DIR),
            name=run_name,
            exist_ok=True,
            seed=0,
            mosaic=args.mosaic,
            mixup=args.mixup,
            copy_paste=args.copy_paste,  # synthesize extra instances of rare classes
            close_mosaic=args.close_mosaic,  # disable mosaic in the final N epochs
            lr0=args.lr0,
            lrf=args.lrf,
            cos_lr=args.cos_lr,
            patience=args.patience,
            scale=args.scale,
            freeze=args.freeze if args.freeze > 0 else None,
            cache=args.cache,
            pin_memory=args.pin_memory,
        )
    best = OUT_DIR / run_name / "weights" / "best.pt"
    shutil.copyfile(best, final_weight)
    print(f"Best weight copied to: {final_weight}")
    return final_weight


def validate(args, weight: Path) -> None:
    model = YOLO(str(weight))
    results = model.val(data=str(Path(args.data)), split="val", imgsz=args.imgsz,
                        device=args.device, workers=0)  # workers=0 avoids dataloader deadlock on corrupt images
    print(f"mAP50: {results.box.map50:.4f}   mAP50-95: {results.box.map:.4f}")
    print("Per-class mAP50-95:")
    maps = results.box.maps  # np.ndarray indexed by class id
    for cid, name in model.names.items():
        print(f"  {name:18s} {maps[cid]:.4f}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--workers", type=int, default=8,
                   help="dataloader workers (raise to feed GPU when CPU-bound)")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--device", type=str, default="0,1")
    p.add_argument("--mosaic", type=float, default=1.0)
    p.add_argument("--mixup", type=float, default=0.0)
    p.add_argument("--copy-paste", type=float, default=0.0,
                   help="copy-paste ratio (synthesizes rare-class instances)")
    p.add_argument("--close-mosaic", type=int, default=10)
    p.add_argument("--val-only", action="store_true")
    p.add_argument("--model", type=str, default=None,
                   help="weight to validate with --val-only (default: final weight)")
    p.add_argument("--base", type=str, default="yolo26s.pt",
                   help="pretrained base model; run name + final weight derive "
                        "from its stem. Stay on yolo26s: the COCO-80 download "
                        "default yolo26n.pt has no soldier/military_vehicle, the "
                        "two classes the alert chain depends on")
    p.add_argument("--name", type=str, default=None,
                   help="override run name + final weight name "
                        "(default: derived from --base stem)")
    p.add_argument("--resume", action="store_true",
                   help="resume from <run>/weights/last.pt (continue from saved epoch after a crash/kill)")
    p.add_argument("--data", type=str, default=str(DATA_YAML),
                   help="data yaml used by --val-only (default: heretic-6c.yaml)")
    # Warm fine-tune flags (back-compat: defaults keep old behavior)
    p.add_argument("--lr0", type=float, default=0.01)
    p.add_argument("--lrf", type=float, default=0.01)
    p.add_argument("--cos-lr", action="store_true")
    p.add_argument("--patience", type=int, default=50)
    p.add_argument("--scale", type=float, default=0.5)
    p.add_argument("--freeze", type=int, default=0)
    p.add_argument("--cache", type=str, default=None, help="cache images in RAM (ram) or disk")
    p.add_argument("--pin-memory", action="store_true", help="pin dataloader memory for faster H2D")
    args = p.parse_args()

    if not Path(args.data).exists():
        raise SystemExit(f"Missing {args.data} — run prepare_heretic_6c_dataset.py first")

    run_name = args.name if args.name else run_name_for(args.base)
    final_weight = OUT_DIR / f"{run_name}.pt"

    if args.val_only:
        weight = Path(args.model) if args.model else final_weight
    else:
        weight = train(args, ROOT / args.base, run_name, final_weight)
    validate(args, weight)


if __name__ == "__main__":
    main()
