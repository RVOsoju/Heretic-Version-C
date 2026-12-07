---
title: "Heretic C Phase 5 - 3-month roadmap (no budget, WiFi private, 360P UAV)"
description: "Lộ trình 14 tuần (hạn chót cứng 21/01/2027) cho đồ án Heretic C: tracking + YOLO 6 class + mạng riêng + UAV 360P + demo E2E, ngân sách 0 đồng mua mới."
status: in-progress
priority: P1
effort: "14w"
branch: "main"
tags: [roadmap, phase5, 3-month, no-budget, uav, vpn, yolo]
blockedBy: []
blocks: []
created: "2026-10-15T09:41:57.389Z"
createdBy: "ck:plan"
source: skill
---

# Heretic C Phase 5 — Lộ trình 14 tuần (hạn chót cứng 21/01/2027)

## Overview

Kế hoạch thực thi Phase 5 (definition of done của đồ án) trong 14 tuần — **hạn chót cứng
21/01/2027 (T5): phải xong TẤT CẢ** (user chốt 04/12) — ngân sách 0 đồng:
chỉ dùng laptop TUF F15 (runtime), server 4× RTX 5000 Ada (fine-tune), UAV demo:
**i1 Pro** (mini drone 360–480P, WiFi → app phone — chim tập, đã có tay 23/10) +
**DJI Mini 2** (249g, GPS + áp kế + gimbal 4K — demo chính, user mua riêng, chưa có).
Mỗi tuần có 1 deliverable đo được; mọi điểm mù được ghi nhận và có deadline giải quyết.
Nguồn scope: `docs/project-overview-pdr.md` (S1–S7, AC1–AC11).

**Giới hạn cứng (quyết định 2026-10-15):** không LoRa, không E88 Pro, không haptic (AC4 fallback = flash HUD + SLM),
không thermal. TelemetryFeed interface (UDP 8888, JSON `{id,lat,lon,t}`) giữ nguyên
(+ trường `alt` optional từ W7 cho tam giác phân GPS — feed không đổi).

## 14-week roadmap

