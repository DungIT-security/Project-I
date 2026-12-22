# IV. Results

## 4.1 Kết quả khảo sát lưới siêu tham số (Grid Search)

Kết quả thực nghiệm của toàn bộ 9 cấu hình siêu tham số trên tập huấn luyện (2.508.772 mẫu) và tập kiểm thử (627.194 mẫu) được tổng hợp trong bảng sau:

| `max_depth` | `n_estimators` | F1 huấn luyện | Accuracy kiểm thử | Precision kiểm thử | Recall kiểm thử | F1 kiểm thử | Thời gian huấn luyện (giây) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 5 | 0,9353 | 0,9425 | 0,9449 | 0,9425 | 0,9356 | 7,99 |
| 3 | 10 | 0,9341 | 0,9417 | 0,9452 | 0,9417 | 0,9344 | 8,45 |
| 3 | 30 | 0,9362 | 0,9438 | 0,9475 | 0,9438 | 0,9365 | 19,83 |
| 5 | 5 | 0,9984 | 0,9985 | 0,9983 | 0,9985 | 0,9984 | 8,24 |
| 5 | 10 | 0,9980 | 0,9980 | 0,9979 | 0,9980 | 0,9979 | 11,44 |
| 5 | 30 | 0,9981 | 0,9982 | 0,9980 | 0,9982 | 0,9981 | 25,76 |
| **10** | **5** | **0,9996** | **0,9996** | **0,9996** | **0,9996** | **0,9996** | **12,18** |
| 10 | 10 | 0,9995 | 0,9995 | 0,9995 | 0,9995 | 0,9995 | 16,28 |
| 10 | 30 | 0,9995 | 0,9996 | 0,9996 | 0,9996 | 0,9995 | 42,76 |

Cấu hình `max_depth = 10, n_estimators = 5` đạt **Weighted F1 = 0,9996** (giá trị trước làm tròn `0,999617`) và **Accuracy = 0,9996** (`0,999649`) chỉ trong **12,18 giây** huấn luyện — nhanh gấp **3,5 lần** so với cấu hình 30 cây (`42,76 giây`) trong khi đạt hiệu năng tương đương hoặc nhỉnh hơn ở chữ số thập phân thứ tư.

![Heatmap kết quả Grid Search Random Forest](../figures/grid_heatmap_f1_acc.png)

## 4.2 Hiệu năng chi tiết của mô hình tốt nhất trên từng lớp

Đánh giá chi tiết mô hình tối ưu (`max_depth = 10, n_estimators = 5`) trên **627.194 mẫu kiểm thử** cho thấy sự phân hóa rõ rệt giữa nhóm lớp đa số và nhóm lớp thiểu số:

| Lớp nhãn (`Label`) | Precision | Recall | F1-score | Support (mẫu test) |
|---|---:|---:|---:|---:|
| `Benign` | 0,9997 | 0,9998 | 0,9998 | 449.482 |
| `Bot` | 0,9983 | 0,9991 | 0,9987 | 57.238 |
| `DoS attacks-Hulk` | 1,0000 | 1,0000 | 1,0000 | 92.383 |
| `DoS attacks-SlowHTTPTest` | 1,0000 | 1,0000 | 1,0000 | 27.978 |
| `Brute Force -Web` | 1,0000 | 0,2500 | 0,4000 | 72 |
| `Brute Force -XSS` | 1,0000 | 0,6000 | 0,7500 | 30 |
| `SQL Injection` | 1,0000 | 0,2727 | 0,4286 | 11 |
| **Accuracy tổng thể** | — | — | **0,9996** | **627.194** |
| **Macro Avg** | **0,9997** | **0,7317** | **0,7967** | **627.194** |
| **Weighted Avg** | **0,9996** | **0,9996** | **0,9996** | **627.194** |

## 4.3 Phân tích ma trận nhầm lẫn (Confusion Matrix)

