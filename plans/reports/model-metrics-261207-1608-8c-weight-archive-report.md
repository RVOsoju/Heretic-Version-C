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

### 5.2 Leakage: `domainval-k2` nằm **bên trong** tập train

So khớp tên gốc Roboflow (bỏ hậu tố augmentation `.rf.<hash>`) giữa `domainval-k2/images` và
`heretic-8c` các split — `domainval-k2` 220 ảnh → 197 tên nguồn duy nhất:

| Split | Số ảnh | Trùng tên file chính xác | Trùng **tên nguồn** Roboflow |
|---|---|---|---|
| train | 27938 | 0 | **147 / 197** frame K2 = **74.6%** |
| val | 3343 | 0 | 0 |
| test | 3187 | 0 | 0 |

Cụ thể: **259 ảnh trong `train/images` (0.93% tổng train) chính là frame K2**, chỉ khác
`.rf.<hash>`. Không ảnh nào lọt vào val hay test.

→ **`domainval-k2` là tập train, không phải tập held-out.** Số 0.9725 chỉ nói "model học thuộc dữ
liệu nó đã thấy", **không** phải bằng chứng generalization sang domain K2. Kết luận "fine-tune K2
giúp model trên domain K2" **không có bằng chứng** với data hiện có; muốn đo thật phải có frame K2
held-out chưa từng vào train.

**Nặng hơn với weight production.** Pool K2 gốc có **1467 file nhưng chỉ 740 frame nguồn** —
Roboflow xuất 1–4 biến thể augmentation (`.rf.<hash>`) cho mỗi frame (317 frame ×1, 173 ×2,
196 ×3, 54 ×4 = 1467). `prepare_heretic_6c_dataset.py:54` khai `"splits": {"train": "train"}` —
đổ **toàn bộ** split train của K2 vào `heretic-6c/train`, không chừa phần held-out nào:

| Dataset | Frame K2 trong train | Tỷ lệ trên 740 frame nguồn |
|---|---|---|
| `heretic-8c/train` (27938 ảnh, prefix `k2_`) | 690 | 93.2% |
| **`heretic-6c/train`** (25737 ảnh, prefix `k2__`) | **740** | **100%** |

`domainval-k2` cũng vậy: 197 frame, **197/197 (100%)** nằm trong `heretic-6c/train`.

→ **Không tồn tại frame K2 nào held-out đối với `yolo26s-military-6c-1280.pt`.** Mọi số đo trên
domain K2 với weight này đều là đo thuộc lòng.

### 5.3 Phần còn lại của §5 vẫn đúng

Chuỗi trên `heretic-8c` val: 0.6315 (base) → 0.6224 → 0.6077. Fine-tune K2 làm **giảm** accuracy
in-domain — hiện tượng catastrophic forgetting, đúng như dự đoán khi fine-tune trên một domain
clip khác. Curve §5.1 còn cho thấy mất mát xảy ra **ngay trong 3 epoch đầu** (0.63 → 0.501), 36
epoch sau mới về lại 0.625 — **vẫn dưới 0.6315 của base**. Không epoch nào của fine-tune vượt
được base trên cùng tập val.

- Log `k2-retrain.log:400` còn một lỗi bỏ sau: `SyntaxError: dataset/heretic-8c/domainval-k2.yaml
  'train:' key missing` — yaml này chỉ để val, không train được.

### 5.4 Tập K2 held-out mới — đã stage, còn thiếu nhãn

Frame sạch duy nhất còn lại là **frame chưa từng annotate**, không phải frame tách từ pool 740
(đã dính hết). Trên đĩa có 4 clip trích từ video K2, tổng 2400 frame:

| Clip | Frame | Pool có dùng? | Căn cứ |
|---|---|---|---|
| `k2-cyclops4` | 834 | **có** | số frame nguồn của pool chạy 1..809; chỉ clip này dài ≥ 809 |
| `k2-cyclops5` | 467 | không | 467 < 809 |
| `k2-soledar` | 449 | không | 449 < 809 |
| `k2-tobrazky` | 650 | không | 650 < 809 |

Tên file pool là `NNNN_jpg.rf.<hash>.jpg` — đúng quy ước `NNNN.jpg` của các thư mục frame. Ba clip
nhỏ đều ngắn hơn 809, và không cặp/ba clip nào có tổng bằng 809 (916 / 1099 / 1117) → pool chỉ
thể đến từ `cyclops4`. **Đây là suy luận từ đánh số, chưa chứng minh bằng nhãn**: mọi clip đều
720×1280 nên độ phân giải không phân biệt được, và md5 không khớp vì Roboflow biến đổi mọi ảnh.
MD5 cũng đã thử: 0/2400 frame thô trùng pool — nhất quán với việc ảnh bị augmentation, không
phủ nhận nguồn gốc.

`prepare_k2_heldout.py` đã stage **150 frame** (50/clip, lấy cách đều mỗi ~9 frame để trải đều
toàn clip thay vì một chuỗi gần-trùng-nhau; không dùng RNG nên chạy lại ra đúng một set):

```bash
.venv/bin/python prepare_k2_heldout.py --per-clip 50   # -> dataset/k2-heldout/images (29 MB)
```

Còn thiếu **nhãn** — đó là bước chỉ người làm được:

