# Advisor Handoff Report — Laptop Setup, Sensor Fusion, CQB RAG Corpus, HUD & Benchmark

> **Ngày:** 2026-12-30 | **Máy thực hiện:** Laptop runtime (Asus TUF F15 — **Intel Core i7-12700H**, 16 GB RAM, **RTX 3050 4 GB VRAM**, Windows 11, `.venv` Python 3.13.6)  
> **Mục đích file này:** Đồng bộ đầy đủ bối cảnh kỹ thuật, những file nặng đang bị `.gitignore`, các lỗi đã sửa, quyết định kiến trúc, kết quả benchmark A/B và kiểm thử video thực tế để user và trợ lý AI trên máy dev (`4× RTX 5000 Ada`) tiếp tục phát triển song song mà không bị mất ngữ cảnh.

---

## 1. Tóm tắt điều hành (Executive Summary)

1. **Đã cài đặt & verify xong toàn bộ stack VLM + LLM + Embedding chạy 100% CPU trên laptop** (nhường toàn bộ RTX 3050 4 GB VRAM cho YOLO26s):
   - VLM `Qwen2.5-VL-3B-Instruct` (`Q4_K_M` + `mmproj Q8_0`) qua `llama-cpp-python 0.3.38` (biên dịch AVX2): **warm ~11.5–16s** (đạt ≤20s).
   - LLM `qwen2.5:3b` qua Ollama ép CPU (`num_gpu=0`, `num_thread=6`): **~13–15.5s** (tránh treo GPU trên RTX 3050 4 GB).
   - Embedders `BAAI/bge-small-en-v1.5` (clustering) và `BAAI/bge-large-en-v1.5` (RAG): ép `device="cpu"`, đã cache offline.
2. **Đã phát hiện & sửa toàn bộ lỗi runtime trong code `advisor/` ban đầu**, đồng thời **nâng cấp kiến trúc phân vai cảm biến (Sensor Fusion)** để không lệ thuộc VLM đoán chi tiết vi mô:
   - YOLO + ByteTrack + GPS truyền thẳng **Structured Tactical Facts** vào VLM, LLM và `rules.py` (`advisor/tactical_facts.py`).
   - Vẽ **Set-of-Mark** (`E1 35m`, `ARMOR`, `CIV`, `ALLY`) lên bản copy frame cho VLM tập trung đọc địa hình vĩ mô (`terrain`, `available_cover`).
   - Thêm **short-circuit tất định (0 ms)** khi không có tác nhân/mục tiêu nào trong khung (`actors=[]` & `total_detections=0`).
3. **Đã xây bộ RAG Corpus CQB (24 docs / 39 chunks) + Benchmark tự động hóa 60 tình huống đóng băng (`corpus_hash = fada19318e3155e0`):**
   - Nâng cấp Retrieval từ Dense thuần (**V1**) lên **Hybrid Okapi BM25 + Dense RRF + Echelon Filter + Per-Source Diversity Cap + EN–VI Glossary** (**V2**):
     - `HitRate@5`: **89.1% → 96.4% (+7.3%)** · `HitRate@10`: **96.4% → 100.0%**
     - `Recall@5`: **76.4% → 85.2% (+8.8%)** · `MRR`: **0.699 → 0.785** · `NDCG@5`: **0.661 → 0.758**
     - `Redundancy@5`: **18.3% → 0.0%** · `Echelon Hit Rate`: **100.0%** · `Latency p50`: **90 ms**
     - `Citation Accuracy`: **66.7% → 100.0% (+33.3%)** · `Avg Gen Latency`: **18.5s → 15.5s**
4. **Đã hoàn thiện tích hợp HUD 4 góc tiếng Việt & kiểm thử thực tế trên clip chiến trường `assets/k2_4_combat.mp4` (90s full stack):**
   - Gộp VLM + RAG + LLM chạy **tuần tự trong 1 thread nền duy nhất** + giới hạn **6 thread CPU** (`VLM_THREADS=6`, `LLM_NUM_THREAD=6`) → hết tranh chấp CPU.
   - Đề xuất chiến thuật chuyển sang **3 trường cấu trúc tiếng Việt thuần túy** (`situation_vi`, `tactic_vi`, `caution_vi`) + mở rộng địa hình VLM (`trench_field`, `wooded_line`, `road_railway`, `earth_trench`).
   - Bố cục HUD 4 góc thoáng toàn cảnh: panel `CỐ VẤN CQB` vẽ tiếng Việt có dấu qua Pillow (wrap theo pixel thực, tự co ôm sát chữ, bỏ dòng `Nguồn:` khỏi màn hình) đặt **sát góc phải dưới**; hộp cảnh báo thu gọn **sát góc trái dưới**.
   - **Đo thực tế trên laptop chạy đồng thời YOLO26s FP16 + Advisor:** **median 22.6 FPS** (vượt AC8 ≥15 FPS), **VRAM max 1,432 / 4,096 MB** (35% VRAM, vượt AC9 <3.8 GB), hồi quy `test_radar_blips` **46/46 PASS** + `test_telemetry_chain` **25/25 PASS**.

