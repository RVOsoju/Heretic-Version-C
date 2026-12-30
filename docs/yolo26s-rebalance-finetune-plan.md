# Kế hoạch bổ sung Dataset, Cân bằng Class & Warm Fine-Tune `yolo26s-military-6c-1280`

> **Handoff cho máy dev (`4× RTX 5000 Ada`):**
> Đọc file này trước khi chuẩn bị `heretic-6c-v2` và chạy fine-tune. Mọi số liệu baseline, tỷ lệ pha trộn, nguồn dataset ngoài, tham số warm fine-tune rút ngắn thời gian (~2–5 giờ thay vì nhiều ngày) và tiêu chí nghiệm thu đều đã chốt bên dưới.

## 0. Lộ trình thực thi xong trong 1 ngày (Execution Checklist cho Agent trên máy dev)

> **Nguyên tắc vàng để làm xong trọn gói trong 1 ngày mà KHÔNG bị tắc khâu vẽ nhãn tay hay làm hỏng model:**
> - **Cân bằng 2 chiều từ ĐA NGUỒN** — tuyệt đối không cố cào 133k box `soldier` chỉ từ 1 kênh YouTube (sẽ làm model overfit chiến hào Ukraine). Thay vào đó: **hạ `person` xuống ~60k** (`DOWNSAMPLE = {0: 0.45}`) + **nạp ~5k–10k box `soldier` nhãn sạch có sẵn** từ `AMAD-5` / `KIIT-MiTA` / `Roboflow Aerial` + **repeat ×2** + **`copy_paste=0.15`** → đạt tỷ lệ cân bằng **`person : soldier ≈ 3 : 1 – 4 : 1`**.
> - **KHÔNG train thẳng trên nhãn auto-label chưa qua người duyệt** (xem bằng chứng kiểm chứng ở Mục 2.C bên dưới). Do đó tách rõ **2 nhánh chạy song song** trong ngày:

### Nhánh A — Train & ra weight `yolo26s-military-6c-1280-v2.pt` ngay trong ngày (0 tốn công vẽ tay)
1. **Tải & map nguồn có sẵn nhãn sạch (Mục 2.A & 2.B):** `AMAD-5` (Kaggle) + `KIIT-MiTA` (GitHub/Kaggle) + `Roboflow Aerial Soldiers / Military Equipment` (và tùy chọn subset góc cao ≤15–20% của `Military Assets 12c`).
2. **Build `dataset/heretic-6c-v2/` (Mục 3):**
   - Cập nhật `DOWNSAMPLE = {0: 0.45, 2: 0.15}` (giảm `person` từ 133.7k → ~60k, giữ `car` ~60k).
   - Bật **repeat ×2** cho nguồn thực địa chất lượng cao (`K2` cũ 1.467 ảnh + `AMAD-5` + `KIIT-MiTA`), kéo `soldier` lên **~18k–25k box**.
   - **Audit bắt buộc trước khi bấm train:** in bảng tổng số ảnh + tổng box từng class (`0..5`) và xác nhận `person : soldier ≤ 4 : 1`, 0 file nhãn lỗi, val giữ nguyên tách sạch (không dính ảnh train).
3. **Thêm 6 cờ warm fine-tune vào `train/train_military_yolo.py` (Mục 4.2):** `--lr0`, `--lrf`, `--cos-lr`, `--patience`, `--scale`, `--freeze` (tương thích ngược 100%, sửa đường dẫn `--base` nhận trực tiếp `weights/yolo26s-military-6c-1280.pt`).
4. **Chạy Warm Fine-Tune 40 epoch @ `imgsz=1280` (Mục 4.3):** khởi tạo ấm từ `weights/yolo26s-military-6c-1280.pt`, GPU `0,2` (KHÔNG đụng GPU 1), `batch=32`, `lr0=0.002`, `lrf=0.05`, `cos_lr=True`, `copy_paste=0.15`, `close_mosaic=12` (~2–5 giờ xong trên 4× RTX 5000 Ada).
5. **Nghiệm thu A/B (Mục 5):** So per-class P/R/mAP50 + Confusion Matrix (`soldier ↔ person`, `military_vehicle ↔ truck/soldier`) với baseline `yolo26s-military-6c-1280.pt` + chạy thử trên clip held-out trước khi thay weight mặc định.

