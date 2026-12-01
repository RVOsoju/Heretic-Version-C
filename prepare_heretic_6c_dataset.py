"""Build the merged 6-class YOLO dataset (heretic-6c) from 3 pre-labeled sources.

Sources (all YOLO .txt labels):
  - MVRSD      dataset/mvrsl-military-vehicle/Filtered_MVD  -> military_vehicle (5 classes merged)
  - VisDrone   dataset/visdrone-vehicles-person             -> person, car, motorcycle, truck
  - Mendeley   dataset/mendeley-uav-military/dataset        -> soldier, military_vehicle, person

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
}

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}

# Box-level downsampling of the two dominant classes so the rare threat classes
# (soldier/truck) get a bigger share of the gradient. car and person are the bulk
# of all boxes. Keep-probability per target class id; applied to TRAIN ONLY so
# val/test stay full-density for unbiased mAP. Seeded -> reproducible.
DOWNSAMPLE = {2: 0.3, 0: 0.5}  # car->0.3, person->0.5


def remap_label(text: str, cmap: dict, rng: random.Random, downsample: dict) -> str:
    """Rewrite class ids; drop excluded/malformed lines; downsample dominant classes."""
    kept = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        cls = int(parts[0])
        if cls in cmap:
            tid = cmap[cls]
            if rng.random() < downsample.get(tid, 1.0):
                kept.append(f"{tid} " + " ".join(parts[1:]))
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
