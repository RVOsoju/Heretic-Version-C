---
phase: 4
title: "Test end-to-end với HUD + checklist hiện trường"
status: pending
priority: P1
effort: "1-2 buổi (cần Mini 2 + laptop)"
dependencies: [3]
---

# Phase 04: Integration test + hiện trường

## Overview

Chứng minh chuỗi đầy đủ: Mini 2 bay (hoặc bật cách ly trên bàn) → app iPhone đọc telemetry →
UDP → laptop `heretic_phase4_hud.py --telemetry --geo` → HUD dùng alt/heading/pitch thật thay
giá trị NOMINAL. Kèm checklist mạng + quy trình ký lại 7 ngày trước demo.

## Context Links

- [plan.md](plan.md)
- [tactical_telemetry_feed.py](../../../tactical_telemetry_feed.py) — UDP 8888, staleness 5s
- [tactical_targets.py](../../../tactical_targets.py) — `build_uav_pose()` ưu tiên:
  `--cam-alt` > UDP `alt` > NOMINAL 30m; heading: `--uav-heading` > UDP `hdg` > chord GPS
- [phase-02](phase-02-ios-app-mvp.md) — mapping đơn vị đã chốt

## Key Insights

- Test trong nhà được: bật RC-N1 + Mini 2 (không cất cánh) — app vẫn đọc GPS fix (trong nhà
  có thể yếu), alt (áp kế), heading, gimbal pitch (xong gimbal trong app/RC). UDP vẫn gửi.
- **Mạng hiện trường (TODO cũ — network-setup)**: iPhone vừa cắm cáp vào RC-N1 (link
  OcuSync) vừa cần **WiFi cùng LAN với laptop** để gửi UDP. Phương án: WiFi nhà/trường; hoặc
  hotspot từ điện thoại thứ 3; hoặc bật Mobile Hotspot từ laptop Windows (iPhone vào hotspot
  đó). Không dùng WiFi do chính RC-N1 phát (RC-N1 không phát WiFi).
- `pitch` từ UDP đang được feed **lưu nhưng chưa tiêu thụ** trong `build_uav_pose()` (khe hở
  wiring 1 dòng đã phát hiện trước đó) → phase này wiring luôn pitch vào CameraPose nếu
  semantics khớp (đã chốt mapping ở phase-02).
- GPS age: thêm log số tuổi gói GPS vào [GEO] summary (cải tiến đã bàn, làm luôn ở đây nếu
  tiện — 1-2 dòng, không bắt buộc).
- **Demo/bảo vệ**: ký lại IPA trong vòng 7 ngày trước buổi demo (Sideloadly ~5 phút) — đưa vào
  checklist ngày T-1.

## Requirements

- Functional:
  - Chạy thực: app gửi 2-5 Hz; laptop nhận, `--telemetry --geo` chạy không crash; HUD hiển thị
    vị trí/follow dùng alt+heading thật (so sánh: tắt app → về NOMINAL, có flag [GEO] khác nhau).
  - Mất WiFi > 5s → feed đánh dấu stale, HUD fallback an toàn (hành vi có sẵn, chỉ xác nhận).
  - Pitch gimbal thay đổi khi xoay gimbal → số liệu trên HUD/[GEO] đổi theo.
- Non-functional: không sửa hợp đồng UDP (app theo feed, không feed theo app); test không làm
  bẩn các file sim/test hiện có.

## Implementation Steps

1. Wiring pitch: sửa `build_uav_pose()`/`tactical_targets.py` nhận `pitch` từ feed (đã lưu) →
   `CameraPose.pitch_deg` (thay NOMINAL khi có). Chạy `test_telemetry_chain.py` + test liên quan
   phải xanh (tester agent theo workflow).
2. Test trong nhà: RC + Mini 2 bật, iPhone cùng WiFi, nhập IP laptop vào app → theo dõi log
   UDP trên laptop (`--telemetry`), xác nhận 5 field + tuổi gói.
3. So sánh số liệu: app/phone hiện lat-lon-alt-hdg-pitch vs DJI Fly/MSDK sample; alt so với độ
   cao bay thực (nếu ra ngoài bay được — ưu tiên bay thử ngắn B1 nếu thời tiết cho phép).
4. Bay thử ngắn (nếu có thể): xác nhận --geo ra khoảng cách/bearing hợp lý với mục tiêu; ghi
   lại số liệu vào report ngắn `plans/reports/`.
5. Checklist T-1 demo: ký lại IPA, pin, WiFi hiện trường, RC-N1 + cáp Lightning, laptop sạc.
6. Code-review + tester cho sửa pitch (bước 1) theo workflow chuẩn.

## Todo List

- [ ] Wiring pitch UDP → CameraPose (sửa tactical_targets.py)
- [ ] test_telemetry_chain.py xanh sau sửa
- [ ] Test trong nhà: UDP 5 field + staleness fallback
- [ ] Đối chiếu số liệu với DJI Fly
- [ ] (Nếu bay được) bay thử + số liệu --geo vào report
- [ ] Checklist demo T-1

## Success Criteria

- [ ] HUD chạy `--telemetry --geo` với nguồn thật từ iPhone, không còn cảnh báo NOMINAL
      alt/pitch khi app gửi
- [ ] Stale > 5s → fallback mượt, không crash, có log rõ
- [ ] Pitch gimbal phản ánh đúng vào pose (thử xoay gimbal)
- [ ] Quy trình demo T-1 viết xong, user tự làm được

## Risk Assessment

- WiFi hiện trường yếu/không có → hotspot dự phòng; UDP nhỏ (vài trăm bytes/gói) nên mạng kém
  vẫn chịu được; mất gói không sao (2-5 Hz, staleness 5s).
- Bay thử phụ thuộc thời tiết/phép (node >250g — user đã nhận trách nhiệm giấy phép) → phase
  này không bắt buộc bay; test trong nhà đủ chứng minh chuỗi telemetry.
- Sửa pitch chạm vào pipeline đang chạy → bắt buộc test suite xanh trước khi dùng thật (bước 6).

## Next Steps

Sau khi chuỗi telemetry chạy thật: lập plan riêng cho **video relay H264→UDP** (thay AirPlay)
và kalman lọc telemetry nếu dữ liệu hiện trường cho thấy rung.