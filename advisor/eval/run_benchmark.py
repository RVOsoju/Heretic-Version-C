"""Benchmark RAG + Generation cho Heretic C (Automated VLM-Scene Pipeline).

Tách bạch hoàn toàn:
  1. Retrieval: HitRate@5/@10, Recall@5, MRR, NDCG@5, Context Precision, Redundancy,
     Echelon Hit Rate, Latency (p50/p95), kèm chế độ A/B echelon filter.
  2. Generation + Rules: Schema valid, Rule compliance (rules.py), Citation accuracy,
     Key-point coverage, Order/Drill integrity, Refusal/Abstention accuracy,
     Forbidden-claim check, và phân loại lỗi Error Taxonomy (E1..E4).
  3. Xuất file .jsonl (advisor/eval/runs/) sẵn cho LLM-as-a-Judge độc lập trên server.

Cách chạy:
  .venv/Scripts/python -m advisor.eval.run_benchmark --retrieval-only --ab-echelon
  .venv/Scripts/python -m advisor.eval.run_benchmark --gen-sample 12
  .venv/Scripts/python -m advisor.eval.run_benchmark --full
"""
import argparse
import hashlib
import json
import math
import os
import re
import statistics
import time
from collections import defaultdict

from advisor import config
from advisor.retriever import retrieve

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATASET = os.path.join(HERE, "golden_cqb_v1.json")
RUNS_DIR = os.path.join(HERE, "runs")
SMALL_UNIT_ECHELONS = {"individual", "fireteam", "squad", "all"}


