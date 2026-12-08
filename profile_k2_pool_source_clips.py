"""Identify which source clips the labeled K2 pool actually contains.

Why this exists: check_k2_heldout_leakage.py found 90 of 150 staged held-out
frames matching a pool image at dHash distance 0, i.e. pixel-identical. The
staged set is therefore contaminated and every clip it drew from was uploaded.
That contradicts prepare_k2_heldout.py, which assumed three of the four clips
were never uploaded.

The likely mechanism: Roboflow disambiguates same-named uploads by appending a
content hash, so `.rf.<hash>` marks a *different source frame*, not an
augmentation. The four clips each number their frames from 0001, so cyclops4
frame 0001 and soledar frame 0001 coexist in the pool as two distinct images
under one base stem. That also explains VAR in the leakage test: variants sharing
a base stem are unrelated pictures, so they hash as far apart as random.

This script measures the mechanism instead of inferring it. For every pool image
it finds the nearest raw frame across all four clips; the winning clip is that
pool image's source. Pool images whose nearest raw frame is still far away came
from footage no longer on disk. Grouping those winners by frame number then shows
whether one stem really does collect one image per clip.

Run time is dominated by hashing ~3900 JPEGs, roughly a minute.

Writes dataset/k2-clip-attribution.tsv (pool filename -> source clip). That file is
what makes a clip-disjoint train/val split possible: holding out one whole clip
measures generalization to footage the model never saw, with no new annotation. A
per-file split cannot do this -- two frames nine apart in the same clip are
near-identical, so they land on opposite sides and inflate the score.
"""

from collections import Counter, defaultdict

from check_k2_heldout_leakage import CYCLOPS4, POOL, ROOT, dhash, hamming

ASSETS = ROOT / "assets"

# Persisted so the dataset builder can split by clip without re-hashing ~3900 JPEGs.
OUT_TSV = ROOT / "dataset" / "k2-clip-attribution.tsv"

# All four raw clip extractions on disk. cyclops4 is the one the leakage test
# already proved to be in the pool; the other three are what is in question.
CLIPS = {
    "cyclops4": CYCLOPS4,
    "cyclops5": ASSETS / "k2-cyclops5-frames",
    "soledar": ASSETS / "k2-soledar-frames",
    "tobrazky": ASSETS / "k2-tobrazky-frames",
}

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
UNEXPLAINED_AT = 16  # >= nay thi anh goc khong con tren dia


def frame_number(name):
    """Lay so frame tu ten file (0001.jpg hoac 0001_jpg.rf.<hash>.jpg -> 1)."""
    stem = name.split(".")[0]
    return int(stem) if stem.isdigit() else None


def hash_dir(directory):
    return [(p, dhash(p)) for p in sorted(directory.iterdir())
            if p.suffix.lower() in IMAGE_EXTS]


def main():
    raw = {}
    for clip, directory in CLIPS.items():
        raw[clip] = hash_dir(directory)
        print("  %-10s %4d frame" % (clip, len(raw[clip])))
    pool = hash_dir(POOL)
    print("  %-10s %4d anh\n" % ("pool", len(pool)))

    # tim nguon cua tung anh pool: clip nao co frame gan nhat
    origin = {}
    for pp, ph in pool:
        best_clip, best_d = None, 99
        for clip, entries in raw.items():
            for _, rh in entries:
                d = hamming(ph, rh)
                if d < best_d:
                    best_clip, best_d = clip, d
        origin[pp.name] = (best_clip if best_d < UNEXPLAINED_AT else "khong-ro",
                           best_d)

    print("Nguon cua %d anh pool (gan nhat trong 4 clip):" % len(pool))
    for clip, n in Counter(c for c, _ in origin.values()).most_common():
        print("  %-16s %4d  (%.1f%%)" % (clip, n, 100.0 * n / len(pool)))

    # chung minh co che: moi so frame gomMot anh tu moi clip khac nhau
    by_stem = defaultdict(list)
    for name, (clip, _) in origin.items():
        by_stem[frame_number(name.split("_")[0] + ".jpg")].append(clip)
    pure = sum(1 for clips in by_stem.values() if len(set(clips)) == len(clips))
    print("\nSo frame pool: %d | so frame ma cac anh cua no den tu nhieu clip "
          "khac nhau: %d (%.0f%%)"
          % (len(by_stem), pure, 100.0 * pure / len(by_stem)))
    print("  vi du 3 so frame dau:")
    for stem in sorted(by_stem)[:3]:
        print("    %04d -> %s" % (stem, sorted(by_stem[stem])))

    unknown = [(n, d) for n, (_, d) in origin.items() if d >= UNEXPLAINED_AT]
    print("\nAnh pool khong tim thay goc tren dia: %d/%d" % (len(unknown), len(pool)))
    for name, d in sorted(unknown, key=lambda t: -t[1])[:5]:
        print("  %2d bit  %s" % (d, name))

    # origin stores (clip, dHash distance); the TSV carries the clip only, since
    # that is all a train/val split needs and a tuple repr would not parse.
    OUT_TSV.write_text("".join("%s\t%s\n" % (n, c[0])
                               for n, c in sorted(origin.items())))
    print("\nghi %d dong -> %s" % (len(origin), OUT_TSV.relative_to(ROOT)))
    print("prepare_heretic_6c_dataset.py --k2-val-clip doc tap nay de chia")
    print("train/val theo clip: mot fold chi can chay lai, khong can annotate.")


if __name__ == "__main__":
    main()