---
title: RTMP control panel + test harness refactor
status: in-progress
priority: P1
effort: medium
branch: main
tags: [rtmp, testing, harness, gui]
created: 2026-12-28
---

# Plan: RTMP control panel + test harness refactor

## Bối cảnh

- RTMP E2E đã PASS 7/7 (28/12, `plans/reports/tester-261228-0120-rtmp-e2e-test-result.md`).
  Nhưng test RTMP hiện tại = chạy tay từng lệnh terminal (MediaMTX → DJI Fly nhập URL →
  HUD `--source rtsp`) — bất tiện, không có số tự đo tập trung.
- Mạch ESP32/NEO-6M đã về → cần test phần cứng, nhưng chưa có harness nào cho
  ESP32-UDP / soldier-GPS-serial (bom §6 = thủ công).
- 7 test hiện tại: mỗi file tự định nghĩa `main()` + `check()` + `sys.exit(1)`,
  không runner chung, test nặng (YOLO/subprocess) trộn với test nhẹ (pure math).

## Mục tiêu

**Track A — Test harness (không động production code):**
1. `test_harness.py` — `check()` + summary + exit code dùng chung (migrate từng file,
   verify PASS trước khi sang file tiếp).
2. `run_all_tests.py` — 1 lệnh chạy cả suite, bảng tổng kết; test nặng nhãn `--slow`.
3. 2 test phần cứng mới: `test_esp32_udp.py` (UDP sender alt/hdg → `TelemetryFeed`),
   `test_soldier_gps_serial.py` (`read_soldier_gps` + serial mock).

**Track B — RTMP control panel:**
- `rtmp_control_panel.py` (Tkinter, stdlib, Windows): nhập tay tham số (đường dẫn
  MediaMTX, URL DJI Fly push, URL HUD pull, cờ HUD), nút Start/Stop MediaMTX + HUD,
  parse stdout HUD (`[FPS]`/`[MODE]`/`[GEO]`) hiện stats tự đo: FPS median/min/max,
  resolution (từ `Cv2Source.cap`), độ trễ ước tính, trạng thái recording, log console.
- Mode "Probe" (không YOLO): mở `Cv2Source` trực tiếp đo FPS/res/bitrate thuần.

## Phases

| # | Phase | Status |
|---|-------|--------|
| 1 | [test_harness.py](phase-01-test-harness.md) | pending |
| 2 | [migrate 7 test + run_all_tests.py](phase-02-migrate-and-runner.md) | pending |
| 3 | [2 test phần cứng](phase-03-hardware-tests.md) | pending |
| 4 | [rtmp_control_panel.py](phase-04-rtmp-control-panel.md) | pending |
| 5 | [verify + docs](phase-05-verify-and-docs.md) | pending |

## Success criteria

- [x] `python run_all_tests.py` → bảng tổng kết 6/6 fast PASS, exit 0 (slow: tracking 7/7,
      360p 2/2, degradation 9/9 verify riêng)
- [x] `test_esp32_udp.py` PASS 9/9 (alt/hdg parse đúng, `fresh()` hoạt động)
- [x] `test_soldier_gps_serial.py` PASS 3/3 — **phát hiện + sửa bug thật** `_nmea_coord`
      kinh độ (DDDMM lấy 2 chữ số → lon sai ~19°)
- [x] Panel compile + parser `[FPS]`/`[MODE]`/`[GEO]` verify (HUD lên hình cần DJI Fly thật)
- [x] Production code: chỉ sửa 1 bug `_nmea_coord` (verify regression: telemetry_chain 25/25)
