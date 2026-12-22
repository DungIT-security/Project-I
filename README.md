# Phân Loại Mối Đe Dọa Mạng Trên Dữ Liệu Lưu Lượng CSE-CIC-IDS2018 Bằng Random Forest Classifier

Hệ thống phân loại đa lớp lưu lượng mạng có giám sát (Multi-class Network Intrusion Detection) trên bộ dữ liệu chuẩn **CSE-CIC-IDS2018**, kết hợp quy trình tiền xử lý dữ liệu quy mô lớn (>3,14 triệu luồng), tìm kiếm lưới siêu tham số cho mô hình **Random Forest Classifier**, và phân tích chuyên sâu dưới cả hai góc nhìn **học thuật** lẫn **vận hành trung tâm điều hành an ninh mạng (SOC)**.

---

## 1. Tổng Quan Bài Toán & Dữ Liệu

### 1.1 Phát biểu bài toán
Cho vector đặc trưng đầu vào $x_i \in \mathbb{R}^{78}$ biểu diễn các thống kê luồng mạng (network flow) được trích xuất bởi công cụ **CICFlowMeter**, mô hình ánh xạ:

$$f: x_i \rightarrow \hat{y}_i \in \{0, 1, 2, 3, 4, 5, 6\}$$

tương ứng với **7 lớp lưu lượng** thu thập trong 3 ngày (`02/03/2018`, `16/02/2018`, `23/02/2018`) từ kho dữ liệu công khai AWS S3 (`s3://cse-cic-ids2018`).

### 1.2 Quy mô và đặc điểm bộ dữ liệu
* **Dữ liệu thô ban đầu:** `3.145.725` bản ghi $\times$ `80` cột (~`1,07 GB` trên 3 tệp CSV).
* **Quy trình làm sạch:**
  1. Hợp nhất 3 tệp theo ngày và loại bỏ `1` dòng tiêu đề lặp bị lẫn trong dữ liệu ngày `16/02/2018`.
  2. Quy đổi `13.204` ô vô cực (`inf`/`-inf` phát sinh do phép chia cho thời lượng luồng bằng `0`) sang giá trị khuyết thiếu (`NaN`).
  3. Kiểm soát ngưỡng khuyết thiếu cột ở mức `11,78%` (bảo toàn toàn bộ `78` đặc trưng số do tỷ lệ thiếu chỉ đạt `0,31%` ở `Flow Byts/s` và `Flow Pkts/s`), sau đó loại bỏ `9.758` bản ghi chứa giá trị thiếu.
  4. Loại bỏ cột `Timestamp` để chống rò rỉ thông tin thời điểm thu thập và mã hóa nhãn mục tiêu sang số nguyên `0..6`.
* **Tập dữ liệu sạch hoàn chỉnh:** `3.135.966` mẫu $\times$ `78` đặc trưng số (`41` nguyên, `37` thực), chia phân tầng **80:20** (`seed=42`) thành `2.508.772` mẫu huấn luyện và `627.194` mẫu kiểm thử.

| Mã nhãn | Nhãn (Label) | Số mẫu sạch | Tỷ lệ (%) | Số mẫu Test (20%) |
| :---: | :--- | ---: | ---: | ---: |
| `0` | `Benign` | 2.247.407 | 71,6655% | 449.482 |
| `1` | `Bot` | 286.191 | 9,1261% | 57.238 |
| `2` | `Brute Force -Web` | 362 | 0,0115% | 72 |
| `3` | `Brute Force -XSS` | 151 | 0,0048% | 30 |
| `4` | `DoS attacks-Hulk` | 461.912 | 14,7295% | 92.383 |
| `5` | `DoS attacks-SlowHTTPTest` | 139.890 | 4,4608% | 27.978 |
| `6` | `SQL Injection` | 53 | 0,0017% | 11 |
| **Tổng** | **7 lớp** | **3.135.966** | **100,0000%** | **627.194** |

> **Lưu ý chất lượng dữ liệu:** Dữ liệu tồn tại mức mất cân bằng lớp cực đoan (`42.404:1` giữa `Benign` và `SQL Injection`) cùng `819.459` vector đặc trưng trùng lặp hoàn toàn (`26,13%` tập sạch, tập trung chủ yếu ở các luồng tấn công tự động `DoS` và `Bot`).

---

## 2. Kết Quả Thực Nghiệm Chính

Khảo sát lưới siêu tham số trên `max_depth` $\in \{3, 5, 10\}$ và `n_estimators` $\in \{5, 10, 30\}$ (`criterion="gini"`, `random_state=42`):

* **Cấu hình tối ưu:** `max_depth = 10`, `n_estimators = 5`
  * **Accuracy (Test):** `0,9996` (`0,999649`)
  * **Weighted F1 (Test):** `0,9996` (`0,999617`)
  * **Macro Precision / Recall / F1:** `0,9997` / `0,7317` / `0,7967`
  * **Thời gian huấn luyện:** `12,18 giây` (nhanh gấp ~3,5 lần cấu hình 30 cây).

### Hiệu năng chi tiết theo từng lớp (Tập kiểm thử: 627.194 mẫu)

| Lớp nhãn (Label) | Precision | Recall | F1-score | Support |
| :--- | :---: | :---: | :---: | ---: |
| `Benign` | 0,9997 | 0,9998 | 0,9998 | 449.482 |
| `Bot` | 0,9983 | 0,9991 | 0,9987 | 57.238 |
| `DoS attacks-Hulk` | 1,0000 | 1,0000 | 1,0000 | 92.383 |
| `DoS attacks-SlowHTTPTest` | 1,0000 | 1,0000 | 1,0000 | 27.978 |
| `Brute Force -Web` | 1,0000 | 0,2500 | 0,4000 | 72 |
| `Brute Force -XSS` | 1,0000 | 0,6000 | 0,7500 | 30 |
| `SQL Injection` | 1,0000 | 0,2727 | 0,4286 | 11 |

