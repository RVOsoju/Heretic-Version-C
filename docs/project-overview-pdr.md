# PDR — Heretic Version C: Target, Scope & Acceptance Criteria

**Dự án:** HUD chiến thuật cho lính — YOLO + cảnh báo tiếng Việt (template + SLM Ollama optional) + HUD + telemetry UAV
**Ngày:** 2026-10-07 · **Cập nhật:** 2026-12-02 (kịch bản **operator đứng im điều khiển UAV** — Mini 2 = sensor chính; radar **operator-centered, heading-up** (la bàn mặt đất GY-85 → `--heading`) + **la bàn drone** (Mini 2 HMC5883) correct bearing; **bỏ chấm UAV** trên minimap (DJI Fly đã hiện); radar **hiện blip địch + đồng đội** với motion handling (track_id + EMA + afterglow); **3 node** = operator+la bàn, đồng đội+GPS, Mini 2+GPS+la bàn; **bỏ log đường bay**; lính di chuyển = backup) · 2026-12-01 (YOLO re-scope **8→6 class**: bớt `boat`+`bus`, giữ `person`; so sánh YOLO26s/11s — plan `261130-1745-yolo-6class-rescope-comparison`) · 2026-11-30 (UAV demo chính đổi **Mini 2 SE → Mini 2** — Mini 2 SE hết hàng; cùng 249g/GPS/áp kế/gimbal/OcuSync 2.0, camera 4K thay 1080P — không đổi pipeline 360P) · 2026-10-26 (W2 xong → **M1 done**: object-height anchor — sim 30m sai 1.2–1.3%; flash HUD 3 khung @30fps (AC4); AC1 re-ID 0.0%/150 khung; AC2 vận tốc sai 1.2%; AC3 1 cảnh báo/ngưỡng — `test_tracking.py` 7/7 + telemetry 20/20) · **B9 (nguồn `soldier`) có 2 nguồn cụ thể do user tìm 26/10: Mendeley ~8k (bird's-eye, YOLO format) + Roboflow ~4.8k — verify W3d3 (license + spot-check label + tham số thu)** · 2026-10-23 (UAV demo: **i1 Pro** đã có (chim tập) + **DJI Mini 2** (demo chính — GPS + áp kế + gimbal 4K, user mua riêng); downlink = WiFi → app phone → scrcp; W7 tam giác phân GPS giữ nguyên) · 2026-10-19 (kênh câu chữ: **template là chính** (0ms, 0 VRAM) + **SLM optional** `--slm` — giải phóng ~2GB VRAM, không phụ thuộc Ollama) · 2026-10-16 (feedback giảng viên: **dataset góc UAV** + **UAV theo dõi mục tiêu** + **FOV indicator** + **khoảng cách target→lính = tam giác phân GPS** (W7) + **object-height anchor** (W2) — UAV bay vòng quanh lính, không bay trên đầu; 2026-10-15: không tài trợ, mạng riêng WiFi/4G+VPN, UAV được cấp 360P+ — **chưa rõ ngày về**, 8 class chốt: person/soldier + 5 xe thường + military_vehicle)
**Runtime target:** Asus TUF F15 FX507 — RTX 3050 (4GB VRAM), i7-12700H, 16GB DDR4, **Windows 11**
**Kịch bản:** 1 lính + 1 UAV. Phi sát thương — chỉ phát hiện + cảnh báo, không vũ khí tự động.

> **GIẢ ĐỊNH 2026-10-15: KHÔNG CÓ TÀI TRỢ** — chỉ dùng thiết bị có sẵn:
> laptop TUF F15, server dev (4× RTX 5000 Ada — fine-tune), UAV demo (xem dưới).
> Mọi phần cứng mua mới (LoRa, E88 Pro, module rung, Lepton) = **BLOCKED** cho tới khi user báo phần cứng mới.
> **UAV demo (cập nhật 2026-11-30):** **i1 Pro** (mini drone 360–480P, WiFi → app phone,
> không GPS/MAVLink — chim tập, đã có tay) + **DJI Mini 2** (249g, **GPS + áp kế + gimbal
> 4K**, bay 31 phút — demo chính, user mua riêng; downlink = RC-N1 → **cáp USB** →
> DJI Fly (app phone) → **AirPlay qua WiFi (iPhone; sửa 19/11 — scrcp Android-only)**;
> điều khiển: **không MAVLink** (đã xác định 04/12 — §9, §10.2). UAV "được cấp" (nếu về)
> = lựa chọn thay thế. Chi tiết mạng chân drone: `network-setup.md` PART 7.

---

## 1. Target (mission statement)

Heretic C là **hệ thống cảnh báo chiến thuật demo/đồ án đạt 70–80% sát thực tế**:
**chế độ chính (02/12) = operator đứng im điều khiển UAV** (Mini 2 = sensor platform chính),
operator là **tâm radar cố định**; **lính di chuyển = backup** (chiến trường biến thiên).
từ video trinh sát (UAV 360P+/webcam), hệ thống phát hiện + theo dõi mục tiêu, phân biệt
địch/đồng đội qua GPS, và cảnh báo lính qua 3 kênh — hình (box + minimap),
**im lặng** (haptic rung khi có phần cứng — OPSEC: không lộ vị trí),
và **câu chữ** (template 0ms; SLM optional — màn C2) — chạy thời gian thực trên laptop cá nhân,
liên kết UAV qua **mạng riêng WiFi** (không phụ thuộc hạ tầng dân dụng): video
đi **AirPlay** (iPhone DJI Fly → UxPlay trên laptop, qua hotspot) + telemetry
UDP 8888 cùng 1 mạng — **mạng riêng là critical path** (quyết định 19/11: WiFi-only;
iPhone là iOS → AirPlay, không scrcp).

## 2. Definition of done

| Cột mốc | Nội dung | Trạng thái |
|---------|----------|------------|
| **Core (cam kết)** | **Phase 5** — tracking + mạng riêng + YOLO 6 class (MVRSD) + UAV patrol/FOV + demo UAV được cấp 360P+ | = done của dự án |
| **Blocked (chờ phần cứng)** | Haptic rung (chưa có module) · Phase 6: thermal Lepton + mesh đa lính + node độc lập | chỉ khi có phần cứng/tài trợ |

"Đảm bảo hoàn thành target" được enforce bằng **acceptance criteria §5** —
mỗi mục scope có 1 lệnh kiểm thử và ngưỡng pass cụ thể. Không demo là pass khi
chưa chạy được đủ AC1–AC11 (AC4 = chế độ fallback hình ảnh cho tới khi có haptic).

## 3. Scope IN (Phase 5 — core)

| # | Mục | Chi tiết | AC |
|---|-----|----------|----|
| S1 | **Tracking (ByteTrack)** | Real-time; track_id ổn định; tính **vận tốc + tốc độ tiếp cận**; gater chuyển key từ `(target, bearing)` sang `track_id`; **nhiều target → cảnh báo target gần nhất** (câu cảnh báo + HUD có khoảng cách m + hướng từ lính); **khoảng cách target→lính**: W2 **object-height anchor** (scale = kích thước thật class / chiều cao box, ±15–25%, không cần alt UAV) → W7 **tam giác phân GPS** (GPS UAV + alt + góc chúi + FOV + pixel → lat/lon target → 2D tới lính, ±10–15%) — model pixel-scale cố định 0.05 chỉ đúng ở độ cao ~15–22m (sai ×1.5–3 ở 30–50m) | AC1–AC3 |
| S2 | **Kênh cảnh báo im lặng** | **Hiện tại: HUD flash + SLM (chưa có module rung).** Haptic (Arduino + motor) giữ làm mục blocked — bật lại khi có phần cứng, AC4 fallback = flash hình <100ms | AC4 |
| S3 | **Mạng riêng WiFi + link loss** | **Thay LoRa** (quyết định 2026-10-15). **Re-scope 18/11: bỏ WireGuard** (không có SIM 4G, demo trong vùng phủ AP) — hotspot WPA2 riêng + UDP 8888; **interface `TelemetryFeed` không đổi**; link đứt → chế độ cục bộ TTL 5s (đã có `STALE_AFTER_S`); **video pipe AirPlay qua WiFi**: drone → iPhone (DJI Fly) → AirPlay qua hotspot → UxPlay trên laptop (Mini 2 không có link trực tiếp laptop; iPhone là iOS → không scrcp); OcuSync ép 5.8GHz để tách khỏi hotspot 2.4GHz | AC5 |
| S4 | **UAV tuần tra + FOV + theo dõi** | Flycam bay theo lộ trình quanh vị trí người được bảo vệ — **bay tay theo route gợi ý** (đã xác định 04/12: Mini 2 không MAVLink → variant A "upload mission tự động" loại; xem §9); laptop vẽ **vùng phủ camera** (cone) lên minimap; **minimap = radar operator-centered, heading-up** (la bàn mặt đất GY-85 → `--heading`), **bỏ chấm UAV** (DJI Fly đã hiện vị trí Mini 2), **bearing target correct bằng la bàn drone** (Mini 2 HMC5883) → blip địch đúng chỗ khi drone bay/quay, radar **hiện blip địch (track_id) + đồng đội (node-id)** với motion (EMA + afterglow 2–3s), **3 node** = operator+la bàn, đồng đội+GPS, Mini 2+GPS+la bàn; **chế độ follow: UAV bay theo vị trí mục tiêu** (sim: theo track; real: HUD chỉ hướng + khoảng cách cho phi công bay theo); **indicator target trong/ngoài tầm nhìn UAV**; mode sim khi chưa bay thật | AC6 |
| S5 | **YOLO 6 class (góc UAV)** | 6 class (re-scope 2026-12-01 từ 8c — bớt `bus`+`boat`, **giữ `person`**): `person, soldier, car, motorcycle, truck, military_vehicle` — **gộp tất cả xe quân sự thành 1 class** (không phân tank/IFV/pháo), **loại máy bay**, **phân biệt người thường/lính**. Dataset **đặc thù UAV** (yêu cầu giảng viên 2026-10-16): MVRSD (góc drone/satellite, gộp label) + **VisDrone** (ảnh drone: person + 3 xe) + footage UAV thật tự quay (khi UAV về — gold standard, đồng thời là nguồn `soldier` B9); **tham số thu (độ cao, tốc độ, FOV) ghi vào báo cáo**; server multi-GPU; **pin version ultralytics server=laptop** | AC7 |
| S6 | **Demo UAV (i1 Pro / Mini 2, 360P+)** | Video source abstraction (webcam / RTSP / UVC / file / **mirror window — AirPlay iPhone**); hiệu chỉnh YOLO cho input 360P; chạy demo end-to-end bằng UAV thật | AC8 |
| S7 | **Kênh câu chữ (template + SLM optional)** | template f-string = **chính** (0ms, 0 VRAM, luôn hoạt động); SLM qwen2.5:3b Ollama = optional qua `--slm` (cảnh báo tiếng Việt ≤12 từ, advisory chỉ cho C2) — **không** vào vòng lặp thời gian thực | AC10 |

**Dataset 6 class — trả lời "bao nhiêu đối tượng, cụ thể gì" (yêu cầu giảng viên 2026-10-16):**

| Class | Nguồn chính | Góc quay | Ghi chú |
|-------|------------|----------|---------|
| `military_vehicle` | MVRSD (~3000 ảnh, gộp mọi label xe QS) | Drone/satellite | Verify độ cao thu từ dataset card (W3) |
| `person, car, motorcycle, truck` | **VisDrone** (drone) | Drone (VisDrone) | Đáp ứng "dataset thu từ UAV" |
| `soldier` | **B9: dataset mở góc UAV — Mendeley ~8k (bird's-eye, YOLO format) + Roboflow ~4.8k** (user tìm 26/10); footage UAV thật tự quay (i1 Pro) = bonus domain-adapt | Drone/bird's-eye | **Verify W3d3** (license + spot-check 50–100 label + tham số thu: độ cao/FOV/resolution); mapping Soldier→soldier, Tank→military_vehicle, People→person, Drone→loại; không có → escalate (5 class) |

**Tham số thu UAV** (ghi trong báo cáo đồ án): độ cao 30–50m, tốc độ 3–5 m/s, camera hướng
xuống/tilt trước, target cách 10–50m ≈ 20–60 px.

## 4. Scope OUT (đoạn rõ để tránh phình)

- **LoRa** — thay bằng WiFi riêng (quyết định 2026-10-15); **WireGuard** — bỏ 18/11 (không có SIM 4G, demo trong vùng phủ AP; kiến trúc trong suốt transport — thêm WG sau chỉ là config).
- **E88 Pro** — không có ngân sách; dùng **UAV được cấp** thay thế.
- **Haptic module** — blocked (chưa có phần cứng); cảnh báo im lặng hiện tại = flash hình + câu chữ.
- Mesh đa lính / node RPi–Jetson / NPU trên UAV — **Tier C** (kiến trúc mesh-ready: model `Track`, `TelemetryFeed` là điểm hội tụ).
- Triển khai thật: anti-jam, rugged, mật mã đầy đủ, nguồn điện >2h.
- **Thermal ban đêm** — Phase 6, không tính trong done.
- Khoảng cách **đo** thật (stereo/ToF/LiDAR) — W2: object-height anchor (±15–25%); từ W7: **tam giác phân GPS từ UAV** (±10–15% — *median, xem ghi chú cuối §5 trước khi trích dẫn*); stereo/ToF = Phase 6.
- CQB <10m, nhóm mục tiêu di chuyển rất nhanh — YOLO không hứa.
- Target 0,2s cho SLM — **không đạt được** (floor ~0,4s qua Ollama API, đã đo).
- **Log đường bay UAV** — bỏ 02/12 (không thấy mục đích hữu dụng; DJI Fly đã ghi position + map Mini 2).

## 5. Acceptance criteria (đo được — cơ chế "đảm bảo")

| # | Tiêu chí | Cách verify | Ngưỡng pass |
|---|----------|-------------|-------------|
| AC1 | Track ID ổn định | `test_tracking.py` (mới) trên video sim: 1 người di chuyển liên tục | ≥100 khung, re-ID <5% |
| AC2 | Tốc độ tiếp cận | Cùng script, so vel tính được với ground truth sim (W2: scale object-height anchor; W7: re-verify trên sim UAV bay vòng + tam giác phân GPS) | Sai <10% |
| AC3 | Gater theo track_id + target gần nhất | `test_telemetry_chain.py` (update): mục tiêu cắt ngưỡng 100m một lần; payload 3 target → chọn gần nhất | Báo đúng 1 lần, không lặp; câu cảnh báo có **khoảng cách + hướng** của target gần nhất |
| AC4 | Cảnh báo im lặng | **Fallback:** gater trigger → HUD flash; (haptic khi có phần cứng: decide→rung <200ms) | Flash <100ms, **không phát âm** |
| AC5 | Mạng riêng + link loss | Bench 2 node qua hotspot riêng + UDP 8888: HUD nhận position 1Hz; cắt link mô phỏng đứt | Bench: sai <1m so sim; đứt link → local mode sau ≤5s, không crash |
| AC6 | UAV patrol + FOV + follow | `--sim` với lộ trình waypoints + mục tiêu di động (bay thật ở M4) | Cone FOV đúng hướng; **UAV sim bay theo vị trí mục tiêu (follow mode)**; indicator trong/ngoài tầm nhìn đúng |
| AC7 | YOLO 6 class (góc UAV) | `yolo val` trên val (MVRSD + VisDrone + soldier) + 1 clip demo có lính + xe quân sự | mAP50 ≥ 0,75; soldier + military_vehicle được box + SLM cảnh báo; **mAP COCO không giảm >5%**; weight chạy trên 3050 (cùng version ultralytics); **tham số thu (độ cao/tốc độ/FOV) ghi trong báo cáo** |
| AC8 | UAV demo live | Video 360P+ từ UAV (i1 Pro / Mini 2) → HUD | ≥15fps; người trong khung → cảnh báo <2s |
| AC9 | VRAM 4GB | `nvidia-smi -l 1` 30s đầu chạy full; cố tình OOM | <3,8GB ổn định; `--cpu` khởi động lại bình thường |
| AC10 | Câu cảnh báo | Log `--sim` | template: 0ms, luôn hoạt động (không phụ thuộc Ollama); SLM optional: <1,5s/call (warm), câu ≤12 từ, tiếng Việt |
| AC11 | Demo end-to-end | Kịch bản demo 10 phút (§7) chạy một lượt | Không interrupt; đủ kênh cảnh báo |

> **Ghi chú độ chính xác khoảng cách từ W7 (tam giác phân GPS — đo 04/12).** Con số
> "±10–15%" ở S1/§4 là **median, không phải bảo đảm ở mọi geometry**. Monte-Carlo (ground
> truth 100 m, UAV 60 m quanh lính): median **2.9%** (pitch σ1°, alt σ1 m) → **7.6%**
> (pitch σ3°, alt σ2 m, pixel σ5 px). Nhưng chia theo lớp mới thấy vấn đề: **54% mẫu trong
> vùng phủ nằm ở băng α > 70°** (rìa xa) mà **median riêng của băng này đã 14.1%** — sát
> ngưỡng; băng α 45–70° (46% mẫu) median 4.8% / p90 11.9%. Nguyên nhân giải tích:
> `Δd/d ≈ 2·Δpitch_rad / sin(2α)` phình khi α → 90°, nên **đuôi p90 < 15% chỉ đạt khi gimbal
> pitch được hiệu chuẩn σ ≲ 1.5°**; với σ3° (chưa đo) p90 ~30%. Đây là lý do **B1** (đo FOV
> + alt + pitch thật, **qua đường mirror UxPlay** chứ không phải trong app DJI Fly trên
> điện thoại) là điều kiện tiên quyết trước khi tin số khoảng cách ở hiện trường.
> Chi tiết + bảng phát hiện review: `plans/261204-1611-w7-geolocation-radar-follow/phase-01-geolocation-math.md`.

## 6. Non-functional requirements

| Yêu cầu | Giá trị |
|---------|---------|
| Chạy trên TUF F15 (RTX 3050 4GB) | Bắt buộc; server 4× 5000 Ada chỉ để dev/fine-tune |
| Windows 11 | Guide + code target (COMx cho USB TTL) |
| Ollama native port 11434 | **Không** cần `OLLAMA_HOST` trên laptop |
| YOLO fps | 20–40 GPU (720p) / 15+ (360P) / 8–15 CPU (`--cpu`) |
| SLM latency (chỉ khi `--slm`) | 0,8–1,5s/call — chấp nhận vì gater bắn cách quãng; template = 0ms |
| Nguồn điện | 30–60 phút pin laptop |
| Degradation | 3 chế độ: đầy đủ / chỉ mạng vị trí / cục bộ — hệ không crash khi link đứt |

## 7. Kịch bản demo 10 phút (AC11)

1. Bật HUD (câu cảnh báo = template mặc định; thêm `--slm` + bật Ollama nếu muốn câu SLM — warmup tự chạy).
2. UAV bay (thật hoặc replay 360P) **theo route quanh vị trí người được bảo vệ** (GPS lính 1Hz là tâm minimap): người "địch" đi vào từ xa.
3. HUD: box đỏ + mũi tên hướng + track id ổn định + cone FOV UAV + **badge "mục tiêu trong tầm nhìn"**.
4. ~100m (ngưỡng cảnh báo): HUD flash + câu SLM trên màn C2:
   **"CẢNH BÁO: Kẻ địch cách 95m hướng Đông"** — nhiều target thì SLM **chọn target gần nhất**.
5. **UAV chuyển chế độ follow: bay theo vị trí mục tiêu** — HUD cập nhật liên tục
   khoảng cách (m) + hướng từ lính đến địch (tam giác phân GPS từ UAV, ±10–15%;
   vị trí lính từ GPS 1Hz).
6. Radar (operator-centered, heading-up): **blip địch (đỏ) + đồng đội (xanh)**; địch di chuyển → blip trượt mượt (EMA + afterglow), đồng đội không bị cảnh báo.
7. Cắt mạng node telemetry (tắt WiFi node) → HUD chuyển local mode sau 5s, không crash.
8. (Bay thật) UAV đổi waypoint / GOTO mục tiêu, FOV di chuyển theo.

## 8. Ngân sách & mốc thời gian (14 tuần, hạn chót cứng 21/01/2027)

**Ngân sách: 0 VND mua mới** — dùng laptop + server dev + UAV được cấp.
(Các hạng mục 2026-10-07 cũ — LoRa, E88 Pro, module rung — đã loại/blocked.)

**Mốc (plan chi tiết từng tuần: `plans/261015-1637-phase5-3-month-roadmap/`):**
- M1 (tuần 1–2) tracking + gater track_id → AC1–AC3
- M2 (tuần 3–4) fine-tune MVRSD + VisDrone (góc UAV) trên server → AC7
- M3 (tuần 5–6) mạng riêng (hotspot + UDP) + link loss + video AirPlay + camera 360P → AC5, AC8 (nửa)
- M4 (tuần 7–8) FOV/patrol + tích hợp full + degradation modes → AC6, AC8
- M5 (tuần 9–14) field test + demo E2E + tài liệu đồ án + buffer → AC9–AC11;
  **hạn chót cứng 21/01/2027 (T5)** — W13 buffer, W14 tổng kết/nộp (user chốt 04/12/2026)

## 9. Rủi ro chính

| Rủi ro | Mitigation |
|--------|------------|
| **FOV/alt/pitch thực của Mini 2 chưa đo** (input tam giác phân GPS) — *downlink đã rõ: RC-N1 → cáp USB → DJI Fly → **AirPlay** (sửa 19/11 — iPhone là iOS)* | **FOV phải đo qua window UxPlay trên laptop** (đường mirror thật) chứ không phải trong app DJI Fly — nếu không `--cam-fov` không khớp pixel YOLO thấy → distance lệch hệ thống (`network-setup.md` §7.3). σpitch 3° → p90 range ~30% → bắt buộc đọc gimbal pitch. Sim-first tới khi có số (B1) |
| ~~UAV không hỗ trợ MAVLink/GCS~~ **→ ĐÃ XÁC NHẬN (04/12): Mini 2 không MAVLink** | DJI không dùng MAVLink (MAVLink Inspector: *"DJI aircraft do not use MAVLink and are not supported"*) + DJI Mobile SDK không hỗ trợ Mini 2 → **variant A loại hẳn**. S4 = bay tay theo route gợi ý + FOV + HUD chỉ hướng — vẫn đạt AC6 (sim + bay thật) |
| Chất lượng detection trên 360P (người 20m chỉ ~40–60 px) | Chạy model hiện tại trên frame 360P mẫu ở tuần 1; hiệu chỉnh input size/NMS ở M3 |
| MVRSD tải qua Baidu — server có thể không truy cập | Verify tuần 3; fallback: AMAD/InvictusRex (GitHub release) |
| Fine-tune 6 class degrade detection COCO cũ | Fine-tune trên heretic-6c; AC7 yêu cầu mAP COCO không giảm >5% |
| AirPlay-over-WiFi là **critical path** (video + telemetry cùng mạng); hotspot Windows chỉ 2.4GHz + hay drop client khi mang tải | W5d5 bench chất lượng mạng (fps ổn định, packet loss, tải đồng thời); ép OcuSync 5.8GHz tách băng tần; fallback: router có sẵn làm AP 5GHz / replay video 360P qua file (PDR §7) |
| VisDrone license / tham số thu chưa verify | Verify license + độ cao thu ở W3; fallback: MVRSD + footage tự quay (ghi trade-off trong báo cáo) |
| **alt/FOV của UAV được cấp chưa biết** (input tam giác phân GPS) | B1: đo khi UAV về (bay 30m, marker 10m, đếm pixel) + verify alt; sim nominal h=30m, FOV 60° tới đó; re-verify trước W9 |
| Object-height anchor: người ngồi/đằng người (box ngắn) → over-estimate | `box_h < 8px` → fallback scale 0.05; bảng kích thước theo class; W7 GPS là model chính, anchor là cầu nối + fallback |
| **Node Mini 2 (GPS + la bàn) ~20g → tổng >250g** | Cần đăng ký bay (ngưỡng >250g) — **user tự lo giấy phép** (02/12) · không phải blocker W9 |

## 10. Câu hỏi mở (chưa giải quyết)

1. **Downlink video** — ĐÃ RÕ: i1 Pro = **WiFi → app phone**; Mini 2 = **OcuSync → RC-N1 → cáp USB → DJI Fly** (sửa 04/12 — trước đây ghi "WiFi → app phone" cho cả hai, sai vì RC-N1 không phát WiFi). Cả hai → bridge **AirPlay → laptop (iPhone, sửa 19/11 — scrcp Android-only)**. Chi tiết + 5 mục chưa verify: `network-setup.md` PART 7.
2. ~~**DJI Virtual Port** (Mini 2) có GOTO/waypoint ổn định không?~~ **ĐÃ ĐÓNG 04/12 = KHÔNG.** DJI không dùng MAVLink + Mobile SDK không hỗ trợ Mini 2 → **variant A (upload mission tự động) loại**, chỉ làm variant B (bay tay theo route gợi ý + HUD chỉ hướng). Chi tiết `network-setup.md` §7.6.
3. ~~**Telemetry UAV (lat/lon/alt) đi đường nào?**~~ **ĐÃ CHỌN T2 (user, 04/12):** ESP32 + NEO-6M gắn lên Mini 2 → GPS/alt **thật**, đúng kiến trúc đề xuất. Đã nhận hệ quả **+25 g → vượt 250 g → phải đăng ký bay**. **Blocker còn mở: nguồn** — Mini 2 không có FC/BEC chạm được (3 phương án: pin LiPo riêng / hạ từ pin drone 7,2 V qua LM2596 / USB-C output) → `hardware-bom.md` §3. Linh kiện chưa về (đặt 04/12) → việc W8; W7 chạy sim + T1 tạm khi demo trong nhà. So sánh 3 phương án: `network-setup.md` §7.5.
4. Có sẵn **SIM 4G/data** nào không (nếu không → chỉ dùng WiFi riêng)?
5. Module rung (haptic) có được cấp thêm sau này không?
6. **Nguồn ảnh class `soldier`** (B9) — **đã có 2 nguồn cụ thể (user tìm 26/10): Mendeley ~8k + Roboflow ~4.8k** → verify W3d3 (license + spot-check label + tham số thu) trước train W4; footage i1 Pro tự quay = bonus domain-adapt.
7. Alt + gimbal pitch + FOV thực — Mini 2: **có áp kế + đọc góc gimbal trong app** (23/10) → input tam giác phân GPS (W7). **Bắt buộc đo FOV qua đường mirror** (§9, `network-setup.md` §7.3); verify số thực trước W9.