Trong tổng số **627.194** mẫu kiểm thử chỉ có **220 mẫu bị dự đoán sai** (tỷ lệ lỗi `0,0351%`), nhưng phân bố lỗi tập trung vào các lớp tấn công web thiểu số:

- **`DoS attacks-Hulk` (92.383 mẫu) & `DoS attacks-SlowHTTPTest` (27.978 mẫu)**: Đạt **100% Recall** (`92.383/92.383` và `27.978/27.978`), không có bất kỳ mẫu nào bị nhầm lẫn.
- **`Benign` (449.482 mẫu)**: Dự đoán đúng **449.386** mẫu (Recall **99,98%**), chỉ có **96** mẫu bị nhận nhầm thành `Bot` (`0,02%`).
- **`Bot` (57.238 mẫu)**: Dự đoán đúng **57.188** mẫu (Recall **99,91%**), có **50** mẫu bị nhận nhầm thành `Benign` (`0,09%`).
- **Nhóm tấn công web thiểu số**:
  - **`Brute Force -Web` (72 mẫu)**: Nhận diện đúng **18** mẫu (**Recall = 25,00%**), còn **54** mẫu (**75,00%**) bị phân loại nhầm thành `Benign`.
  - **`Brute Force -XSS` (30 mẫu)**: Nhận diện đúng **18** mẫu (**Recall = 60,00%**), còn **12** mẫu (**40,00%**) bị phân loại nhầm thành `Benign`.
  - **`SQL Injection` (11 mẫu)**: Nhận diện đúng **3** mẫu (**Recall = 27,27%**), còn **8** mẫu (**72,73%**) bị phân loại nhầm thành `Benign`.

| ![Ma trận nhầm lẫn số lượng](../figures/confusion_matrix_counts.png) | ![Ma trận nhầm lẫn chuẩn hóa](../figures/confusion_matrix_norm.png) |
|---|---|

![So sánh phân bố lớp thực tế và dự đoán](../figures/class_distribution_comparison.png)

## 4.4 Phân tích Top 20 đặc trưng quan trọng nhất

Trong tổng số 78 đặc trưng có **66 đặc trưng đóng góp giá trị khác 0** và **12 đặc trưng có độ quan trọng bằng `0,0`** (gồm **10 cột hằng số** hoàn toàn trên 3 ngày thu thập như `Bwd PSH Flags`, `Fwd URG Flags`, `Bwd Byts/b Avg`, `CWE Flag Count`, cùng 2 đặc trưng không được chọn tách nút là `Active Std` và `Fwd PSH Flags`). Top 20 đặc trưng dẫn đầu chiếm tới **91,62%** tổng điểm quan trọng của toàn mô hình:

| Hạng | Tên đặc trưng (`Feature`) | Importance (Gini) | Nhóm thông tin mạng |
|---:|---|---:|---|
| 1 | `Init Fwd Win Byts` | 0,1105 | Kích thước cửa sổ TCP khởi tạo chiều đi |
| 2 | `Pkt Len Var` | 0,1047 | Phương sai độ dài gói tin trong luồng |
| 3 | `Fwd Header Len` | 0,0690 | Tổng kích thước header các gói chiều đi |
| 4 | `Fwd Seg Size Min` | 0,0615 | Kích thước phân đoạn tối thiểu chiều đi |
| 5 | `Dst Port` | 0,0573 | Cổng dịch vụ đích (HTTP 80/443, v.v.) |
| 6 | `Fwd Pkts/s` | 0,0554 | Tốc độ gói tin chiều đi mỗi giây |
| 7 | `Flow IAT Max` | 0,0491 | Khoảng thời gian giữa 2 gói lớn nhất trong luồng |
| 8 | `Fwd IAT Tot` | 0,0440 | Tổng thời gian giãn cách giữa các gói chiều đi |
| 9 | `Flow IAT Min` | 0,0427 | Khoảng thời gian giữa 2 gói nhỏ nhất trên toàn luồng (2 chiều) |
| 10 | `TotLen Fwd Pkts` | 0,0404 | Tổng dung lượng gói chiều đi |
| 11 | `Flow Byts/s` | 0,0404 | Tốc độ truyền dữ liệu byte/giây của luồng |
| 12 | `Tot Fwd Pkts` | 0,0333 | Tổng số gói tin chiều đi |
| 13 | `PSH Flag Cnt` | 0,0319 | Số lượng cờ TCP PSH (đẩy dữ liệu) |
| 14 | `TotLen Bwd Pkts` | 0,0305 | Tổng dung lượng gói chiều về |
| 15 | `Fwd IAT Mean` | 0,0283 | Thời gian giãn cách trung bình chiều đi |
| 16 | `Bwd Seg Size Avg` | 0,0280 | Kích thước phân đoạn trung bình chiều về |
| 17 | `Fwd IAT Min` | 0,0275 | Thời gian giãn cách nhỏ nhất giữa 2 gói riêng chiều đi |
| 18 | `Fwd Pkt Len Max` | 0,0228 | Độ dài gói lớn nhất chiều đi |
| 19 | `Pkt Len Mean` | 0,0216 | Độ dài trung bình của gói tin |
| 20 | `Down/Up Ratio` | 0,0172 | Tỷ lệ lưu lượng tải xuống / tải lên |

