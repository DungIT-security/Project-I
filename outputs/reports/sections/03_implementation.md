# III. Implementation

## 3.1 Lý do lựa chọn mô hình huấn luyện (Random Forest Classifier)

Trong bài toán phân loại lưu lượng mạng CSE-CIC-IDS2018, mô hình **Random Forest Classifier** [3] (thuộc nhóm học kết hợp *Ensemble Learning — Bagging*) được lựa chọn làm bộ phân loại cốt lõi dựa trên 5 cơ sở kỹ thuật:

1. **Xử lý hiệu quả dữ liệu bảng nhiều đặc trưng số và biên phân tách phi tuyến**: Dữ liệu sau tiền xử lý gồm 78 đặc trưng thống kê lưu lượng (thời lượng luồng, phương sai độ dài gói, cờ TCP, kích thước cửa sổ khởi tạo, tốc độ gói/byte) với nhiều ngưỡng phân tách phi tuyến giữa lưu lượng `Benign` và từng loại tấn công (`Bot`, `DoS`, `Brute Force`, `SQL Injection`). Các cây quyết định trong rừng ngẫu nhiên cho phép phân hoạch trực tiếp không gian đặc trưng theo các ngưỡng này.
2. **Giảm phương sai và chống quá khớp nhờ Bagging & chọn đặc trưng ngẫu nhiên**: Thay vì dùng một cây quyết định đơn lẻ dễ học vẹt nhiễu, Random Forest huấn luyện đồng thời $N$ cây trên các tập mẫu lấy ngẫu nhiên có hoàn lại (*bootstrap samples*), đồng thời tại mỗi nút tách chỉ xét ngẫu nhiên khoảng $\sqrt{78} \approx 8$ đặc trưng. Cơ chế bỏ phiếu đa số (*majority voting*) giúp mô hình ổn định và tổng quát hóa tốt trên hơn 3,13 triệu mẫu.
3. **Không nhạy cảm với chênh lệch thang đo (scale) của đặc trưng**: Biên độ giữa các cột CICFlowMeter chênh lệch rất lớn (từ cờ nhị phân `0/1` đến thời lượng luồng hàng chục triệu micro-giây hoặc phương sai độ dài gói hàng trăm nghìn). Khác với SVM, KNN hay mạng nơ-ron đòi hỏi chuẩn hóa thang đo, cây quyết định chỉ dựa trên thứ tự giá trị để tách nút nên miễn nhiễm với độ lệch thang đo.
4. **Khả năng diễn giải trực tiếp qua độ quan trọng Gini**: Mô hình cung cấp trực tiếp chỉ số giảm độ bất thuần khiết trung bình (*Mean Decrease in Impurity — Gini Importance*) cho từng đặc trưng, giúp nhận diện các chỉ báo mạng mang tính quyết định.
5. **Tốc độ huấn luyện song song và cân bằng chi phí — độ chính xác trên dữ liệu lớn**: Khả năng xây dựng các cây độc lập theo đa luồng giúp rút ngắn đáng kể thời gian huấn luyện trên hơn 2,5 triệu bản ghi mà vẫn duy trì độ chính xác rất cao [1].

![Kiến trúc bên trong mô hình Random Forest Classifier](../figures/model_pipeline.png)

## 3.2 Thiết lập tìm kiếm lưới siêu tham số và tiêu chí đánh giá

Để khảo sát sự cân bằng giữa năng lực biểu diễn, nguy cơ quá khớp và chi phí tính toán, thực nghiệm triển khai tìm kiếm lưới (*Grid Search*) trên 2 siêu tham số chính với hạt giống ngẫu nhiên cố định nhằm đảm bảo tính tái lập:

- **Độ sâu tối đa của cây (`max_depth`)**: $\in \{3, 5, 10\}$
- **Số lượng cây trong rừng (`n_estimators`)**: $\in \{5, 10, 30\}$

Tổng cộng **9 cấu hình** được huấn luyện trên tập huấn luyện (`2.508.772` mẫu) và đánh giá trên tập kiểm thử độc lập (`627.194` mẫu). Cấu hình tối ưu được chọn dựa trên chỉ số **Weighted F1-score** cao nhất trên tập kiểm thử, kết hợp theo dõi đồng thời:
- Các chỉ số tổng hợp: `Accuracy`, `Weighted Precision`, `Weighted Recall`, `Weighted F1-score`, `Macro Avg` và thời gian huấn luyện (giây).
- Đánh giá chi tiết từng lớp: Bảng phân loại chi tiết và ma trận nhầm lẫn cả theo số lượng tuyệt đối lẫn tỷ lệ chuẩn hóa theo hàng (*Recall* từng lớp).
- Phân tích đóng góp đặc trưng theo thứ tự giảm dần của điểm Gini Importance.