### Nhánh B — Chạy song song chuẩn bị lô `@k2army` mới (cho vòng duyệt CVAT/Roboflow)
- Chạy lệnh 1 dòng `dataset_prep/extract_and_prelabel_uav.py` trên **7 clip train + 2 clip val (`nOK7UB2HL9E`, `sMbxRw0x9M0`)** ngay trên máy dev (Mục 2.C) để xuất sẵn các gói `.zip` pre-label (~1.200–1.500 frame sạch, ~2.500–3.500 box `soldier`).
- Để sẵn `.zip` cho người duyệt/sửa nhanh trên **CVAT / Roboflow** (chỉ gộp vào vòng fine-tune v2.1 sau khi đã duyệt tay sạch sẽ). Nếu có thêm clip tự quay DJI 30–50m khu dân cư VN thì đưa vào cùng vòng đó làm hard-negative `person`/`car`/`truck`.

---

## 1. Tổng hợp hiện trạng & Chẩn đoán mất cân bằng trong `heretic-6c`

Theo `docs/dataset-capture-parameters.md` và báo cáo chốt W9 `plans/reports/model-comparison-261204-1548-640-vs-1280-w9-report.md`:

- **Tổng số ảnh hiện tại:** **31.663 ảnh** (`25.737 train` / `3.041 val` / `~2.885 test`), tổng **291.962 box** trên tập train (sau downsample `car` 0.15).
- **4 nguồn hiện có (100% góc aerial/UAV):** MVRSD (13.582 ảnh), VisDrone (9.209 ảnh), Mendeley (7.985 ảnh), K2 combat thật (1.467 ảnh — chỉ ở train).
- **Baseline runtime hiện tại (`weights/yolo26s-military-6c-1280.pt`, best epoch 55, 30–35 FPS @1280 FP16 trên RTX 3050 laptop):**

| Class ID | Tên class | # Box train hiện tại | Baseline P | Baseline R | Baseline mAP50 | Baseline mAP50-95 | Vấn đề thực tế |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | `person` | **133.663** | **0.498** | 0.800 | 0.744 | 0.382 | Áp đảo nặng (`18.4 : 1` so với `soldier`), Precision thấp do kéo nhầm `soldier`/nền sang `person` |
| 1 | `soldier` | **7.273** | 0.786 | 0.908 | 0.883 | 0.602 | **Quá ít box**, chỉ có 1.467 ảnh combat thật; ra video UAV xa/mờ dễ rơi sang `person` |
| 2 | `car` | 63.434 | 0.938 | 0.614 | 0.843 | 0.587 | Ổn |
| 3 | `motorcycle` | 38.566 | 0.393 | 0.799 | 0.661 | 0.331 | Precision thấp nhưng không phải lớp cảnh báo chính |
| 4 | `truck` | 16.225 | **0.433** | **0.555** | **0.494** | 0.335 | **Lớp yếu nhất**, dễ nhập nhèm với xe tải quân sự |
| 5 | `military_vehicle` | 32.801 | 0.846 | 0.955 | 0.952 | 0.700 | Nặng MVRSD nền sạch, thiếu xe ngụy trang/giáp lồng/đổ nát thực địa |
| **Tổng** | **all (6 lớp)** | **291.962** | **0.649** | **0.772** | **0.763** | **0.489** | Tổng ảnh đã đủ lớn, nhưng **chưa cân bằng class & thiếu domain giao thoa** |

Ngoài ra, nguồn dân sự (`VisDrone`) và nguồn thực địa (`K2`) **tách rời hoàn toàn bối cảnh** nên model ít học ranh giới `soldier` vs `person` và `military_vehicle` vs `truck` trong cùng khung hình.

**Kết luận đánh giá hiện trạng:**
- **Về tổng số ảnh (31.663 ảnh):** Đã đủ lớn cho kiến trúc `yolo26s` (không cần tăng phình lên 60k–100k ảnh).
- **Về độ cân bằng & chất lượng phân bố:** **Chưa đạt cân bằng** — cần hạ tỷ lệ `person : soldier` từ **18.4 : 1** xuống **~3 : 1 – 4 : 1** và bổ sung mạnh ảnh thực địa có cả quân sự + dân sự trước khi train lại.

---

## 2. Nguồn Dataset & Video quân sự UAV bên ngoài đề xuất thu thập