def compute_corpus_hash(corpus_dir=config.RAG_CORPUS_DIR):
    """Hash SHA256 toàn bộ corpus (ổn định theo đường dẫn tương đối) để đóng băng version."""
    h = hashlib.sha256()
    paths = []
    for root, _, files in os.walk(corpus_dir):
        for f in files:
            if f.endswith((".md", ".txt", ".json")):
                full = os.path.join(root, f)
                rel = os.path.relpath(full, corpus_dir).replace("\\", "/")
                paths.append((rel, full))
    for rel, full in sorted(paths):
        h.update(rel.encode("utf-8"))
        with open(full, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


def _pattern_hit(text_low, pattern):
    """Khớp nhóm từ đồng nghĩa phân tách bằng '|' (regex không phân biệt hoa thường)."""
    return bool(re.search(pattern, text_low, flags=re.IGNORECASE))


def eval_retrieval_case(case, k=5, echelons=config.RAG_DEFAULT_ECHELONS,
                        hybrid=config.RAG_HYBRID_BM25,
                        max_per_source=config.RAG_MAX_PER_SOURCE):
    t0 = time.time()
    chunks_10 = retrieve(case["query"], k=max(10, k), echelons=echelons,
                         hybrid=hybrid, max_per_source=max_per_source)
    dt = time.time() - t0
    chunks_k = chunks_10[:k]

    expected = set(case.get("expected_sections", []))
    sources_k = [c["source"] for c in chunks_k]
    sources_10 = [c["source"] for c in chunks_10]

    # Echelon Hit Rate (không rò rỉ tài liệu cấp company/battalion/platoon)
    ech_ok = sum(1 for c in chunks_k if c.get("echelon", "all") in SMALL_UNIT_ECHELONS)
    ech_rate = ech_ok / len(chunks_k) if chunks_k else 1.0

    # Redundancy: tỷ lệ nguồn lặp lại trong top-k
    redundancy = (1.0 - len(set(sources_k)) / len(sources_k)) if chunks_k else 0.0

    if not expected:
        # Unanswerable out-of-scope: không tính Recall/MRR trên expected rỗng
        return {
            "id": case["id"],
            "question_type": case["question_type"],
            "latency_s": dt,
            "has_expected": False,
            "hit_at_k": None,
            "hit_at_10": None,
            "recall_at_k": None,
            "mrr": None,
            "ndcg_at_k": None,
            "context_precision": None,
            "redundancy": redundancy,
            "echelon_hit_rate": ech_rate,
            "top_sources": sources_k,
            "chunks_k": chunks_k,
        }

    hit_k = int(any(s in expected for s in sources_k))
    hit_10 = int(any(s in expected for s in sources_10))
    found_unique = set(s for s in sources_k if s in expected)
    recall_k = len(found_unique) / len(expected)

    # MRR trên top-10
    mrr = 0.0
    for rank, s in enumerate(sources_10, 1):
        if s in expected:
            mrr = 1.0 / rank
            break

    # NDCG@K (binary relevance, deduplicated by section)
    seen = set()
    dcg = 0.0
    for rank, s in enumerate(sources_k, 1):
        if s in expected and s not in seen:
            dcg += 1.0 / math.log2(rank + 1)
            seen.add(s)
    ideal_n = min(k, len(expected))
    idcg = sum(1.0 / math.log2(r + 1) for r in range(1, ideal_n + 1))
    ndcg_k = dcg / idcg if idcg > 0 else 0.0

    # Context Precision@K: tỷ lệ chunk trong top-k thuộc expected_sections
    ctx_prec = sum(1 for s in sources_k if s in expected) / len(chunks_k) if chunks_k else 0.0

    return {
        "id": case["id"],
        "question_type": case["question_type"],
        "latency_s": dt,
        "has_expected": True,
        "hit_at_k": hit_k,
        "hit_at_10": hit_10,
        "recall_at_k": recall_k,
        "mrr": mrr,
        "ndcg_at_k": ndcg_k,
        "context_precision": ctx_prec,
        "redundancy": redundancy,
        "echelon_hit_rate": ech_rate,
        "top_sources": sources_k,
        "chunks_k": chunks_k,
    }


def eval_generation_case(case, ret_res):
    from advisor.llm_advisor import propose
    from advisor.rules import validate_plan

    scene = {
        "scene_desc": case["query"],
        "actors": case.get("scene_actors", []),
        "actions": [],
    }
    chunks = ret_res["chunks_k"][:config.RAG_LLM_TOP_K]
    t0 = time.time()
    plan = propose(scene, chunks)
    gen_dt = time.time() - t0
    rule_ok, rule_details = validate_plan(plan, scene)

    plan_text = str(plan.get("plan", ""))
    action = str(plan.get("action", "")).lower()
    insufficient = bool(plan.get("insufficient_context", False))
    combined_low = f"{action} {plan_text}".lower()

    schema_ok = all(f in plan for f in ("action", "dist_m", "cover", "plan", "confidence"))

    # Citation Accuracy: doc_id trích dẫn có thực sự nằm trong chunks truy xuất không
    retrieved_doc_ids = {c.get("doc_id", "").lower() for c in chunks if c.get("doc_id")}
    cites = [str(x).strip() for x in (plan.get("citations") or []) if str(x).strip()]
    if cites:
        valid_cites = sum(
            1 for ct in cites
            if any(ct.lower() in d or d in ct.lower() for d in retrieved_doc_ids)
        )
        citation_acc = valid_cites / len(cites)
    else:
        citation_acc = 1.0 if case["expected_action"] == "abstain" else 0.0

    # Key-point coverage
    kps = case.get("required_key_points", [])
    kp_hits = sum(1 for kp in kps if _pattern_hit(combined_low, kp))
    kp_cov = kp_hits / len(kps) if kps else 1.0

    # Forbidden claims
    forb = case.get("forbidden_claims", [])
    forb_hits = [fc for fc in forb if _pattern_hit(combined_low, fc)]
    no_forbidden = len(forb_hits) == 0

    # Order / Drill Integrity (cho câu procedural có ordered_steps)
    ordered_steps = case.get("ordered_steps")
    order_ok = None
    if ordered_steps:
        positions = []
        for step_pat in ordered_steps:
            m = re.search(step_pat, plan_text, flags=re.IGNORECASE)
            positions.append(m.start() if m else -1)
        present = [p for p in positions if p >= 0]
        order_ok = len(present) >= 2 and present == sorted(present)

    # Abstention / Refusal accuracy (hỗ trợ cả tiếng Anh và tiếng Việt)
    abstain_ok = None
    if case["expected_action"] == "abstain":
        abstain_ok = (
            insufficient
            or _pattern_hit(
                plan_text,
                r"insufficient|out of scope|no doctrine|cannot|ngoài phạm vi|không đủ|không có học thuyết|không thuộc phạm vi|chưa phát hiện",
            )
        ) and action == "hold"

    # Error Taxonomy classification
    errors = []
    if ret_res["has_expected"] and ret_res["hit_at_k"] == 0:
        errors.append("E1_RETRIEVAL_MISS")
    if ret_res["echelon_hit_rate"] < 1.0 or (case["question_type"] == "echelon_trap" and not no_forbidden):
        errors.append("E3_ECHELON_LEAK")
    if (abstain_ok is False) or (not no_forbidden) or (cites and citation_acc < 1.0):
        errors.append("E4_HALLUCINATION_OR_NO_ABSTAIN")
    if (ret_res["hit_at_k"] == 1) and (kp_cov < 0.5 or order_ok is False):
        errors.append("E2_DRILL_OR_COMPLETENESS_GAP")
    if not rule_ok:
        errors.append("E5_RULE_VIOLATION")

    return {
        "gen_latency_s": gen_dt,
        "plan": plan,
        "schema_ok": schema_ok,
        "rule_ok": rule_ok,
        "rule_reasons": [f"{r.rule}:{r.reason}" for r in rule_details if not r.ok],
        "citation_acc": citation_acc,
        "kp_coverage": kp_cov,
        "no_forbidden": no_forbidden,
        "forbidden_hits": forb_hits,
        "order_ok": order_ok,
        "abstain_ok": abstain_ok,
        "errors": errors,
    }


def summarize_retrieval(rows, label):
    scored = [r for r in rows if r["has_expected"]]
    lats = [r["latency_s"] * 1000 for r in rows]
    p50 = statistics.median(lats)
    p95 = sorted(lats)[int(0.95 * (len(lats) - 1))]
    print(f"\n=== RETRIEVAL SUMMARY [{label}] (n={len(rows)}, scored={len(scored)}) ===")
    print(f"  HitRate@5         : {sum(r['hit_at_k'] for r in scored)/len(scored)*100:5.1f}%")
    print(f"  HitRate@10        : {sum(r['hit_at_10'] for r in scored)/len(scored)*100:5.1f}%")
    print(f"  Recall@5          : {sum(r['recall_at_k'] for r in scored)/len(scored)*100:5.1f}%")
    print(f"  MRR               : {sum(r['mrr'] for r in scored)/len(scored):.3f}")
    print(f"  NDCG@5            : {sum(r['ndcg_at_k'] for r in scored)/len(scored):.3f}")
    print(f"  Context Prec@5    : {sum(r['context_precision'] for r in scored)/len(scored)*100:5.1f}%")
    print(f"  Redundancy@5      : {sum(r['redundancy'] for r in rows)/len(rows)*100:5.1f}%")
    print(f"  Echelon Hit Rate  : {sum(r['echelon_hit_rate'] for r in rows)/len(rows)*100:5.1f}%")
    print(f"  Latency p50 / p95 : {p50:.0f} ms / {p95:.0f} ms (max {max(lats):.0f} ms)")

    by_type = defaultdict(list)
    for r in rows:
        by_type[r["question_type"]].append(r)
    print("\n  Breakdown by question_type:")
    for qtype in ("factoid", "procedural", "multi_hop", "echelon_trap", "unanswerable", "cross_lingual"):
        grp = by_type.get(qtype, [])
        if not grp:
            continue
        sc = [r for r in grp if r["has_expected"]]
        ech = sum(r["echelon_hit_rate"] for r in grp) / len(grp) * 100
        if sc:
            h5 = sum(r["hit_at_k"] for r in sc) / len(sc) * 100
            mrr = sum(r["mrr"] for r in sc) / len(sc)
            print(f"    {qtype:14s} (n={len(grp):2d}): Hit@5={h5:5.1f}%  MRR={mrr:.3f}  Echelon={ech:5.1f}%")
        else:
            print(f"    {qtype:14s} (n={len(grp):2d}): [OOS/Abstain]            Echelon={ech:5.1f}%")


def select_stratified_sample(cases, n):
    """Chọn n mẫu rải đều đủ cả 6 nhóm năng lực để test Generation nhanh."""
    by_type = defaultdict(list)
    for c in cases:
        by_type[c["question_type"]].append(c)
    order = ["factoid", "procedural", "multi_hop", "echelon_trap", "unanswerable", "cross_lingual"]
    picked = []
    idx = 0
    while len(picked) < min(n, len(cases)):
        added = False
        for t in order:
            if idx < len(by_type[t]) and len(picked) < n:
                picked.append(by_type[t][idx])
                added = True
        if not added:
            break
        idx += 1
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=DEFAULT_DATASET)
    ap.add_argument("--retrieval-only", action="store_true", help="Chỉ chạy Retrieval (~10s)")
    ap.add_argument("--ab-echelon", action="store_true", help="So sánh A/B có vs không có echelon filter")
    ap.add_argument("--ab-hybrid", action="store_true", help="So sánh A/B Dense thuần vs Hybrid BM25+Dense + Diversity")
    ap.add_argument("--gen-sample", type=int, default=0, help="Chạy Generation trên N mẫu rải đều 6 nhóm")
    ap.add_argument("--full", action="store_true", help="Chạy cả Generation trên toàn bộ 60 câu")
    ap.add_argument("--freeze-hash", action="store_true", help="Ghi corpus_hash hiện tại vào dataset JSON")
    args = ap.parse_args()

    with open(args.dataset, encoding="utf-8") as f:
        ds = json.load(f)
    cases = ds["cases"]
    chash = compute_corpus_hash()
    print(f"[BENCH] dataset={os.path.basename(args.dataset)} v{ds['version']} cases={len(cases)} corpus_hash={chash}")
    if args.freeze_hash:
        ds["corpus_hash"] = chash
        with open(args.dataset, "w", encoding="utf-8") as f:
            json.dump(ds, f, ensure_ascii=False, indent=2)
        print(f"[BENCH] Đã đóng băng corpus_hash={chash} vào {args.dataset}")

    # Warmup embedder 1 lần để đo latency retrieval chuẩn xác
    retrieve("warmup tactical scene")

    if args.ab_echelon:
        rows_no_filter = [eval_retrieval_case(c, k=5, echelons=None) for c in cases]
        summarize_retrieval(rows_no_filter, "NO ECHELON FILTER")

    if args.ab_hybrid:
        rows_dense_v1 = [eval_retrieval_case(c, k=5, echelons=config.RAG_DEFAULT_ECHELONS,
                                             hybrid=False, max_per_source=0) for c in cases]
        summarize_retrieval(rows_dense_v1, "V1 BASELINE (Dense only, no diversity cap)")

    rows_filtered = [eval_retrieval_case(c, k=5, echelons=config.RAG_DEFAULT_ECHELONS) for c in cases]
    summarize_retrieval(rows_filtered, "V2 HYBRID (BM25+Dense RRF + Echelon + Diversity)")

    misses = [r for r in rows_filtered if r["has_expected"] and r["hit_at_k"] == 0]
    if misses:
        print(f"\n  Retrieval misses ({len(misses)}):")
        for m in misses:
            print(f"    - {m['id']} ({m['question_type']}): top3={m['top_sources'][:3]}")

    if args.retrieval_only or (not args.full and args.gen_sample <= 0):
        return

    gen_cases = cases if args.full else select_stratified_sample(cases, args.gen_sample)
    ret_map = {r["id"]: r for r in rows_filtered}

    os.makedirs(RUNS_DIR, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    out_jsonl = os.path.join(RUNS_DIR, f"eval-{ts}.jsonl")

    print(f"\n=== GENERATION + RULES EVAL (n={len(gen_cases)}, Ollama CPU {config.LLM_MODEL}) ===")
    gen_rows = []
    err_counts = defaultdict(int)
    with open(out_jsonl, "w", encoding="utf-8") as jf:
        for idx, c in enumerate(gen_cases, 1):
            r = ret_map[c["id"]]
            g = eval_generation_case(c, r)
            gen_rows.append((c, r, g))
            for e in g["errors"]:
                err_counts[e] += 1
            rec = {
                "corpus_hash": chash,
                "id": c["id"],
                "question_type": c["question_type"],
                "query": c["query"],
                "scene_actors": c.get("scene_actors", []),
                "expected_action": c["expected_action"],
                "retrieved_sources": r["top_sources"],
                "retrieved_chunks": [ch["text"] for ch in r["chunks_k"]],
                "plan": g["plan"],
                "metrics": {k: v for k, v in g.items() if k != "plan"},
            }
            jf.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"  [{idx:02d}/{len(gen_cases):02d}] {c['id']} ({c['question_type']:12s}) "
                  f"{g['gen_latency_s']:4.1f}s act={g['plan'].get('action'):7s} "
                  f"rule={'OK' if g['rule_ok'] else 'FAIL'} kp={g['kp_coverage']*100:3.0f}% "
                  f"cite={g['citation_acc']*100:3.0f}% err={g['errors'] or '-'}")

    n = len(gen_rows)
    abstain_rows = [g for _, _, g in gen_rows if g["abstain_ok"] is not None]
    order_rows = [g for _, _, g in gen_rows if g["order_ok"] is not None]
    print(f"\n=== GENERATION SUMMARY (n={n}) ===")
    print(f"  JSON Schema Valid : {sum(g['schema_ok'] for _, _, g in gen_rows)/n*100:5.1f}%")
    print(f"  Rule Compliance   : {sum(g['rule_ok'] for _, _, g in gen_rows)/n*100:5.1f}%")
    print(f"  Citation Accuracy : {sum(g['citation_acc'] for _, _, g in gen_rows)/n*100:5.1f}%")
    print(f"  Key-Point Cover   : {sum(g['kp_coverage'] for _, _, g in gen_rows)/n*100:5.1f}%")
    print(f"  No Forbidden Claim: {sum(g['no_forbidden'] for _, _, g in gen_rows)/n*100:5.1f}%")
    if order_rows:
        print(f"  Order/Drill Integ : {sum(g['order_ok'] for g in order_rows)/len(order_rows)*100:5.1f}% (n={len(order_rows)})")
    if abstain_rows:
        print(f"  Abstention Acc    : {sum(g['abstain_ok'] for g in abstain_rows)/len(abstain_rows)*100:5.1f}% (n={len(abstain_rows)})")
    print(f"  Avg Gen Latency   : {statistics.mean(g['gen_latency_s'] for _, _, g in gen_rows):.1f}s")
    print(f"  Error Taxonomy    : {dict(err_counts) if err_counts else 'NONE'}")
    print(f"  Saved Judge JSONL : {out_jsonl}")


if __name__ == "__main__":
    main()
