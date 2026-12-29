"""Verify RAG Phase 2: >=20 docs, atomic battle drills, <1s retrieval, top-5 precision >=60%."""
import pickle
import time

from advisor import config
from advisor.retriever import expand_query_with_glossary, retrieve

# 10 kịch bản test đa dạng (Anh + Việt + thuật ngữ CQB) với tập nguồn kỳ vọng
SCENES = [
    (
        "Armed soldier hiding behind thin wooden wall and drywall inside room 20m ahead",
        {"mcrp_12_10b1_structural_cover_vs_concealment.md", "tc_3_21_75_individual_movement_cover_concealment.md"},
    ),
    (
        "Fireteam stacked outside doorway preparing to enter and clear a room (fatal funnel)",
        {"bd6_enter_and_clear_a_room.md", "attp_3_06_11_building_clearing_techniques.md"},
    ),
    (
        "Enemy armored military_vehicle watching down a wide urban boulevard 80m away",
        {"mcrp_12_10b1_armor_and_vehicles_in_urban.md", "00_heretic_cqb_playbook.md"},
    ),
    (
        "Squad ambushed at 25m close range inside a near ambush kill zone",
        {"bd4_react_to_near_ambush.md"},
    ),
    (
        "Crossing a wide street intersection under possible rooftop observation",
        {"attp_3_06_11_urban_movement_streets_intersections.md"},
    ),
    (
        "Unidentified civilians mixed with armed soldier 40m ahead near building entrance",
        {"atp_3_06_20_cordon_search_civilians_roe.md", "tc_3_22_9_pid_angles_and_cqm.md", "00_heretic_cqb_playbook.md"},
    ),
    (
        "Evaluating common squad errors and pass fail criteria during MOUT room clearing",
        {"tc_90_1_mout_evaluation_and_common_errors.md"},
    ),
    (
        "Conceptual breaching of a locked urban door with SOSRA security isolation",
        {"attp_3_06_11_breaching_concepts.md"},
    ),
    (
        "Lính bị phục kích cự ly gần trong đô thị cần thoát ly tiếp xúc",
        {"bd4_react_to_near_ambush.md", "bd3_break_contact.md"},
    ),
    (
        "Tổ đi đầu cắt lát góc khuất và quét hành lang cầu thang chữ T trong nhà nhiều tầng",
        {"bd7_enter_building_and_clear_hallway.md", "attp_3_06_11_building_clearing_techniques.md"},
    ),
]


def main():
    with open(config.RAG_INDEX + ".pkl", "rb") as f:
        chunks = pickle.load(f)
    unique_sources = {c["source"] for c in chunks}
    atomic_drills = [c for c in chunks if c.get("category") == "battle_drill"]
    print(f"[RAG-VERIFY] docs={len(unique_sources)} chunks={len(chunks)} atomic_drills={len(atomic_drills)}")
    assert len(unique_sources) >= 20, f"Cần >=20 docs, hiện có {len(unique_sources)}"
    assert all(c["atomic"] for c in atomic_drills), "Battle drill bị cắt đôi!"

    # Warmup embedder (chỉ tải 1 lần khi chạy thật)
    retrieve("warmup query")

    hits = 0
    latencies = []
    for i, (q, expected) in enumerate(SCENES, 1):
        t0 = time.time()
        res = retrieve(q, k=5)
        dt = time.time() - t0
        latencies.append(dt)
        got_names = [r["source"].split("/")[-1] for r in res]
        ok = any(name in expected for name in got_names)
        hits += int(ok)
        expanded = expand_query_with_glossary(q) != q
        print(f"  [{i:02d}] {'HIT ' if ok else 'MISS'} ({dt*1000:5.0f}ms, gloss={'Y' if expanded else 'N'}) top3={got_names[:3]}")

    precision = hits / len(SCENES)
    max_lat = max(latencies)
    print(f"[RAG-VERIFY] Top-5 hit rate: {hits}/{len(SCENES)} ({precision*100:.0f}%), max_latency={max_lat:.3f}s")
    assert precision >= 0.60, f"Precision {precision:.2f} < 0.60"
    assert max_lat < 1.0, f"Latency {max_lat:.3f}s >= 1.0s"
    print("[RAG-VERIFY] PASS")


if __name__ == "__main__":
    main()
