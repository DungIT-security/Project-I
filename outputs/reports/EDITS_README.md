# Nhật Ký Chỉnh Sửa Mã Nguồn & Cấu Hình Pipeline (`EDITS_README.md`)

Tài liệu này chỉ ghi nhận các chỉnh sửa, sửa lỗi và chuẩn hóa được thực hiện trực tiếp trên mã nguồn, cấu hình và pipeline hiện có của dự án.

---

## 1. Cấu hình dự án: [`.gitignore`](../../.gitignore)
- **Lý do sửa**: Tệp `.gitignore` ban đầu trống, chưa chặn theo dõi các thư mục dữ liệu thô dung lượng lớn và kết quả sinh ra (`data/`, `outputs/`, `.venv/`).
- **Thay đổi cụ thể**:
  - Bổ sung quy tắc bỏ qua `data/`, `outputs/`, `.venv/`, `__pycache__/`, `*.py[cod]`, `*$py.class`, `.pytest_cache/`, `.ipynb_checkpoints/`, `.DS_Store`, `Thumbs.db`.

---

## 2. Thu thập dữ liệu: [`src/01_download_aws.py`](../../src/01_download_aws.py)
- **Lý do sửa**: Đường dẫn lưu dữ liệu thô `OUT_DIR` dùng đường dẫn tương đối phụ thuộc vào thư mục làm việc hiện tại (CWD).
- **Thay đổi cụ thể**:
  - Bổ sung docstring mô tả chức năng script.
  - Chuẩn hóa `OUT_DIR` theo `PROJECT_ROOT = Path(__file__).resolve().parents[1]` (`PROJECT_ROOT / "data" / "raw" / "cse_cic_ids2018"`).

---

## 3. Tiền xử lý — Gộp & Khảo sát: [`src/02_preprocess/merge and view.py`](../../src/02_preprocess/merge%20and%20view.py)
- **Lý do sửa**:
  - File `Friday-16-02-2018_TrafficForML_CICFlowMeter.csv` chứa 1 dòng tiêu đề lặp (`Label == "Label"`) lẫn trong dữ liệu, khiến các cột số bị đọc thành kiểu chuỗi (`StringDtype` / `object`) và gây lỗi `pyarrow.lib.ArrowInvalid` khi ghi `00_merged_raw.parquet`.
  - Đường dẫn `RAW_DIR` và `OUT_DIR` trước đó phụ thuộc vào CWD; phần thống kê `view_dataframe` chưa tách riêng thống kê `inf/-inf` theo từng cột, dòng trùng lặp và cột hằng số.
- **Thay đổi cụ thể**:
  - Chuẩn hóa `RAW_DIR` và `OUT_DIR` theo `PROJECT_ROOT = Path(__file__).resolve().parents[2]`.
  - Bổ sung hàm `clean_loaded_dataframe()` để loại bỏ dòng tiêu đề lặp (`Label == "Label"`), chuẩn hóa khoảng trắng cột `Label` và `Timestamp`, và ép kiểu số (`pd.to_numeric(..., errors="coerce")`) cho các cột đặc trưng ngoài nhóm `NON_NUMERIC_COLS = {"Label", "Timestamp", "Flow ID", "Src IP", "Dst IP"}`.
  - Bổ sung kiểm tra đồng bộ kiểu dữ liệu trước khi gọi `to_parquet()`.
  - Mở rộng `view_dataframe()` để hiển thị thêm dung lượng RAM, khoảng thời gian `Timestamp`, tỷ lệ `%` từng nhãn, chi tiết `+inf`/`-inf` theo từng cột số, số dòng trùng lặp hoàn toàn và danh sách cột số hằng số (`nunique <= 1`).

---

