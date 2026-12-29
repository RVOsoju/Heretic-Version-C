"""VLM slow track — Qwen2.5-VL-3B (CPU) mô tả cảnh + YOLO metadata.

Chạy nền mỗi VLM_INTERVAL_S, KHÔNG chặn YOLO GPU. Output:
    {scene_desc, actors, actions, scene_cluster}
scene_cluster: embedding BGE-small -> k-means 50 (cho dedup phase 4).
"""
import base64
import json
import os
import re
import threading

import cv2
import numpy as np

from advisor import config
from advisor.tactical_facts import (annotate_set_of_mark, format_facts_prompt,
                                    summarize_tactical_facts)

PROMPT = """You are a macro-terrain analyst for a UAV overhead camera.
Targets are already detected and marked on the image (E=enemy soldier, ARMOR=military vehicle,
CIV=civilian, ALLY=friendly GPS, VEH=civilian vehicle). Do NOT guess weapon details or interior
room walls that are not visible from the air.
Describe the visible macro terrain, likely cover/concealment around the marked targets, and
return ONLY valid JSON:
{{"terrain": "urban_street|intersection|alley|building_exterior|open_field|trench_field|wooded_line|road_railway|indoor_corridor|unknown",
 "available_cover": "concrete_masonry|earth_trench|vehicles_only|foliage_or_wood|open_ground|unknown",
 "scene_desc": "<1-2 concise factual sentences linking marked targets to terrain and cover>",
 "actors": ["<visible classes>"],
 "actions": ["<moving|static|approaching|taking_cover>"],
 "scene_cluster": 0}}

Verified YOLO+Tracker+GPS facts:
{tactical_facts}
"""


def _frame_to_data_uri(frame, max_side=config.VLM_MAX_IMAGE_SIDE):
    """Resize khung BGR giữ tỉ lệ và mã hóa JPEG data URI cho Qwen2.5-VL."""
    h, w = frame.shape[:2]
    longest = max(h, w)
    if longest > max_side:
        scale = max_side / float(longest)
        frame = cv2.resize(frame, (max(1, int(w * scale)), max(1, int(h * scale))),
                           interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    if not ok:
        return None
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _parse_json_object(text):
    """Trích object JSON đầu tiên (bỏ markdown code fence nếu model bọc)."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    m = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return {"scene_desc": cleaned, "actors": [], "actions": []}


class VlmSlowTrack:
    """Thread nền: chụp frame + metadata YOLO -> VLM -> scene_desc."""

    def __init__(self, frame_getter, meta_getter):
        self.frame_getter = frame_getter   # () -> numpy frame
        self.meta_getter = meta_getter     # () -> list dict {class, box, track_id, distance_m}
        self.latest = None                 # dict scene_desc + cluster
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._vlm = None
        self._has_vision = False
        self._embedder = None
        self._centroids = None

    def _load(self):
        if self._vlm is None:
            from llama_cpp import Llama
            chat_handler = None
            if config.VLM_MMPROJ and os.path.isfile(config.VLM_MMPROJ):
                from llama_cpp.llama_chat_format import Qwen25VLChatHandler
                chat_handler = Qwen25VLChatHandler(clip_model_path=config.VLM_MMPROJ,
                                                   verbose=False)
                self._has_vision = True
            self._vlm = Llama(model_path=config.VLM_MODEL, chat_handler=chat_handler,
                              n_ctx=4096, n_threads=config.VLM_THREADS, verbose=False)
        if self._embedder is None:
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer("BAAI/bge-small-en-v1.5", device="cpu")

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
        facts = summarize_tactical_facts(meta)
        prompt = PROMPT.format(tactical_facts=format_facts_prompt(facts))
        content = []
        if self._has_vision and frame is not None:
            marked = annotate_set_of_mark(frame, meta)
            uri = _frame_to_data_uri(marked)
            if uri:
                content.append({"type": "image_url", "image_url": {"url": uri}})
        content.append({"type": "text", "text": prompt})
        out = self._vlm.create_chat_completion(
            messages=[{"role": "user", "content": content if len(content) > 1 else prompt}],
            max_tokens=256,
            temperature=config.VLM_TEMPERATURE,
        )
        raw = out["choices"][0]["message"]["content"] or ""
        scene = _parse_json_object(raw)
        scene.setdefault("terrain", "unknown")
        scene.setdefault("available_cover", "unknown")
        scene.setdefault("scene_desc", raw.strip())
        # Hợp nhất actors từ VLM + ground-truth YOLO/GPS (đảm bảo không bao giờ rơi mất 'ally'/'person'/'soldier')
        vlm_actors = scene.get("actors") if isinstance(scene.get("actors"), list) else []
        merged_actors = sorted(set(str(a).lower() for a in vlm_actors) | set(facts["actors"]))
        scene["actors"] = merged_actors
        scene.setdefault("actions", [])
        scene["facts"] = facts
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