![Top 20 đặc trưng quan trọng nhất](../figures/top20_feature_importances.png)

## 4.5 Phân tích ý nghĩa kết quả

### 4.5.1 Ý nghĩa về mặt học thuật

Sự đối lập giữa **Weighted F1 = 0,9996** và **Macro F1 = 0,7967** (`Macro Recall = 0,7317`) phản ánh trực tiếp thiên lệch của tiêu chí tách nút Gini trước tỷ lệ mất cân bằng **42.404:1** giữa `Benign` (`2.247.407` mẫu) và `SQL Injection` (`53` mẫu), khiến `40%–75%` mẫu tấn công web thiểu số bị hấp thụ về nhãn `Benign`. Về độ nhạy siêu tham số, bước nhảy `Weighted F1` từ **0,9356** (`max_depth = 3`) lên **0,9984** (`max_depth = 5`) và bão hòa ở **0,9996** (`max_depth = 10`), trong khi tăng `n_estimators` từ `5` lên `30` không cải thiện hiệu năng nhưng kéo dài thời gian huấn luyện từ **12,18 giây** lên **42,76 giây**, cho thấy dấu hiệu lưu lượng mạng có cấu trúc phân nhánh điều kiện theo tầng. Ngoài ra, 78 đặc trưng thống kê tầng giao vận (L3/L4) phân tách rất tốt `DoS` và `Bot` (`99,91%–100%` Recall) nhưng khó tách biệt các tấn công tầng ứng dụng (L7) mang payload độc hại trong HTTP/HTTPS.

### 4.5.2 Ý nghĩa về mặt áp dụng thực tế

Với cấu hình gọn nhẹ (`max_depth = 10, n_estimators = 5`, huấn luyện `12,18` giây), mỗi luồng suy luận chỉ tốn tối đa `50` phép so sánh ngưỡng đơn giản, phù hợp làm cảm biến lọc tuyến đầu thông lượng cao cho `DoS` và `Botnet`. Trên góc độ vận hành SOC, **Precision = 1,0000** trên các lớp tấn công web và DoS giúp giảm thiểu báo động giả (*Alert Fatigue*), song mức **Recall = 0,25–0,60** ở tấn công web khẳng định IDS tầng luồng bắt buộc phải kết hợp cùng tường lửa ứng dụng web (WAF) và phân tích HTTP payload theo kiến trúc phòng thủ chiều sâu. Đồng thời, loại bỏ **12 đặc trưng có độ quan trọng `0,0`** (trong đó có `10` cột hằng số) và ưu tiên **Top 20 đặc trưng cốt lõi** (chiếm **91,62%** tổng đóng góp) giúp tối ưu đáng kể tài nguyên trích xuất dữ liệu cảm biến mạng và lưu trữ SIEM.