1. Upload 150 ảnh lên Roboflow (project `k2-combat-labeling-t42j6`, workspace `sowns-workspace`),
   annotate 2 lớp `military_vehicle` + `soldier`.
2. Map id về schema 6 lớp (`military_vehicle` 0 → 5, `soldier` 1 → 1) ghi vào
   `dataset/k2-heldout/labels/<tên>.txt`, đúng tên `<clip>__<stem>.txt`. File rỗng = negative
   sample, hợp lệ.
3. Đo: `.venv/bin/python train_military_yolo.py --val-only --model weights/yolo26s-military-6c-1280.pt
   --data dataset/k2-heldout/k2-heldout.yaml --imgsz 1280 --device 0`.

Hai ràng buộc cần nhớ khi đọc kết quả:

- **Chỉ 2 dòng `soldier` và `military_vehicle` có nghĩa.** yaml khai đủ 6 lớp vì ultralytics đối
  chiếu id lớp của dataset với id của model, không remap — nên 4 lớp không annotate sẽ không có
  ground truth và dòng `all` của bảng val không dùng được.
- **Nếu sai tiền đề** (pool hóa ra chứa frame của 3 clip này) thì bộ này lại thành tập train. Cách
  phát hiện rẻ nhất sau khi có nhãn: mAP held-out cao bất thường so với mọi tập ngoài domain →
  nghi trùng. Muốn chắc hoàn toàn thì hỏi lại nguồn upload của project Roboflow.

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
4. **Số K2 (§5) đã loại hẳn khỏi bằng chứng.** Leakage xác nhận bằng số: 147/197 frame K2 (74.6%)
   nằm trong `heretic-8c/train`, và **740/740 (100%)** nằm trong `heretic-6c/train` → 0.9725 là
   điểm trên tập train, không phải generalization. Cái duy nhất còn dùng được của 2 run này là
   chuỗi 0.6315 → 0.6224 → 0.6077 trên **cùng** tập val 8c: fine-tune K2 **không** giúp gì
   in-domain, và không epoch nào vượt được base.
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
| 1 | Leakage K2? | **Có, xác nhận bằng số.** 259 ảnh train (0.93%) là frame K2; 147/197 tên nguồn (74.6%) trùng; 0 trùng val/test. Số 0.9725 vô hiệu → §5.2 |
| 2 | Fine-tune K2 bắt đầu từ mAP bao nhiêu? | Weight gốc **không recover được** (args + checkpoint bị resume ghi đè). Nhưng curve đủ 100 epoch còn trong `results.csv`: 0.610 (ep1) → 0.501 (ep3) → 0.625 (ep39) → 0.608 (ep100); `k2-retrain.log:21` = resume từ epoch 40 → §5.1 |
| 3 | Đổi tên run dir? | **Đã đổi** `weights/yolo26s-military-8c` → `weights/yolo26s-military-8c-rebal`. Grep toàn repo: chỉ report này tham chiếu đường dẫn đó |
| 4 | Số instance tập val 6c? | **3041 ảnh / 36397 instance**, kèm bảng per-class đầy đủ → §6.1. Đồng thời chứng minh tập val 6c ≠ tập val 8c bỏ 2 lớp → §6.3 |
| 5 | Nguyên nhân `car` lệch W9 → lần đo 07/12? | **Không phải nhiễu, không phải weight khác, không phải tập val khác.** Val tất định 3/3; md5 khớp; in-training vs standalone chỉ ≤0.009/lớp (đo trên 8c). `car 0.843` của W9 không có nguồn nào còn sót → §6.1.1 |
| 6 | Tạo tập K2 held-out mới? | **Đã stage 150 frame** từ 3 clip chưa từng upload (`prepare_k2_heldout.py`). Kèm phát hiện nặng hơn: `heretic-6c/train` chứa **740/740** frame K2 → weight production không có frame K2 nào sạch → §5.2, §5.4 |

## Câu hỏi còn mở

1. **Nhãn cho 150 frame K2 held-out.** Frame đã sẵn trong `dataset/k2-heldout/images`, nhưng
   không có cách nào tự tạo nhãn trung thực — chính leakage ở §5.2 là lý do phải làm việc này.
   Cần người upload lên Roboflow + annotate 2 lớp (`military_vehicle`, `soldier`), rồi map id về
   schema 6 lớp. Chi phí: ~150 ảnh. Nếu không làm được thì báo cáo **phải bỏ hẳn claim về
   generalization sang domain K2** cho weight 6c-1280.
2. **Tiền đề "3 clip chưa từng upload" chưa được chứng minh.** Căn cứ là suy luận từ đánh số frame
   (pool chạy 1..809; chỉ `cyclops4` dài ≥ 809). Muốn chắc: hỏi lại nguồn upload của project
   Roboflow `k2-combat-labeling-t42j6`, hoặc đối chiếu sau khi có nhãn. Nếu sai, bộ 150 ảnh này
   lại là tập train và chỉ công sức annotate bị mất.
3. **`--per-clip` bao nhiêu là đủ?** Mặc định 50/clip = 150 ảnh. Pool K2 gốc có ~2 box/frame; nếu
   muốn khoảng tin cậy hẹp cho 2 lớp thì cần nhiều hơn. Đây là đánh đổi công annotate với độ
   chắc của số liệu — cần user chốt trước khi annotate.