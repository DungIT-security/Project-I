# II. Research Design

## 2.1 Tổng quan về Dataset CSE-CIC-IDS2018

### 2.1.1 Nguồn gốc và cấu trúc 3 tập dữ liệu theo ngày

Nghiên cứu sử dụng 3 tập dữ liệu lưu lượng mạng dạng bảng thuộc bộ chuẩn **CSE-CIC-IDS2018** [2], được trích xuất từ lưu lượng mạng bằng công cụ CICFlowMeter với **80 cột chung** (gồm 78 đặc trưng lưu lượng số, 1 trường dấu thời gian và 1 cột nhãn mục tiêu):

| STT | Tập dữ liệu theo ngày thu thập | Dung lượng (bytes) | Số dòng thô | Số cột | Các nhãn có trong tập dữ liệu (trước làm sạch) |
|---|---|---:|---:|---:|---|
| 1 | `Friday-02-03-2018_TrafficForML_CICFlowMeter.csv` | 352.368.373 | 1.048.575 | 80 | `Benign` (762.384), `Bot` (286.191) |
| 2 | `Friday-16-02-2018_TrafficForML_CICFlowMeter.csv` | 333.723.605 | 1.048.575 | 80 | `DoS attacks-Hulk` (461.912), `Benign` (446.772), `DoS attacks-SlowHTTPTest` (139.890), `Label` (1 dòng tiêu đề lặp) |
| 3 | `Friday-23-02-2018_TrafficForML_CICFlowMeter.csv` | 382.840.456 | 1.048.575 | 80 | `Benign` (1.048.009), `Brute Force -Web` (362), `Brute Force -XSS` (151), `SQL Injection` (53) |
| **Tổng** | **3 tập dữ liệu hợp nhất** | **1.068.932.434** | **3.145.725** | **80** | **7 lớp nhãn hợp lệ + 1 dòng tiêu đề lặp** |

### 2.1.2 Vấn đề chất lượng dữ liệu và biến động kích thước qua làm sạch

Khảo sát thống kê trên dữ liệu thô ghi nhận 4 vấn đề cốt lõi chi phối thiết kế tiền xử lý:

1. **Dòng tiêu đề lặp lẫn trong dữ liệu (*embedded header*)**: Tập ngày `16/02/2018` chứa **1 dòng tiêu đề lặp** nằm lẫn trong phần bản ghi. Nếu không loại bỏ trước khi hợp nhất, toàn bộ 80 cột của tập này bị đọc thành kiểu chuỗi, gây xung đột kiểu dữ liệu khi ghép với hai ngày còn lại.
2. **Giá trị vô cực và khuyết thiếu**: Do thời lượng luồng bằng 0 phát sinh phép chia cho 0 khi tính tốc độ truyền tải, dữ liệu thô xuất hiện **13.204 ô vô cực (`inf`/`-inf`)** tập trung tại các cột tốc độ luồng cùng **6.312 ô khuyết thiếu ban đầu** ở chỉ số tốc độ byte (`Flow Byts/s`). Sau khi quy đổi toàn bộ giá trị vô cực về khuyết thiếu, tổng số ô thiếu là **19.516 ô**, phân bố đúng trên 2 đặc trưng: `Flow Byts/s` (**9.758 ô**, chiếm **0,31%**) và `Flow Pkts/s` (**9.758 ô**, chiếm **0,31%**).
3. **Biến động số dòng và cấu trúc cột trước/sau làm sạch**:
   - **Dữ liệu thô ban đầu**: 3.145.725 dòng × 80 cột (78 đặc trưng số + 1 trường thời gian + 1 nhãn phân loại).
   - **Sau hợp nhất & xóa dòng tiêu đề lặp**: 3.145.724 dòng × 80 cột.
   - **Sau lọc bản ghi khuyết thiếu**: 3.135.966 dòng × 80 cột (loại bỏ 9.758 bản ghi chứa giá trị thiếu; toàn bộ 9.758 bản ghi này đều thuộc lớp `Benign`).
   - **Sau loại bỏ dấu thời gian & mã hóa nhãn**: 3.135.966 dòng × 80 cột gồm đúng **78 đặc trưng số** (41 đặc trưng kiểu số nguyên và 37 đặc trưng kiểu số thực), giữ nguyên nhãn gốc để đối chiếu và bổ sung 1 cột nhãn đã mã hóa số nguyên (`0`–`6`).