| Tuần | Ngày | Deliverable | Verify |
|------|------|-------------|--------|
| **W1 ✓** | 19/10–25/10 | **✓ DONE 19/10 (W1d1–d5):** baseline 11/11 + 16 khung; ByteTrack (`model.track`, bytetrack.yaml) + `TrackStore` (velocity/approach/prune) + gater re-key `track_id` (fallback cũ) + `test_360p_precision.py` (360P tổng hợp) | ✓ `boxes.id` ổn định 30 khung (0 re-ID), overhead **1.5ms <5ms**; precision 360P **P 0.74/R 0.79** → B6 |
| **W2 ✓** | 26/10–01/11 | **✓ DONE 26/10 (W2d1–d5):** object-height anchor (`tactical_height_anchor.py` — scale/class + fallback 0.05, `make_sim_frame` vật lý 30m/FOV60°) + flash HUD (3 khung @30fps, không âm) + `test_tracking.py` (150 khung, YOLO26n + ByteTrack thật) + AC3 vào `test_telemetry_chain.py` → **M1 done** | ✓ AC1: 150/150 khung, re-ID **0.0%** · AC2: 2.32 vs 2.29 m/s (**sai 1.2%**) · anchor 1.2–1.3% (<25%) · AC3: 105→95m cùng track = 1 cảnh báo, 3 target → chọn 42m · AC4: flash ≈100ms · 20/20 + 7/7 checks PASS |
| **W3** | 02/11–08/11 | **✓ Prep data XONG SỚM 27–28/10:** MVRSD 13,582 ảnh (mirror InvictusRex → **B5 đóng**) + VisDrone 9,209 ảnh có label + Mendeley 7,985 ảnh (fix 782 label thiếu newline) + **COCO boat 3,025 ảnh (cat_id 9, `prepare_coco_boat_subset.py`)** — tải + verify hết; **heretic-8c hợp nhất: 33,221 ảnh, 8 class đầy đủ** (`prepare_heretic_8c_dataset.py`, visual check 6/6); B9-Mendeley verify xong (CC BY 4.0, spot-check + render) | `heretic-8c.yaml` hợp lệ 33,221 ảnh, 0 malformed, boat = 10,576 boxes ✓ 28/10; **bảng tham số thu 4 nguồn ✓ 29/10** (`docs/dataset-capture-parameters.md`); còn: log sheet footage tự quay (khi đi quay); Roboflow backup (token, không block) |
| **W4 ✓** | 09/11–15/11 | **✓ DONE SỚM 30/10–04/11 (W4d1–d5):** fine-tune 8c: 26n-100ep mAP50 0.5557 (plateau, data-limited) → escalate **26s-rebal 100ep = 0.6314** (soldier **0.895**, mil_vehicle **0.957**); K2 combat clip thật: soldier 2,236 det + 3 tank box conf 0.73–0.81; SLM 8c (DANGEROUS_TARGETS −person) + `--model`; K2 domain finetune 11/10 (`k2-cp`). **Gate mAP50 ≥0.75 KHÔNG đạt (0.631) — chấp nhận có lý do** (data-limited, mission class đạt — report W4) | mission class đạt (soldier/mil_vehicle); **laptop FPS verify ✓ 18/11: 13–17fps @720p K2 (peak 21) trên 4GB** — AC8 (≥15@360P) dự kiến vượt, re-measure 360P ở W6; TensorRT engine = booster tùy chọn phía laptop · report `weekly-261104-w4-report.md` |
| **W5** | 16/11–22/11 | **Re-scope 18/11 (user chốt — bỏ WireGuard, không có SIM 4G)**: hotspot WPA2 riêng + UDP 8888 + `udp_position_sender.py` + **link-loss drill** (≤5s local, không crash) + **test pipe AirPlay qua WiFi** (iPhone là iOS — scrcp Android-only, sửa 19/11 — phi công đứng xa; clip K2 trên iPhone, không cần UAV) — **mạng riêng = critical path** (quyết định 19/11: WiFi-only, loại USB/BT/scrcp) · **code server ✓ 19/11** (sender + test 7/7 + docs + W6 code) | `test_link_loss.py` PASS (AC5) ✓; AirPlay WiFi fps ổn định + UDP 8888 đồng thời không degrade (bench laptop 23/11) |
| **W6** | 23/11–29/11 | Video source abstraction (`--source webcam/rtsp/uvc/file/window`); hiệu chỉnh YOLO cho 360P → **M3 done** — **code ✓ 19/11**: `tactical_video_source.py` (5 kinds) + `--source`/`--source-url` + `bench_window_capture.py` | ≥15fps @360P; người trong khung → cảnh báo <2s (nửa AC8) — đo laptop 23/11 (W6d3/d4) |
| **W7** | 30/11–06/12 | **Badge target trong/ngoài tầm nhìn** (cone visual trên minimap đã BỎ theo user 11/16 — minimap hiện = radar heading-up + mũi tên N + `--heading`; FOV indicator giữ dạng text badge) + **radar operator-centered: bỏ chấm UAV (DJI Fly đã hiện) + la bàn drone (Mini 2 HMC5883) correct bearing + blip địch/đồng đội (motion: track_id + EMA + afterglow 2–3s)** + tuần tra + **chế độ follow target** (**bay tay theo route gợi ý + HUD chỉ hướng/khoảng cách** — đã xác định 04/12: Mini 2 không MAVLink → variant A "HUD tự upload mission" loại, xem B2) + **tam giác phân GPS** (`tactical_geolocation.py`: pose UAV + pixel → lat/lon target; `alt` vào payload UDP; đo FOV → B1) | `--sim` lộ trình waypoint: **UAV bay theo vị trí mục tiêu**, **khoảng cách target→lính sai <15%** so ground truth (AC6 sim) |
| **W8** | 07/12–13/12 | Tích hợp full: telemetry qua mạng riêng, 4 chế độ degradation (full/position-only/local/**mất video → frame cuối + banner MẤT LIÊN KẾT**), link-loss test → **M4 done** | AC6 (bay thật nếu được, nếu không sim+bench); AC8: 10 phút live ổn định; cắt link → local ≤5s không crash |
| **W9** | 14/12–20/12 | Field test 1 với UAV demo (Mini 2; i1 Pro nếu chưa kịp) — 5 kịch bản, ghi log + video | Log: 5/5 kịch bản chạy, issue list đã triage (critical/minor) |
| **W10** | 21/12–27/12 | Stress: VRAM 4GB, link loss, latency + fix | AC9: <3.8GB/30s, OOM → `--cpu` khởi động lại OK; 5 vòng cắt/ghép link ≤5s |
| **W11** | 28/12–03/01 | Demo end-to-end 10 phút (kịch bản PDR §7) + 2 buổi rehearsal | AC11: 1 lượt chạy không interrupt, có ghi hình; re-verify AC1–AC11 |
| **W12** | 04/01–10/01 | Tài liệu đồ án (cập nhật `docs/`, báo cáo cuối) + buffer | `docs/` đồng bộ (deployment + mạng riêng, PDR status, BOM status); báo cáo đồ án đủ bảng kết quả AC1–AC11 |
| **W13** | 11/01–17/01 | **Buffer dự phòng (nới từ hạn cũ 10/01 → 21/01/2027):** re-run field test nếu còn issue critical; thêm rehearsal; fix nốt minor | Mọi issue critical W9–W12 đã đóng; demo chạy lại sạch 1 lượt |
| **W14** | 18/01–**21/01** | **Tổng kết cuối — HẠN CHÓT CỨNG 21/01/2027 (T5):** nộp báo cáo đồ án + `docs/` chốt version + rehearsal tổng | ✅ **Dự án hoàn tất:** AC1–AC11 xanh, báo cáo nộp đúng hạn |

**Ngoài plan (11/16–18):** TensorRT export script (engine build + FPS test = phía laptop, user) ·
minimap radar heading-up + `--heading` (độ la bàn) + mũi tên N — sẵn chờ module GY-85 (user mua;
DJI Mobile SDK không hỗ trợ Mini 2 → heading **display** từ la bàn mặt đất GY-85; **bearing drone**
từ la bàn HMC5883 gắn Mini 2 — 02/12).
Plan `261116-1156-tensorrt-minimap-radar` (completed).

**Ngoài plan (02/12) — kịch bản operator đứng im + radar** (quyết định user 02/12):
- **Chế độ chính: operator đứng im điều khiển UAV** (Mini 2 = sensor chính); **lính di chuyển = backup**.
- **Radar operator-centered, heading-up** (la bàn mặt đất **GY-85** → `--heading`, đã build 261116) + **la bàn drone (Mini 2 HMC5883)** correct bearing camera→true (drone bay/quay → blip địch vẫn đúng chỗ).
- **Bỏ chấm UAV** trên minimap (DJI Fly đã hiện vị trí Mini 2) + **bỏ log đường bay** (không thấy mục đích).
- **Radar hiện blip địch (track_id) + đồng đội (node-id)** với motion handling: EMA smoothing + afterglow 2–3s (mất target → fade, không biến đột ngột).
- **3 node**: operator (GPS NEO-6M + la bàn GY-85) · đồng đội (GPS NEO-6M) · Mini 2 (GPS NEO-6M + la bàn HMC5883).
- *Lưu ý:* node Mini 2 ~20g (cân node tối giản) → tổng >250g → cần đăng ký bay — **user lo giấy phép** (02/12) · không phải blocker W9.

## Sơ đồ hệ thống

```
                    MẠNG RIÊNG (WPA2 WiFi) + UDP 8888
  ┌────────────────────────────┐          ┌─────────────────────────────────────────────┐
  │  UAV DEMO                  │          │  LAPTOP C2 — TUF F15 (RTX 3050 4GB, Win11)  │
  │  i1 Pro (tập) / Mini 2  │  video   │                                             │
  │  (GPS + gimbal + la bàn)   │          │  YOLO 8c + ByteTrack → TrackStore          │
  │  camera ───────────────────┼─────────►│    → gater (key = track_id) → câu cảnh báo │
  │   WiFi → app phone (DJI Fly)          │      (template 0ms; SLM qwen2.5 optional)  │
  │   → AirPlay → laptop      │          │    → HUD OpenCV: box + minimap + cone FOV  │
  │                            │ position │  TelemetryFeed UDP :8888 (interface giữ    │
  │  GPS + alt + góc gimbal    │          │  nguyên, TTL 5s = STALE_AFTER_S)           │
  │  (Mini 2) ──────────────┼─────────►│                                             │
  └────────────────────────────┘  1Hz     └─────────────────────────────────────────────┘
                                    JSON
  ┌────────────────────────────┐          ┌─────────────────────────────────────────────┐
  │  OPERATOR (đứng im)        │          │  NODE GPS ĐỒNG ĐỘI (tuỳ chọn)               │
  │  NEO-6M ── USB TTL ────────┼─────────►│  UDP 8888 {id, lat, lon, t} → chấm xanh     │
  │  (tâm radar + la bàn)      │          │  trên minimap, không bị cảnh báo            │
  └────────────────────────────┘          └─────────────────────────────────────────────┘
```

3 chế độ degradation: **FULL** (video + vị trí) / **POS-ONLY** (mất video, còn vị trí) / **LOCAL** (mất mọi link,
dữ liệu cũ >5s tự vô hiệu — cơ chế `STALE_AFTER_S` đã có ở `tactical_telemetry_feed.py:23`).

## Register điểm mù (blind spots)

| # | Điểm mù | Impact | Khi nào hết mù | Cách giải quyết |
|---|---------|--------|----------------|-----------------|
| B1 | **alt + FOV thực của Mini 2** (input tam giác phân GPS) — *downlink đã rõ 23/10: cả i1 Pro lẫn Mini 2 đều WiFi → app phone → mirror → laptop (sửa 19/11: iPhone là iOS → **AirPlay**)* | Variant video W6 = mirror window (**AirPlay**; chốt 23/10, sửa 19/11); geolocation W7 (nominal h=30m, FOV 60° tới đó) | **Khi Mini 2 về tay + 1 tuần** | **Đo FOV (bay 30m, đánh dấu 2 điểm cách 10m, đếm pixel) + verify alt + đọc góc gimbal app**; ghi kết quả vào đây; tới trước W9 (field test). **⚠ sửa 04/12:** đếm pixel **phải qua window UxPlay trên laptop** (đường mirror thật), KHÔNG đếm trong app DJI Fly trên phone — YOLO thấy window, không thấy camera, nên `--cam-fov` sẽ không khớp pixel → distance lệch hệ thống (`docs/network-setup.md` §7.3). Thêm: σpitch 3° đẩy p90 range lên ~30% (`test_geolocation.py`) → **bắt buộc đọc gimbal pitch**, không chỉ FOV/alt. **⚠ thêm 04/12 (review):** khi đo FOV phải ghi rõ là **FOV ngang (horizontal) hay chéo (diagonal)** — spec camera thường công bố chéo, còn `focal_px` trong `tactical_geolocation.py` giả định **ngang**; lấy nhầm số chéo sẽ **lệch hệ thống mọi khoảng cách** (f_px to hơn → α nhỏ hơn → d_noi), không phải noise. Ghi kèm cả **độ phân giải clip thật** vì `f_px` tính theo pixel của **window UxPlay**, không phải của cảm biến |
| B2 | **MAVLink/GCS** — Mini 2: **DJI Virtual Port** (MAVLink tập hợp giới hạn: telemetry + GOTO/waypoint) — verify thực | W7: upload waypoint tự động (variant A) vs bay tay theo route gợi ý (variant B — build trước) | **✓ ĐÓNG 04/12 = KHÔNG CÓ** | **variant A (upload mission tự động) KHÔNG khả thi** với Mini 2: (a) DJI không dùng MAVLink — MAVLink Inspector: *"DJI aircraft do not use MAVLink and are not supported"*; (b) DJI Mobile SDK không hỗ trợ Mini 2 (v4/v5 chỉ Mavic/Air/Matrice/Enterprise, đến cả Air 3 còn thiếu); (c) thuật ngữ "DJI Virtual Port" không có trong tài liệu DJI — gần nhất là *Virtual Stick API* (Mobile SDK), cũng không áp dụng Mini 2. Ngoại lệ duy nhất: **Litchi** hỗ trợ Mini 2 qua partnership (không phải SDK công khai) → có waypoint nhưng **không lập trình được**. → **chỉ làm variant B** (đúng thứ plan đã build trước); chi tiết `docs/network-setup.md` §7.6. *(bằng chứng từ search 04/12, chưa test trên máy — nếu sau này dùng Litchi thì mở lại)* |
| B3 | **Vị trí UAV** — Mini 2: **có GPS + áp kế** ✓ (spec 23/10); i1 Pro: không GPS (chỉ chim tập) | W7 tam giác phân GPS khả thi với Mini 2 | **Đóng khi Mini 2 về tay** (verify GPS lock + alt) | i1 Pro không block gì (chỉ tập bay + test AirPlay bridge) |
| B4 | Node ESP32+NEO-6M trong BOM **chưa mua** (`hardware-bom.md` ghi "chưa mua") | Không có node GPS vật lý → demo dùng `--soldier-gps` + đồng đội mô phỏng | W1 | Đếm kho; nếu không có → dùng đường sim (code đã hỗ trợ) |
| B5 | **MVRSD qua Baidu pan** — server có truy cập không? | — | **✓ ĐÓNG 27/10** | MVRSD đã tải qua **mirror InvictusRex (GitHub LFS)** — không cần Baidu; 13,582 ảnh verify YOLO format |
| B6 | **Chất lượng 360P** (người 20m ≈ 40–60px) | Detection rớt → phải tune imgsz/NMS ở W6 | W1 (video tổng hợp); retest frame thật khi UAV về | **W1d5 ✓ (19/10):** `test_360p_precision.py` — 30 frame 640×360 (bus.jpg pan): **P 0.74 / R 0.79** (conf ≥0.25, person ~170px) — người to; khi bay thật (i1 Pro / Mini 2) retest frame thật (người 16–40px) mới là dữ liệu quyết định |
| B7 | **SIM 4G** có sẵn không | Không có → chỉ WiFi (tầm ngắn), demo phải trong vùng phủ AP | W5 | Kiểm tra kho; không ảnh hưởng kiến trúc (4G là uplink dự phòng) |
| B9 | **Nguồn ảnh class `soldier`** — user đã tìm 26/10: **Mendeley ~8k** (bird's-eye, YOLO format, Soldier/Drone/Tank/People, label CVAT→YOLO .txt — `data.mendeley.com/datasets/9z7yrcrpjk`) + **Roboflow ~4.8k** (backup, v1, export YOLOv8/v11 — `universe.roboflow.com/1-ukcc8/uav-tank-soldier-cjbmf`) | Verify fail (license/chất lượng label) → không fine-tune được `soldier` (chỉ còn `person`) | **✓ Mendeley verify xong sớm 27/10** | Mendeley: 7,985 ảnh / 16,341 boxes (soldier 3,436), license CC BY 4.0, spot-check label + render 4 class OK, fix 782 file thiếu newline; map Soldier→soldier, Tank→military_vehicle, People→person, Drone→loại (952 ảnh negative train); **Roboflow = deferred backup** (cần token, không block); tham số thu: bird's-eye/altitude variation, không số cố định → ghi báo cáo; fallback footage i1 Pro (bonus domain-adapt) giữ nguyên |

## KPI (acceptance criteria — PDR §5)

| AC | Tiêu chí | Verify | Ngưỡng pass |
|----|----------|--------|-------------|
| AC1 | Track ID ổn định | `test_tracking.py` trên video sim | ≥100 khung, re-ID <5% |
| AC2 | Tốc độ tiếp cận | Cùng script, so với ground truth sim | Sai <10% |
| AC3 | Gater theo track_id + target gần nhất | `test_telemetry_chain.py` (update) | Cắt ngưỡng 100m 1 lần → báo đúng 1 lần; 3 target → SLM chọn gần nhất, câu có khoảng cách + hướng |
| AC4 | Cảnh báo im lặng (fallback) | gater trigger → HUD flash | Flash <100ms, không phát âm |
| AC5 | Mạng riêng + link loss | `test_link_loss.py`: 2 node qua hotspot + UDP 8888 | HUD nhận position 1Hz, sai <1m so sim; đứt link → local ≤5s, không crash |
| AC6 | UAV patrol + FOV + follow | `--sim` lộ trình waypoints + target di động (bay thật ở W8) | Cone FOV đúng hướng; **UAV sim bay theo vị trí target**; badge trong/ngoài tầm nhìn đúng |
| AC7 | YOLO 6 class (góc UAV) | `yolo val` val MVRSD+VisDrone + 1 clip có lính + xe quân sự | mAP50 ≥0.75; `soldier` + `military_vehicle` được box + SLM cảnh báo; mAP COCO giảm ≤5 điểm; weight chạy trên 3050 (pin version ultralytics server=laptop); **tham số thu (độ cao/tốc độ/FOV) ghi báo cáo** |
| AC8 | UAV được cấp live | Video 360P+ → HUD | ≥15fps; người trong khung → cảnh báo <2s |
| AC9 | VRAM 4GB | `nvidia-smi -l 1` 30s đầu chạy full; cố tình OOM | <3.8GB ổn định; `--cpu` khởi động lại bình thường |
| AC10 | SLM | Log `--sim` | <1.5s/call (warm); câu ≤12 từ, tiếng Việt |
| AC11 | Demo end-to-end | Kịch bản 10 phút (PDR §7) chạy 1 lượt | Không interrupt; đủ kênh cảnh báo |

## Phases

| Phase | Name | Status |
|-------|------|--------|
| 1 | [Tracking and gater track_id](./phase-01-tracking-and-gater-track-id.md) | **Done** (W1 ✓ 19/10, W2 ✓ 26/10 — AC1–AC4 + anchor; còn item UAV về tay trước W9 = B1–B3) |
| 2 | [YOLO 8-class fine-tune MVRSD](./phase-02-yolo-8-class-fine-tune-mvrsd.md) | **Done** (W4 ✓ sớm 30/10–04/11 — 26s-rebal mAP50 0.6314, mission class soldier 0.895 / mil_vehicle 0.957; gate 0.75 miss đã chấp nhận có lý do) → **6c re-scope (S14, plan 261130-1745)** |
| 3 | [Mạng riêng + link loss + video AirPlay + camera 360P](./phase-03-private-network-vpn-and-360p-camera.md) | Pending |
| 4 | [FOV patrol and integration](./phase-04-fov-patrol-and-integration.md) | Pending |
| 5 | [Field test demo and docs](./phase-05-field-test-demo-and-docs.md) | Pending |

## Dependencies

- **P1 → P4** — tracking feed cho integration; kết quả 360P (B6 bước 1) định hướng tune W6.
- **P2 độc lập với P1** — chạy song song trên server (W3–W4), không đụng file của P1.
- **P2 → P5** — model 8 class dùng trong demo W11.
- **P3 → P4** — integration cần mạng riêng + camera 360P đã có.
- **P4 → P5** — field test/demo trên hệ tích hợp xong.
- **Ngoại bộ:** UAV demo — i1 Pro **đã có tay 23/10 (chim tập)**; Mini 2 **chưa có** (user mua riêng) — gate B1–B3 còn lại (đo FOV/alt + verify DJI Virtual Port) khi Mini 2 về tay; chỉ block khối W5–W8 (bay thật W8/W9), **W1–W4 không bị block** (sim-first); quyền truy cập Baidu (gate B5, khối W4); nguồn ảnh `soldier` (gate B9, khối W4 train).

## Open questions

1. **Downlink video** — ĐÃ RÕ (23/10): i1 Pro + Mini 2 đều **WiFi → app phone** (DJI Fly) → bridge **mirror → laptop** (variant video W6 chốt; **sửa 19/11: iPhone là iOS → AirPlay, không scrcp** — scrcp/adb chỉ chạy Android). UAV "được cấp" (nếu về) vẫn là lựa chọn thay thế.
2. **DJI Virtual Port** (Mini 2) có GOTO/waypoint ổn định không (tuần tra tự động)? → verify khi nhận máy → variant A/B tuần tra W7.
3. Có sẵn **SIM 4G/data** nào không? → nếu không: chỉ WiFi riêng (demo trong vùng phủ AP).
4. Module rung (haptic) có được cấp thêm sau này không? → giữ blocked; AC4 fallback flash + SLM.
5. **Nguồn ảnh class `soldier`** (B9) — user đã tìm 26/10: Mendeley ~8k (bird's-eye, YOLO format) + Roboflow ~4.8k → verify license + chất lượng label + tham số thu W3d3; footage i1 Pro = bonus domain-adapt (không còn nguồn chính).
6. Alt + góc gimbal — Mini 2: **có áp kế + đọc góc gimbal trong app** ✓ (23/10) → input tam giác phân GPS (W7); verify số liệu thực khi nhận máy.

## Validation Log

### Session 1 — 2026-10-15 (validate-workflow, interview)

**Trigger:** user chọn `/ck:plan validate` sau khi plan được tạo.

**Câu hỏi + câu trả lời (verbatim ý chính):**

1. *UAV được cấp về tay khi nào?* → **"Chưa rõ/chậm hơn"** (chậm hơn W1 dự kiến).
2. *Field test có chỗ bay rõ ràng không?* → **"Có chỗ bay rõ ràng"** (không cần escalate).
3. *8 class cuối cùng là gì?* → **chốt mới:** nhận diện `person` (người thường) và `soldier` (lính); xe: `car, motorcycle, truck, bus, boat` giữ nguyên + gộp toàn bộ xe quân sự thành 1 class `military_vehicle`; **loại máy bay các loại; không nhận diện cụ thể loại xe quân sự** (tăng/IFV/pháo → `military_vehicle`).
4. *Fine-tune trên server — tài nguyên GPU?* → **"Được khóa nhiều GPU, nhưng nên đẩy nhanh fine-tune và training YOLO26, và đảm bảo chọn đúng và đủ phiên bản của YOLO26 để sau khi training khi clone dự án về laptop cá nhân (RTX 3050 4GB VRAM và Intel i7 12700F) có thể chạy được"** → multi-GPU + **pin version ultralytics (server == laptop)**.

**Decisions confirmed (đóng):**
- W1–W4 **không** phụ thuộc UAV → sim-first; UAV là gate cho khối W5–W8 (variant video W6, bay thật W8/W9).
- Class list 8c = `person, soldier, car, motorcycle, truck, bus, boat, military_vehicle` (PDR S5 + AC7 đã cập nhật).
- B9 mới: nguồn ảnh `soldier`, deadline W3d3, fallback escalate giảng viên (7 class).
- Fine-tune multi-GPU (`device=0,1`, batch tăng, epochs giảm ~30) + pin version ultralytics/torch vào repo.
- Field test location OK — không thay đổi phase-05.

**Verification Results (codebase claims):** 16 claims checked, 16 verified, 0 failed
(`tactical_slm.py:31,35-42,53,56-57,94` · `tactical_telemetry_feed.py:23,31,79-80` ·
`heretic_phase4_hud.py:29,60,80,184,193-195,204` · `tactical_hud_renderer.py:55,129`).

**Action items → phase impact:**
- plan.md: W1 (code-only, 360P tổng hợp), W3 (B9), W5 (sim-first), B1–B3 deadline, B6, B8→B9, KPI AC7, dependencies, open questions.
- phase-01: W1d5 → 360P tổng hợp; B1–B3 khi UAV về.
- phase-02: 8 class mới, mapping `military_vehicle`, B9, multi-GPU, pin version.
- phase-03: sim-first, variant chốt khi UAV về.
- phase-04: variant B (bay tay theo route) build trước; variant A (MAVLink) chỉ nếu B2=yes.

### Session 2 — 2026-10-16 (feedback giảng viên sau buổi trình bày)

**Feedback (tóm):** dataset phải rõ số đối tượng + cụ thể gì; **dataset thu từ UAV**
(độ cao, tốc độ, tham số — đặc thù UAV); nhiều object → cảnh báo cái **gần nhất**;
**ngưỡng khoảng cách** → cảnh báo người bảo vệ; người được bảo vệ gửi **vị trí liên tục**
để xác định hướng; target **trong tầm nhìn UAV** không; **UAV bay theo đối tượng**
(tóm lại: bay trên đầu → đi cùng → đo khoảng cách m + hướng → cảnh báo).

**Đã có sẵn (verify code, không sửa):** target gần nhất — `tactical_slm.py:104`
(`closest = min(alerting, key=distance)`); ngưỡng 100m/−10m/−1m — `tactical_slm.py:48`;
vị trí lính 1Hz → `distance_m` + `bearing` — `heretic_phase4_hud.py:61-72`;
câu SLM đã có khoảng cách + hướng (SYSTEM_PROMPT example).

**Decisions mới:**
- **Dataset góc UAV**: thêm **VisDrone** (ảnh drone: person, car, motorcycle, truck, bus)
  làm nguồn chính; MVRSD verify tham số thu (độ cao) từ dataset card; footage UAV thật
  tự quay (độ cao 30–50m, 3–5 m/s) = gold standard + nguồn `soldier` (B9);
  **tham số thu ghi vào báo cáo đồ án** (AC7).
- **Follow mode UAV** (Phase 4): sim = bay theo vị trí target (smoothing centroid track);
  real = MAVLink GOTO (variant A) / HUD chỉ hướng + khoảng cách cho phi công (variant B).
- **FOV indicator** (Phase 4): `point_in_cone(target_xy, cone)` → badge
  "MỤC TIÊU TRONG/NGOÀI TẦM NHÌN".
- Kịch bản demo §7 PDR: thêm step follow + câu cảnh báo có m + hướng.

**Impact:** PDR (S1/S4/S5, bảng dataset 8 class, AC3/AC6/AC7, §7, rủi ro VisDrone) ·
plan.md (W3/W4/W7, KPI) · phase-02 (VisDrone + tham số thu) · phase-04 (follow + FOV
indicator) · supervisor-briefing (mục trả lời feedback).

### Session 3 — 2026-10-16 (hình học bay vòng + model khoảng cách)

**Câu hỏi (user):** UAV bay vòng quanh lính (không trên đầu) thì tính khoảng cách
target→lính thế nào? (User nhớ code đang ánh xạ qua độ cao + góc chúi + pixel.)
**Verify:** `heretic_phase4_hud.py:29,41-57` — code hiện tại là model pixel-scale phẳng
(`PIXEL_TO_METER = 0.05`, tâm ảnh = lính), **không có** alt/tilt → đúng chỉ khi UAV
thẳng trên đầu; bay vòng → sai có hệ thống.
**Decisions (user chốt):** tam giác phân GPS (GPS UAV + alt + góc chúi + FOV + pixel →
lat/lon target → 2D tới lính, ±10–15%) đặt **Phase 4 (W7)**; Phase 1 không đổi (gater
model-agnostic, vẫn nhận `distance_m`); bay vòng (bán kính 60–80m) + follow tách tầm
phát hiện (xuyến 30–40m trên 360P) khỏi tầm đo (GPS) → ngưỡng 100m giữ nguyên.
**Impact:** phase-04 (tactical_geolocation.py, `alt` payload, đo FOV/alt → B1, success
criteria +1, risk +1) · PDR (header, S1, Scope OUT, AC2, §7 step 5, rủi ro, open Q6) ·
plan.md (W7, B1, open Q6) · supervisor-briefing (header, §3 Q&A mới, §4 điểm trung thực).

### Session 4 — 2026-10-16 (object-height anchor — cầu nối W2)

**Câu hỏi (user):** pixel distance có khó khăn gì, cách nào tốt hơn? Hướng tiếp cận
xác định thế nào?
**Verify:** `PIXEL_TO_METER = 0.05` hiệu chuẩn cho footprint 32×18m → độ cao ~15–22m;
ở độ cao bay plan 30–50m scale thật 0.064–0.16 → **sai hệ thống ×1.5–3** (cảnh báo
100m trigger thực ở ~35–70m). Bearing hiện tại: atan2 4 hướng, giả định cạnh trên ảnh
= Bắc → sai khi UAV quay đầu.
**Decisions (user chốt):** thêm **object-height anchor vào Phase 1 (W2)** — scale =
kích thước thật class / chiều cao box (bảng `CLASS_HEIGHT_M`), fallback 0.05 khi
`box_h < 8px`; ±15–25%, không cần phần cứng, giảm nhẹ B1. W7 (tam giác phân GPS) vẫn
là model chính. Hướng tiếp cận W7: bearing = atan2(GPS target − GPS lính) (la bàn thật,
không phụ thuộc camera) + "đang tiếp cận" = dR/dt < 0 từ velocity track.
**Impact:** phase-01 (overview, requirements, architecture, W2d1 mới, success +1, risk +1) ·
PDR (header, S1, Scope OUT, AC2, rủi ro) · plan.md (W2) · supervisor-briefing (§3, §4).

### Session 5 — 2026-10-16 (review toàn bộ trước khi bắt đầu W1)

**Scope:** plan.md + 5 phase files + PDR + briefing — consistency, AC coverage, ngày tuần,
interface, điểm start W1.
**Gap find + fix ngay:**
1. **AC4 (flash <100ms) không có bước implement ở phase nào, code không có `flash`**
   (grep verify) → đặt vào Phase 1 W2d2 (gater trigger → overlay ≤3 khung @30fps, không âm);
   phase-01 (overview/req/arch/files/steps/success) + plan.md W2 cập nhật.
2. `make_sim_frame` (`heretic_phase4_hud.py:108`) sinh khung theo constant 0.05 → không có
   ground truth vật lý để test height anchor → W2d1 thêm sub-step: sinh khung theo
   (h=30m, FOV 60°): `scale = 2h·tan(FOV/2)/360`, box người = 1.7/scale px.
3. Payload UDP: plan.md ghi "giữ nguyên `{id,lat,lon,t}`" nhưng phase-04 thêm `alt` (W7)
   → ghi rõ `alt` là trường **optional**, `TelemetryFeed` không đổi.
4. W1 thêm **baseline test suite đầu tuần** (11/11 + `--sim`) trước khi sửa code.
5. Briefing §6 M4: thiếu geolocation → bổ sung.
**OK (không đổi):** 8 class list đồng bộ 5 file · AC1–AC11 đều có phase + tuần (AC4 đã fix) ·
ngày W1–W12 khớp (W1 = T2 19/10) · dependencies P1–P5 đúng · B1–B9 có deadline ·
`TelemetryFeed`/gater interface không đổi · 200-line rule: phase-04 tách `tactical_uav_fov.py`/
`tactical_geolocation.py` sẵn.
**Còn mở (fix dần — có deadline trong register):** B1–B3 (UAV về, trước W9) · B5 (Baidu, W3d1) ·
B6 (360P, W1 + retest) · B7 (SIM 4G, W5) · B9 (ảnh soldier, W3d3) · alt/FOV thực (B1) ·
`military_vehicle` height 3.0m (verify W4).

### Session 6 — 2026-10-19 (W1 thực thi: W1d1–W1d5)

**Scope:** thực hiện W1 theo plan (code-only, UAV-agnostic).
**Đã làm:**
1. Cleanup: xóa `heretic_phase1.py` + `heretic_phase2.py` (prototype cũ 25/9); sửa docstring
   `tactical_slm.py` (tham khảo phase2 → pipeline).
2. Baseline đầu tuần: `test_telemetry_chain.py` **11/11 PASS** + `--sim` **16/16 khung**
   (Ollama 11434 CPU-only timeout trên dev server → khung "quiet" — môi trường, không phải lỗi).
3. **W1d1:** `heretic_phase4_hud.py` — `model()` → `model.track(persist=True,
   tracker="bytetrack.yaml")`; verify trên `assets/bus-360p.mp4` (30 khung): `boxes.id`
   ổn định, **0 re-ID** (3 person ids 1/2/12); overhead ByteTrack **1.5ms/khung <5ms**.
4. **W1d2:** `tactical_tracker.py` (mới, 66 dòng) — `TrackStore`: update/velocity/approach/
   prune, cửa sổ 5 khung, max_age 2s. `update` thêm tham số `scale` (velocity = Δpx/Δt×scale).
5. **W1d3:** `build_tactical_data` + `enemies_payload` thêm `track_id` + `approach_mps`
   (backward-compat: param optional, `.get()` trong payload).
6. **W1d4:** `tactical_slm.py` `_key()` ưu tiên `track_id`, fallback `(target, bearing)` —
   sim/demo không track không đổi hành vi.
7. **W1d5:** `test_360p_precision.py` (mới) — video 640×360 30 khung từ bus.jpg (pan);
   **P 0.74 / R 0.79** (conf ≥0.25) → log B6. assets/ thêm bus-720p-canvas.jpg + bus-360p.mp4.
**Verify:** tester 6/6 PASS 0 regression · code-reviewer a–e PASS, 0 BLOCKER/MAJOR,
5 MINOR (last_warned không prune — bounded, chấp nhận; file 234 dòng >200 — pre-existing;
GT circularity 360P — documented; assets/ nên commit).
**Còn mở W1 (cho W2):** `test_tracking.py` (AC1/AC2), object-height anchor (AC2/AC3),
flash HUD (AC4), AC3 gater 100m, B4 (đếm kho node ESP32 — việc vật lý của user).

### Session 7 — 2026-10-19 (quyết định: kênh câu chữ = template chính + SLM optional)

**Câu hỏi (user):** "LLM vai trò quá mờ nhạt — nên loại bỏ, cảnh báo/logic/tính toán
đặt ở back-end, sẽ nhẹ hơn."
**Verify:** đúng một phần — logic đã 100% ở back-end (gater, distance, closest, flash);
SLM chỉ render payload → câu tiếng Việt. Chi phí thật: ~2GB/4GB VRAM + 0,4–1,5s + phụ
thuộc Ollama (timeout 10s khi down).
**Decision (user chốt: hybrid):** template f-string = kênh chính (0ms, 0 VRAM, luôn hoạt
động, `template_alert()` trong `tactical_slm.py`); SLM = optional qua `--slm`
(warmup + call chỉ khi bật; Ollama down → fallback template). `DANGEROUS_TARGETS` +
`soldier, military_vehicle` (forward-compat 8 class W4). `--sim` giờ 2,6s (trước ~2,5 phút)
và ra khung `*_alert.png` có câu chữ.
**Lý do không bỏ hẳn:** "câu chữ AI" là 1 trong 3 kênh của PDR + story đồ án + đã trình
giảng viên; hybrid giữ story mà hệ robust hơn. Quantization: qwen2.5:3b Ollama đã là
Q4_K_M (~2GB) — sweet spot, không đổi.
**Impact:** `tactical_slm.py` (template_alert, evaluate_alert(use_slm), --slm) ·
`heretic_phase4_hud.py` (--slm, warmup có điều kiện) · `test_telemetry_chain.py` (+3
checks = 14) · PDR (header, §1, S1, S7, AC10, §7, risks) · briefing (header, §1, §4, §5) ·
plan.md (architecture).

### Session 8 — 2026-10-23 (UAV demo chốt: i1 Pro + Mini 2, W7 giữ nguyên)

**Bối cảnh:** UAV "được cấp" chưa rõ ngày về; user mua **i1 Pro** (Shopee, mini drone
360–480P, WiFi → app phone 50–100m, 2.4GHz, pin 10–15 phút, không GPS, không MAVLink).
**Decision (user chốt):** (1) **i1 Pro = chim tập** (rèn phi công + test AirPlay bridge);
(2) **chờ DJI Mini 2 làm UAV demo chính** (249g, GPS + áp kế + gimbal 4K, bay 31 phút,
user mua riêng ~7–9tr) — **W7 tam giác phân GPS giữ nguyên** (user không muốn bỏ W7);
(3) downlink cả 2 drone = **WiFi → app phone → mirror → laptop** → **variant video W6 chốt** (sửa 19/11: iPhone là iOS → **AirPlay**, không scrcp)
(loại RTSP/FPV 5.8G); (4) S4: Mini 2 có **DJI Virtual Port** (MAVLink giới hạn:
GOTO/waypoint) → patrol/follow mode đầy đủ, verify khi nhận máy; i1 Pro không MAVLink.
**Impact:** plan.md (overview, sơ đồ, W7/W9, B1–B3, B6, dependencies, open Q1/Q2/Q6) ·
PDR (header, giả định, S4, S6, AC8, risks, open Q1/Q2/Q6) · briefing (header, §1, §6, §7, §8).
**Còn mở:** ngày mua Mini 2 (cần về trước W9); đo FOV/alt + verify virtual port (B1/B2
khi nhận máy); 5 câu spec i1 Pro (GPS/app/tilt/trần bay/pin) — giảm độ ưu tiên vì chỉ chim tập.

### Session 9 — 2026-10-26 (W2 done: object-height anchor + flash AC4 + test_tracking AC1/AC2/AC3 → M1 done)

**Bối cảnh:** đầu W2 (26/10) — user: "xong W2 đã, nếu chiều chưa xong thì song song W3".
**Verify (đo thật, không mock):**
- **W2d1 anchor:** `tactical_height_anchor.py` — scale = kích thước class / box_h, fallback
  0.05 (class thiếu hoặc box_h <8px); `make_sim_frame` vật lý 30m/FOV60° (scale 0.02706 m/px,
  người 62px). Frame tổng hợp 15m/10m → anchor sai **1.2–1.3%** (ngưỡng <25%; constant 0.05
  cũ sai ×1.92 trên cùng frame).
- **AC4 flash:** `render_hud(flash=)` overlay đỏ toàn màn, 3 khung @30fps ≈ 100ms, không API
  âm thanh (grep verify). `sim_hud_90m_quiet.png` đỏ = frame 2/3 decay sau alert 95m.
- **AC1/AC2 (`test_tracking.py` mới):** 150 khung 30fps, person 62px (crop bus.jpg) đi
  1100→680px, YOLO26n + ByteTrack thật @imgsz=1280 → detection **150/150**, re-ID **0.0%**,
  approach **2.32 vs gt 2.29 m/s (sai 1.2%)**.
- **AC3 (`test_telemetry_chain.py` +6 checks = 20):** 105m→95m cùng track_id = đúng 1 cảnh
  báo, 95m lặp = im lặng; 3 target 95/42/60m → chọn **42m**.
- `--sim` 16/16 khung, gater nhịp 10m/1m đúng.
**Issues fix sau code-review (0 BLOCKER/MAJOR, 3 MINOR):** `full_track_approach` đọc cục bộ
`detections` thay vì `store.tracks` (cửa sổ 5 khung — tên không đúng nội dung); bỏ check
tautological `3/30 <= 0.1`; strip tham chiếu plan (W2/AC4) khỏi comment code (test giữ AC
cho traceability).
**Impact:** `tactical_height_anchor.py` (mới) · `heretic_phase4_hud.py` (per-box anchor,
sim vật lý, flash) · `tactical_hud_renderer.py` (flash param) · `test_tracking.py` (mới,
7 checks) · `test_telemetry_chain.py` (20 checks) · phase-01 **completed** · plan.md W2 ✓.
**Còn mở W3 (02/11):** MVRSD (test Baidu = B5) + VisDrone download trên server; W4 gate
mAP50 ≥0.75 → 26s fallback (26l loại — VRAM 4GB).

### Session 10 — 2026-10-26 (B9: nguồn dataset `soldier` do user tìm — Mendeley + Roboflow)

**Bối cảnh:** user đưa 5 dataset tìm được (Mendeley Multi-Class UAV Military ~8k bird's-eye
YOLO format Soldier/Drone/Tank/People; Roboflow UAV-tank-soldier ~4.8k; UAV-CPD camouflage;
KIIT-MiTA thermal/night; Simuletic commercial 3D) hỏi có dùng được cho train YOLO26 không.
**Đánh giá:**
- ✅ **Mendeley ~8k = primary B9** — bird's-eye + YOLO format đúng 8 class, Soldier→soldier,
  Tank→military_vehicle, People→person (bonus), Drone→**loại** (PDR: loại máy bay).
- ✅ **Roboflow ~4.8k = backup** — export YOLOv8/v11, cùng domain.
- ❌ **UAV-CPD** (camouflage, ngoài kịch bản) · **KIIT-MiTA** (thermal/night = Phase 6) ·
  **Simuletic** (commercial 3D, 0 VND).
**Quyết định:** B9 chuyển từ "research mở" → **verify 2 nguồn cụ thể W3d3** (download + license
+ spot-check 50–100 label + tham số thu: độ cao/FOV/resolution). Footage i1 Pro tự quay hạ
thành **bonus domain-adapt** (không còn là nguồn chính). Fallback escalate 7 class giữ nguyên
nếu cả 2 nguồn verify fail.
**Impact:** plan.md W3 row + B9 register + open Q5 · PDR header + S5 soldier row + open Q5 ·
briefing §3 dataset table soldier row.
**Links (user gửi 26/10 14:55):** Mendeley `data.mendeley.com/datasets/9z7yrcrpjk` (label CVAT→YOLO
.txt; card ghi bird's-eye + altitude variation, **không có số cố định** độ cao/FOV) · Roboflow
`universe.roboflow.com/1-ukcc8/uav-tank-soldier-cjbmf` (v1, export YOLOv8/v11).
**Còn mở:** verify thật trên server W3d3 (WebSearch API lỗi 400 — không verify link live được).

### Session 11 — 2026-10-27/28 (Prep dataset: 3 nguồn tải + verify, heretic-8c hợp nhất 30,196 ảnh)

**Bối cảnh:** user yêu cầu chuẩn bị file dataset training; user tìm link MVRSD + VisDrone;
Mendeley user tự download qua browser (curl không được — signed-URL cần JS).
**Đã làm:**
- **MVRSD** (13,582 ảnh, 5 class, YOLO native) qua **mirror InvictusRex (GitHub LFS)** —
  không cần Baidu → **B5 đóng**.
- **VisDrone** (9,209 ảnh có label: train 6,471/val 548/test-dev 1,610, 10 class, YOLO)
  qua HuggingFace mirror.
- **Mendeley** (7,985 ảnh / 16,341 boxes: tank 5,583/drone 1,486/people 5,836/soldier 3,436,
  CC BY 4.0) — spot-check label OK; **782 file thiếu trailing newline** đã fix (329 dòng "lỗi"
  khi `cat` = artifact join giữa file, data gốc sạch); **B9 (Mendeley) verify xong sớm**;
  Roboflow = deferred (cần token, backup).
- **`prepare_heretic_8c_dataset.py`** (mới, 112 dòng) → `dataset/heretic-8c/`:
  **30,196 ảnh** (train 24,270/val 3,041/test 2,885), 8 class, symlink ảnh + label remap,
  `heretic-8c.yaml`. Mapping: MVRSD 5c→military_vehicle · VisDrone ped+people→person,
  car/motor/truck/bus (loại bicycle/van/tricycle/awning) · Mendeley Soldier→soldier,
  Tank→military_vehicle, People→person, Drone→loại. Verify: 0 malformed, 0 class ID ngoài
  [0,7], visual render 4/4 (soldier/military_vehicle/person/negative).
- **Decision (user chốt 27/10):** giữ 1,359 ảnh drone Mendeley làm **negative sample**
  (label rỗng) — giảm false positive với vật thể trên không; không xóa ảnh.
**Lưu ý W4:** mất cân bằng car 187k vs soldier 3.4k (54:1) → cân nhắc class weighting/
oversampling; boat = 0 sample (COCO subset chưa làm).
**Impact:** `prepare_heretic_8c_dataset.py` (mới) · `dataset/heretic-8c/` (mới, gitignored) ·
plan.md (W3 row, B5 đóng, B9 verify, Session 11).
**Còn mở:** Roboflow token (backup) · tham số thu UAV ghi báo cáo (W3).

### Session 12 — 2026-10-28 (COCO boat subset: 3,025 ảnh → heretic-8c đầy đủ 8 class)

**Bối cảnh:** user chốt "xử lý COCO trước, prep W4 để sau" + đi báo cáo giảng viên về dataset.
**Đã làm:**
- Tải COCO 2017 (annotations 242MB + train2017.zip 19.34GB) → parse `instances_train2017.json`.
- **`prepare_coco_boat_subset.py`** (mới): extract chỉ ảnh có box boat, label boat-only class 0,
  split 80/10/10 deterministic (image_id order, index%10) → `dataset/coco-boat-subset/`
  **3,025 ảnh / 10,576 box** (train 2,421/val 302/test 302; loại 35 box iscrowd).
- **`prepare_heretic_8c_dataset.py`**: thêm source "coco" (map 0→6) → re-run.
- **heretic-8c final: 33,221 ảnh** (train 26,691/val 3,343/test 3,187), boat = 10,576 boxes.
- Verify: 33,221 label files 0 malformed, class ID ∈[0,7], coord ∈[0,1]; visual render 2/2 boat.
**Bug catch (visual check):** draft đầu dùng **cat_id 51 = bowl** (không phải boat) → render ra
ảnh nồi bếp; boat thật là **cat_id 9** → sửa + re-run. Visual check bắt được, không leak vào train.
**Lưu ý W4:** boat COCO = cảnh harbor/street (boat to, gần) vs UAV bird's-eye (boat nhỏ) → domain
gap, chấp nhận (boat = class phụ cảnh báo, không phải class chính). Mất cân bằng car 187k vs
soldier 3.4k (54:1) vẫn là điểm chú ý chính khi fine-tune.
**Impact:** `prepare_coco_boat_subset.py` (mới) · `prepare_heretic_8c_dataset.py` (+coco source) ·
`dataset/coco-boat-subset/` + `dataset/heretic-8c/` (gitignored) · plan.md (W3 row, Session 12).
**Còn mở:** Roboflow token (backup) · tham số thu UAV ghi báo cáo (W3) · **prep W4 fine-tune**
(server multi-GPU + pin version ultralytics server==laptop) — user defer.

### Session 13 — 2026-11-30 (UAV demo chính đổi Mini 2 SE → Mini 2 — Mini 2 SE hết hàng)

**Bối cảnh:** Mini 2 SE hết hàng ở nơi mua; user chốt mua **DJI Mini 2** thay thế.
**Decision (user chốt):** UAV demo chính = **DJI Mini 2** (thay Mini 2 SE). 2 model gần
như giống nhau cho dự án: cùng 249g, GPS + áp kế, gimbal, OcuSync 2.0 (~6–10 km), bay
31 phút, <250g — downlink AirPlay (DJI Fly → iPhone → laptop) giữ nguyên. Khác duy nhất:
camera **4K** (Mini 2) thay 1080P (Mini 2 SE) — không ảnh hưởng pipeline 360P.
**Impact:** plan.md (overview, W9, sơ đồ, B1–B3, B6, dependencies, open Q1/Q2/Q6) ·
PDR (header, giả định, S3, S4, S6, AC8, risks, open Q) · briefing (header, §1, §6, §7, §8) ·
network-setup (sơ đồ) · dataset-capture-parameters (mục 3) · phase-03 (đường video +
geolocation). Gate B1–B3 (đo FOV/alt + verify DJI Virtual Port) giữ nguyên, deadline "khi
Mini 2 về tay".
**Còn mở:** ngày mua Mini 2 (cần về trước W9 field test); đo FOV/alt + verify virtual port
khi nhận máy.

### Session 14 — 2026-12-01 (YOLO re-scope 8→6 class + so sánh YOLO26s/11s)

**Bối cảnh:** Feedback giảng viên (checkpoint 25/11): (1) so sánh model hiện tại với
YOLOv10/v11, (2) giảm class không cần thiết (boat, bus), (3) thu thập thêm data tăng mAP
nếu cần.
**Decision (user chốt 30/11–01/12):** 8→**6 class** (bớt `boat`+`bus`, **giữ `person`** —
load-bearing cho "không báo dân thường"). So sánh = **YOLO26s vs YOLO11s** (cùng framework
ultralytics 8.4.162 → fair, apples-to-apples; `yolo10s.pt` không có trên `ultralytics/assets`
v8.4.0, chỉ `yolov10b.pt` → **loại v10** — pipeline THU riêng, so không cùng thang). Plan
mới: `plans/261130-1745-yolo-6class-rescope-comparison/` (3 phase: P1 re-scope dataset+code+
docs → P2 re-train 6c + so sánh → P3 data top-up truck/motorcycle, optional). Model **6c** =
model cho **W9 field test** (phải xong trước 14/12).
**Impact:** plan mới (4 file, **P1 Done 01/12** — re-scope + **re-filter**: thêm K2 combat
1,467 ảnh thật, rebalance car 0.3→0.15 + person full, quality filter sub-pixel/OOR/polygon→bbox
→ `heretic-6c` 31,663 ảnh / 291,962 box / 0 malformed) · deliverable W4 8c→6c (W4 ✓ 8c vẫn
valid; 6c là follow-up re-scope, không làm lại W4) · GPU: cần **2** cho 2 train song song
(server 4× RTX 5000 Ada; 01/12 cả 4 GPU trống, chỉ `tritonserver` resident ~632MiB/GPU).
**Còn mở:** **P2** 2 train (yolo26s-6c + yolo11s-6c, 100ep) + bảng so (mAP50+FPS+params) —
**chờ GPU cấp phép** (user đang đi xin) · P3 data top-up truck/moto (optional; quyết 01/12:
train as-is trước, top-up chỉ nếu P2 per-class mAP thật sự yếu) · kỳ vọng mAP 6c ~0.66.

### Session 15 — 2026-12-04 (hạn chót cứng 21/01/2027 + model W9 = 26s-1280)

**Bối cảnh:** (1) P2 hoàn tất sớm hơn dự kiến — 26s-6c @640 và @1280 đều train xong 100ep
trước W9 (14/12); (2) user chốt hạn chót dự án.
**Kết quả P2 (validate best.pt, 3041 ảnh val):** 26s-1280 **mAP50 0.763 / 50-95 0.489** vs
26s-640 0.649/0.397 vs 11s-640 0.642/0.394 — cả 7 lớp tăng khi lên 1280; **soldier R 0.908**
(tốt nhất mọi model, giảm nguy cơ bỏ sót lính → person). FPS laptop đo 03/12: **30–35 FPS @1280 FP16**
(`quantize=16` = thay thế `half` deprecated, verify FP16 thật) → AC8 ≥15 vượt gấp đôi.
Chi tiết: `plans/reports/model-comparison-261204-1548-640-vs-1280-w9-report.md`.
**Decision (user chốt 04/12):**
- **Hạn chót cứng = 21/01/2027 (T5): xong TẤT CẢ** — lộ trình 12 tuần → **14 tuần**: thêm
  **W13 (11/01–17/01) buffer** + **W14 (18/01–21/01) tổng kết/nộp**. W1–W12 giữ nguyên ngày.
- **Model W9 field test = `weights/yolo26s-military-6c-1280.pt`** (best epoch 55).
**Impact:** plan.md (title, overview, bảng W13/W14, session này) · PDR §8 (M5 → tuần 9–14,
hạn chót) · supervisor-briefing (6 chỗ "12 tuần" → 14 tuần + hạn chót) · phase-05 (W13/W14).
**Còn mở:** re-test FPS laptop với best.pt chính thức (tối 04/12, user) · Mini 2 về tay trước
W9 + B1/B2 (đo FOV/alt, verify virtual port — việc user) · commit weight mới + deletion
epoch41 + edit `heretic_phase4_hud.py`.

### Session 16 — 2026-12-04 (Mini 2 về tay; khởi động code W7)

**Bối cảnh:** Mini 2 (UAV demo chính) đã về tay user → gate B1–B3 mở (deadline register
"Khi Mini 2 về tay + 1 tuần" → làm ngay cuois tuần 04–06/12, trước W9 14/12).
**Kết quả/quyết định:**
- Node phần cứng (3× ESP32+NEO-6M, GY-85, HMC5883) **chưa mua — user đặt 04/12** → W8 tích
  hợp dùng GPS sim (`udp_position_sender.py` / `--soldier-gps`); node thật chỉ cần cho W9.
- **User chốt: code W7 ngay** (không chờ số B1): `tactical_geolocation.py` (tam giác phân GPS
  + `alt` optional vào payload UDP 8888, nominal h=30m/FOV 60° tới khi có số B1) · radar blip
  địch (track_id) + đồng đội (node-id) + EMA + afterglow 2–3s · **follow variant B** (route gợi
  ý + HUD chỉ hướng — variant A chờ verify B2) · badge text trong/ngoài tầm nhìn. Sim-first,
  không phụ thuộc drone thật. Plan W7 = `plans/261204-1611-w7-geolocation-radar-follow/`
  (6 phase, ~18h; 8 OQ đã chốt 04/12 — user chốt closed-loop follow P2 + tạo README.md).
**Việc user cuối tuần (drone trong tay):** B1 bay đo FOV/alt (30m, 2 điểm cách 10m, đếm pixel,
đọc gimbal pitch) · B2 verify DJI Virtual Port (QGroundControl) → chốt variant A/B · B3 GPS
lock + áp kế · giấy phép bay (node >250g → đăng ký).
**Còn mở:** plan W7 → implement (session này) · số B1 → defaults geolocation · ~~B2 → variant A~~ (đã đóng — xem Session 17).

### Session 17 — 2026-12-04 (vá chỗ trống network-setup chân drone; đóng B2)

**Bối cảnh:** user phát hiện `docs/network-setup.md` chỉ cover **chân clip** (hotspot + UxPlay
+ AirPlay + iSH), còn chân drone đúng **1 dòng placeholder** `[sau này, W9]`. Scout xác nhận
đúng → viết bổ sung.
**Kết quả/quyết định:**
- Thêm **PART 7** vào `docs/network-setup.md` (7.1 băng tần · 7.2 5 mục ⚠verify · 7.3 pixel
  geometry · 7.4 latency budget · 7.5 telemetry UAV · 7.6 MAVLink dead-end · 7.7 thứ tự bay)
  + sửa sơ đồ topology đầu doc (RC-N1 thiếu) + 5 dòng Troubleshooting.
- **Sửa sai bản chất ở sơ đồ cũ:** RC-N1 là controller *phone-based* — **không màn hình,
  không phát WiFi**; video xuống iPhone bằng **cáp USB**, không phải mạng. Nên Part 0–1 giữ
  nguyên, chỉ thêm drone vào đầu chuỗi.
- **Đóng B2 = variant A không khả thi** (DJI không MAVLink + Mobile SDK không hỗ trợ Mini 2)
  → W7 chỉ làm **variant B**. Không đổi code (plan đã build variant B trước).
- **Sửa cách đo B1:** FOV phải đếm pixel **trên window UxPlay của laptop** (đường mirror thật),
  không phải trong app DJI Fly trên phone — nếu không `--cam-fov` không khớp pixel YOLO thấy.
- **Phát hiện mới (chưa xử lý): telemetry UAV không có đường.** AirPlay chỉ mang video;
  node `uav` cần lat/lon/alt qua UDP 8888. Ba phương án **T1** (sender giả trên laptop — 0đ,
  demo được nhưng phải ghi rõ) / **T2** (ESP32+NEO-6M gắn lên Mini 2 — thật nhưng +25g →
  **vượt 250g phải đăng ký**, không có điểm bắt vít rõ trên khung Mini 2) / **T3** (OCR số
  telemetry từ hình — thật, fragility cao).
**Việc user cuois tuần:** bay lần đầu → làm theo §7.7 (D1 gate tiên quyết: iPhone giữ WiFi khi
cắm cable RC-N1?).
**Còn mở:** ~~chốt T1/T2/T3~~ · D1–D5 chưa verify (chưa bay) · số B1 · **Phase 02 W7 chưa được
duyệt** (câu hỏi "làm tiếp Phase 02 hay review Phase 01 trước" vẫn treo).

### Session 18 — 2026-12-04 (chốt T2; review Phase 01 trước khi làm Phase 02)

**Quyết định user:**
- **Telemetry UAV = T2** (ESP32 + NEO-6M gắn lên Mini 2 → GPS/alt thật). Đã nhận hệ quả
  **+25 g → Mini 2 vượt 250 g → phải đăng ký bay** (nhất quán với PDR §9 row "Node Mini 2
  ~20g → tổng >250g"). T1 (sender giả) chỉ dùng tạm khi demo trong nhà; T3 (OCR) bỏ.
- **Mini 2 user từng bay rồi** → D1–D5 (PART 7) làm được ngay, không cần chờ ai.
- **Thứ tự W7: review Phase 01 trước, rồi mới làm Phase 02.**

**Phát hiện mới khi ghi T2 vào doc (chưa ai để ý):** `hardware-bom.md` §3 vẽ nguồn từ
**"BEC 5 V (FC flycam)"** — **Mini 2 không có FC/BEC chạm được** (pin pack kín, USB-C chỉ
sạc, chưa verify output). → Thêm blocker + 3 phương án nguồn vào `hardware-bom.md` §3.
Đây là việc phải chốt **trước khi lắp**, không phải sau.

**Việc đã làm:** `docs/network-setup.md` PART 7 (chân drone) · `docs/hardware-bom.md` §3
(blocker nguồn Mini 2) · `docs/project-overview-pdr.md` §9/§10 (đóng B2, mở T2→chốt T2) ·
`docs/supervisor-briefing.md` (bỏ MAVLink GOTO khỏi mô tả follow).
**Đang chạy:** code-reviewer cho Phase 01 (`tactical_geolocation.py` + `test_geolocation.py`).
**Còn mở:** kết quả review Phase 01 · blocker nguồn T2 (a/b/c) · D1–D5 · số B1.

### Session 19 — 2026-12-04 (review Phase 01: 5 Important, không Critical — đã sửa hết)

**Kết luận review:** không lỗi nào làm sai kết quả ở cấu hình nominal; tất cả là **lỗ hổng
bảo vệ** + **lỗ hổng kiểm chứng**. Chi tiết đầy đủ ở
`plans/261204-1611-w7-geolocation-radar-follow/phase-01-geolocation-math.md` §"Kết quả review".

1. **Test suite mù với lỗi đổi dấu** (nặng nhất). Round-trip + orbit tự nhất qua hai chiều
   nên feed `ground_to_pixel` vào `pixel_to_ground` là identity **bất kể dấu đúng/sai**.
   Reviewer patch module: flip `psi` cả 2 hàm → **32/32 PASS exit 0**. Dấu hiện tại **đúng**
   (reviewer tự suy vector, khớp tính tay) nhưng không có gì ghi lại. → thêm **4 golden
   vector hard-code**; chứng minh lại: flip `psi` → **2 FAIL exit 1**, flip trục `v` → **4 FAIL**.
2. **`alt ≤ 0` / NaN lọt qua mọi guard** → `alt=0` cho "mục tiêu 60 m" giả ở **mọi**
   detection; NaN đi qua `TacticalAlertGater` thật xuất câu
   **`CẢNH BÁO: Kẻ địch cách nanm hướng Bắc!`** + `json.dumps` viết token `NaN` vào prompt
   Ollama. → `_pose_ok()` (finite, `0 < alt`, `0 < fov < 180`), đặt ở **cả hai chiều**.
3. **`fov = 0` → `ZeroDivisionError`** — tớ tự tìm khi sửa (2), reviewer không nêu.
4. **`uav_heading_deg` không có bảo vệ jitter**: NEO-6M σ2.5 m → UAV **đứng yên thật** vẫn
   trả heading 84.5% số lần với giá trị gần đều (median 88°); docstring cũ khẳng định ngược
   lại. Heading sai **quay mọi mục tiêu cùng một góc** (50° ở 100 m = lệch ngang ~85 m).
   → ngưỡng **2 m/2 s → 20 m/4 s** (median lỗi ~7°).
5. **Noise budget chỉ đo khoảng cách, 0 heading.** → thêm `s_hdg` + metric compass; gate
   đổi sang 2 nguồn code control được: **pixel-only p90 < 5%** (đo 1.3%),
   **alt-only p90 < 12%** (đo 8.5%); aggregate chỉ còn INFO.

**Thu hẹp tuyên bố AC6 (quan trọng cho báo cáo):** "median 7.6%" là **thống kê hỗn hợp**.
Chia theo lớp: **54%** mẫu trong vùng phủ ở băng **α > 70°** mà **median riêng đã 14.1%**
(sát ngưỡng <15%); băng α 45–70° median 4.8%. → đã ghi vào PDR §5 (ghi chú cuối) + PDR §4.
**Không phải lỗi code** — là `Δd/d ≈ 2·Δpitch_rad/sin(2α)` phình khi α→90°, chỉ **B1** đóng.

**Doc đã cập nhật:** phase-01 (bảng review + thu hẹp AC6 + sửa orbit 249→360/360) ·
PDR §4/§5 (ghi chú độ chính xác) · roadmap B1 (thêm **FOV ngang vs chéo** + độ phân giải
window) · roadmap W7 row (bỏ MAVLink, đã đóng B2) · `network-setup.md` §7.3 (ghi rõ ngang/chéo) ·
phase-02 step 4 (nguong heading 2m/2s → 20m/4s).
**Trạng thái:** `tactical_geolocation.py` 187 dòng · `test_geolocation.py` 201 dòng / 31 check
PASS exit 0 · `test_telemetry_chain.py` không đổi, vẫn PASS · plan-ref grep sạch.
**Còn mở:** blocker nguồn T2 (a/b/c — tớ nghiêng phương án *pin LiPo riêng*) · D1–D5 · số B1.
**Tiếp theo:** Phase 02 (UDP `alt` + wiring HUD + modularize) — user đã cho làm tiếp sau review.
