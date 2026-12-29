"""Orchestrator: VLM (Set-of-Mark + macro terrain) + YOLO/GPS Facts -> RAG -> LLM -> rules -> dedup."""
import threading
import time

from advisor import config
from advisor.dedup_cache import DedupCache
from advisor.llm_advisor import propose
from advisor.retriever import retrieve
from advisor.rules import validate_plan
from advisor.tactical_facts import format_facts_prompt
from advisor.vlm_slow_track import VlmSlowTrack


class Advisor:
    def __init__(self, frame_getter, meta_getter):
        self.vlm = VlmSlowTrack(frame_getter, meta_getter).start()
        self.dedup = DedupCache(ttl=config.DEDUP_TTL_S)
        self.current_plan = None
        self.last_run = 0.0

    def tick(self):
        """Chạy 1 vòng (gọi từ thread nền mỗi 30s)."""
        scene = self.vlm.latest
        if not scene:
            return
        # Ghép mô tả địa hình VLM + Tactical Facts định lượng cho truy vấn RAG
        facts_txt = format_facts_prompt(scene.get("facts"))
        query = scene.get("scene_desc", "")
        if facts_txt and facts_txt != "No YOLO/GPS targets detected.":
            query = f"{query} | {facts_txt}"
        chunks = retrieve(query, k=config.RAG_LLM_TOP_K)
        plan = propose(scene, chunks)
        ok, results = validate_plan(plan, scene)
        plan["_valid"] = ok
        plan["_rules"] = [f"{r.rule}: {r.reason}" for r in results if not r.ok]
        plan["_scene_cluster"] = scene.get("scene_cluster")
        cached = self.dedup.get(scene.get("scene_cluster"), plan)
        self.current_plan = cached or plan
        self.last_run = time.time()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _loop(self):
        while True:
            time.sleep(config.LLM_INTERVAL_S)
            try:
                self.tick()
            except Exception as e:
                print(f"[ADVISOR] {e}")
