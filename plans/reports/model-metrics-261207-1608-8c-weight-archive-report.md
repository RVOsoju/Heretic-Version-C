# Bảng số liệu weight 8-class — archive tham chiếu lịch sử

Ngày: 07/12/2026 | Mục đích: chốt một bảng số liệu đầy đủ của các weight 8c để sau này báo cáo
so sánh. User 07/12: *"weight 8c thì tạm thời giữ làm lịch sử tham chiếu để sau này báo cáo so
sánh sau, còn mọi thứ chuyển trọng tâm về weight 6c 1280"*.

**Weight 8c KHÔNG phải model chạy runtime.** Runtime = `weights/yolo26s-military-6c-1280.pt`.
Schema 8c (`person, soldier, car, motorcycle, truck, bus, boat, military_vehicle`) đã re-scope
thành 6c từ 01/12 — `bus` + `boat` bỏ, authority là `docs/project-overview-pdr.md:53`.

Bảng này **thay thế** phần số liệu 8c rải rác trong `weekly-261104-w4-report.md:12-14` (bảng đó
chỉ có 6/8 lớp per-class AP50, thiếu `person`/`car`, không có P/R/mAP50-95).

---

## 1. Nguồn số liệu và cách đọc

**Tất cả số trong report này trích từ log train còn sót trên disk, KHÔNG đo lại.** Mỗi log chứa
**2** bảng per-class: (1) `Validating .../weights/best.pt` cuối training, (2) lần validate cuối
đưa ra dòng `mAP50: ...`. Report dùng **bảng (2)** — cùng bảng đã đưa ra số mà W4 đã ghi. Hai
bảng lệch nhau ≤ 0.004 (nondeterminism giữa 2 lần chạy val cùng weight).

| Run | Log (nguồn) | Weight | mtime |
|---|---|---|---|
| 26n-8c, 100ep | `train_yolo26n_8c_100ep_261030.log:594` | `yolo26n-military-8c.pt` | 30/10 18:46 |
| 26s-8c, 100ep, aug mặc định | `train_yolo26s_8c_100ep_261102.log:595` | `yolo26s-military-8c-base.pt` | 02/11 13:22 |
| 26s-8c, 100ep, rebal + copy_paste | `train_yolo26s_8c_rebal_261102.log:593` | `yolo26s-military-8c.pt` | 02/11 16:43 |
| K2 fine-tune (resume) | `k2-retrain.log:351,369` | `yolo26s-military-8c-k2.pt` | 10/11 13:59 |
| K2 + copy_paste 0.2, 40ep | `k2-cp-finetune.log:274,292,313` | `yolo26s-military-8c-k2-cp.pt` | 10/11 17:25 |

Cấu hình chung 3 run from-scratch (verified `weights/yolo26s-military-8c-rebal/args.yaml` + trainer
header trong log): **imgsz 640**, batch 64, 100 epochs, seed 0, `device 0,3`, ultralytics 8.4.162
/ torch 2.14.0+cu130, dataset `heretic-8c` (**27938 train / 3343 val / 3187 test**, 38931 instance
val). Augmentation: mosaic 1.0, randaugment, erasing 0.4, fliplr 0.5, scale 0.5, translate 0.1,
close_mosaic 10, AMP, **không** mixup/cutmix/degrees.

> ⚠️ **Run dir từng bị ghi đè — đã đổi tên ngày 07/12.** Cả run 26s-base và 26s-rebal đều dùng
> `--name yolo26s-military-8c`, nên run dir chứa `args.yaml` + `results.csv` của **rebal**
> (`copy_paste: 0.3`), không phải của base. Đã `mv weights/yolo26s-military-8c` →
> `weights/yolo26s-military-8c-rebal` cho đúng tên. An toàn vì run dir nằm trong `weights/*/`
> thuộc `.gitignore` và **không** có code/docs nào tham chiếu đường dẫn này (verified grep toàn
> repo — chỉ report này nhắc tới, và đã cập nhật). Curve của base **vẫn chỉ** còn trong log.

---

## 2. Tổng hợp — 3 run from-scratch, cùng tập val `heretic-8c` (3343 ảnh)

| Run | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|
| 26n-8c | 0.658 | 0.539 | **0.5557** | 0.3345 |
| 26s-8c (aug mặc định) | **0.739** | 0.597 | **0.6315** | **0.3943** |
| 26s-8c (rebal + copy_paste 0.3) | 0.705 | **0.611** | 0.6314 | 0.3908 |

- 26n → 26s: **+0.076 mAP50**, cả 8 lớp cùng tăng.
- 26s mặc định → 26s rebal: **total đi ngang** (0.6315 → 0.6314) nhưng P↓ R↑ và đổi thứ hạng
  giữa các lớp — đây là trade-off có chủ đích, xem §3.
- Curve 26s-base phẳng từ ~epoch 50: 50 epoch cuối dao động 0.632–0.636, đỉnh 0.636 tại dòng val
  thứ 69–70. 26n còn phẳng hơn (W4 ghi: 30→100 ep chỉ +0.016).

## 3. Per-class mAP50 (8 lớp, đủ cả 3 run)

| Lớp | Instance val | 26n | 26s-base | 26s-rebal |
|---|---|---|---|---|
| person | 14989 | 0.449 | 0.540 | 0.489 |
| **soldier** | 251 | 0.838 | 0.876 | **0.895** |
| car | 14064 | 0.738 | 0.799 | 0.752 |
| motorcycle | 4886 | 0.357 | 0.467 | **0.497** |
| truck | 750 | 0.279 | 0.365 | **0.368** |
| *bus* ← đã bỏ | 251 | 0.422 | 0.565 | **0.586** |
| *boat* ← đã bỏ | 1080 | 0.422 | 0.486 | **0.507** |
| **military_vehicle** | 2660 | 0.940 | 0.955 | **0.957** |

## 4. Per-class P / R — hai run 26s, để thấy rebal đổi cái gì

| Lớp | base P | base R | rebal P | rebal R |
|---|---|---|---|---|
| person | 0.686 | 0.495 | 0.721 | 0.416 |
| soldier | 0.895 | 0.880 | 0.896 | 0.892 |
| car | 0.760 | 0.781 | **0.906** | 0.594 |
| motorcycle | 0.629 | 0.426 | 0.461 | **0.572** |
| truck | 0.647 | 0.318 | 0.545 | **0.353** |
| bus | 0.744 | 0.506 | 0.688 | **0.562** |
| boat | 0.638 | 0.437 | 0.534 | **0.552** |
| military_vehicle | 0.910 | 0.935 | 0.887 | **0.947** |

Recipe rebal = downsample cấp box **chỉ trên tập train**: `car` 0.3, `person` 0.5 + `copy_paste`
0.3. Đúng như thiết kế: `car`/`person` (2 lớp chiếm 29053/38931 = 75% instance val) bị giảm
sức ảnh hưởng → precision `car` vọt 0.760→0.906, recall các lớp ít data (motorcycle, truck, bus,
boat, military_vehicle) cùng tăng. Đổi lại recall `car` rơi 0.781→0.594 và `person` 0.495→0.416.
**Cả 2 lớp đó đều không phải mục tiêu cảnh báo chính của HUD.**

