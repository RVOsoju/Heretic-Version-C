"""Orchestrator: VLM -> RAG -> LLM -> rules -> plan (mỗi ~30s, CPU song song)."""
import time

from advisor import config
from advisor.llm_advisor import propose
from advisor.retriever import retrieve
from advisor.rules import validate_plan
from advisor.vlm_slow_track import VlmSlowTrack


class Advisor:
    def __init__(self, frame_getter, meta_getter):
        self.vlm = VlmSlowTrack(frame_getter, meta_getter).start()
        self.current_plan = None
        self.last_run = 0.0

    def tick(self):
        """Chạy 1 vòng (gọi từ thread nền mỗi 30s)."""
        scene = self.vlm.latest
        if not scene:
            return
        chunks = retrieve(scene.get("scene_desc", ""))
        plan = propose(scene, chunks)
        ok, results = validate_plan(plan, scene)
        plan["_valid"] = ok
        plan["_rules"] = [f"{r.rule}: {r.reason}" for r in results if not r.ok]
        plan["_scene_cluster"] = scene.get("scene_cluster")
        self.current_plan = plan
        self.last_run = time.time()

    def start(self):
        import threading
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _loop(self):
        while True:
            time.sleep(config.LLM_INTERVAL_S)
            try:
                self.tick()
            except Exception as e:
                print(f"[ADVISOR] {e}")