## 4. Tiền xử lý — Làm sạch dòng: [`src/02_preprocess/clean.py`](../../src/02_preprocess/clean.py)
- **Lý do sửa**:
  - Lệnh `np.issubdtype(df[col].dtype, np.number)` gây lỗi `TypeError: Cannot interpret '<StringDtype(na_value=<NA>)>' as a data type` trên pandas 3.0 khi duyệt qua cột `Timestamp`.
  - Lệnh `df.isin([np.inf, -np.inf])` và `df.replace(...)` quét cả các cột chuỗi và tạo nhiều bản sao DataFrame tốn RAM.
  - Đường dẫn `IN_PATH` và `OUT_DIR` phụ thuộc vào CWD.
- **Thay đổi cụ thể**:
  - Chuẩn hóa `IN_PATH` và `OUT_DIR` theo `PROJECT_ROOT = Path(__file__).resolve().parents[2]`.
  - Thay `np.issubdtype(...)` bằng `pd.api.types.is_numeric_dtype(df[col])` và bỏ qua rõ ràng `NON_NUMERIC_COLS = {"Label", "Timestamp", "Flow ID", "Src IP", "Dst IP"}`.
  - Tối ưu lọc nhãn `Label` (loại thêm giá trị rỗng `""`, `"none"`, `"<na>"`) bằng mặt nạ boolean, tránh tạo bản sao dư thừa khi không có dòng bị loại.
  - Giới hạn bước chuyển `inf/-inf -> NaN` trên các cột số thực (`select_dtypes(include=["floating"])`) theo từng cột, đồng thời in thống kê số ô `NaN` sau làm sạch và tỷ lệ `%` phân bố nhãn.

---

## 5. Tiền xử lý — Lọc giá trị null: [`src/02_preprocess/filter_nun.py`](../../src/02_preprocess/filter_nun.py)
- **Lý do sửa**:
  - Đường dẫn `IN_PATH` và `OUT_DIR` dùng đường dẫn tương đối phụ thuộc CWD.
  - Thông báo lỗi `assert` tham chiếu sai tên tệp bước trước (`02_1_clean_rows.py` thay vì `clean.py`).
- **Thay đổi cụ thể**:
  - Bổ sung docstring mô tả bước 2 tiền xử lý.
  - Chuẩn hóa `IN_PATH` và `OUT_DIR` theo `PROJECT_ROOT = Path(__file__).resolve().parents[2]`.
  - Cập nhật thông báo `assert` thành `"Hãy chạy clean.py trước."`.

---

## 6. Tiền xử lý — Mã hóa nhãn & đặc trưng: [`src/02_preprocess/encoded.py`](../../src/02_preprocess/encoded.py)
- **Lý do sửa**:
  - Kiểm tra kiểu chuỗi bằng `df[c].dtype == "O"` không tương thích với `StringDtype` trên pandas 3.0, và `np.issubdtype(df[c].dtype, np.number)` có nguy cơ gây `TypeError` nếu còn cột phi số.
  - Đường dẫn `IN_PATH` và `OUT_DIR` dùng đường dẫn tương đối; thông báo lỗi `assert` tham chiếu sai tên tệp (`02_2_filter_nulls.py` thay vì `filter_nun.py`).
- **Thay đổi cụ thể**:
  - Bổ sung docstring mô tả bước 3 tiền xử lý.
  - Chuẩn hóa `IN_PATH` và `OUT_DIR` theo `PROJECT_ROOT = Path(__file__).resolve().parents[2]`.
  - Cập nhật thông báo `assert` thành `"Hãy chạy filter_nun.py trước."`.
  - Thay toàn bộ kiểm tra `df[c].dtype == "O"` và `np.issubdtype(df[c].dtype, np.number)` bằng `pd.api.types.is_numeric_dtype(df[c])` (bỏ import `numpy` không còn dùng).

---