## 5. Hai run fine-tune trên K2 — số liệu domain K2 **vô hiệu** (leakage đã xác nhận)

| Run | Weight | mAP50 trên `heretic-8c` val (3343) | mAP50 trên `domainval-k2` (219) |
|---|---|---|---|
| K2 fine-tune, copy_paste 0.3, 100ep | `-k2.pt` | 0.6224 | — |
| K2 + copy_paste 0.2, 40ep, `max_det` 300 | `-k2-cp.pt` | 0.6077 | ~~0.9725~~ **không dùng được — xem §5.2** |

### 5.1 Curve K2 đã recover đủ — log mất nhưng `results.csv` còn nguyên

`k2-retrain.log:21` ghi rõ *"Resuming training ... from epoch 40 to 100 total epochs"* → log chỉ
chứa epoch 40–100 (61 epoch, `:333`). Nhưng `weights/yolo26s-military-8c-k2/results.csv` **còn đủ
100 epoch, đánh số liên tục 1→100** → đường cong fine-tune không mất. Cột `time` reset 5 lần
(epoch 18, 27, 28, 35, 40) = run bị kill rồi resume 5 đợt, mỗi đợt ghi tiếp vào cùng một
`results.csv`.

| Epoch | mAP50 | Diễn biến |
|---|---|---|
| 1 | 0.610 | bắt đầu |
| 3 | **0.501** | **đáy** — warmup 3 epoch (lr0 0.01) xáo weights của model đã hội tụ |
| 39 | **0.625** | đỉnh = `best.pt` |
| 41–88 | 0.622–0.623 | plateau |
| 100 | 0.608 | tụt chậm cuối run |

- `best.pt` = epoch 39 → val cuối trong log 0.6224 lệch in-training 0.62514 đúng **0.0027**, nằm
  trong băng sai số ≤ 0.004 đã đo ở §1. *(Tự sửa: lần đối chiếu đầu tiên tôi so 0.6224 với
  **epoch 100** (0.60804) thay vì **epoch tốt nhất** (0.62514) → lệch 0.014, tưởng có mâu thuẫn.
  Không có mâu thuẫn.)*
- `best.pt` và `last.pt` cùng size + cùng mtime 13:58 vì `k2-retrain.log:334-335` strip optimizer
  khỏi **cả hai** ở cuối run.
- **Không recover được weight gốc mà fine-tune bắt đầu từ**: cả `args.yaml` lẫn `train_args` bên
  trong checkpoint đều bị đợt resume ghi đè thành `last.pt`. Chỉ suy ra được nó khởi đầu từ một
  trong hai weight 26s-8c (rebal 0.6314 / base 0.6315 — chênh nhau không đáng kể).

### 5.2 Leakage K2 — cơ chế thật là **trùng gần**, không phải trùng tên

Bản trước của mục này đưa ra hai con số **sai**, cả hai từ cùng một lỗi: chuẩn hóa tên file pool về
"số frame nguồn" rồi so các số đó. Bốn clip K2 đều đánh số từ `0001`, nên số frame **trùng nhau
giữa các clip** — phép so đó đếm cả trùng giả. Đo lại bằng tên file chính xác + dHash 64 bit:

| Phép đo | Kết quả |
|---|---|
| Pool → `heretic-6c/train` | **1467/1467 (100%)** — `prepare_heretic_6c_dataset.py:54` khai `"splits": {"train": "train"}`, đổ nguyên pool, không chừa phần held-out |
| Pool → `heretic-8c/train` | 1247/1467 (85.0%) — `merge_k2_combat_into_heretic8c.py` chia 85/15 |
| `domainval-k2` → `heretic-8c/train`, **trùng tên file** | **0/220 (0%)** — tách sạch về tên |
| `domainval-k2` → K2 trong `heretic-8c/train`, **trùng gần** (dHash) | **70/220 (32%) ≤ 2 bit** · 121/220 (55%) ≤ 6 bit · 171/220 (78%) ≤ 12 bit · max 20 |
| `domainval-k2` → `heretic-6c/train` | **220/220 (100%)** |

**Cơ chế thật:** chia 85/15 **theo từng file**, không theo clip. Hai frame kề nhau cùng một clip
rơi vào hai bên với xác suất ~85%, nên 32% ảnh `domainval-k2` có một bản gần giống nằm ngay bên
train. `domainval-k2` vẫn bị nhiễm dù tên file không trùng một chữ nào.

→ **Số 0.9725 vẫn vô hiệu**, nhưng vì lý do khác lý do bản trước ghi. Kết luận "fine-tune K2 giúp
model trên domain K2" vẫn **không có bằng chứng** với data hiện có.

**Và nặng hơn với weight production.** `heretic-6c/train` chứa **toàn bộ** pool (1467/1467), nên
`domainval-k2` nhiễm 100% đối với `yolo26s-military-6c-1280.pt`. Không tồn tại frame K2 nào
held-out cho weight đang chạy.

**Bài học cho lần sau:** mọi phép đo leakage trên dữ liệu video phải theo **clip**, không theo
file. Chia theo file là chia theo từng frame của cùng một chuỗi video → luôn tạo trùng gần hai bên
ranh giới.

### 5.3 Phần còn lại của §5 vẫn đúng

Chuỗi trên `heretic-8c` val: 0.6315 (base) → 0.6224 → 0.6077. Fine-tune K2 làm **giảm** accuracy
in-domain — hiện tượng catastrophic forgetting, đúng như dự đoán khi fine-tune trên một domain
clip khác. Curve §5.1 còn cho thấy mất mát xảy ra **ngay trong 3 epoch đầu** (0.63 → 0.501), 36
epoch sau mới về lại 0.625 — **vẫn dưới 0.6315 của base**. Không epoch nào của fine-tune vượt
được base trên cùng tập val.

- Log `k2-retrain.log:400` còn một lỗi bỏ sau: `SyntaxError: dataset/heretic-8c/domainval-k2.yaml
  'train:' key missing` — yaml này chỉ để val, không train được.

### 5.4 Tập K2 held-out — đã stage, rồi bị chính phép thử bác bỏ (07/12)

Bản trước của mục này khẳng định 3 clip (`cyclops5` / `soledar` / `tobrazky`) chưa từng upload,
dựa trên suy luận từ đánh số frame. **Khẳng định đó SAI**, và suýt khiến cậu bỏ 2–3 tiếng annotate
cho một tập dữ liệu nhiễm. Ba phép đo ngày 07/12 bác bỏ nó.