---

## 2. Các file nặng bị `.gitignore` (cần tái tạo trên máy dev sau khi `git pull`)

Những thư mục/file sau **KHÔNG có trong Git** (đã thêm vào `.gitignore`):

| Đường dẫn local (gitignored) | Dung lượng | Nguồn / Cách tái tạo trên máy dev |
|---|---|---|
| `advisor/models/qwen2.5-vl-3b-q4km.gguf` | 1,840.5 MB | Tải từ `https://huggingface.co/ggml-org/Qwen2.5-VL-3B-Instruct-GGUF/resolve/main/Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf` (nguồn dự phòng tương đương: `unsloth/Qwen2.5-VL-3B-Instruct-GGUF`). **Lưu ý:** link cũ `Qwen/Qwen2.5-VL-3B-Instruct-GGUF` trả về `401 Unauthorized`. |
| `advisor/models/mmproj-Qwen2.5-VL-3B-Instruct-Q8_0.gguf` | 805.6 MB | Tải từ `https://huggingface.co/ggml-org/Qwen2.5-VL-3B-Instruct-GGUF/resolve/main/mmproj-Qwen2.5-VL-3B-Instruct-Q8_0.gguf` (bắt buộc để `Qwen25VLChatHandler` đọc ảnh thật). |
| `advisor/rag_index.faiss` & `advisor/rag_index.faiss.pkl` | ~0.3 MB | Chạy `python -m advisor.rag_index` sau khi pull (tự build từ `advisor/corpus/`). |
| `advisor/raw_pdfs/` | (trống) | Nơi chứa các file PDF US Army / USMC đầy đủ khi user tải qua trình duyệt để trích chương bằng `advisor/ingest_pdf.py`. |
| `advisor/eval/runs/` | ~80 KB/run + ảnh preview | Log `.jsonl` kết quả từng lượt benchmark (cho LLM-as-a-Judge độc lập trên server) + ảnh `preview_snapshots/` kiểm tra HUD thực tế. |
| HuggingFace cache (`~/.cache/huggingface/hub/`) | ~1.5 GB | `BAAI/bge-small-en-v1.5` (~133 MB) và `BAAI/bge-large-en-v1.5` (~1.34 GB), tự tải ở lần chạy đầu hoặc pre-download trước khi chạy offline (`HF_HUB_OFFLINE=1`). |
| Ollama model `qwen2.5:3b` | 1.9 GB | `ollama pull qwen2.5:3b` (đã có sẵn trên laptop). |

### Lưu ý môi trường đặc thù của laptop (để máy dev không sửa nhầm)
1. **CPU laptop là Intel Core i7-12700H (không có AVX-512, chỉ có AVX2):**
   - Wheel dựng sẵn `llama_cpp_python-0.3.38-py3-none-win_amd64.whl` từ `abetlen.github.io/whl/cpu` bị crash **`OSError: [WinError -1073741795] (0xc000001d — STATUS_ILLEGAL_INSTRUCTION)`** ngay lúc `llama_backend_init()`.
   - Đã xử lý trên laptop bằng cách giải nén sdist (lọc bỏ thư mục Svelte `vendor/llama.cpp/ui/` để tránh lỗi Windows MAX_PATH 260 ký tự) và biên dịch bằng **MSVC 2022** với:
     `CMAKE_ARGS="-A x64 -DGGML_NATIVE=OFF -DGGML_AVX512=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON"`.
   - `advisor/setup_laptop.sh` đã được cập nhật ghi chú cảnh báo này và đổi URL sang `ggml-org`.