4. **Mất cân bằng lớp cực đoan (*extreme class imbalance*)**: Lưu lượng bình thường (`Benign`) chiếm hơn 71% tổng số luồng, trong khi cả ba loại tấn công ứng dụng web cộng lại chỉ có 566 mẫu (chưa tới 0,02% dữ liệu).

| Mã nhãn | Nhãn (`Label`) | Số mẫu trước lọc khuyết thiếu | Số mẫu sau làm sạch | Tỷ lệ sau làm sạch (%) |
|---:|---|---:|---:|---:|
| 0 | `Benign` | 2.257.165 | 2.247.407 | 71,6655% |
| 1 | `Bot` | 286.191 | 286.191 | 9,1261% |
| 2 | `Brute Force -Web` | 362 | 362 | 0,0115% |
| 3 | `Brute Force -XSS` | 151 | 151 | 0,0048% |
| 4 | `DoS attacks-Hulk` | 461.912 | 461.912 | 14,7295% |
| 5 | `DoS attacks-SlowHTTPTest` | 139.890 | 139.890 | 4,4608% |
| 6 | `SQL Injection` | 53 | 53 | 0,0017% |
| **Tổng** | **7 lớp** | **3.145.724** | **3.135.966** | **100,0000%** |

![Xem trước mẫu dữ liệu và phân bố 7 lớp nhãn thực tế](../figures/dataset_preview.png)

## 2.2 Các lựa chọn thiết kế tiền xử lý và chia tập dữ liệu

Thay vì xử lý rời rạc từng tệp, quy trình thiết kế thống nhất các nguyên tắc tiền xử lý nhằm đảm bảo tính nhất quán kiểu dữ liệu và chống rò rỉ thông tin (*data leakage*):

1. **Đồng bộ lược đồ và làm sạch nhiễu kiểu dữ liệu**: Lấy giao tập cột chung giữa các ngày thu thập (80 cột), loại bỏ các dòng có nhãn rỗng hoặc lặp tiêu đề, đồng thời ép kiểu toàn bộ đặc trưng lưu lượng về dạng số trước khi chuyển đổi các giá trị vô cực (`inf`/`-inf`) sang khuyết thiếu (`NaN`).
2. **Kiểm soát khuyết thiếu theo ngưỡng 11,78%**: Thống kê tỷ lệ khuyết thiếu theo từng cột và áp dụng ngưỡng loại cột **11,78%** [1]. Vì hai cột chứa giá trị thiếu đều chỉ ở mức **0,31%** (rất nhỏ so với ngưỡng), toàn bộ 78 đặc trưng lưu lượng được giữ nguyên; chỉ loại bỏ trực tiếp 9.758 bản ghi chứa giá trị thiếu để bảo toàn tính toàn vẹn số liệu.
3. **Loại bỏ trường thời gian và mã hóa nhãn**: Trường dấu thời gian (`Timestamp`) được loại bỏ hoàn toàn trước khi huấn luyện vì mỗi ngày thu thập tương ứng với một kịch bản tấn công riêng biệt; nếu giữ lại, mô hình sẽ học thuộc khung thời gian thu thập thay vì học hành vi mạng thực chất. Nhãn mục tiêu dạng chuỗi được ánh xạ sang số nguyên liên tục từ `0` đến `6` theo thứ tự chữ cái.
4. **Phân chia tập dữ liệu có phân tầng**: Dữ liệu sạch (`3.135.966` mẫu) được tách theo tỷ lệ **80:20** với kỹ thuật lấy mẫu phân tầng theo nhãn mục tiêu và hạt giống ngẫu nhiên cố định, tạo thành **2.508.772 mẫu huấn luyện** và **627.194 mẫu kiểm thử**. Cách chia này đảm bảo ngay cả lớp hiếm nhất là `SQL Injection` (53 mẫu) vẫn hiện diện đúng tỷ lệ ở cả hai tập (42 mẫu huấn luyện, 11 mẫu kiểm thử).