**Sai ở đâu.** `dataset/k2-combat-labeling/README.roboflow.txt` ghi rõ *"No image augmentation
techniques were applied"* → hậu tố `.rf.<hash>` **không phải** ảnh augment. Nó là cơ chế Roboflow
phân biệt các file **trùng tên** khi upload. Bốn clip đều đánh số từ `0001`, nên frame `0001` của
cả bốn clip cùng tồn tại trong pool dưới bốn ảnh khác nhau. Bản trước của §5.2 gọi pool là
"1467 file = 740 frame gốc + biến thể augmentation" — **cả hai vế đều sai**: 1467 là số ảnh, 740 là
**số frame khác nhau**, và mỗi số frame chứa tới 4 ảnh đến từ 4 clip khác nhau.

**Bằng chứng.** Ba script mới, dùng dHash 64 bit; hiệu chỉnh thực tế cho thấy cùng frame → 0–2 bit,
khác frame → 16–25 bit, nên ngưỡng 6 bit là separation sạch:

| Phép đo | Kết quả |
|---|---|
| Nguồn gốc 1467 ảnh pool | cyclops4 519 · tobrazky 499 · soledar 332 · cyclops5 117 — **0 ảnh không truy được nguồn** |
| Số frame mà các ảnh cùng số đến từ nhiều clip | **739/740 (100%)** — vd `0001` → cyclops4 + cyclops5 + soledar |
| Frame thô có mặt trong pool | **1321/2400 (55%)** — tobrazky 71% · soledar 67% · cyclops4 54% · cyclops5 22% |
| 150 frame held-out đã stage | **89–90/150 (59–60%) trùng pixel** (dHash ≤ 6, median 0) với frame trong tập train |

61 frame còn lại cô lập cục bộ — frame cùng clip gần nhất đã nằm trong pool cách ~247 frame và 21
bit, tức đúng nền "không liên quan". Nhưng sự cô lập đó là **artifact của việc upload rải rác**,
không phải bảo đảm về domain mới; hơn nữa 61 frame × ~3 box/ảnh ≈ 185 box là quá ít cho một mAP có
ý nghĩa. Không nên annotate.

**Kết luận: trên đĩa không còn footage K2 sạch nào.** `assets/` chỉ chứa 4 clip này; các `.mp4`
còn lại đều là bản transcode h264 hoặc bản render detect của chính chúng. Muốn có tập K2 held-out
thật thì phải có footage mới (chuyến bay đo B1 hoặc footage từ Mini 2).

**Không mất gì về chuẩn.** AC7 (`docs/project-overview-pdr.md:91`) chỉ yêu cầu val trên MVRSD +
VisDrone + soldier với mAP50 ≥ 0,75, cộng 1 clip demo có lính + xe quân sự — **không yêu cầu claim
generalization sang domain K2**. Weight 6c-1280 đạt 0,758 trên val 6c (§6.1). Footage K2 là phần
thêm có giá trị, không phải chuẩn phải đạt.

**Script còn lại làm gì.** `prepare_k2_heldout.py` vẫn chạy và vẫn stage được, nhưng tiền đề của nó
đã sai — đừng dùng cho đến khi có footage mới. `check_k2_heldout_leakage.py`,
`profile_k2_pool_source_clips.py`, `measure_k2_heldout_neighbor_leakage.py` là bộ công cụ đo
leakage; chạy lại được trên bất kỳ tập frame nào so với pool, và nên chạy **trước khi** annotate
bất kỳ tập dữ liệu mới nào.

Một ràng buộc vẫn đúng nếu sau này làm tập held-out: yaml phải khai đủ 6 lớp vì ultralytics đối
chiếu id lớp của dataset với id của model, không remap — nên chỉ 2 dòng `soldier` và
`military_vehicle` của bảng val có nghĩa, dòng `all` không dùng được.

### 5.5 Khôi phục phép đo K2 — split theo clip, không annotate, không tải lại (08/12)

§5.4 nói "không còn footage K2 sạch". Đúng cho **footage mới**, nhưng nếu hiểu thành "phải bỏ
K2" thì sai. K2 vẫn là data train hợp lệ — và chiếm hơn nửa lớp soldier. Cái mất là **khả năng
đo**, không phải data. Phép đo khôi phục được bằng cách chia train/val **theo clip** thay theo file.

**Vì sao K2 không thể bỏ.** Đếm box trong `heretic-6c`:

| Nguồn | box `soldier` ở train | box `soldier` ở val |
|---|---|---|
| K2 | **3836 (56,3%)** | **0** |
| mendeley | 2983 | 251 |
| **tổng** | **6819** | **251** |

Và `heretic-6c/val` **không có ảnh K2 nào**: soldier AP 0,883–0,895 ở §6.1 được đo trên 251 box
của mendeley duy nhất, chưa từng chạm footage chiến thuật thật. Đó đúng là lỗ hổng mà 0,9725 từng
lấp. Bỏ K2 = bỏ 56% dữ liệu của lớp quyết định.

**Attribution — 1467/1467 ảnh pool truy được về clip** (`profile_k2_pool_source_clips.py`, dHash,
0 ảnh không rõ):

| clip | ảnh | box `soldier` | box `military_vehicle` |
|---|---|---|---|
| cyclops4 | 519 | 1742 | 0 |
| soledar | 332 | 1648 | 0 |
| cyclops5 | 117 | 322 | 0 |
| tobrazky | 499 | 124 | **631** |
| **tổng** | **1467** | **3836** | **631** |

Attribution có sẵn + label có sẵn → **chia theo clip là phép chia miễn phí**: không bay lại,
không annotate, không cần Roboflow. tobrazky là clip `military_vehicle` duy nhất.

**Roboflow xác nhận không thiếu gì.** API cho `sowns-workspace/k2-combat-labeling-t42j6` v2 trả
về: `"images": 1467`, `"unannotated": 0`, `"splits": {"train": 1467, "valid": 0, "test": 0}`,
`"classes": {"military_vehicle": 631, "soldier": 3836}`, `"augmentation": {}`. Khớp tuyệt đối bản
local → **không cần nạp lại**, và cũng chẳng có split valid/test nào để lấy.

> **Sửa một lỗi đếm.** Bản trước của §5 ghi pool có 3006 box — sai, vì `cat *.txt` gộp các file
> không có trailing newline thành một dòng nên mất box. Đếm từng file: **4467 box** (3836 + 631),
> khớp API Roboflow và khớp 100% với `heretic-6c/train` (0/1467 file lệch).

**Năm fold đã dựng** bằng `prepare_heretic_6c_dataset.py --k2-val-clip` → `dataset/k2fold-*`:

| fold | val = clip | ảnh val | box soldier val | K2 train còn lại |
|---|---|---|---|---|
| cyclops4 | cyclops4 | 519 | 1742 | 948 |
| cyclops5 | cyclops5 | 117 | 322 | 1350 |
| soledar | soledar | 332 | 1648 | 1135 |
| tobrazky | tobrazky | 499 | 124 (+631 mv) | 968 |
| c5tb (gộp 2 clip) | cyclops5 + tobrazky | 616 | 446 (+631 mv) | 851 |

