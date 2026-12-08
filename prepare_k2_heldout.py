"""DO NOT USE. Stages K2 held-out frames, but every K2 frame on disk is already trained on.

Measured false on 2026-12-07. check_k2_heldout_leakage.py found 90 of the 150 frames this
script stages to be pixel-identical (dHash <= 6 of 64 bits) to a frame already inside
heretic-6c/train, and profile_k2_pool_source_clips.py traced all 1467 pool images to the
four clips on disk -- cyclops4 519, tobrazky 499, soledar 332, cyclops5 117 -- with none
unaccounted for. All four clips were uploaded. No clean K2 footage remains.

Why the original reasoning failed. The pool's largest source frame number is 0809 and only
k2-cyclops4 (834 frames) is long enough to produce it, so cyclops4 was uploaded -- that half
holds. The conclusion drawn from it, that the other three clips were not, does not follow:
those clips also number their frames from 0001, so they sit inside the same 1..809 range and
numbering cannot distinguish them.

Two further corrections. README.roboflow.txt states no augmentation was applied, so the
`.rf.<hash>` suffix is Roboflow disambiguating same-named uploads from different clips, not
an augmentation variant; and the pool's 740 "base frames" are 740 frame numbers, each
carrying up to four images from four different clips.

What a real held-out set needs: new footage, split by clip rather than by file. A per-file
split puts near-identical frames from one clip on both sides of the boundary -- that is what
invalidated heretic-8c/domainval-k2, where 32% of 220 images are pixel-identical to a frame
in heretic-8c/train despite zero filename overlap. Run check_k2_heldout_leakage.py against
the new frames before spending any annotation effort.

How it works, kept for reference: it samples evenly spaced frames from the three clips in
HELDOUT_CLIPS and copies them into `dataset/k2-heldout/images/`. It does NOT produce labels.
K2 annotation is a 2-class project (military_vehicle, soldier) and the labels have to come
from a human. Upload the staged images to Roboflow, label them, export, then remap the class
ids to the 6-class schema (military_vehicle 0 -> 5, soldier 1 -> 1) into
`dataset/k2-heldout/labels/` with the same `<clip>__<stem>.txt` naming. Empty label files
are valid negative samples.

The yaml declares the full 6-class schema on purpose: ultralytics matches dataset class
ids against the model's class ids and does not remap, so a 2-class yaml cannot be scored
against a 6-class weight. Consequence: only the `soldier` and `military_vehicle` rows of
the val table mean anything -- the four unannotated classes have no ground truth, so the
`all` row is not a usable summary.

Sampling is evenly spaced by construction (no RNG), so re-running reproduces the exact
same set. Spacing rather than a contiguous burst keeps the sample spread over the whole
clip instead of a few seconds of near-identical video frames.
"""

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dataset" / "k2-heldout"

# Clips staged below. All three were in fact uploaded to Roboflow; see module docstring.
HELDOUT_CLIPS = ("k2-cyclops5", "k2-soledar", "k2-tobrazky")

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}

# 6-class schema, identical order to prepare_heretic_6c_dataset.py. The held-out set is
# annotated with only indices 1 (soldier) and 5 (military_vehicle).
CLASSES = ["person", "soldier", "car", "motorcycle", "truck", "military_vehicle"]


def sample_evenly(frames, n):
    """Lay n frame cach deu tren toan chieu dai clip, khong lap lai.

    Tra toan bo danh sach khi n >= so frame co san. Khong dung RNG nen chay lai
    ra dung mot set.
    """
    if n >= len(frames):
        return list(frames)
    if n == 1:
        return [frames[0]]
    return [frames[round(i * (len(frames) - 1) / (n - 1))] for i in range(n)]


def stage(per_clip):
    """Copy frame da chon vao OUT/images + ghi yaml. Chay lai cho ket qua giong het."""
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "images").mkdir(parents=True)
    (OUT / "labels").mkdir(parents=True)

    total = 0
    for clip in HELDOUT_CLIPS:
        src = ROOT / "assets" / f"{clip}-frames"
        if not src.is_dir():
            print("  bo qua %s (khong ton tai)" % clip)
            continue
        frames = sorted(p for p in src.iterdir() if p.suffix.lower() in IMAGE_EXTS)
        chosen = sample_evenly(frames, per_clip)
        for p in chosen:
            # prefix clip de khong trung ten giua 3 clip cung danh so 0001.jpg
            shutil.copy2(p, OUT / "images" / ("__".join((clip, p.name))))
        total += len(chosen)
        print("  %-16s %4d frame co san -> lay %3d (cu %d)"
              % (clip, len(frames), len(chosen), len(frames) // max(1, len(chosen))))

    # path tuyet doi: ultralytics doi tuong doi `path` theo CWD, khong theo vi tri yaml
    (OUT / "k2-heldout.yaml").write_text(
        "path: %s\n" % OUT.resolve().as_posix()
        + "train: images\n"
        + "val: images\n"
        + "test: images\n"
        + "nc: %d\n" % len(CLASSES)
        + "names: %s\n" % CLASSES
    )
    print("\nDa stage %d frame -> %s" % (total, OUT))
    print("Chua co label. Upload len Roboflow, nhan, roi map id ve schema 6 class")
    print("(military_vehicle 0 -> 5, soldier 1 -> 1) vao %s/labels." % OUT)
    print("Chu y: chi dong `soldier` va `military_vehicle` cua bang val la co y nghia.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--per-clip", type=int, default=50,
                    help="so frame lay moi clip (mac dinh 50 -> 150 frame)")
    stage(ap.parse_args().per_clip)


if __name__ == "__main__":
    main()