### Top đặc trưng quan trọng nhất (Gini Importance)
Top 20 đặc trưng dẫn đầu đóng góp tới **91,62%** tổng điểm quan trọng của mô hình, nổi bật là:
1. `Init Fwd Win Byts` (`0,1105`) — Kích thước cửa sổ TCP khởi tạo chiều đi
2. `Pkt Len Var` (`0,1047`) — Phương sai độ dài gói tin trong luồng
3. `Fwd Header Len` (`0,0690`) — Tổng kích thước header các gói chiều đi
4. `Fwd Seg Size Min` (`0,0615`) — Kích thước phân đoạn tối thiểu chiều đi
5. `Dst Port` (`0,0573`) — Cổng dịch vụ đích

---

## 3. Thảo Luận & Hàm Ý Triển Khai SOC

* **Ảo giác chỉ số Weighted vs. Macro:** `Weighted F1 = 0,9996` bị chi phối bởi 4 lớp đa số (`99,98%` dữ liệu), che khuất tỷ lệ bỏ sót `40%–75%` ở nhóm tấn công ứng dụng web (`Macro F1 = 0,7967`).
* **Giới hạn tầng giao vận ($L3/L4$) vs. Tầng ứng dụng ($L7$):** Thống kê luồng của CICFlowMeter tách biệt hoàn hảo các cuộc tấn công làm biến dạng nhịp độ gói tin (`DoS`, `Bot`), nhưng không đọc được payload HTTP của `SQL Injection` hay `XSS`.
* **Kiến trúc phòng thủ chiều sâu tại SOC:** Mô hình gọn nhẹ (`5` cây, độ sâu `10`, tối đa `50` phép so sánh/luồng) có `Precision = 1,0000` trên nhóm tấn công web/DoS giúp hạn chế **Alert Fatigue**, rất phù hợp làm **bộ lọc tuyến đầu (inline IDS)** chặn nhanh DoS/Botnet, nhưng bắt buộc phải kết hợp cùng **WAF** và hệ thống phân tích log HTTP ($L7$).
* **Hạn chế & Hướng cải thiện:** Khử trùng lặp luồng hoặc đánh giá *Leave-One-Day-Out* để chống rò rỉ mẫu lặp; dùng `StratifiedKFold` chọn siêu tham số theo `Macro F1` / `PR-AUC`; áp dụng `class_weight="balanced"` hoặc tái lấy mẫu có kiểm soát trên tập huấn luyện; loại bỏ `10` cột hằng số và đối sánh thêm với `XGBoost`/`LightGBM`.

---

## 4. Cấu Trúc Thư Mục Dự Án

```text
├── data/
│   └── raw/cse_cic_ids2018/         # 3 tệp CSV thô từ AWS S3 (quản lý qua Git LFS)
├── src/
│   ├── 01_download_aws.py           # Tải dữ liệu CSE-CIC-IDS2018 từ AWS S3
│   ├── 02_preprocess/               # Pipeline hợp nhất, làm sạch inf/NaN, lọc null và mã hóa
│   ├── 03_model/model.py            # Huấn luyện & Grid Search Random Forest Classifier
│   ├── 03_train_rf.py               # Script điều phối huấn luyện mô hình
│   ├── 04_evaluate.py               # Đánh giá chi tiết, ma trận nhầm lẫn & feature importance
│   └── 04_generate_report_assets.py # Sinh bảng CSV và biểu đồ PNG cho báo cáo
├── scripts/
│   └── package_overleaf_zip.py      # Đóng gói nguồn LaTeX chuẩn Overleaf
├── outputs/
│   ├── models/                      # Mô hình tối ưu (.joblib) & kết quả Grid Search (.csv)
│   ├── preprocessing/               # Thống kê cột chung, tóm tắt khuyết thiếu & ánh xạ nhãn
│   └── reports/                     # Các section LaTeX/Markdown, bảng số liệu & biểu đồ
├── main.tex                         # Tệp nguồn báo cáo LaTeX chính
├── main.pdf                         # Bản PDF báo cáo hoàn chỉnh
├── requirements.txt                 # Danh sách thư viện Python cần thiết
└── README.md
```

---

## 5. Hướng Dẫn Cài Đặt & Tái Lập Thực Nghiệm

### 5.1 Cài đặt môi trường
```bash
git lfs install
git clone https://github.com/DungIT-security/Project-I.git
cd Project-I

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 5.2 Chạy quy trình xử lý, huấn luyện và đánh giá
```bash
# 1. Tải dữ liệu (nếu chưa kéo qua Git LFS)
python src/01_download_aws.py

# 2. Chạy các bước tiền xử lý trong src/02_preprocess/
# (Hợp nhất CSV -> Làm sạch inf/NaN -> Lọc bản ghi thiếu -> Mã hóa nhãn)

# 3. Huấn luyện Grid Search & đánh giá mô hình Random Forest
python src/03_train_rf.py
python src/04_evaluate.py
python src/04_generate_report_assets.py
```

---

## 6. Tài Liệu Tham Khảo

1. **CSE & CIC (2018)**, *A Realistic Cyber Defense Dataset (CSE-CIC-IDS2018)*, AWS Open Data Registry (`s3://cse-cic-ids2018`).
2. **L. Breiman (2001)**, *Random Forests*, Machine Learning, Vol. 45, No. 1, pp. 5–32.
3. **Asad Hasan (2024)**, *Application of Machine Learning on Cyber Threat Intelligence Data*, Master's Thesis.