val mỗi fold **chỉ chứa K2** (đã kiểm: 0 ảnh không phải `k2_`), nên soldier AP đọc ra là thuần
"unseen clip", không pha với mendeley/visdrone. Muốn đối chiếu in-domain thì val chính weight đó
trên `heretic-6c/val`. Fold `cyclops5` vừa là phương án rẻ nhất vừa là một fold của phép chia
4-fold — chạy 4-fold thì tự động có, không cần train thêm lần nữa.

**Các fold so sánh được với nhau — đã kiểm bằng md5.** Gộp nhãn train không phải K2 của cả 5 fold
ra cùng một giá trị `c84dec726e56156a37e6bc8874945999`. Nguyên nhân: `SOURCES` xử lý K2 **sau
cùng**, nên rút ảnh K2 khỏi train không làm dịch luồng `rng` downsample của ba nguồn kia. Khác
biệt duy nhất giữa các fold là phép chia K2.

**Vẫn không claim được điều gì mới.** Đây là *khái quát hóa cross-clip* — cùng domain footage
chiến thuật, khác địa điểm, khác clip. Không phải cross-domain. Số này sẽ **thấp hơn** in-domain
và đó là bình thường, không phải hồi quy; giá trị của nó nằm ở chỗ nói được model còn nhận ra
lính ở nơi nó chưa từng thấy.

### 5.6 Fold chạy ở 640 nhưng production suy luận ở 1280 (08/12)

**Production dùng imgsz nào.** `heretic_phase4_hud.py:275` gọi `model.track(...)` **không truyền
`imgsz`**. Ultralytics 8.4.162 khôi phục imgsz lúc train từ checkpoint vào `overrides`
(`engine/model.py:221`), rồi `predict()` xếp `args = {**self.overrides, **custom, **kwargs}`
(`engine/model.py:531`) — `overrides` là lớp nền, `kwargs` ưu tiên cao nhất. Không có `imgsz` trong
`kwargs` ⇒ weight đang ship chạy ở **1280**:

| weight | `overrides.imgsz` |
|---|---|
| `yolo26s-military-6c-1280.pt` (default của `--model`) | **1280** |
| `yolo26s-military-6c.pt` | 640 |

Hệ quả: 5 fold train **và** val ở 640, nên số cross-clip của fold đo một cấu hình không được ship.
Không phải lỗi — 640 rẻ hơn nhiều và vẫn trả lời được câu hỏi khái quát hóa — nhưng phải đọc đúng:
**số 640 là sàn, không phải giá trị của production.**

**Soldier nhỏ cỡ nào ở 640** (đo trên chính label các fold val, quy về pixel sau letterbox):

| fold | box soldier | median chiều cao @640 | % < 20 px @640 |
|---|---|---|---|
| cyclops4 | 1742 | 21.0 px | **44.4%** |
| soledar | 1648 | 20.5 px | **45.9%** |
| tobrazky | 124 | 22.5 px | 41.9% |
| c5tb | 446 | 34.8 px | 19.1% |
| cyclops5 | 322 | 39.5 px | 10.2% |

Ở 1280 các hộp này đôi lên (median ~42 px) nên phần "quá nhỏ" giảm mạnh. **Ba fold có nhiều soldier
nhất lại là ba fold có vật thể nhỏ nhất.**

**Điều đó làm bẩn một phân tích trong §5.5.** Thiết kế 5 fold dự định phân tách "domain shift" khỏi
"thiếu data train" bằng cách so AP với phần K2 bị lấy khỏi train (3.2 / 8.4 / 11.6 / 43.0 / 45.4%).
Nhưng kích thước vật thể **cũng** biến theo fold theo cùng chiều: cyclops4 = 21.0 px + lấy bỏ 45.4%,
cyclops5 = 39.5 px + lấy bỏ 8.4%. Hai biến này **không trực giao**. Cặp duy nhất sạch để kết luận về
data volume là **cyclops4 (21.0 px, 45.4%) ↔ tobrazky (22.5 px, 3.2%)**: vật gần bằng nhau nhưng
lượng data bị lấy khác nhau 14 lần. Mọi so sánh kiểu cyclops4 vs cyclops5 đều phải trừ hao kích thước
trước khi nói.

**Đỉnh hội tụ — 50 epoch là đúng, không phải 100.** Cả hai run tham chiếu đều đạt đỉnh rồi giảm:

| run | đỉnh | ep100 |
|---|---|---|
| 6c @640 | ep53 = 0.65595 | 0.63106 |
| 6c @1280 | ep55 = 0.76297 | 0.75475 |

**Chi phí — sửa lại lần hai.** Con số 7 min/epoch ban đầu đo lúc `vite build` (691% CPU) và ComfyUI
tranh chấp, load average khi đó 40.78/56 core. Cả hai đã chết, load còn 6.55:

| cấu hình | min/epoch | nguồn |
|---|---|---|
| 640, batch 64, **1 GPU** (fold đang chạy) | **2.27** | `results.csv` ep10→13 |
| 640, batch 128, 2 GPU (run tham chiếu) | 1.41 | epoch cuối |
| 1280, batch 32, 2 GPU (run tham chiếu) | 9–12 | delta dương |

⇒ 50 epoch @640 trên 1 GPU ≈ **2 h/fold**, 5 fold ≈ **10–11 h** — không phải 28–30 h đã báo.
Hệ số 1 GPU/2 GPU = 2.27/1.41 ≈ 1.6 (hai cấu hình này cùng 64 ảnh/GPU/step nên đây là hệ số số
GPU thuần). Suy ra 1280 trên 1 GPU ≈ **14.5–19 min/epoch → 12–16 h**. Cần hiệu chỉnh sau 3 epoch
đầu: run 1280 tham chiếu bị resume nhiều lần nên cột `time` không đơn điệu (ep50 = 3846 s sau
ep40 = 24812 s) — chỉ trích được delta, không trích được tổng.

**Cross-check bằng wall clock (ep45, 08/12).** Cột `time` của fold đang chạy: ep1 = 421.2 s (gồm
quét dataset lần đầu), ep10→45 cho **134.3–140.4 s/epoch = 2.24–2.34 min/epoch**, khớp 2.27. Trung
bình cả 45 epoch là 3.09 min/epoch — cao hơn vì ep1 gánh chi phí một lần, **không** dùng số này để
ngoại suy. Wall clock 13:27:36 → 15:48 = 8437 s so với `time` ep45 = 8350 s: lệch 1%, nên cột
`time` tin được ở fold này.

**So sánh phải là soldier-avec-soldier, không phải `all`-avec-`all`.** val của fold chỉ có ground
truth `soldier` (thêm `military_vehicle` ở tobrazky/c5tb) nên dòng `all` của nó là mean **một lớp**;
trong khi `heretic-6c/val` đủ 6 lớp nên `all` là macro-mean **sáu lớp** (0.649 @640, 0.758 @1280 ở
§6.1/Tách biến). Neo đúng để đối chiếu là dòng `soldier` in-domain: **mAP50 0.883 @1280** (§6.1,
251 instance mendeley); @640 chưa có số riêng — val in-domain đã xếp vào queue sẽ cho.

