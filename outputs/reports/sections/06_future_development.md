# VI. Future Development

Dựa trên các phát hiện về mặt học thuật và vận hành thực tiễn từ thực nghiệm hiện tại, các hướng phát triển tiếp theo được đề xuất gồm:

## 6.1 Xử lý mất cân bằng lớp cho nhóm tấn công ứng dụng web

Để khắc phục độ phủ thấp trên 3 lớp thiểu số (`Brute Force -Web`: `25,00%`, `SQL Injection`: `27,27%`, `Brute Force -XSS`: `60,00%`), cần triển khai:
- **Gán trọng số lớp theo nghịch đảo tần suất**: Phạt nặng hơn khi phân loại sai các lớp thiểu số ngay trong hàm mục tiêu Gini mà không làm phình kích thước dữ liệu huấn luyện.
- **Tái lấy mẫu có kiểm soát trên tập huấn luyện**: Kết hợp giảm mẫu có chọn lọc (*undersampling*) ở lớp `Benign` (`2,24` triệu mẫu) hoặc sinh mẫu tổng hợp (*SMOTE / ADASYN*) **chỉ áp dụng sau khi đã tách tập kiểm thử** để tránh rò rỉ dữ liệu và nâng cao `Macro F1`.

## 6.2 Chuẩn hóa quy trình kiểm định chéo và tinh gọn không gian đặc trưng

- Áp dụng **kiểm định chéo phân tầng 5 phần (*5-fold Stratified Cross-Validation*)** hoặc tách riêng tập kiểm định (*Validation Set*) để chọn siêu tham số tối ưu theo **Macro F1-score** / **PR-AUC**, giữ tập kiểm thử hoàn toàn độc lập cho bước đánh giá cuối cùng.
- Loại bỏ **10 cột hằng số** hoàn toàn ngay từ bước tiền xử lý (cùng rà soát 2 đặc trưng có độ quan trọng `0,0` là `Active Std` và `Fwd PSH Flags`) nhằm giảm số chiều đặc trưng từ `78` xuống `66–68`, rút ngắn thời gian trích xuất và huấn luyện mà không ảnh hưởng độ chính xác.

## 6.3 Mở rộng mô hình đối chứng

Thử nghiệm và đối sánh công bằng trên cùng tập chia dữ liệu với các thuật toán tăng cường độ dốc (*Gradient Boosting*) chuyên trị dữ liệu bảng mất cân bằng như **XGBoost**, **LightGBM** hoặc **CatBoost** (kết hợp trọng số lớp hoặc hàm mất mát *Focal Loss*), đồng thời mở rộng dải độ sâu và số cây khi chạy kiểm định chéo.

## 6.4 Mở rộng dữ liệu đa ngày và kết hợp thông tin tầng ứng dụng (L7) / CTI

- Mở rộng thực nghiệm sang **toàn bộ 10 ngày thu thập** của CSE-CIC-IDS2018 để bao phủ thêm các nhóm tấn công khác như *DDoS (HOIC, LOIC-UDP)*, *Infiltration*, *SSH-Bruteforce* và *FTP-Bruteforce*, đồng thời gia tăng số lượng mẫu tấn công web.
- Kết hợp đặc trưng thống kê lưu lượng L3/L4 với các nguồn dữ liệu tầng ứng dụng L7 (nhật ký HTTP, độ dài/entropy URI, mã phản hồi web) hoặc dữ liệu tình báo mối đe dọa mạng (**CTI** / danh sách IOC) nhằm khắc phục giới hạn quan sát của thống kê luồng đối với `SQL Injection` và `XSS`.
