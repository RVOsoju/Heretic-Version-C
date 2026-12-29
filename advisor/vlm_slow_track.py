"""VLM slow track — Qwen2.5-VL-3B (CPU) mô tả cảnh + YOLO metadata.

Chạy nền mỗi VLM_INTERVAL_S, KHÔNG chặn YOLO GPU. Output:
    {scene_desc, actors, actions, scene_cluster}
scene_cluster: embedding BGE-small -> k-means 50 (cho dedup phase 4).
"""
import json
import threading
import time

import numpy as np

from advisor import config

PROMPT = """You are a tactical scene analyst. Given the frame and YOLO detections,
describe the scene briefly and return ONLY JSON:
{"scene_desc": "...", "actors": ["soldier", "car"], "actions": ["moving", "static"],
 "scene_cluster": 0}

YOLO detections:
{yolo_meta}

Frame: see attached image.
"""


class VlmSlowTrack:
    """Thread nền: chụp frame + metadata YOLO -> VLM -> scene_desc."""

    def __init__(self, frame_getter, meta_getter):
        self.frame_getter = frame_getter   # () -> numpy frame
        self.meta_getter = meta_getter     # () -> list dict {class, box, track_id, distance_m}
        self.latest = None                 # dict scene_desc + cluster
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._vlm = None
        self._embedder = None
        self._centroids = None

    def _load(self):
        if self._vlm is None:
            from llama_cpp import Llama
            self._vlm = Llama(model_path=config.VLM_MODEL, n_ctx=4096,
                              n_threads=8, verbose=False)
        if self._embedder is None:
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer("BAAI/bge-small-en-v1.5")

    def _cluster(self, desc):
        vec = self._embedder.encode([desc], normalize_embeddings=True)[0]
        if self._centroids is None:
            rng = np.random.RandomState(42)
            self._centroids = rng.randn(config.SCENE_CLUSTER_N, vec.shape[0]).astype("float32")
        return int(np.argmax(self._centroids @ vec))

    def run_once(self):
        self._load()
        frame = self.frame_getter()
        meta = self.meta_getter() or []
        prompt = PROMPT.format(yolo_meta=json.dumps(meta))
        out = self._vlm(prompt, max_tokens=512, temperature=config.VLM_TEMPERATURE)
        try:
            scene = json.loads(out["choices"][0]["text"])
        except Exception:
            scene = {"scene_desc": out["choices"][0]["text"], "actors": [], "actions": []}
        scene["scene_cluster"] = self._cluster(scene.get("scene_desc", ""))
        with self._lock:
            self.latest = scene
        return scene

    def loop(self):
        while not self._stop.wait(config.VLM_INTERVAL_S):
            try:
                self.run_once()
            except Exception as e:
                print(f"[VLM] {e}")

    def start(self):
        threading.Thread(target=self.loop, daemon=True).start()
        return self

    def stop(self):
        self._stop.set()