**Đã bật cả 5 fold @1280 (08/12).** User: *"cậu chạy 1 fold 1280 nhé, nếu đủ khả năng thì sẽ chạy
hết cả 5 fold ở 1280 luôn cho chắc"*. Đã tính khả năng: **đủ**, nhưng giá phải nói rõ trước khi chạy.

Queue 1280 nối tiếp sau queue 640 — chờ queue 640 thoát rồi mới chạy, vì GPU 0 chỉ nhận một job tại
một thời điểm. Thứ tự `cyclops4 → soledar → tobrazky → cyclops5 → c5tb`: **cyclops4 trước** vì nhiều
box nhất (1742 → AP ổn định) và vật nhỏ nhất (44.4% < 20 px) ⇒ tín hiệu về độ phân giải mạnh nhất,
ra sớm nhất.

| cấu hình | min/epoch (1 GPU) | 50 ep/fold | 5 fold |
|---|---|---|---|
| 640, batch 64 | 2.24–2.34 | ~2.7 h | ~13.5 h |
| 1280, batch 16 | 14.5–19.3 | 12–16 h | **60–80 h** |

Cộng hai queue ≈ **71–91 h ≈ 3–4 ngày** GPU 0 liên tục. Còn dư so với hạn 21/01/2027, và GPU này
đang không có việc gì khác. Nếu bị gián đoạn thì resume được bằng `--resume` + `last.pt`.

`--name k2fold-<fold>-1280` để không ghi đè weight 640. `--batch 16` = đúng tải mỗi GPU của run 1280
tham chiếu (batch 32 trên 2 GPU) nên VRAM đã được chứng minh trên đúng loại card 32 GB; ultralytics
tích lũy gradient tới `nbs=64` nên batch không làm dịch lịch LR — khớp với phép so lịch LR (batch 64
và 128 cho lịch giống nhau đến 3 chữ số: 0.00997/0.00995 ở ep1, 0.02879/0.02936 ở ep3). Mỗi fold
train xong sẽ val in-domain @1280 ngay trước khi sang fold kế, để số in-domain và cross-clip đến
cùng một lúc chứ không dồn hết về cuối.

**PID đang chạy (08/12):** cyclops4 @640 = `8917`; queue 640 = `10621`; queue 1280 = `35290`.
Log: `train-k2fold-<fold>-261208.log`, `train-k2fold-<fold>-1280-261208.log`,
`val-indomain-k2fold-<fold>[-1280]-261208.log`, `k2fold-queue.log`, `k2fold-queue-1280.log`.

**Dừng sớm:** `kill 35290` sau khi cyclops4 @1280 xong sẽ hủy 4 fold còn lại mà không ảnh hưởng fold
đang chạy; `kill 10621` hủy phần còn lại của queue 640. Chỉ nên dùng nếu số của cyclops4 @1280 cho
thấy độ phân giải không phải nguyên nhân (dòng 1 của bảng tiêu chí dưới) — khi đó 4 fold còn lại
không mua thêm gì.

**Val in-domain không có sức mạnh thống kê để trả lời câu hỏi độ phân giải (đo 08/12).** Val
in-domain cho soldier mAP50 = **0.885 @640** (P 0.760 / R 0.884 / mAP50-95 0.557) so với **0.883
@1280** — gần như phẳng, dễ đọc thành "độ phân giải không ảnh hưởng tới soldier". Nhưng đo chiều cao
hộp cho thấy phép thử này **mất sức mạnh**:

| tập val | median chiều cao hộp @640 | % dưới 20 px | box soldier | box/ảnh |
|---|---|---|---|---|
| in-domain `heretic-6c/val` | **81.8 px** | **0.0%** | 251 | 1.27 |
| cyclops4 (cross-clip) | 21.0 px | 44.4% | 1742 | 3.36 |

(p5/p25/p75 in-domain = 39.0 / 65.7 / 97.4 px; chỉ 0.8% dưới 32 px. Nguồn: 190 ảnh 1280×720,
41 ảnh 640×640, 20 ảnh 800×540.)

Hộp in-domain **lớn gấp ~4 lần** và gần như không có hộp nhỏ. Vật đã 82 px thì 640 đã đủ nét, nên
kết quả phẳng là **ắt chắn theo thiết kế tập val**, không phải bằng chứng về độ phân giải. Cyclops4
mới đúng là vùng mà 1280 phải khác nhau.

⇒ Hai hệ quả:

1. **Câu hỏi độ phân giải chỉ trả lời được từ cột cross-clip.** Khoảng cách 0.885 − 0.7897 = 0.095
   **không đọc được như domain gap** — hai cột lệch nhau cùng lúc ba biến: kích thước vật (82 vs
   21 px), mật độ (3.36 vs 1.27 box/ảnh), lượng instance (1742 vs 251). Phép so sạch duy nhất là
   **trong cùng một cột**: 640 vs 1280 trên chính tập val đó.
2. Cột in-domain @640 và @1280 vẫn có ích, nhưng chỉ cho **mAP50-95** (0.557 → 0.604): độ phân giải
   cao cải thiện **định vị hộp**, không cải thiện **tỷ lệ phát hiện**. mAP50 là ngưỡng IoU 0.5, đã
   dễ đạt từ trước.

Điều này củng cố thứ tự đã chọn (cyclops4 @1280 trước — nhiều box nhất + vật nhỏ nhất ⇒ sức mạnh
thử nghiệm lớn nhất) và làm rõ điều kiện `kill` 4 fold còn lại: nếu cyclops4 @1280 **cũng** phẳng
thì độ phân giải không phải nguyên nhân, và 4 fold sau không mua thêm gì về câu hỏi này.

**Tiêu chí quyết định:**

| kết quả fold 1280 | kết luận | việc cần làm |
|---|---|---|
| cross-clip ≈ fold 640 | độ phân giải **không** phải nguyên nhân | báo cáo limitation; production vẫn dùng 1280 được |
| cross-clip nhảy lên gần in-domain | gap chủ yếu là **độ phân giải** | production đã đúng; số 640 chỉ là cấu hình yếu hơn |
| in-domain 1280 cũng thấp | recipe/pipeline hỏng | **không** báo cáo cross-clip; sửa trước |

---

## 6. 8c (đã archive) vs 6c-1280 (đang chạy) — ĐẶT CẠNH NHAU, KHÔNG TRỘN

Số 6c-1280 lấy từ `model-comparison-261204-1548-640-vs-1280-w9-report.md` (log train 6c đã bị
xóa, không trích lại được từ nguồn gốc).

