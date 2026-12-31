"""Build the merged 6-class YOLO dataset (heretic-6c) from 4 pre-labeled sources.

Sources (all YOLO .txt labels):
  - MVRSD      dataset/mvrsl-military-vehicle/Filtered_MVD  -> military_vehicle (5 classes merged)
  - VisDrone   dataset/visdrone-vehicles-person             -> person, car, motorcycle, truck
  - Mendeley   dataset/mendeley-uav-military/dataset        -> soldier, military_vehicle, person
  - K2 combat  dataset/k2-combat-labeling                   -> soldier, military_vehicle (real footage)

bus + boat were dropped from the 8-class schema (re-scope 2026-12-01): VisDrone bus
boxes and the COCO-boat source are excluded, so their label lines drop and affected
images become negative/other-class samples.

Output: dataset/heretic-6c-v2/{train,val,test}/{images,labels} + heretic-6c-v2.yaml
Images are symlinked (no disk duplication); labels are rewritten with mapped
class IDs. Excluded classes drop their label lines; an image left with no box
becomes an empty label file = negative sample (supplies "nothing to alert on").
Re-run safe: output dir is rebuilt from scratch.

--k2-val-clip builds a clip-disjoint diagnostic: the named K2 clips leave train and
become the entire val split, other sources contributing train only. A per-file split
cannot do this -- adjacent frames of one clip are near-identical and would straddle
the boundary. Needs dataset/k2-clip-attribution.tsv from profile_k2_pool_source_clips.py.
K2 is the last source, so moving its images leaves the other sources bit-identical.
"""
import argparse
import random
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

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
DOWNSAMPLE = {0: 0.45, 2: 0.15}  # v2: person 0.45, car 0.15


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


def load_k2_clips() -> dict:
    """Pool image filename -> source clip. Written by profile_k2_pool_source_clips.py."""
    path = ROOT / "dataset" / "k2-clip-attribution.tsv"
    if not path.exists():
        raise SystemExit(f"missing {path} - run profile_k2_pool_source_clips.py first")
    out = {}
    for line in path.read_text().splitlines():
        if line.strip():
            name, clip = line.split("\t")
            out[name] = clip
    return out


def build(out_dir: Path, k2_val_clips=frozenset()) -> None:
    """Assemble dataset. k2_val_clips non-empty => those K2 clips are the whole val split."""
    # Validate before rmtree: a typo would otherwise delete an existing dataset first.
    clips = load_k2_clips() if k2_val_clips else {}
    unknown = sorted(k2_val_clips - set(clips.values()))
    if unknown:
        raise SystemExit(f"unknown K2 clip {unknown}; have {sorted(set(clips.values()))}")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    per_split, per_class = {}, {i: 0 for i in range(len(CLASSES))}
    rng = random.Random(0)  # reproducible downsampling
    for tag, src in SOURCES.items():
        for split, src_split in src["splits"].items():
            if k2_val_clips and tag != "k2" and split != "train":
                continue
            img_dir = src["base"] / src_split / "images"
            lbl_dir = src["base"] / src_split / "labels"
            made, counts = set(), {}
            for img_file in sorted(img_dir.iterdir()):
                if img_file.suffix.lower() not in IMAGE_EXTS:
                    continue
                lbl_file = lbl_dir / (img_file.stem + ".txt")
                if not lbl_file.exists():
                    continue
                dst = out_dir / split
                if tag == "k2" and clips.get(img_file.name) in k2_val_clips:
                    dst = out_dir / "val"
                if dst not in made:
                    (dst / "images").mkdir(parents=True, exist_ok=True)
                    (dst / "labels").mkdir(parents=True, exist_ok=True)
                    made.add(dst)
                ds = DOWNSAMPLE if split == "train" else {}
                label = remap_label(lbl_file.read_text(), src["map"], rng, ds)
                # v2: repeat x2 cho nguon soldier-chat luong cao (k2 + mendeley)
                for rep in range(2 if tag in ("k2", "mendeley") else 1):
                    dst_name = f"{tag}__{img_file.name}" if rep == 0 else f"{tag}x2__{img_file.name}"
                    (dst / "images" / dst_name).symlink_to(img_file.resolve())
                    (dst / "labels" / f"{dst_name[:-4]}.txt").write_text(
                        label + "\n" if label else "")
                for line in label.splitlines():
                    per_class[int(line.split()[0])] += 1
                counts[dst.name] = counts.get(dst.name, 0) + 1
            for dst_name, n in sorted(counts.items()):
                per_split[dst_name] = per_split.get(dst_name, 0) + n
                print(f"  {tag:9s} {dst_name:5s}: {n} images")
    # path MUST be absolute: ultralytics resolves relative `path` against CWD,
    # not the yaml location, so a bare "." breaks training when run from repo root.
    yaml_text = (
        f"path: {out_dir.resolve().as_posix()}\n"
        "train: train/images\n"
        "val: val/images\n"
        "test: test/images\n"
        f"nc: {len(CLASSES)}\n"
        f"names: {CLASSES}\n"
    )
    (out_dir / f"{out_dir.name}.yaml").write_text(yaml_text)
    print(f"\nTotal: {sum(per_split.values())} images | " +
          ", ".join(f"{CLASSES[i]}: {per_class[i]}" for i in range(len(CLASSES))))
    print(f"Output: {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="heretic-6c",
                    help="ten thu muc con trong dataset/ (mac dinh: build production)")
    ap.add_argument("--k2-val-clip", default="",
                    help="clip K2 vao val thay vi train, cach nhau bang dau phay "
                         "(cyclops4|cyclops5|soledar|tobrazky)")
    args = ap.parse_args()
    if args.k2_val_clip and args.out == "heretic-6c":
        ap.error("--k2-val-clip is a diagnostic; it must not overwrite production heretic-6c")
    clips = {c.strip() for c in args.k2_val_clip.split(",") if c.strip()}
    build(ROOT / "dataset" / args.out, frozenset(clips))


if __name__ == "__main__":
    main()
