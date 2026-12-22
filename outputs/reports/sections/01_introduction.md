# I. Introduction

## 1.1 Bối cảnh và vấn đề an ninh mạng

Sự mở rộng nhanh chóng của hạ tầng điện toán đám mây, dịch vụ web và hệ thống mạng doanh nghiệp đã kéo theo sự gia tăng cả về quy mô lẫn mức độ tinh vi của các cuộc tấn công mạng. Trong các hệ thống giám sát và phân tích mối đe dọa mạng (*Cyber Threat Intelligence — CTI*), dữ liệu lưu lượng mạng ở cấp độ luồng (*network flow*) chứa lượng thông tin lớn được ghi nhận liên tục từ nhiều giao thức và dịch vụ khác nhau. Tuy nhiên, các hệ thống phát hiện xâm nhập truyền thống dựa trên tập luật tĩnh hoặc chữ ký (*signature-based IDS*) gặp nhiều hạn chế khi lưu lượng thay đổi cấu trúc, lưu lượng bình thường (*Benign*) chiếm tỷ trọng áp đảo, hoặc xuất hiện đa dạng hình thái tấn công từ từ chối dịch vụ (*DoS*), mạng botnet (*Bot*) đến tấn công ứng dụng web (*Brute Force -Web*, *Brute Force -XSS*, *SQL Injection*).

Do đó, việc ứng dụng học máy (*Machine Learning*) để tự động phân tích các đặc trưng thống kê lưu lượng mạng và phân loại mối đe dọa trở thành một hướng tiếp cận thiết thực [1]. Báo cáo này trình bày nghiên cứu và đánh giá thực nghiệm một hệ thống phân loại đa lớp dựa trên **Random Forest Classifier** đối với tập dữ liệu lưu lượng mạng **CSE-CIC-IDS2018**, đồng thời phân tích sâu ý nghĩa học thuật và giá trị vận hành thực tế tại trung tâm điều hành an ninh mạng (SOC).

## 1.2 Phát biểu bài toán

Bài toán được đặt ra là **phân loại đa lớp có giám sát** (*multi-class classification*) trên dữ liệu lưu lượng mạng dạng bảng được trích xuất bởi công cụ **CICFlowMeter** từ bộ dữ liệu **CSE-CIC-IDS2018** [2].

Cho một vector đặc trưng đầu vào $\mathbf{x}_i \in \mathbb{R}^{78}$ biểu diễn các thống kê của một luồng mạng (bao gồm cổng đích, giao thức, thời lượng luồng, kích thước cửa sổ TCP khởi tạo, thống kê kích thước gói tin và tốc độ truyền tải), mô hình cần ánh xạ:

$$f: \mathbf{x}_i \rightarrow \hat{y}_i \in \{0, 1, 2, 3, 4, 5, 6\}$$

tương ứng với 7 lớp lưu lượng được khảo sát trên 3 ngày thu thập (`02/03/2018`, `16/02/2018`, `23/02/2018`): `Benign`, `Bot`, `Brute Force -Web`, `Brute Force -XSS`, `DoS attacks-Hulk`, `DoS attacks-SlowHTTPTest`, và `SQL Injection`. Thách thức trọng tâm của bài toán nằm ở quy mô dữ liệu lớn (hơn 3,14 triệu bản ghi thô chứa nhiễu định dạng, giá trị vô cực và khuyết thiếu) kết hợp với **sự mất cân bằng lớp cực đoan**, khi lớp `Benign` chiếm tới 71,67% sau làm sạch trong khi các lớp tấn công web như `SQL Injection` chỉ có 53 mẫu (0,0017%).

## 1.3 Tóm tắt hướng tiếp cận

Hệ thống đề xuất được tổ chức thành một quy trình xử lý và đánh giá khép kín gồm hai pha chính (Hình 1):

1. **Làm sạch và chuẩn hóa dữ liệu lưu lượng**: Hợp nhất dữ liệu từ 3 ngày thu thập, loại bỏ bản ghi tiêu đề lặp bị lẫn trong dữ liệu, quy đổi toàn bộ giá trị vô cực sang khuyết thiếu, kiểm soát ngưỡng thiếu dữ liệu ở mức 11,78% [1] kết hợp loại bỏ bản ghi khuyết thiếu, loại bỏ trường dấu thời gian nhằm tránh rò rỉ thông tin thời điểm thu thập, và mã hóa nhãn phân loại sang dạng số nguyên từ 0 đến 6. Tập dữ liệu hoàn chỉnh gồm **3.135.966 mẫu × 78 đặc trưng số**.
2. **Huấn luyện và đánh giá Random Forest Classifier**: Chia tập dữ liệu theo tỷ lệ 80:20 có phân tầng để bảo toàn tỷ lệ các lớp hiếm, tìm kiếm lưới siêu tham số trên độ sâu tối đa (`max_depth` $\in \{3, 5, 10\}$) và số lượng cây (`n_estimators` $\in \{5, 10, 30\}$), sau đó đánh giá toàn diện bằng các chỉ số tổng hợp, ma trận nhầm lẫn từng lớp và mức độ đóng góp đặc trưng theo tiêu chí Gini.

![Tổng quan quy trình xử lý dữ liệu và huấn luyện Random Forest Classifier trên CSE-CIC-IDS2018](../figures/training_pipeline.png)