| | 26s-8c base | 26s-8c rebal | **26s-6c-1280** |
|---|---|---|---|
| Dataset | `heretic-8c` | `heretic-8c` | `heretic-6c` |
| Số lớp | 8 | 8 | **6** |
| Tập val | 3343 ảnh / 38931 inst | 3343 ảnh / 38931 inst | **3041 ảnh / 36397 inst** (đo lại 07/12) |
| **imgsz** | **640** | **640** | **1280** |
| Augmentation | mặc định | mặc định + downsample car 0.3 / person 0.5 (train-only) + copy_paste 0.3 | mặc định |
| mAP50 | 0.6315 | 0.6314 | **0.763** |
| mAP50-95 | 0.3943 | 0.3908 | **0.489** |
| P / R | 0.739 / 0.597 | 0.705 / 0.611 | 0.649 / 0.772 |
| soldier mAP50 / R | 0.876 / 0.880 | 0.895 / 0.892 | **0.883 / 0.908** |
| military_vehicle mAP50 | 0.955 | **0.957** | 0.952 |
| military_vehicle R | 0.935 | 0.947 | 0.955 |
| *Đo lại 07/12 — `val-6c-1280-261207.log:198-204`* | — | — | *mAP50 **0.7579** / mAP50-95 **0.4885** / P **0.652** / R **0.772*** |

> ⚠️ **Ba cột này KHÔNG cùng trục so sánh.** Khác nhau đồng thời **3 biến**: (1) dataset + tập val
> khác nhau (không chỉ khác số lớp — 27938/3343 vs 25737/3041), (2) **imgsz 640 vs 1280**,
> (3) recipe augmentation khác nhau ở cột rebal. Mọi hiệu số giữa các cột là **không giải thích
> được** nếu không tách 3 biến này. Không được viết "6c tốt hơn 8c 13 điểm mAP" trong báo cáo.

### 6.1 Đo lại 07/12 trên GPU 0 — weight 6c-1280 tái lập được

```
.venv/bin/python train_military_yolo.py --val-only \
    --model weights/yolo26s-military-6c-1280.pt \
    --data dataset/heretic-6c/heretic-6c.yaml --imgsz 1280 --device 0
```
→ `val-6c-1280-261207.log:198-204`. Đây là lần đầu số 6c có log riêng (log train 6c đã xóa nên số
trong report W9 không trích lại được từ nguồn gốc).

| Lớp | Ảnh | Instance | P | R | mAP50 | mAP50-95 | W9 ghi nhận (mAP50 / mAP50-95) |
|---|---|---|---|---|---|---|---|
| **all** | 3041 | 36397 | 0.652 | 0.772 | **0.758** | **0.488** | 0.763 / 0.489 |
| person | 1059 | 13968 | 0.510 | 0.800 | 0.742 | 0.382 | 0.744 / 0.382 |
| soldier | 197 | 251 | 0.786 | 0.908 | 0.883 | 0.604 | 0.883 / 0.602 |
| car | 515 | 13997 | 0.938 | 0.613 | 0.822 | 0.578 | 0.843 / 0.587 |
| motorcycle | 483 | 4773 | 0.397 | 0.799 | 0.659 | 0.332 | 0.661 / 0.331 |
| truck | 266 | 748 | 0.433 | 0.553 | 0.488 | 0.333 | 0.494 / 0.335 |
| military_vehicle | 1495 | 2660 | 0.846 | 0.955 | 0.953 | 0.701 | 0.952 / 0.700 |

- **Tái lập được.** 4/6 lớp khớp W9 trong ±0.002 — `soldier` và `military_vehicle` khớp tuyệt đối
  cả P/R/mAP50. `R` tổng khớp chính xác 0.772; `mAP50-95` lệch 0.0005.
- Chênh duy nhất đáng kể: **`car` mAP50 0.843 → 0.822** (−0.021). Vì `car` chiếm
  13997/36397 = 38% instance, riêng nó đã giải thích 0.021/6 = **0.0035 trong tổng chênh 0.005**
  của mAP50 (0.763 → 0.758); phần còn lại là `truck` (−0.006) và `person` (−0.002).

### 6.1.1 Nguyên nhân chênh `car` — khoanh vùng bằng phương pháp loại trừ

Bốn giả thuyết, kiểm tra cả bốn:

| # | Giả thuyết | Phép thử | Kết quả |
|---|---|---|---|
| 1 | Val nhiễu / không tất định | Chạy standalone thêm 2 lần trên đúng file đó | **3/3 giống hệt từng chữ số** (`all` 0.652/0.772/0.758/0.488; `car` 0.938/0.613/0.822/0.578) → **loại** |
| 2 | W9 đo weight khác | `md5sum` | `weights/yolo26s-military-6c-1280.pt` ≡ `…/weights/best.pt` = `b6406e2b3821be0c574ad42b5bdd1b77`; `last.pt` khác (`f8072aa6…` = epoch 100) → **loại** |
| 3 | Khác tập val | Đếm ảnh / instance | Cả hai 3041 ảnh / 36397 instance, `car` 515/13997 → **loại** |
| 4 | Ngữ cảnh in-training ≠ standalone | So 2 bảng per-class trong mỗi log 8c (`train_yolo26s_8c_100ep`, `…_rebal`) | 18 cặp lớp: \|ΔmAP50\| ≤ **0.009**, riêng `car` −0.001 / −0.003 → **không đủ** giải thích +0.021 |

Nguồn gốc số W9 cũng không sạch: `results.csv` của run có 100 epoch với 5 đường nối resume
(epoch 41, 42, 64, 69, 91). Dòng `all` của W9 (0.649/0.772/0.763/0.489) **không** khớp epoch 55
(0.648/0.773/0.763/0.489 — epoch có mAP50 cao nhất) mà khớp **epoch 57**; epoch có fitness cao nhất
— cái mà ultralytics dùng chọn `best.pt` — là **epoch 56**. Nghĩa là chính W9 cũng không trích từ
một bảng val khớp đúng weight đã chốt.

Và không còn log nào chứa bảng per-class 6c-1280: cả 6 file
`weights/train-6c-logs/yolo26s-6c-1280-*.log` chỉ in dòng `all` mỗi epoch. 1920 lần chuỗi `Box(P`
trong `attempt1.log` là **title của progress-bar**, không phải bảng — parser tìm bảng ≥ 8 dòng trả
về **0 bảng** cho cả 6 file. `car 0.843` vì thế không truy được nguồn.

**Kết luận:** số 6c đưa vào báo cáo = **bảng §6.1**, vì đó là số duy nhất thỏa cả hai điều kiện
(a) gắn với md5 đã kiểm chứng, (b) tái lập 3/3 lần. `car 0.843` của W9 gắn nhãn **không kiểm chứng
được**. Chênh 0.021 trên một lớp / 0.005 trên tổng không đổi bất kỳ quyết định W9 nào — khoảng
cách 1280 so với 640 là +0.114, gấp 20 lần chênh này.

### 6.2 Lợi ích của imgsz 1280 tập trung vào lớp vật nhỏ