Do điều kiện thực tế tại Việt Nam không thể bay drone quay tại khu vực quân sự, ta chia nguồn bổ sung thành **4 nhóm bổ trợ lẫn nhau**:

### Nhóm A — Dataset UAV / Aerial ưu tiên số 1 (đúng góc nhìn từ trên cao, có sẵn nhãn YOLO)

| # | Tên Dataset & Link | Quy mô & Đặc điểm | Mapping sang `heretic-6c` (`0..5`) | Lưu ý / License |
| --- | --- | --- | --- | --- |
| 1 | **AMAD-5: Aerial Military Asset Detection** ([Kaggle](https://www.kaggle.com/datasets/rupankarmajumdar/amad-5-aerial-military-asset-detection-dataset)) | Góc UAV đa mục tiêu (đoàn xe, địa hình hỗn hợp), định dạng YOLO `.txt`, có cả quân sự lẫn dân sự cùng bối cảnh | `civilian -> 0`, `soldier -> 1`, `civilian_vehicle -> 2`, `military_tank -> 5`, `military_vehicle -> 5` | **Rất hợp để sửa lỗi nhầm `soldier ↔ person` và `mil_veh ↔ vehicle`** |
| 2 | **KIIT-MiTA** ([GitHub `Sudip-329/KIIT-MiTA-website`](https://github.com/Sudip-329/KIIT-MiTA-website) / Kaggle search `KIIT-MiTA`) | ~1.700 ảnh drone độ phân giải cao, 4.100+ box duyệt tay bằng CVAT, YOLO format | `Soldier -> 1`; `Tank / Artillery / M. Rocket Launcher / Radar / Vehicle -> 5` *(kiểm tra mẫu lớp `Vehicle` trước khi map sang `5` hay `4`)*; bỏ `Missile` | **Educational & Research Use Only** (phù hợp đồ án học thuật) |
| 3 | **Soldiers Aerial View** ([Roboflow Universe](https://universe.roboflow.com/tejreddym/soldiers-aerial_view)) | Chuyên biệt nhận diện quân nhân góc nhìn từ trên cao (UAV/aerial), export trực tiếp YOLOv8/11 `.txt` | `soldier -> 1` | Bù trực tiếp thiếu hụt class `soldier` góc UAV |
| 4 | **Military Equipment Detection from Drones** ([Roboflow Universe](https://universe.roboflow.com/drones-dataset-jfgqt/military-equipment-detection-hfrae)) | Trang thiết bị / xe quân sự chụp từ drone, export trực tiếp YOLO `.txt` | Các lớp tăng/thiết giáp/xe quân sự → `5` | Bổ sung đa dạng góc bay nghiêng & cao cho `military_vehicle` |

### Nhóm B — Dataset hỗn hợp lớn (CHỈ lấy subset lọc góc cao / ngụy trang)

| # | Tên Dataset & Link | Quy mô & Đặc điểm | Mapping sang `heretic-6c` | Cảnh báo quan trọng |
| --- | --- | --- | --- | --- |
| 5 | **Military Assets Dataset (12 Classes — YOLOv8)** ([Kaggle](https://www.kaggle.com/datasets/rawsi18/military-assets-dataset-12-classes-yolo8-format)) | ~26.315 ảnh, có riêng lớp **`camouflage_soldier`** (lính ngụy trang) và `military_truck`, `military_tank`, `military_vehicle`, `civilian` | `civilian -> 0`; `soldier, camouflage_soldier -> 1`; `military_tank, military_truck, military_vehicle, military_artillery -> 5`; bỏ `weapon`, `trench`, `aircraft`, `warship` | **Trộn cả ảnh chụp ngang mặt đất!** Chỉ lọc ảnh góc cao/nghiêng hoặc giới hạn **≤15–20% tổng số `soldier` mới** để tránh kéo model lệch khỏi góc UAV |
| 6 | **YOLO Military Dataset (RL4PCD)** ([Roboflow Universe](https://universe.roboflow.com/rl4pcd/yolo-military-s48o9)) | Nhiều nghìn ảnh phòng thủ/quân sự, export YOLO | Lọc chỉ lấy ảnh aerial/drone: `soldier -> 1`, `tank/vehicle -> 5` | Kiểm tra chất lượng nhãn trước khi gộp |
| 7 | **Synthetic UAV (Arma 3)** ([GitHub `AlexandreSajus/Military-Vehicles-Image-Recognition`](https://github.com/AlexandreSajus/Military-Vehicles-Image-Recognition)) | Ảnh mô phỏng UAV độ cao ~100m nhiều điều kiện ánh sáng | `military_vehicle -> 5` | Chỉ dùng phụ trợ nếu vẫn thiếu mẫu xe quân sự ở góc nghiêng |

### Nhóm C — Bổ sung Footage UAV chiến trường thực tế qua Active Learning (kênh `@k2army`, script tự động sẵn có)

Thay vì tách frame và vẽ tay từ đầu, đã viết sẵn script tự động `dataset_prep/extract_and_prelabel_uav.py` (chạy được cả laptop RTX 3050 lẫn máy dev):
- Tự tải video 1080p H.264 vào `assets/k2-<id>.mp4` (đã gitignore sẵn qua `assets/k2-*.mp4`).
- Tách thưa 1 frame / 2.5 giây (`0.4 fps`), bỏ 8s intro/outro, tự lọc **frame mờ** (Laplacian variance) và **frame trùng cảnh** (64-bit dHash), đặt tên có prefix `<clip_tag>_<sec>s_<seq>.jpg` (tránh lỗi trùng tên `0001.jpg` trên Roboflow).
- Chạy `weights/yolo26s-military-6c-1280.pt` (FP16, `imgsz=1280`, `conf=0.20`) sinh sẵn file `.txt` YOLO + ảnh `preview/` + gói `.zip` kéo thẳng vào **CVAT / Roboflow** để người duyệt sửa nhanh (nhanh gấp **5–8 lần** vẽ tay).
- Cờ `--combat-remap-person-to-soldier` *(CHỈ dùng cho clip tiền tuyến thuần quân sự xác nhận 0% dân thường)*: tự động đổi sẵn box dự đoán `person (0) → soldier (1)` trong bộ pre-label giúp giảm 80–90% thao tác đổi nhãn khi duyệt.
- **Lưu ý bắt buộc (đã kiểm chứng thực tế trên clip Donbass `3PbBoEYCQM0`):**
  - Chạy thử trên laptop RTX 3050 FP16 mất **67 giây** cho clip 9:35: lọc còn **131 frame sạch không trùng** (bỏ 30 frame trùng + 63 frame rỗng thừa), thu được **318 box `soldier`** (trong đó **225/318 = 70.8% bị weight cũ đoán nhầm thành `person`** và được `--combat-remap-person-to-soldier` tự chuyển sẵn sang `soldier`!), kèm `14 military_vehicle`, `7 truck`, `2 motorcycle`.
  - Tuy nhiên khi kiểm tra trực tiếp ảnh `preview/`, weight cũ vẫn có ca **bỏ sót xe con dân sự trên đường** và **bắt nhầm bụi cây/xe con ở ngưỡng `0.31` thành `military_vehicle`**. Do đó pre-label **PHẢI qua duyệt/sửa tay** trên CVAT hoặc Roboflow trước khi gộp train — tuyệt đối không train mù trên nhãn tự động thô để tránh khuếch đại lỗi sai.

**Lệnh tách riêng 2 clip Val clip-disjoint (KHÔNG trộn vào train):**
```bash
.venv/bin/python dataset_prep/extract_and_prelabel_uav.py \
  --url "https://youtu.be/nOK7UB2HL9E" \
  --url "https://youtu.be/sMbxRw0x9M0" \
  --combat-remap-person-to-soldier --zip
```

**Danh sách 10 clip mới đề xuất từ `https://www.youtube.com/@k2army` (khác hoàn toàn 5 clip cũ `c5tb`, `cyclops4`, `cyclops5`, `soledar`, `tobrazky`):**

| Vai trò | Video ID | Thời lượng | Nội dung trọng tâm | Class hưởng lợi |
| --- | --- | :---: | --- | --- |
| Train | `3PbBoEYCQM0` | 9:35 | Donbass Soledar–Siversk (đã tải sẵn trên laptop) | `soldier`, `military_vehicle`, `truck` |
| Train | `PcnbFgbgV9c` | 6:56 | DRONE CALL: phát hiện bộ binh ngụy trang | `soldier` (ngụy trang) |
| Train | `IFdSNepZSQE` | 8:33 | Drone bám sát bộ binh di chuyển cự ly gần–trung | `soldier` (rõ dáng) |
| Train | `7uNmFEnP6BY` | 10:51 | Xe tăng, xe tải hậu cần và bộ binh | `soldier`, `truck`, `military_vehicle` |
| Train | `-f4_UBIlOLo` | 8:16 | Bộ binh tấn công bằng xe máy | `soldier`, `motorcycle` |
| Train | `po6eZnJvrVs` | 6:35 | Bộ binh bỏ xe máy & kho hậu cần | `soldier`, `motorcycle`, `truck` |
| Train | `kco4Mws7__k` | 7:56 | Drone truy đuổi bộ binh và xe quân sự | `soldier`, `military_vehicle` |
| Train | `3JS29F4c8sg` | 12:11 | Bộ binh ẩn nấp trong cây cối / nhà cửa | `soldier` (che khuất) |
| **Val (clip-disjoint)** | `nOK7UB2HL9E` | 4:57 | Đánh chặn mũi tiến công hướng Zaporizhzhia | Giữ riêng đo generalization (KHÔNG cho vào train) |
| **Val (clip-disjoint)** | `sMbxRw0x9M0` | 4:44 | Bộ binh di chuyển địa hình mùa đông | Giữ riêng đo generalization (KHÔNG cho vào train) |

**Lệnh chạy trọn gói 1 dòng trên máy dev (tải + tách + lọc mờ/trùng + pre-label + đóng `.zip`):**
```bash
.venv/bin/python dataset_prep/extract_and_prelabel_uav.py \
  --url "https://youtu.be/PcnbFgbgV9c" \
  --url "https://youtu.be/IFdSNepZSQE" \
  --url "https://youtu.be/7uNmFEnP6BY" \
  --url "https://youtu.be/-f4_UBIlOLo" \
  --url "https://youtu.be/po6eZnJvrVs" \
  --url "https://youtu.be/kco4Mws7__k" \
  --url "https://youtu.be/3JS29F4c8sg" \
  --combat-remap-person-to-soldier --zip
```

### Nhóm D — Tận dụng Footage tự quay DJI 30–50m tại khu dân cư Việt Nam (hợp pháp 100%)

Dù không có quân nhân thật, **300–500 frame tự quay bằng đúng chiếc DJI ở độ cao 30–50m, góc gimbal 30°–60°** tại khu dân cư / đường phố / bãi đất trống vẫn **cực kỳ giá trị**:
- **Vai trò 1 — Hard-Negative cho `soldier` và `military_vehicle`:** Dạy model rằng người đi bộ mặc áo tối/đội mũ ở 30–50m là `person` (triệt báo động giả `soldier`), xe tải/xe bán tải/xe công trình là `truck`/`car` (triệt báo động giả `military_vehicle`).
- **Vai trò 2 — Domain Calibration:** Khớp đúng đặc trưng ống kính, nén video, ánh sáng và kích thước pixel thực tế ở trần bay 30–50m của hệ thống.
- Giữ riêng **~20% (1 clip ngắn)** để làm thước đo tỷ lệ báo động giả (`False Positive Rate` của `soldier` trên khu dân cư phải tiến về 0).

---

## 3. Cấu hình Tỷ lệ Pha trộn Dataset (`heretic-6c-v2`)

Mục tiêu: hạ độ lệch `person : soldier` từ **18.4 : 1** xuống còn **~3 : 1 đến 4 : 1**, tăng tỷ trọng thực địa cho `soldier` & `military_vehicle`, nhưng vẫn giữ đủ 6 class để không tụt mAP dân sự.

### 3.1. Điều chỉnh `DOWNSAMPLE` & Repeat trong `dataset_prep/prepare_heretic_6c_dataset.py`

| Class | Hiện tại (`heretic-6c`) | Đề xuất (`heretic-6c-v2`) | Cách làm trong script |
| --- | ---: | ---: | --- |
| `0: person` | 133.663 | **~55.000 – 65.000** | Đổi `DOWNSAMPLE`: thêm `0: 0.45` (giảm nhẹ áp đảo nhưng vẫn đủ rất lớn cho độ chính xác dân thường) |
| `1: soldier` | 7.273 | **~18.000 – 25.000** | Gộp AMAD-5 + KIIT-MiTA + Roboflow Aerial + Active-Learning combat + **repeat ×2** cho ảnh thực địa chất lượng cao (K2 + Donbass mới + AMAD-5) |
| `2: car` | 63.434 | **~55.000 – 63.000** | Giữ `2: 0.15` như cũ |
| `3: motorcycle` | 38.566 | **~35.000 – 38.000** | Giữ nguyên `1.0` |
| `4: truck` | 16.225 | **~18.000 – 22.000** | Giữ nguyên `1.0` + bổ sung `truck` từ footage DJI 30–50m |
| `5: military_vehicle` | 32.801 | **~38.000 – 45.000** | Bổ sung AMAD-5 + KIIT-MiTA + Active-Learning combat; nếu MVRSD quá áp đảo nền sạch thì có thể downsample MVRSD riêng ở mức `0.7` |

### 3.2. Nguyên tắc Replay khi Warm Fine-Tune (chống quên kiến thức cũ)
- **Phương án 1 — Full Balanced Fine-Tune (khuyến nghị trên 4× RTX 5000 Ada):** Dùng toàn bộ `heretic-6c-v2` (đã áp `DOWNSAMPLE = {0: 0.45, 2: 0.15}` + nguồn mới), warm-start từ `weights/yolo26s-military-6c-1280.pt`, chỉ chạy **40 epoch** (thay vì 100 epoch từ đầu).
- **Phương án 2 — Fast Replay Fine-Tune (nhanh nhất, < 1–2 giờ):** Nếu chỉ muốn test nhanh nguồn mới trước, gom **100% ảnh mới** (AMAD-5 + KIIT-MiTA + Active-Learning + DJI 30–50m) + **trộn ngẫu nhiên 25–30% ảnh từ `heretic-6c` cũ (đủ cả 6 class)**, chạy **30 epoch** với `lr0=0.0015`.

---

## 4. Mẹo rút ngắn thời gian & Tham số Warm Fine-Tune trên Máy Dev (`4× RTX 5000 Ada`)

Thay vì train từ đầu `yolo26s.pt` 100 epoch ở `imgsz=1280` (tốn nhiều ngày), **warm fine-tune trực tiếp từ `weights/yolo26s-military-6c-1280.pt`** giữ lại toàn bộ đặc trưng 1280 đã hội tụ, giúp rút thời gian xuống **còn ~2–5 giờ** (35–45 epoch trên 2 GPU `0,2`).

### 4.1. Bảng tham số chuẩn khuyến nghị

| Tham số | Train từ đầu (cũ) | Warm Fine-Tune (đề xuất) | Lý do |
| --- | --- | --- | --- |
| `--base` | `yolo26s.pt` | **`weights/yolo26s-military-6c-1280.pt`** | Khởi tạo ấm từ weight 6c-1280 hiện tại |
| `--imgsz` | `1280` | **`1280`** | Khớp 1:1 độ phân giải inference trên HUD |
| `--epochs` | `100` | **`40`** (kèm `patience=15`) | Đủ hội tụ khi warm-start, tự dừng sớm nếu bão hòa |
| `--batch` | `32` (`0,2`) / `24` (`0`) | **`32`** (`0,2`) / **`24`** (`0`) | Giữ nguyên theo `train_1280_supervisor.sh` |
| `lr0` | `0.01` (mặc định) | **`0.002`** (SGD) hoặc **`0.0005`** (AdamW) | **Quan trọng nhất:** LR quá cao sẽ phá vỡ trọng số cũ và gây catastrophic forgetting |
| `lrf` / `cos_lr` | `0.01` / False | **`0.05` / `True`** | Hạ LR mượt theo đường cosine về cuối |
| `warmup_epochs` | `3.0` | **`3.0`** | Ổn định gradient các epoch đầu khi gặp phân phối mới |
| `mosaic` / `close_mosaic` | `1.0` / `10` | **`0.8` / `12`** | 12 epoch cuối tắt mosaic để khóa biên box & tỷ lệ vật thể thật ở 1280 |
| `copy_paste` | `0.0` | **`0.15`** | **Cực hữu ích:** dán thêm instance `soldier` vào khung hình có `person`/`car`/`truck`, giúp model học trực tiếp ranh giới `soldier ↔ person` |
| `mixup` | `0.0` | **`0.05`** | Nhẹ để chống overfit vào ảnh thực địa ít mẫu |
| `scale` | `0.5` | **`0.6`** | Phủ rộng dải kích thước vật thể từ trần bay 30–50m tới 120m+ |
| `hsv_h / hsv_s / hsv_v` | `0.015 / 0.7 / 0.4` | **`0.015 / 0.6 / 0.4`** | Chống lệ thuộc màu áo tối/ánh nắng |
| `freeze` | `0` | **`0`** (hoặc `10` nếu tập mới rất nhỏ <2.000 ảnh) | Mở toàn bộ backbone khi có >5.000 ảnh mới; khóa 10 layer đầu nếu tập mới nhỏ |

### 4.2. Gợi ý bổ sung CLI flags cho `train/train_military_yolo.py` (tương thích ngược 100%)

Trên máy dev, có thể thêm 6 tham số tùy chọn sau vào `train/train_military_yolo.py` (mặc định giữ nguyên hành vi cũ, chỉ kích hoạt khi truyền cờ):

```python
# Trong argparse:
p.add_argument("--lr0", type=float, default=0.01)
p.add_argument("--lrf", type=float, default=0.01)
p.add_argument("--cos-lr", action="store_true")
p.add_argument("--patience", type=int, default=50)
p.add_argument("--scale", type=float, default=0.5)
p.add_argument("--freeze", type=int, default=0)

# Truyền thêm vào model.train(...):
lr0=args.lr0,
lrf=args.lrf,
cos_lr=args.cos_lr,
patience=args.patience,
scale=args.scale,
freeze=args.freeze if args.freeze > 0 else None,
```

*(Lưu ý nhỏ trong `train/train_military_yolo.py`: nếu `--base` truyền đường dẫn tương đối `weights/yolo26s-military-6c-1280.pt` thì kiểm tra `Path(args.base)` tồn tại trực tiếp trước khi ghép `ROOT / args.base`, vì `ROOT` của file này nằm trong thư mục `train/`.)*

### 4.3. Lệnh chạy mẫu trên máy dev (`GPU 0,2`)

```bash
.venv/bin/python train/train_military_yolo.py \
  --base weights/yolo26s-military-6c-1280.pt \
  --data dataset/heretic-6c-v2/heretic-6c-v2.yaml \
  --epochs 40 --patience 15 \
  --batch 32 --workers 8 --device 0,2 --imgsz 1280 \
  --lr0 0.002 --lrf 0.05 --cos-lr \
  --mosaic 0.8 --close-mosaic 12 --copy-paste 0.15 --mixup 0.05 --scale 0.6 \
  --name yolo26s-military-6c-1280-v2
```

---

## 5. Tiêu chí nghiệm thu (Validation Gate) trước khi thay weight mặc định

So sánh A/B trực tiếp `yolo26s-military-6c-1280-v2.pt` với baseline `yolo26s-military-6c-1280.pt` (`mAP50 = 0.763`, `soldier recall = 0.908`):

1. **Tổng thể & không quên class cũ:** `mAP50` tổng ≥ `0.76` và các class dân sự (`person`, `car`, `motorcycle`, `truck`) không tụt quá `1.5%` mAP50.
2. **Confusion Matrix cải thiện đúng 2 điểm yếu:**
   - Giảm rõ rệt ô nhầm `True=soldier → Pred=person`.
   - Giảm rõ rệt ô nhầm `True=military_vehicle → Pred=soldier` và `Pred=truck`.
3. **Kiểm thử thực địa clip-disjoint (ngoài tập train):**
   - Chạy trên clip Donbass 1080p (`demo_3PbBoEYCQM0_1080p_h264.mp4`): tỷ lệ tag đúng `soldier` & `military_vehicle` tăng rõ rệt, ít nhảy nhãn giữa các frame.
   - Chạy trên clip tự quay DJI 30–50m khu dân cư VN: tỷ lệ báo động giả `soldier` / `military_vehicle` ≈ **0%**.
4. **Hiệu năng laptop (RTX 3050 4 GB VRAM, `--fp16`):** Giữ nguyên tốc độ **30–35 FPS** (vì kiến trúc `yolo26s` + `imgsz=1280` không thay đổi).
