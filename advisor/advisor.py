"""Orchestrator tuần tự trong 1 thread nền duy nhất: VLM -> RAG -> LLM -> Rules -> Dedup.

Chạy tuần tự (KHÔNG cho VLM và Ollama chạy song song tranh CPU i7-12700H):
  - Chờ frame đầu tiên (tối đa vài giây thay vì chờ mù 30s) -> chạy ngay chu kỳ đầu
  - VLM Set-of-Mark (~11.5s) -> Hybrid RAG (~0.1s) -> LLM tiếng Việt (~12-15s) -> Rules -> Dedup
  - Nghỉ VLM_INTERVAL_S giữa các chu kỳ; dừng sạch qua `stop()`.
"""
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
    def __init__(self, frame_getter, meta_getter, interval_s=None):
        self.frame_getter = frame_getter
        self.meta_getter = meta_getter
        self.interval_s = config.VLM_INTERVAL_S if interval_s is None else float(interval_s)
        self.vlm = VlmSlowTrack(frame_getter, meta_getter)
        self.dedup = DedupCache(ttl=config.DEDUP_TTL_S)
        self.current_plan = None
        self.last_scene = None
        self.last_run = 0.0
        self.cycles = 0
        self._stop = threading.Event()
        self._thread = None

    def tick(self):
        """Chạy 1 chu kỳ đầy đủ tuần tự: VLM -> RAG -> LLM -> Rules -> Dedup."""
        if self.frame_getter() is None:
            return None
        t0 = time.time()
        scene = self.vlm.run_once()
        t_vlm = time.time() - t0
        self.last_scene = scene

        facts_txt = format_facts_prompt(scene.get("facts"))
        query = scene.get("scene_desc", "")
        if facts_txt and facts_txt != "No YOLO/GPS targets detected.":
            query = f"{query} | {facts_txt}"

        t1 = time.time()
        chunks = retrieve(query, k=config.RAG_LLM_TOP_K)
        t_rag = time.time() - t1

        t2 = time.time()
        plan = propose(scene, chunks)
        t_llm = time.time() - t2

        ok, results = validate_plan(plan, scene)
        plan["_valid"] = ok
        plan["_rules"] = [f"{r.rule}: {r.reason}" for r in results if not r.ok]
        plan["_scene_cluster"] = scene.get("scene_cluster")
        plan["_terrain"] = scene.get("terrain", "unknown")
        plan["_timing"] = {"vlm_s": round(t_vlm, 1), "rag_s": round(t_rag, 3), "llm_s": round(t_llm, 1)}

        cached = self.dedup.get(scene.get("scene_cluster"), plan)
        self.current_plan = cached or plan
        self.last_run = time.time()
        self.cycles += 1
        tag = "DEDUP" if cached is not None else ("OK" if ok else "RULE_FAIL")
        print(f"[ADVISOR #{self.cycles}] {tag} (VLM {t_vlm:.1f}s | RAG {t_rag:.2f}s | LLM {t_llm:.1f}s) "
              f"act={self.current_plan.get('action')} cites={self.current_plan.get('citations')} "
              f"plan={self.current_plan.get('plan', '')}", flush=True)
        return self.current_plan

    def start(self):
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        self.vlm.stop()

    def _loop(self):
        # Đợi có frame đầu tiên rồi nhường 3s để cửa sổ HUD mở mượt trước khi nạp VLM/RAG
        while not self._stop.is_set() and self.frame_getter() is None:
            self._stop.wait(0.5)
        if self._stop.wait(3.0):
            return
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as e:
                print(f"[ADVISOR] {e}", flush=True)
            if self._stop.wait(self.interval_s):
                break