## 7. Huấn luyện & Đánh giá mô hình: [`src/03_model/model.py`](../../src/03_model/model.py)
- **Lý do sửa**: Các đường dẫn đầu vào (`IN_DATA`, `IN_MAP`) và đầu ra (`OUT_MODEL_DIR`, `OUT_FIG_DIR`, `OUT_TBL_DIR`) dùng đường dẫn tương đối phụ thuộc CWD; thiếu docstring/chú thích tiêu chí chọn mô hình.
- **Thay đổi cụ thể**:
  - Bổ sung docstring ở đầu module và chú thích rõ tiêu chí chọn mô hình tốt nhất theo `test_f1`.
  - Neo toàn bộ `IN_DATA`, `IN_MAP`, `OUT_MODEL_DIR`, `OUT_FIG_DIR`, `OUT_TBL_DIR` theo `PROJECT_ROOT = Path(__file__).resolve().parents[2]`.
  - Giữ nguyên mô hình đã lưu (`outputs/models/best_rf_model.joblib`), bảng kết quả (`outputs/reports/tables/*.csv`) và biểu đồ đánh giá hiện có.

---

## 8. Tài liệu báo cáo & đóng gói LaTeX / Overleaf
- **Các tệp đã chỉnh sửa**:
  - [`src/04_generate_report_assets.py`](../../src/04_generate_report_assets.py): Cập nhật phụ đề trong `training_pipeline.png` sang mô tả quy trình kỹ thuật độc lập; điều chỉnh tọa độ nhãn `GIAI ĐOẠN 2` để tránh đường nối cắt qua chữ; điều chỉnh kích thước bảng và trục logarit trong `dataset_preview.png`.
  - [`outputs/reports/sections/01_introduction.md`](sections/01_introduction.md), [`02_research_design.md`](sections/02_research_design.md), [`03_implementation.md`](sections/03_implementation.md), [`04_results.md`](sections/04_results.md), [`05_summary.md`](sections/05_summary.md): Chuyển văn phong sang báo cáo kỹ thuật độc lập (chỉ giữ trích dẫn học thuật `[1]` và mục Tài liệu tham khảo), loại bỏ trùng lặp `training_pipeline.png`, làm rõ cấu trúc 80 cột giữa `02_no_null.parquet` và `03_encoded_dataset.parquet`, và phân biệt rõ `Flow IAT Min` (hạng 9) với `Fwd IAT Min` (hạng 17).
  - [`build/overleaf_report_bundle/main.tex`](../../build/overleaf_report_bundle/main.tex) và [`build/overleaf_report_bundle/sections/01_introduction.tex`](../../build/overleaf_report_bundle/sections/01_introduction.tex) .. [`06_future_development.tex`](../../build/overleaf_report_bundle/sections/06_future_development.tex): Đồng bộ toàn bộ nội dung trên sang LaTeX UTF-8 không BOM, chuẩn hóa công thức toán học ($\text{max\_depth} \in \{3, 5, 10\}$, $\text{n\_estimators} \in \{5, 10, 30\}$), sửa `\nolinkurl{...}` để giảm tràn lề, đặt tiêu đề `Tài liệu tham khảo`, và loại bỏ hoàn toàn lỗi `[?]` / `??`.
  - [`scripts/package_overleaf_zip.py`](../../scripts/package_overleaf_zip.py): Nâng kiểm tra biên dịch `pdflatex` lên 3 pass và kiểm tra điều kiện không còn `undefined reference` / `Label(s) may have changed` trước khi xuất [`overleaf_report_cse_cic_ids2018.zip`](../../overleaf_report_cse_cic_ids2018.zip).

---

## 9. Tái cấu trúc nội dung báo cáo (Tinh giản kỹ thuật & Mở rộng phân tích kết quả)
- **Các tệp đã chỉnh sửa**:
  - [`outputs/reports/sections/01_introduction.md`](sections/01_introduction.md) .. [`06_future_development.md`](sections/06_future_development.md) và [`build/overleaf_report_bundle/main.tex`](../../build/overleaf_report_bundle/main.tex), [`build/overleaf_report_bundle/sections/01_introduction.tex`](../../build/overleaf_report_bundle/sections/01_introduction.tex) .. [`06_future_development.tex`](../../build/overleaf_report_bundle/sections/06_future_development.tex):
