"""Verify VLM trên laptop: mô tả 1 frame sim -> JSON + cluster (<=20s)."""
import time

import numpy as np

from advisor.vlm_slow_track import VlmSlowTrack

def main():
    frame = np.zeros((720, 1280, 3), dtype=np.uint8) + 128
    meta = [{"class": "soldier", "box": [600, 300, 680, 420], "track_id": 1, "distance_m": 50.0}]
    t0 = time.time()
    scene = VlmSlowTrack(lambda: frame, lambda: meta).run_once()
    print(f"[VERIFY] {time.time() - t0:.1f}s -> {scene}")
    assert "scene_desc" in scene and "scene_cluster" in scene
    print("[VERIFY] PASS")

if __name__ == "__main__":
    main()
