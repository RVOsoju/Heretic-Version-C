# Dataset — tham số thu & nguồn (báo cáo đồ án)

Bảng tổng hợp 4 nguồn hợp nhất thành `heretic-6c` (31,663 ảnh, 6 class) +
tham số thu cho phần "dataset đặc thù UAV" (yêu cầu giảng viên 2026-10-16, AC7).
Cập nhật 2026-12-01 (thêm nguồn K2 combat + rebalance + quality filter).

## 1. Bảng 3 nguồn

| Nguồn | Platform | Độ cao | Tốc độ | FOV | Resolution (đo mẫu) | Ảnh (merge) | Class đóng góp | License |
|-------|----------|--------|--------|-----|--------------------|-------------|----------------|---------|
| **VisDrone** | Drone (AISKYEYE, Tianjin U) — urban/suburban China | biến đổi, card không ghi số cố định | — | — | 1360×765 | 9,209 | person, car, motorcycle, truck | CC BY-NC-SA 3.0 |
| **MVRSD** | Aerial (drone/satellite) | card không ghi số cố định | — | — | 640×640 | 13,582 | military_vehicle | (xem card nguồn) |
| **Mendeley** | UAV bird's-eye | card ghi "altitude variation", không số cố định | — | — | 640×640 | 7,985 | soldier, military_vehicle, person | CC BY 4.0 |
| **K2 combat** | Drone aerial (footage thật, Nga — 54 ОМБР) | biến đổi | — | — | biến đổi | 1,467 | soldier, military_vehicle | footage thật (verify license khi cite) |
**Ghi chú trung thực (để trình bày với giảng viên):**
- 4/4 nguồn là góc **aerial/UAV** (VisDrone, MVRSD, Mendeley, K2) — đúng "dataset thu từ UAV".
- **Re-scope 2026-12-01:** bớt `bus` + `boat` (boat từng dùng COCO ground-level — đã loại vì
  class phụ, ít gặp ở kịch bản UAV). Dataset giờ 100% góc aerial.
- Độ cao/tốc độ/FOV của 3 nguồn UAV **không có số cố định** trong dataset card — ghi trung
  thực như vậy, không bịa số. Số cố định chỉ có ở footage tự quay (mục 3).

## 2. Số lượng object theo class (AC7: "rõ số đối tượng + cụ thể gì")

| Class | # box (train, sau downsample) | Nguồn chính |
|-------|-------|-------------|
| person | 133,663 | VisDrone + Mendeley |
| car | 63,434 | VisDrone (downsample 0.15) |
| motorcycle | 38,566 | VisDrone |
| military_vehicle | 32,801 | MVRSD + Mendeley + K2 |
| truck | 16,225 | VisDrone |
| soldier | 7,273 | Mendeley + K2 |
| **Tổng** | **291,962 box / 31,663 ảnh** | |

**Mất cân bằng (đã cải thiện 2026-12-01):** car 63.4k : soldier 7.3k ≈ 8.7:1 (trước 25:1). Strategy:
downsample car 0.3→**0.15**, person **ngừng downsample** (person yếu mAP 0.489 + load-bearing "không báo dân
thường" — 8c downsample 0.5 đã "đói" nó). Thêm K2 combat (soldier ×2, footage thật). Share class yếu
(person+moto+truck) 56%→**65%**. Strategy = train as-is, đọc per-class mAP, iterate (top-up truck/moto, P3)
nếu class đó thật sự yếu sau P2.

## 3. Footage tự quay (i1 Pro / Mini 2) — SẼ BỔ SUNG khi đi quay

Nguồn gold-standard, góc UAV thật, **có tham số cố định** (khác 4 nguồn public trên).
Mỗi lần thu ghi vào log:

| Lần | Ngày | UAV | Độ cao (m) | Tốc độ (m/s) | Tilt/gimbal (°) | FOV (°) | Res | Khoảng cách target (m) | Ghi chú |
|-----|------|-----|-----------|-------------|-----------------|---------|-----|------------------------|---------|
| 1   |      |     |           |             |                 |         |     |                        |         |

Nominal plan: **độ cao 30–50m, tốc độ 3–5 m/s, FOV ~60°** — log thật confirm/sửa số này.
FOV phải **đo** (B1: bay 30m, đánh dấu 2 điểm cách 10m, đếm pixel).

## 4. License summary

- VisDrone **CC BY-NC-SA 3.0** (NC = non-commercial) — phù hợp đồ án học thuật, không thương mại.
- Mendeley: **CC BY 4.0** (gồm cả thương mại).
- MVRSD: theo card nguồn (mirror InvictusRex) — verify khi cite.
