"""Measure how much of the staged K2 held-out set sits inside training data anyway.

check_k2_heldout_leakage.py showed 90 of 150 staged frames are pixel-identical to
a pool image. The other 60 have no exact counterpart, but "not the same frame" is
not "not in the training set". These are video frames taken nine apart from
footage of which 61% is represented in the pool, so a staged frame can be a
near-duplicate of a frame the model has already seen -- same location, same
lighting, same camera, same target. That inflates a domain-generalization score
almost as much as an exact match would.

This measures it rather than assuming it. For every pool image it finds the
nearest raw frame across the four clips, which identifies the raw frames the pool
actually covers. Then for each staged frame it looks up the nearest covered frame
of the SAME clip and reports both the dHash distance and the frame-number gap. A
small gap with a small distance means the staged frame sits inside training data
without itself being in it.

Run time is dominated by hashing ~3900 JPEGs plus a 1467 x 2400 distance sweep.
"""

from collections import Counter

from check_k2_heldout_leakage import (CYCLOPS4, MATCH_AT, POOL, ROOT, dhash,
                                      hamming)

ASSETS = ROOT / "assets"
HELDOUT = ROOT / "dataset" / "k2-heldout" / "images"

CLIPS = {
    "k2-cyclops4": CYCLOPS4,
    "k2-cyclops5": ASSETS / "k2-cyclops5-frames",
    "k2-soledar": ASSETS / "k2-soledar-frames",
    "k2-tobrazky": ASSETS / "k2-tobrazky-frames",
}
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
COVERED_AT = 16  # >= nay coi nhu anh do khong co trong pool


def hash_dir(directory):
    return [(p, dhash(p)) for p in sorted(directory.iterdir())
            if p.suffix.lower() in IMAGE_EXTS]


def stem_number(name):
    """0001.jpg -> 1; k2-cyclops5__0001.jpg -> 1."""
    return int(name.split("__")[-1].split(".")[0])


def main():
    raw = {c: hash_dir(d) for c, d in CLIPS.items()}
    pool = hash_dir(POOL)
    print("da hash %d anh pool + %d frame goc\n"
          % (len(pool), sum(len(v) for v in raw.values())))

    # anh nao trong pool -> tim frame goc gan nhat no
    covered = set()
    for _, ph in pool:
        best, best_p = 99, None
        for entries in raw.values():
            for rp, rh in entries:
                d = hamming(ph, rh)
                if d < best:
                    best, best_p = d, rp
        if best < COVERED_AT and best_p is not None:
            covered.add(best_p)
    per_clip = Counter(p.parent.name for p in covered)
    print("Frame goc co mat trong pool (dHash <= %d bit): %d/%d"
          % (COVERED_AT, len(covered), sum(len(v) for v in raw.values())))
    for clip, directory in CLIPS.items():
        print("  %-14s %4d / %4d  (%.0f%%)"
              % (clip, per_clip[directory.name], len(raw[clip]),
                 100.0 * per_clip[directory.name] / len(raw[clip])))

    # moi frame staged: frame cung clip gan nhat DA co trong pool la gi
    print("\nFrame staged vs frame cung clip gan nhat da nam trong pool:")
    gaps, dists = [], []
    for sp, sh in hash_dir(HELDOUT):
        clip = sp.name.split("__")[0]
        num = stem_number(sp.name)
        best_d, best_gap = 99, 99
        for rp, rh in raw[clip]:
            if rp not in covered:
                continue
            d = hamming(sh, rh)
            if d < best_d:
                best_d = d
                best_gap = abs(stem_number(rp.name) - num)
        gaps.append(best_gap)
        dists.append(best_d)

    n = len(gaps)
    sg, sd = sorted(gaps), sorted(dists)
    print("  so frame        : %d" % n)
    print("  so frame cach    : min %d | median %d | p90 %d | max %d"
          % (sg[0], sg[n // 2], sg[9 * n // 10], sg[-1]))
    print("  dHash distance   : min %d | median %d | p90 %d | max %d"
          % (sd[0], sd[n // 2], sd[9 * n // 10], sd[-1]))
    print("  <= %d bit (gan trung): %d/%d (%.0f%%)"
          % (MATCH_AT, sum(1 for d in dists if d <= MATCH_AT), n,
             100.0 * sum(1 for d in dists if d <= MATCH_AT) / n))
    print("  cach <= 5 frame  : %d/%d (%.0f%%)"
          % (sum(1 for g in gaps if g <= 5), n,
             100.0 * sum(1 for g in gaps if g <= 5) / n))

    print("\nNeu phan lon frame staged co mot frame cung clip gan nhat da nam")
    print("trong pool cach it frame thi 60 frame khong trung khong cuu duoc")
    print("-- chung van trung lap gan voi du lieu da train.")


if __name__ == "__main__":
    main()