So per-class mAP50 của 8c-base@640 (§3) với 6c@1280 (đo lại ở trên):

| Lớp | @640 (8c-base) | @1280 (6c) | Δ |
|---|---|---|---|
| person | 0.540 | 0.742 | **+0.202** |
| motorcycle | 0.467 | 0.659 | **+0.192** |
| truck | 0.365 | 0.488 | +0.123 |
| car | 0.799 | 0.822 | +0.023 |
| soldier | 0.876 | 0.883 | +0.007 |
| military_vehicle | 0.955 | 0.953 | −0.002 |

`person` và `motorcycle` — hai lớp vật nhỏ nhất trong frame — tăng gần 1.5 lần; hai lớp đã chạm
trần ngay từ 640 (`soldier` 0.876, `military_vehicle` 0.955) gần như đứng yên. Đây đúng là chữ ký
của việc tăng phân giải. **Caveat:** bảng này vẫn lẫn 2 biến (imgsz + tập val khác nhau — xem
§6.3), nhưng *quy luật* (vật nhỏ hưởng lợi, lớp đã chạm trần thì không) thì vững.

### 6.3 Tập val 6c KHÔNG phải tập val 8c bỏ đi 2 dòng

Bỏ `bus`/`boat` làm **biến mất 302 ảnh** khỏi tập val (3343 → 3041), và mang theo cả annotation
của các lớp được giữ trên chính những ảnh đó:

| Lớp | Instance val 8c | Instance val 6c | Δ |
|---|---|---|---|
| person | 14989 | 13968 | −1021 |
| soldier | 251 | 251 | 0 |
| car | 14064 | 13997 | −67 |
| motorcycle | 4886 | 4773 | −113 |
| truck | 750 | 748 | −2 |
| military_vehicle | 2660 | 2660 | 0 |
| *bus* / *boat* | 251 / 1080 | — | −1331 (bỏ lớp) |
| **Tổng** | **38931** | **36397** | **−2534** |

Nghĩa là con số "+0.018 của schema effect" bên dưới **không thuần**: nó lẫn cả việc tập val nhỏ
đi 9% và phân bố instance thay đổi.

### Tách biến — cái bảng này cho phép trả lời

W9 đã đo 26s-640 trên `heretic-6c` = mAP50 **0.649** (mAP50-95 0.397, P 0.624, R 0.656). Ghép
vào cho ta một phân rã theo biến:

| Bước | mAP50 | Δ |
|---|---|---|
| 8c @ 640 (aug mặc định) | 0.6315 | — |
| 6c @ 640 (aug mặc định) | 0.649 | **+0.018** ← hiệu ứng schema, cùng imgsz + cùng recipe |
| 6c @ 1280 | **0.758** (đo lại 07/12) · 0.763 (W9) | **+0.109…+0.114** ← hiệu ứng phân giải |

→ **Phân giải 640→1280 đóng góp ~6 lần** thay đổi schema 8c→6c. Nói cách khác: việc re-scope
bỏ `bus`/`boat` **không làm model xấu đi** — ở cùng imgsz và cùng recipe, model 6 lớp còn nhỉnh
hơn một chút.

**Nhưng con số +0.018 không thuần**, và đã xác định được chính xác nó lẫn những gì (§6.3):

1. **Tập val khác nhau** — 3343 ảnh / 38931 inst so với 3041 ảnh / 36397 inst. Bỏ `bus`/`boat`
   làm mất 302 ảnh và kéo theo −1021 instance `person`, −113 `motorcycle`.
2. **Số lớp trong trung bình khác nhau** — mAP50 là macro-average; bỏ 2 lớp khó nhất
   (`bus` 0.565, `boat` 0.486, đều dưới `person` 0.540) khỏi trung bình **tự nâng điểm** không
   cần model khá lên.

Nếu muốn một con số **sạch** hơn cho "schema effect": giới hạn model 8c-base vào 6 lớp được giữ
lại, trung bình cộng macro trên chính tập val 8c = (0.540+0.876+0.799+0.467+0.365+0.955)/6 =
**0.667**, so với 0.649 của model 6c trên tập val 6c. Con số này **tự tính từ bảng per-class**,
ultralytics không in ra, và vẫn là 2 tập val khác nhau → chỉ dùng để nói "cùng bậc", không dùng
làm hiệu số.

---

## 7. Dùng gì cho báo cáo so sánh sau

1. **Bảng §2 + §3 là bảng chính thức cho 8c** — thay cho số rải rác trong W4. Có đủ P/R/mAP50/
   mAP50-95 và đủ 8 lớp.
2. **`bus` 0.586 và `boat` 0.507** (rebal) là số liệu định lượng của 2 lớp đã bị bỏ. Nếu hội đồng
   hỏi "tại sao bỏ", đây là câu trả lời: 2 lớp này cùng với `truck`/`motorcycle` là nhóm yếu nhất,
   và cũng là 2 lớp `yolo26n.pt` (COCO-80) có nhưng pipeline 6c không lọc được — xem
   `CLAUDE.md` mục Gotchas.
3. **Soldier là lớp quyết định** và cả 3 thế hệ đều xác nhận cùng một thứ tự: 26n 0.838 → 26s-base
   0.876 → 26s-rebal 0.895 → 6c-1280 0.883 (recall 0.908, tốt nhất mọi thời điểm). Đây là chuỗi
   số đáng đưa vào báo cáo vì nó trả lời trực tiếp risk person↔soldier.
4. **Số K2 (§5) đã loại hẳn khỏi bằng chứng** — và ngày 07/12 đã đo lại cơ chế cho sạch:
   `domainval-k2` tách tên **sạch** khỏi `heretic-8c/train` (0/220 trùng tên) nhưng **70/220 (32%)
   của nó trùng pixel** với ảnh trong train (121/220 ≤ 6 bit) vì split 85/15 chia theo *file* chứ
   không theo *clip* → 0.9725 vô hiệu. Với weight production còn nặng hơn: `heretic-6c/train` chứa
   **1467/1467 (100%)** pool. Cái duy nhất còn dùng được của 2 run này là chuỗi
   0.6315 → 0.6224 → 0.6077 trên **cùng** tập val 8c: fine-tune K2 **không** giúp gì in-domain, và
   không epoch nào vượt được base.
5. Weight 8c giữ làm archive. **Cả 5 file `weights/*8c*.pt` đều đã bị git track sẵn**
   (`git ls-files 'weights/*.pt'`: `yolo26n-military-8c`, `yolo26s-military-8c-base`,
   `yolo26s-military-8c`, `-k2`, `-k2-cp` — tổng 83 MB / 86,728,921 byte). Run dir
   `weights/*/` thì gitignore. Nghĩa là: archive 8c **đã** nằm trong lịch sử repo, không cần
   gì thêm; nếu sau này muốn gọn repo thì đó là một quyết định riêng, phải commit xoá.

---