2. **Ollama trên RTX 3050 4 GB VRAM bị treo khi nạp `qwen2.5:3b` 100% GPU:**
   - Khi để mặc định, `ollama ps` nạp 2.2 GB lên GPU và request bị timeout 60s, đồng thời tranh VRAM với YOLO26s.
   - Đã thêm `LLM_NUM_GPU = int(os.environ.get("ADVISOR_LLM_NUM_GPU", "0"))` trong `advisor/config.py` và truyền `"num_gpu": config.LLM_NUM_GPU` vào Ollama API. (Trên server dev 4× RTX 5000 Ada có thể override `ADVISOR_LLM_NUM_GPU=-1` nếu muốn chạy nhanh hơn.)
3. **SentenceTransformer ép `device="cpu"`:** cả `bge-small` (trong `vlm_slow_track.py`) và `bge-large` (trong `retriever.py`) đều truyền `device="cpu"` để không lén chiếm ~1.5 GB VRAM của RTX 3050 khi chạy chung với YOLO.

---

## 3. Quá trình sửa lỗi & nâng cấp kiến trúc `advisor/` + HUD

### 3.1. Các lỗi code ban đầu đã phát hiện và sửa
1. **`KeyError` trong `PROMPT.format()`:** cả `advisor/vlm_slow_track.py` (`KeyError: '"scene_desc"'`) và `advisor/llm_advisor.py` (`KeyError: '"action"'`) đều chưa escape dấu ngoặc nhọn JSON `{{...}}`. → Đã sửa + cải tiến parse JSON an toàn (gỡ markdown fence ` ```json ` + fallback regex).
2. **VLM cũ không thực sự đọc ảnh `frame`:** `vlm_slow_track.py` ban đầu chỉ gọi `Llama(...)` text-only, bỏ qua hoàn toàn `frame`. → Đã gắn `Qwen25VLChatHandler(clip_model_path=config.VLM_MMPROJ)`, resize giữ tỉ lệ về `VLM_MAX_IMAGE_SIDE = 512` (~504×280 = 180 vision token, encode ~5.5s, warm total ~11.5–16s trên CPU) và gọi `create_chat_completion()` với JPEG data URI.
3. **Model 3B copy placeholder `"..."`, dịch nhầm `"Hạ cánh"` và bị false-refusal:** đã viết lại prompt tường minh, ép mệnh lệnh dành cho chiến sĩ mặt đất, cấm từ chung chung (`"chờ lệnh"`, `"tránh nguy hiểm"`, `"hạ cánh"`) và làm rõ điều kiện `insufficient_context`.
4. **`retriever.py` crash khi chưa có FAISS index:** đã sửa trả `[]` an toàn nếu thiếu file `.faiss`/`.pkl`.
5. **`NameError` tiềm ẩn trong `heretic/heretic_phase4_hud.py`:** khởi tạo sớm `last_frame = None; tactical = []` trước khi khởi động `Advisor`, hỗ trợ vẽ panel ở `--sim --advisor` và gọi `advisor.stop()` khi thoát.

### 3.2. Phân tích & quyết định kiến trúc: YOLO26s 6 class có đủ không?
- **Nhận định:** **YOLO26s 6 class hiện tại (`person, soldier, car, motorcycle, truck, military_vehicle`, mAP50 0.763, soldier R 0.908) LÀ ĐỦ** cho đúng phạm vi **UAV Overwatch & Tiền-CQB ngoài trời**; **KHÔNG nên train thêm class** (vũ khí/cửa/tường) trước hạn chót 21/01/2027 vì giới hạn độ phân giải vật lý ở độ cao 30–50m (~20–60 px/người).
- **Lỗ hổng đã phát hiện & vá bằng Sensor Fusion (`advisor/tactical_facts.py`):**
  - Trước đây `heretic/tactical_targets.py` đã tính sẵn `side` (`enemy` vs `friendly` từ GPS), `distance_m`, `bearing`, `approach_mps`, `track_id`, `geo`, nhưng `Advisor.tick()` lại để VLM đọc rồi tóm tắt thành 1 câu chữ — làm rơi mất thông tin định lượng và khiến `rules.py` (R2 friendly fire) phải dựa vào việc VLM 3B có tự gõ chữ `"ally"` hay không!
  - **Kiến trúc mới phân vai rạch ròi:**
    - **YOLO + ByteTrack + GPS (`advisor/tactical_facts.py`):** nguồn **ground-truth định lượng & an toàn** — tính `counts`, `closest_enemy`, `closest_motion` (`approaching / receding / static`), `has_hostile`, `has_civilian`, `has_military_vehicle`, `has_friendly_near_50m`, truyền **thẳng** vào `VLM`, `RAG query`, `LLM`, và `rules.py`.
    - **VLM (`Qwen2.5-VL-3B` + Set-of-Mark):** nhận bản copy frame đã đánh dấu `E1 35m`, `ARMOR`, `CIV`, `ALLY` → chỉ làm đúng việc nó giỏi ở 512px là đọc **địa hình vĩ mô** (`terrain`, `available_cover`, mối liên hệ vị trí mục tiêu với địa hình).
    - **Rules Engine (`advisor/rules.py`):** `R1` chặn bắn khi không có địch (hoặc chỉ có dân thường `person`), `R2` chặn friendly fire dựa trực tiếp vào cờ GPS thật `has_friendly_near_50m`, `R3` chặn `advance` khi `cover=False`.
    - **Dedup & Short-circuit:** `advisor/advisor.py` đã nối `DedupCache`; `advisor/llm_advisor.py` short-circuit trả thẳng `hold + insufficient_context=True` trong **0 ms** khi `actors=[]` và `total_detections=0` (5/5 ca OOS không tác nhân PASS trong 0.02 ms).

### 3.3. Vận hành tuần tự, đầu ra tiếng Việt 3 trường & bố cục HUD 4 góc
- **1 thread tuần tự (`advisor/advisor.py`):** thay vì chạy 2 thread ngủ độc lập 30s (từng gây trễ ~80s cho thẻ đầu tiên và tranh CPU giữa `llama.cpp` và `Ollama`), `Advisor._loop()` chờ có frame đầu → chạy tuần tự `VLM → RAG → LLM → Rules → Dedup` → nghỉ `VLM_INTERVAL_S`, dừng sạch qua `stop()`.
- **Giới hạn 6 thread CPU (`advisor/config.py`):** `VLM_THREADS=6`, `LLM_NUM_THREAD=6` để chừa dư địa trên i7-12700H cho decode video + YOLO + render HUD.
- **Đầu ra 3 trường cấu trúc tiếng Việt (`advisor/llm_advisor.py`):** giữ retrieval tiếng Anh (`BGE-large`), LLM xuất `situation_vi` (Tình huống), `tactic_vi` (Hành động cụ thể), `caution_vi` (Lưu ý rủi ro) và tự ghép vào `plan` để tương thích ngược; mở rộng enum địa hình VLM (`trench_field`, `wooded_line`, `road_railway`, `earth_trench`) trong `advisor/vlm_slow_track.py`.
- **HUD 4 góc thoáng toàn cảnh:**
  - `advisor/advisor_panel.py`: vẽ bằng Pillow + Segoe UI hỗ trợ tiếng Việt đầy đủ dấu, wrap theo bề rộng pixel thực (`font.getlength`) và tự co bề rộng hộp ôm sát chữ (margin đều 2 bên 12px, không dư khoảng trống), bỏ hiển thị `Nguồn:` trên UI (vẫn giữ `citations` trong JSON/log), đặt **sát góc phải dưới**.
  - `heretic/tactical_hud_renderer.py`: thu gọn `draw_alert_bar()` thành hộp bán trong suốt **sát góc trái dưới** (tiếng Việt có dấu qua Pillow), trả lại toàn bộ vùng trung tâm cho tầm nhìn UAV.

---

## 4. Kiến trúc RAG Corpus CQB (24 tài liệu / 39 chunks)

### 4.1. Bộ tài liệu đã duyệt & cấu trúc hóa (`advisor/corpus/`)
Toàn bộ viết bằng tiếng Anh (khớp `BGE-large-en-v1.5`) kèm YAML frontmatter (`doc_id`, `title`, `echelon`, `category`, `atomic`), giữ mức học thuyết công khai (Distribution Statement A):
- **Playbook & Glossary:** `00_heretic_cqb_playbook.md`, `01_glossary_cqb_en_vi.md`, `glossary_cqb_en_vi.json` (30 thuật ngữ CQB Anh–Việt dùng cho cả FAISS và query expansion tự động).
- **7 Atomic Battle Drills (`advisor/corpus/drills/`, `atomic: true` — không bao giờ bị cắt đôi giữa các bước):** `bd1` React to Direct Fire Contact, `bd2` Strongpoint/Bunker, `bd3` Break Contact, `bd4` Near Ambush, `bd5` Far Ambush (`ATP 3-21.8` / `TC 3-21.76`), `bd6` Enter & Clear a Room (`ATP 3-21.8`), `bd7` Enter Building & Clear Hallway/Stairwell (`ATTP 3-06.11` / `MCRP 12-10B.1`).
- **Chuyên biệt CQB / Breaching / Kết cấu / Đánh giá (`advisor/corpus/urban/`):** `ATTP 3-06.11` (Building Clearing, Breaching SOSRA ở mức khái niệm, Urban Streets & Intersections), `MCRP 12-10B.1 / MCWP 3-35.3` (Structural Cover vs Concealment & Interior Firing Angles; Armor/Military Vehicles in Urban), `TC 90-1` (MOUT Evaluation Pass/Fail & Common Errors), `ATP 3-06.20` (Cordon/Search, Civilians & ROE/PID).
- **Cơ bản phân đội nhỏ (`advisor/corpus/fundamentals/`):** `ATP 3-21.8` (Squad Roles & Formations), `TC 3-21.76` (Ranger Patrol, Recon & SALUTE), `TC 3-21.75` (Individual Movement 3–5s Rush, Cover/Concealment), `TC 3-22.9` (PID, Cover Positions & Close-Quarters Angles), `MCRP 3-10A.4` (Fireteam Maneuver & Bounding Overwatch).
- **3 tài liệu mồi cấp cao (`advisor/corpus/higher_echelon/`, `echelon: battalion | company | platoon`):** `ATP 3-06.11 (BCT)`, `ATP 3-06 (Company)`, `ATP 3-21.8 (Platoon)` — cố tình đưa vào index để test thực chất bộ lọc `echelon` không kéo nhầm học thuyết cấp đại đội/lữ đoàn vào CQB.
- **Mở rộng từ PDF gốc:** `armypubs.army.mil` và `marines.mil` chặn `curl` tự động bằng trang kiểm tra trình duyệt. Khi user tải PDF chính thức bằng trình duyệt bỏ vào `advisor/raw_pdfs/`, dùng `advisor/ingest_pdf.py` (trích đúng khoảng trang `--pages`, gắn `--echelon`, `--atomic`) rồi chạy lại `python -m advisor.rag_index`.

### 4.2. Thuật toán Retrieval V2 (`advisor/retriever.py`)
1. **EN–VI Glossary Query Expansion:** tự phát hiện từ khóa/alias tiếng Việt hoặc thuật ngữ CQB trong `scene_desc` để bổ sung từ khóa doctrine tiếng Anh.
2. **Hybrid Okapi BM25 + Dense `BGE-large-en-v1.5` qua RRF:** cài BM25 thuần Python (0 dependency ngoài, <1 ms), trộn hạng `1/(60+rank_dense) + 0.65/(60+rank_bm25)`.
3. **Echelon Metadata Filter:** mặc định chỉ lấy `individual | fireteam | squad | all`.
4. **Per-Source Diversity Cap (`RAG_MAX_PER_SOURCE = 1`):** mỗi file nguồn chỉ chiếm tối đa 1 vị trí trong top-K để tránh 2 chunk cùng file đẩy mất Battle Drill đúng.
5. **Top-3 cho LLM (`RAG_LLM_TOP_K = 3`):** giảm ~35–40% token prefill cho `qwen2.5:3b` CPU.

---

## 5. Kết quả Benchmark đóng băng & Kiểm thử video thực tế

### 5.1. Thiết kế bộ test (`advisor/eval/golden_cqb_v1.json`)
- **Định dạng đầu vào:** không giả lập chatbot hỏi đáp; toàn bộ **60 ca test** đều là **payload quan sát tự động từ VLM+YOLO** (`scene_desc` + `scene_actors`), khớp 100% hợp đồng của `Advisor.tick()`.
- **Phân bổ 6 nhóm năng lực:** `factoid` (12 — 20%), `procedural` (15 — 25%, kèm `ordered_steps` đo Order Integrity), `multi_hop` (12 — 20%), `echelon_trap` (9 — 15%), `unanswerable` (6 — 10%), `cross_lingual` (6 — 10%).
- **Đóng băng phiên bản:** `version = 1.0.0`, `corpus_hash = fada19318e3155e0`.
- **Lệnh chạy lại:**
  ```bash
  # Chỉ Retrieval + so sánh A/B (~10-15s)
  python -m advisor.eval.run_benchmark --retrieval-only --ab-echelon --ab-hybrid

  # Generation + Rules trên 12 ca đại diện (~3 phút CPU laptop) hoặc đủ 60 ca trên server
  python -m advisor.eval.run_benchmark --gen-sample 12
  python -m advisor.eval.run_benchmark --full
  ```

### 5.2. Số liệu A/B Retrieval (60 ca, 55 ca có `expected_sections`)

| Chỉ số | Không lọc Echelon | V1 (Dense + Echelon) | **V2 (Hybrid RRF + Echelon + Diversity)** | Ghi chú |
|---|---:|---:|---:|---|
| **HitRate@5** | 87.3% | 89.1% | **96.4%** (53/55) | **+7.3%** so với V1 |
| **HitRate@10** | 94.5% | 96.4% | **100.0%** (55/55) | Không sót ca nào ở top-10 |
| **Recall@5** | 74.5% | 76.4% | **85.2%** | **+8.8%** so với V1 |
| **MRR** | 0.694 | 0.699 | **0.785** | **+0.086** |
| **NDCG@5** | 0.653 | 0.661 | **0.758** | **+0.097** |
| **Redundancy@5** | 17.3% | 18.3% | **0.0%** | Hết hoàn toàn trùng file |
| **Echelon Hit Rate** | 97.3% (nhóm bẫy: 91.1%) | 100.0% | **100.0%** | 0 rò rỉ cấp cao |
| **Latency p50 / p95** | 125ms / 188ms | 98ms / 154ms | **90ms / 152ms** | Mục tiêu <1000ms |

*Phân rã V2 theo từng nhóm (`Hit@5 / MRR`):* `factoid` **100% / 0.861** · `procedural` **100% / 0.813** · `echelon_trap` **100% / 0.926** · `cross_lingual` **100% / 0.667** · `unanswerable` (ca adversarial `UNA-05`) **100%** · `multi_hop` **83.3% / 0.674** (chỉ còn 2 ca miss top-5 là `MHP-03` và `MHP-06`, cả hai đều có trong top-10).

### 5.3. Số liệu Generation + Rules (12 ca đại diện 6 nhóm, `qwen2.5:3b` CPU — bản tiếng Anh trước khi bật tiếng Việt)

| Chỉ số | V1 Baseline | **V2 (Facts + Top-3 + Prompt)** | Sau thêm Short-circuit (`actors=[]`) |
|---|---:|---:|---|
| **JSON Schema Valid** | 100.0% | **100.0%** | 100.0% |
| **Citation Accuracy** | 66.7% | **100.0%** | 100.0% |
| **No Forbidden Claim** | 100.0% | **100.0%** | 100.0% |
| **Avg Gen Latency** | 18.5s | **15.5s** | 0 ms cho ca không tác nhân |
| **Abstention (5 ca OOS không actor)** | — | 50% (LLM 3B bịa ở `UNA-01`, bị R1 chặn) | **100% (5/5 PASS trong 0.02 ms)** |

### 5.4. Kiểm thử thực tế trên clip chiến trường UAV (`assets/k2_4_combat.mp4`, 90 giây)
Chạy đồng thời `YOLO26s GPU (--fp16, imgsz 1280) + ByteTrack + VLM Set-of-Mark + Hybrid RAG + Ollama CPU (tiếng Việt) + HUD Pillow`:

| Tiêu chí | Kết quả đo thực tế | Ngưỡng AC | Trạng thái |
|---|---|---|:-:|
| **FPS steady (n=64 mẫu)** | **median 22.6 FPS** (16.0–36.5 FPS; idle giữa chu kỳ 32–34 FPS) | AC8 ≥ 15 FPS | **PASS** |
| **GPU VRAM (RTX 3050 4 GB)** | **median 1,402 MB · max 1,432 MB** (35% VRAM) | AC9 < 3,800 MB | **PASS** |
| **VLM Set-of-Mark (ảnh thật)** | Nhận diện đúng `open_field` / `wooded_line` / `road_railway`, gắn chính xác `closest_threat` + tốc độ áp sát, 0 bịa vật thể | — | **PASS** |
| **Hồi quy test HUD/Telemetry** | `test_radar_blips` **46/46 PASS** · `test_telemetry_chain` **25/25 PASS** | 100% PASS | **PASS** |
| **Ảnh layout mẫu (đã track Git)** | `advisor/hud_layout_sample.png` (bản gốc `03_k2_t95s_layout_v4_hud.png` — bố cục 4 góc chuẩn); các ảnh thử nghiệm khác nằm ở `advisor/eval/runs/preview_snapshots/` (gitignored) | — | Đã kiểm tra bằng mắt |

### 5.5. Nhận xét & bài học quan trọng cho máy dev
1. **Model 3B (`qwen2.5:3b`) mạnh ở JSON/trích dẫn nhưng vẫn hay vi phạm quy tắc logic chéo:** từng đề xuất `advance` khi `cover: false` (`PRO-01`, `XLI-01`) hoặc `fire` trên tàu chiến không actor (`UNA-01` trước short-circuit). Trong mọi trường hợp, **`advisor/rules.py` đều bắt và chặn chính xác (R1/R3)** — khẳng định *Rules-in-Code* là bắt buộc.
2. **VLM 3B có thể hallucinate vật thể trên ảnh trống/nhiễu:** khi chạy `verify_vlm.py` trên nền xám 1 màu có 1 box giả `soldier`, VLM từng tưởng tượng thêm `"military vehicle nearby"`, nhưng `scene["facts"]["has_military_vehicle"]` từ YOLO báo chuẩn `False`. Lấy `facts` từ YOLO+GPS làm ground truth là sống còn.
3. **Chất lượng câu tiếng Việt trên model 3B:** tách sang 3 trường (`situation_vi`, `tactic_vi`, `caution_vi`) giúp mệnh lệnh nhảy vọt từ *"Giữ vị trí, chờ lệnh"* sang *"Hạ thấp sau gờ đất, không vượt bãi trống và sẵn sàng thoát ly hướng Nam (BD3)"*. Còn 1 điểm nhỏ: ở dòng `caution_vi`, model 3B đôi khi lặp cụm gợi ý có dấu `/` trong prompt → dễ sửa bằng cách bỏ dấu `/` trong câu gợi ý hoặc so sánh với `qwen2.5:7b` cho trạm C2 GPU mạnh hơn.

---

## 6. Việc cần làm tiếp theo (cho cả máy dev và laptop)

1. **Trên máy dev (sau khi `git pull`):**
   - Chạy `python -m advisor.rag_index` để build lại `advisor/rag_index.faiss` tại chỗ.
   - Chạy `python -m advisor.eval.run_benchmark --full` trên GPU (`ADVISOR_LLM_NUM_GPU=-1`) để lấy bộ kết quả đầy đủ **60/60 ca** Generation + xuất `.jsonl` (lưu ý: `golden_cqb_v1.json` đang chứa `required_key_points` tiếng Anh — khi chấm đầu ra tiếng Việt nên chấm bằng LLM-as-a-Judge song ngữ hoặc bổ sung từ khóa tiếng Việt).
   - Viết/chạy script **LLM-as-a-Judge độc lập** (model khác họ, vd `llama3.1:8b` / `mistral` / `qwen2.5:14b` trên 4× RTX 5000 Ada) chấm rubric 0–2 (`Groundedness`, `Order Integrity`, `Abstention`) từ file `.jsonl` và audit tay 10–15% ca fail.
   - Tinh chỉnh thêm prompt `caution_vi` (bỏ dấu `/` trong câu gợi ý) và so sánh A/B `qwen2.5:3b` vs `qwen2.5:7b` cho văn phong quân sự tiếng Việt.
   - Nếu cần nâng sâu nội dung học thuyết: tải PDF chính thức các cuốn đã duyệt vào `advisor/raw_pdfs/` và trích chương chọn lọc bằng `advisor/ingest_pdf.py` (mở rộng Golden Dataset lên 120–150 câu khi corpus >150 chunk).
2. **Trên laptop (tích hợp thực địa):**
   - Test thực tế với **DJI Mini 2 RTMP live (`--source rtsp --fp16 --telemetry --geo --advisor`)** ngoài trời + mạch ESP32/NEO-6M/la bàn QMC5883L (đo B1: FOV/alt/pitch thật + verify R2 chặn friendly fire với GPS đồng đội thật).
   - (Tùy chọn) Sửa 3 bug nhỏ đã ghi nhận ở `rtmp_control_panel.py` (drain stdout MediaMTX, live FPS label, đẩy `probe()` ra thread phụ).
