"""Build the merged 6-class YOLO dataset (heretic-6c) from 4 pre-labeled sources.

Sources (all YOLO .txt labels):
  - MVRSD      dataset/mvrsl-military-vehicle/Filtered_MVD  -> military_vehicle (5 classes merged)
  - VisDrone   dataset/visdrone-vehicles-person             -> person, car, motorcycle, truck
  - Mendeley   dataset/mendeley-uav-military/dataset        -> soldier, military_vehicle, person
  - K2 combat  dataset/k2-combat-labeling                   -> soldier, military_vehicle (real footage)

bus + boat were dropped from the 8-class schema (re-scope 2026-12-01): VisDrone bus
boxes and the COCO-boat source are excluded, so their label lines drop and affected
images become negative/other-class samples.

Output: dataset/heretic-6c/{train,val,test}/{images,labels} + heretic-6c.yaml
Images are symlinked (no disk duplication); labels are rewritten with mapped
class IDs. Excluded classes drop their label lines; an image left with no box
becomes an empty label file = negative sample (supplies "nothing to alert on").
Re-run safe: output dir is rebuilt from scratch.
"""
import random
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dataset" / "heretic-6c"

# Target 6-class schema (re-scoped from 8c on 2026-12-01: dropped bus + boat).
# military_vehicle re-indexed 7 -> 5. person is a civilian and stays (NOT a threat).
CLASSES = ["person", "soldier", "car", "motorcycle", "truck", "military_vehicle"]

# tag -> base dir, split name map, {source class id: target class id}
SOURCES = {
    "mvrsd": {
        "base": ROOT / "dataset" / "mvrsl-military-vehicle" / "Filtered_MVD",
        "splits": {"train": "train", "val": "val", "test": "test"},
        # tank, truck, armored_vehicle, hummer, rocket_artillery -> military_vehicle (id 5)
        "map": {0: 5, 1: 5, 2: 5, 3: 5, 4: 5},
    },
    "visdrone": {
        "base": ROOT / "dataset" / "visdrone-vehicles-person",
        "splits": {"train": "VisDrone2019-DET-train", "val": "VisDrone2019-DET-val",
                    "test": "VisDrone2019-DET-test-dev"},
        # pedestrian+people->person, car, truck, motor->motorcycle;
        # bus (source id 8) + bicycle/van/tricycle/awning-tricycle excluded
        "map": {0: 0, 1: 0, 3: 2, 5: 4, 9: 3},
    },
    "mendeley": {
        "base": ROOT / "dataset" / "mendeley-uav-military" / "dataset",
        "splits": {"train": "train", "val": "Val", "test": "test"},
        # tank->military_vehicle (id 5), people->person, soldier->soldier; drone excluded
        "map": {0: 5, 2: 0, 3: 1},
    },
    "k2": {
        "base": ROOT / "dataset" / "k2-combat-labeling",
        "splits": {"train": "train"},
        # real combat footage: military_vehicle(0)->5, soldier(1)->1 (train split only)
        "map": {0: 5, 1: 1},
    },
}

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}

# Box-level downsampling of the dominant class so weak/rare classes (soldier/truck/
# motorcycle/person) get a bigger share of the gradient. car is the single largest
# box count AND already a strong class (mAP ~0.75), so cut it hard. person is a WEAK
# + load-bearing class (civilian distinction) -> NOT downsampled (was 0.5 in 8c, which
# starved it). Keep-probability per target class id; applied to TRAIN ONLY so val/test
# stay full-density for unbiased mAP. Seeded -> reproducible.
DOWNSAMPLE = {2: 0.15}  # car->0.15; person (0) left at full density


MIN_BOX_FRAC = 0.004  # ~2.5px @640px; drop sub-pixel boxes (annotation noise)


def remap_label(text: str, cmap: dict, rng: random.Random, downsample: dict) -> str:
    """Rewrite class ids; bbox + polygon(->bbox); drop bad/sub-pixel/OOR lines; downsample."""
    kept = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        cls = int(parts[0])
        if cls not in cmap:
            continue
        coords = parts[1:]
        try:
            if len(coords) == 4:  # bbox: cx cy w h
                cx, cy, bw, bh = (float(x) for x in coords)
            elif len(coords) >= 6 and len(coords) % 2 == 0:  # polygon: x1 y1 ... -> bbox
                xs = [float(coords[i]) for i in range(0, len(coords), 2)]
                ys = [float(coords[i]) for i in range(1, len(coords), 2)]
                cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
                bw, bh = max(xs) - min(xs), max(ys) - min(ys)
            else:
                continue  # malformed
        except ValueError:
            continue
        if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0):
            continue  # out-of-bounds center
        if bw < MIN_BOX_FRAC or bh < MIN_BOX_FRAC:
            continue  # sub-pixel box = no signal
        tid = cmap[cls]
        if rng.random() < downsample.get(tid, 1.0):
            kept.append(f"{tid} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
    return "\n".join(kept)


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    per_split, per_class = {}, {i: 0 for i in range(len(CLASSES))}
    rng = random.Random(0)  # reproducible downsampling
    for tag, src in SOURCES.items():
        for split, src_split in src["splits"].items():
            img_dir = src["base"] / src_split / "images"
            lbl_dir = src["base"] / src_split / "labels"
            out_img, out_lbl = OUT / split / "images", OUT / split / "labels"
            out_img.mkdir(parents=True, exist_ok=True)
            out_lbl.mkdir(parents=True, exist_ok=True)
            n_img = 0
            for img_file in sorted(img_dir.iterdir()):
                if img_file.suffix.lower() not in IMAGE_EXTS:
                    continue
                lbl_file = lbl_dir / (img_file.stem + ".txt")
                if not lbl_file.exists():
                    continue
                name = f"{tag}__{img_file.name}"
                (out_img / name).symlink_to(img_file.resolve())
                ds = DOWNSAMPLE if split == "train" else {}
                label = remap_label(lbl_file.read_text(), src["map"], rng, ds)
                (out_lbl / f"{tag}__{img_file.stem}.txt").write_text(
                    label + "\n" if label else "")
                for line in label.splitlines():
                    per_class[int(line.split()[0])] += 1
                n_img += 1
            per_split[split] = per_split.get(split, 0) + n_img
            print(f"  {tag:9s} {split:5s}: {n_img} images")
    # path MUST be absolute: ultralytics resolves relative `path` against CWD,
    # not the yaml location, so a bare "." breaks training when run from repo root.
    yaml_text = (
        f"path: {OUT.resolve().as_posix()}\n"
        "train: train/images\n"
        "val: val/images\n"
        "test: test/images\n"
        f"nc: {len(CLASSES)}\n"
        f"names: {CLASSES}\n"
    )
    (OUT / "heretic-6c.yaml").write_text(yaml_text)
    print(f"\nTotal: {sum(per_split.values())} images | " +
          ", ".join(f"{CLASSES[i]}: {per_class[i]}" for i in range(len(CLASSES))))
    print(f"Output: {OUT}")


if __name__ == "__main__":
    build()