6. **Số 6c-1280 giờ có log riêng** (`val-6c-1280-261207.log`, tái lập 3/3 lần) — không còn phụ
   thuộc report W9. **Dùng bảng §6.1, không dùng bảng per-class của W9**: W9 khớp tổng trong ±0.005
   nhưng `car 0.843` của W9 không truy được nguồn và không tái lập được (§6.1.1). Kèm §6.2: lợi
   ích của 1280 dồn vào `person` (+0.202) / `motorcycle` (+0.192) — đây là lập luận định lượng cho
   quyết định đánh đổi 1280 lấy FPS.

---

## Câu hỏi đã giải quyết 07/12 (user cho phép dùng GPU 0)

| # | Câu hỏi | Kết quả |
|---|---|---|
| 1 | Leakage K2? | **Có — nhưng cơ chế khác bản trước.** Không phải trùng tên (`domainval-k2` vs `heretic-8c/train` = **0/220**) mà là **trùng gần**: 70/220 (32%) ≤ 2 bit dHash, vì split 85/15 chia theo file. `heretic-6c/train` chứa **1467/1467 (100%)** pool → 0.9725 vô hiệu → §5.2 |
| 2 | Fine-tune K2 bắt đầu từ mAP bao nhiêu? | Weight gốc **không recover được** (args + checkpoint bị resume ghi đè). Nhưng curve đủ 100 epoch còn trong `results.csv`: 0.610 (ep1) → 0.501 (ep3) → 0.625 (ep39) → 0.608 (ep100); `k2-retrain.log:21` = resume từ epoch 40 → §5.1 |
| 3 | Đổi tên run dir? | **Đã đổi** `weights/yolo26s-military-8c` → `weights/yolo26s-military-8c-rebal`. Grep toàn repo: chỉ report này tham chiếu đường dẫn đó |
| 4 | Số instance tập val 6c? | **3041 ảnh / 36397 instance**, kèm bảng per-class đầy đủ → §6.1. Đồng thời chứng minh tập val 6c ≠ tập val 8c bỏ 2 lớp → §6.3 |
| 5 | Nguyên nhân `car` lệch W9 → lần đo 07/12? | **Không phải nhiễu, không phải weight khác, không phải tập val khác.** Val tất định 3/3; md5 khớp; in-training vs standalone chỉ ≤0.009/lớp (đo trên 8c). `car 0.843` của W9 không có nguồn nào còn sót → §6.1.1 |
| 6 | Tạo tập K2 held-out mới? | **Footage sạch thì không, nhưng phép đo thì khôi phục được.** Đã stage 150 frame, rồi chính phép thử bác bỏ: **89–90/150 (59–60%) trùng pixel** với tập train, và cả 3 clip "held-out" đều đã upload (0/1467 ảnh pool không truy được nguồn) → §5.4. **08/12:** thay vì đi tìm footage sạch, chia chính 1467 ảnh pool **theo clip** — 5 fold đã dựng, không annotate, không tải lại Roboflow → §5.5 |
| 7 | Có phải nạp lại data K2 từ Roboflow? | **Không.** API v2 trả `"images": 1467`, `"unannotated": 0`, `"splits": {train 1467, valid 0, test 0}`, `"classes": {military_vehicle 631, soldier 3836}` — khớp tuyệt đối bản local, và không tồn tại split valid/test nào để lấy → §5.5 |

## Câu hỏi còn mở

1. ~~Báo cáo bỏ claim K2 hay giữ chỗ chờ footage mới?~~ **Đã giải quyết 08/12 — không cần bỏ.**
   User không muốn bỏ K2, và phép đo khôi phục được bằng split theo clip (§5.5) mà **không cần**
   footage mới. Chỉ claim **cross-domain** (footage từ nguồn/địa hình khác) mới phải bỏ, vì cả 4
   clip K2 cùng một kiểu ảnh chiến thuật. Còn thiếu duy nhất: số liệu 5 fold.
2. ~~Ngân sách train cho 5 fold?~~ **Đã chốt 08/12.** 50 epoch, imgsz 640, **chỉ GPU 0** (user:
   "hiện tại chúng ta chỉ được dùng đúng GPU 0"). Cả 5 fold giữ nguyên, không cắt `c5tb`. Chi phí
   thực đo được **2.27 min/epoch → ~2 h/fold → ~10–11 h** cho 5 fold, rẻ hơn ước tính trước đây
   3 lần vì con số cũ đo lúc máy còn bị `vite build` + ComfyUI tranh chấp → §5.6.
3. ~~`dataset/k2-heldout/` xử lý thế nào?~~ **Đã xoá 08/12** (151 file, 29 MB, 0 symlink nên không
   kéo theo dữ liệu ngoài). Docstring `prepare_k2_heldout.py` đã sửa thành `DO NOT USE` nên cái bẫy
   đã đóng, script vẫn chạy được nếu cần stage lại. Ba script đo leakage **giữ** — chính chúng chỉ ra
   0.9725 vô hiệu, và file attribution do profiler ghi ra là thứ biến 5 fold thành miễn phí.
4. **`merge_k2_combat_into_heretic8c.py` chia 85/15 theo file** là lỗi latent, nhưng 8c đã archive
   và 6c đã train xong → sửa chỉ có giá trị nếu rebuild dataset. Có đáng sửa không?
5. ~~Có đáng chạy 1 fold ở 1280 không?~~ **Đã chốt 08/12 — chạy cả 5 fold @1280.** User: *"cậu chạy
   1 fold 1280 nhé, nếu đủ khả năng thì sẽ chạy hết cả 5 fold ở 1280 luôn cho chắc"*. Đã tính khả
   năng: **đủ**. Giá: 1280 ≈ 14.5–19.3 min/epoch trên 1 GPU → 12–16 h/fold → **60–80 h cho 5 fold**;
   cộng ~11 h còn lại của queue 640 ⇒ **71–91 h ≈ 3–4 ngày** GPU 0 liên tục — vẫn dư trước hạn
   21/01/2027 và GPU này đang không có việc khác. `--batch 16` là đúng tải mỗi GPU đã được chứng minh
   của run 1280 tham chiếu. Queue đã bật (PID 35290), cyclops4 chạy trước để có tín hiệu sớm nhất;
   `kill 35290` sau fold đó sẽ hủy 4 fold còn lại nếu số liệu cho thấy độ phân giải không phải
   nguyên nhân → §5.6.
6. ~~Fold 640 có phải là phép đo đúng để báo cáo không?~~ **Không — và đã chạy cả 5 fold @1280 nên
   câu này hết hiệu lực.** production suy luận ở 1280 (HUD không truyền `imgsz` vào `model.track()`,
   ultralytics lấy `overrides.imgsz` từ chính weight), nên **1280 mới là số khớp cấu hình ship**; dãy
   640 còn lại giữ vai trò cận dưới và để đối chiếu trên cùng một phân hoạch data. Vẫn phải **chú
   thích** trong báo cáo rằng đây là hai cấu hình khác nhau, không phải hai lần đo cùng một phép đo.