- **Lý do và phạm vi chỉnh sửa**:
  - Gộp và tinh giản phần mô tả tiền xử lý giữa Mục 2.2 và Mục 3.1; lược bỏ danh sách cấu trúc thư mục `src/`, tên biến Python nội bộ, tên tệp `.parquet`/`.py`/`.joblib` trung gian và đoạn mã Python khỏi văn xuôi; chỉ giữ sơ đồ pipeline tổng quát và các lựa chọn thiết kế cốt lõi.
  - Gỡ bỏ gói `listings` không còn sử dụng khỏi `main.tex`, chuyển toàn bộ tham chiếu tới nghiên cứu tham khảo xuống mục Tài liệu tham khảo và giữ văn phong báo cáo nghiên cứu/đánh giá độc lập.
  - Bổ sung Mục 4.5 (`Phân tích ý nghĩa kết quả`) gồm hai tiểu mục `Ý nghĩa về mặt học thuật` và `Ý nghĩa về mặt áp dụng thực tế (Vận hành SOC & Triển khai IDS)`, đồng thời cô đọng Chương 5 và Chương 6 theo cấu trúc mới.

---

## 10. Rà soát mã nguồn & dữ liệu thực nghiệm, rút gọn Mục 4.5 và thay Chương 5 bằng `Discussion`
- **Các tệp đã chỉnh sửa**:
  - [`src/04_generate_report_assets.py`](../../src/04_generate_report_assets.py) và [`outputs/reports/figures/model_pipeline.png`](figures/model_pipeline.png): Điều chỉnh khoảng đệm hộp, thống nhất ký hiệu `D1..D5`, cập nhật tổng đóng góp Top 20 đặc trưng từ `89,45%` thành số chính xác `91,62%`, và xuất với `bbox_inches="tight"` để tránh cắt chữ.
  - [`outputs/reports/sections/04_results.md`](sections/04_results.md) và [`build/overleaf_report_bundle/sections/04_results.tex`](../../build/overleaf_report_bundle/sections/04_results.tex): Hiệu chỉnh tổng Top 20 đặc trưng thành `91,62%`; làm rõ `12` đặc trưng có `importance == 0,0` gồm `10` cột hằng số và `2` đặc trưng không được tách nút (`Active Std`, `Fwd PSH Flags`); rút gọn Mục 4.5.1 và 4.5.2 xuống súc tích.
  - Thay [`05_summary.md`](sections/05_discussion.md) / [`05_summary.tex`](../../build/overleaf_report_bundle/sections/05_discussion.tex) bằng [`05_discussion.md`](sections/05_discussion.md) và [`05_discussion.tex`](../../build/overleaf_report_bundle/sections/05_discussion.tex) (cập nhật `\input{sections/05_discussion}` trong [`main.tex`](../../build/overleaf_report_bundle/main.tex)): Trình bày 4 tiểu mục (`5.1 Tổng hợp kết quả thực nghiệm`, `5.2 Các vấn đề và hạn chế còn tồn tại` gồm rò rỉ dữ liệu từ 819.459 bản ghi trùng lặp / 26,13%, selection bias chọn mô hình trực tiếp trên `X_test`, mất cân bằng 42.404:1 với `class_weight=None`, gộp 3 ngày thu thập riêng biệt và giữ 10 cột hằng số, giới hạn tầng L3/L4; `5.3 Ý nghĩa của nghiên cứu`; `5.4 Hướng cải thiện`).
  - [`outputs/reports/sections/06_future_development.md`](sections/06_future_development.md) và [`build/overleaf_report_bundle/sections/06_future_development.tex`](../../build/overleaf_report_bundle/sections/06_future_development.tex): Cập nhật chính xác số cột hằng số (`10` cột hằng số và `2` cột có `importance == 0,0`).
