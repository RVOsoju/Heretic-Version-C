"""Test whether the staged K2 held-out frames overlap the labeled Roboflow pool.

Why this exists: `prepare_k2_heldout.py` stages held-out frames from three clips
that it assumes were never uploaded. That assumption is only half supported. The
pool's largest source frame number is 0809 and only k2-cyclops4 (834 frames) is
long enough to produce it, so cyclops4 was definitely uploaded. But the other
three clips number their frames from 0001, which sits inside the same 1..809
range, so numbering alone cannot rule them out. If one of them was uploaded the
staged set is contaminated and any K2 number measured on it is quietly wrong.

The pool's README.roboflow.txt states "No image augmentation techniques were
applied", so pool images are re-encodings of their source frames rather than
transforms of them. That makes a perceptual hash a sharp discriminator here: the
same frame scores near zero, a different frame scores near random.

Design -- three distributions, one of them a built-in positive control:

  POS   cyclops4 frame -> nearest pool frame. cyclops4 is known to have been
        uploaded, so this is the "same frame" reference. Expect it strongly
        bimodal: about 740 of its 834 frames match, the rest do not.
  TEST  held-out frame -> nearest pool frame. The actual question.
  NEG   cyclops4 frame -> nearest held-out frame. Different clips, different
        scenes; the "unrelated" reference.

VERDICT: TEST sitting near POS means the held-out clips were uploaded and the
staged set must be re-cut. TEST sitting near NEG means they were not.

VAR is a sanity check on the pool itself: distances between variants sharing a
base frame number. Large values would contradict the "no augmentation" claim and
undermine the whole test.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
POOL = ROOT / "dataset" / "k2-combat-labeling" / "train" / "images"
HELDOUT = ROOT / "dataset" / "k2-heldout" / "images"
CYCLOPS4 = ROOT / "assets" / "k2-cyclops4-frames"
OUT_JSON = ROOT / "dataset" / "k2-dhash-distances.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
GRID = 8  # luoi 8x8 -> hash 64 bit
MATCH_AT = 6  # duoi nguong nay coi la cung mot frame
BASE_RE = re.compile(r"_jpg\.rf\.[0-9a-f]{8,}$")


def dhash(path):
    """dHash 64 bit: so sanh do sang cua hai diem ke trong tung dong anh."""
    with Image.open(path) as im:
        gray = im.convert("L").resize((GRID + 1, GRID), Image.LANCZOS)
    px = gray.load()
    bits = 0
    for r in range(GRID):
        for c in range(GRID):
            bits = (bits << 1) | (1 if px[c, r] < px[c + 1, r] else 0)
    return bits


def hamming(a, b):
    return (a ^ b).bit_count()


def hash_all(directory):
    """Hash toan bo anh trong mot thu muc, tra ve danh sach (duong_dan, hash)."""
    return [(p, dhash(p)) for p in sorted(directory.iterdir())
            if p.suffix.lower() in IMAGE_EXTS]


def nearest(queries, refs):
    """Vo cung cua moi query den ref gan nhat. Tra (query, khoang_cach, ref)."""
    out = []
    for qp, qh in queries:
        best, best_ref = 99, None
        for rp, rh in refs:
            d = hamming(qh, rh)
            if d < best:
                best, best_ref = d, rp
        out.append((qp, best, best_ref))
    return out


def stats(values):
    s = sorted(values)
    n = len(s)
    return {
        "n": n, "min": s[0], "p10": s[n // 10], "median": s[n // 2],
        "p90": s[9 * n // 10], "max": s[-1],
        "match": sum(1 for v in s if v <= MATCH_AT),
    }


def row(label, st):
    return ("%-22s %5d %5d %5d %6d %6d %6d %6d"
            % (label, st["n"], st["min"], st["p10"], st["median"],
               st["p90"], st["max"], st["match"]))


def main():
    pool, cyc4, held = hash_all(POOL), hash_all(CYCLOPS4), hash_all(HELDOUT)
    print("pool %d | cyclops4 %d | held-out %d\n" % (len(pool), len(cyc4), len(held)))

    # VAR: khoang cach giua cac bien cung ma frame goc trong pool
    by_base = defaultdict(list)
    for p, h in pool:
        by_base[BASE_RE.sub("", p.stem)].append(h)
    var = [hamming(a, b) for hs in by_base.values() if len(hs) > 1
           for i, a in enumerate(hs) for b in hs[i + 1:]]
    print("VAR bien cung ma trong pool : n=%d min=%d median=%d max=%d"
          % (len(var), min(var), sorted(var)[len(var) // 2], max(var)))
    print("  (neu median VAR lon -> pool bi augment that, phep thu mat yeu co so)\n")

    pos, test, neg = nearest(cyc4, pool), nearest(held, pool), nearest(cyc4, held)

    print("%-22s %5s %5s %5s %6s %6s %6s %6s"
          % ("nhom", "n", "min", "p10", "median", "p90", "max", "<=%d" % MATCH_AT))
    print(row("POS cyclops4->pool", stats([d for _, d, _ in pos])))
    print(row("TEST held-out->pool", stats([d for _, d, _ in test])))
    print(row("NEG cyclops4->heldout", stats([d for _, d, _ in neg])))

    # TEST tach theo tung clip: chi mot clip noi bi nhiem cung du de pha bo ca set
    by_clip = defaultdict(list)
    for qp, d, _ in test:
        by_clip[qp.name.split("__")[0]].append(d)
    print()
    for clip in sorted(by_clip):
        print(row("  TEST " + clip, stats(by_clip[clip])))

    # liet ke frame bi nhiem cung ten file pool ma no trung
    hits = [(qp, d, rp) for qp, d, rp in test if d <= MATCH_AT]
    print("\nFrame held-out trung pool (<= %d bit): %d/%d" % (MATCH_AT, len(hits), len(test)))
    for qp, d, rp in sorted(hits, key=lambda t: t[1])[:10]:
        print("  %2d bit  %s  <->  %s" % (d, qp.name, rp.name))

    pm = sum(1 for _, d, _ in pos if d <= MATCH_AT) / len(pos)
    tm = len(hits) / len(test)
    print("\nTy le trung: POS %.1f%% (ky vong ~89%% = 740/834) | TEST %.1f%%" % (100 * pm, 100 * tm))

    OUT_JSON.write_text(json.dumps({
        "match_at": MATCH_AT,
        "pos": [[str(q), d, str(r)] for q, d, r in pos],
        "test": [[str(q), d, str(r)] for q, d, r in test],
        "neg": [[str(q), d, str(r)] for q, d, r in neg],
        "var": var,
    }, indent=1))
    print("chi tiet day du -> %s" % OUT_JSON.relative_to(ROOT))


if __name__ == "__main__":
    main()