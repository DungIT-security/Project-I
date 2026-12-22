"""Bước 3 tiền xử lý: Loại cột định danh/thời gian, mã hóa nhãn và xuất dữ liệu huấn luyện."""

import json
from pathlib import Path
import pandas as pd
from sklearn.preprocessing import OrdinalEncoder

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IN_PATH = PROJECT_ROOT / "outputs" / "preprocessing" / "02_no_null.parquet"
OUT_DIR = PROJECT_ROOT / "outputs" / "preprocessing"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_COL = "Label"

# Các cột định danh/thời gian nếu có trong bảng thì loại bỏ trước khi huấn luyện
DROP_CANDIDATES = {
    "flow id",
    "timestamp",
    "src ip",
    "dst ip",
    "source ip",
    "destination ip",
}


def main() -> None:
  assert IN_PATH.exists(), (
      f"Không tìm thấy file đầu vào: {IN_PATH}. Hãy chạy filter_nun.py trước."
  )

  df = pd.read_parquet(IN_PATH)
  df.columns = [c.strip() for c in df.columns]
  print(f"[Loaded] {df.shape[0]:,} dòng x {df.shape[1]} cột từ {IN_PATH}")

  # 1. Loại bỏ các cột không phục vụ bài toán phân loại (nếu có)
  cols_to_drop = [c for c in df.columns if c.lower() in DROP_CANDIDATES]
  if cols_to_drop:
    df = df.drop(columns=cols_to_drop).copy()
    print(f"[Drop Irrelevant/ID] Đã loại {len(cols_to_drop)} cột: {cols_to_drop}")
  else:
    print("[Drop Irrelevant/ID] Không có cột định danh/thời gian nào cần loại.")

  # 2. Kiểm tra và ép kiểu số cho các cột đặc trưng số đang nằm ở dạng chuỗi/object
  feature_cols = [c for c in df.columns if c != TARGET_COL]
  non_num_cols = [
      c for c in feature_cols if not pd.api.types.is_numeric_dtype(df[c])
  ]
  for col in non_num_cols:
    converted = pd.to_numeric(df[col], errors="coerce")
    if converted.notna().mean() > 0.95:
      df[col] = converted

  rows_before = len(df)
  df = df.dropna().reset_index(drop=True)
  if len(df) < rows_before:
    print(f"[Dropna After Cast] Loại {rows_before - len(df):,} dòng do ép kiểu số")

  # 3. Mã hóa nhãn mục tiêu sang số nguyên bằng OrdinalEncoder
  encoder = OrdinalEncoder()
  df["category_numerical"] = (
      encoder.fit_transform(df[[TARGET_COL]]).ravel().astype(int)
  )
  label_map = {
      str(idx): name for idx, name in enumerate(encoder.categories_[0])
  }
  print("\n[Label Mapping]")
  for k, v in label_map.items():
    print(f"  {k} -> {v}")

  print("\n[Final Class Counts]")
  print(df[TARGET_COL].value_counts())

  # 4. One-Hot Encoding nếu vẫn còn cột đặc trưng phân loại phi số
  remaining_cat = [
      c
      for c in df.columns
      if c not in {TARGET_COL, "category_numerical"}
      and not pd.api.types.is_numeric_dtype(df[c])
  ]
  if remaining_cat:
    df = pd.get_dummies(df, columns=remaining_cat, dtype=float)
    print(f"\n[One-Hot] Đã mã hóa các cột phân loại: {remaining_cat}")
  else:
    print("\n[One-Hot] Không còn cột đặc trưng phân loại phi số.")

  # 5. Thống kê tỷ lệ đặc trưng số vs phi số
  final_feature_cols = [
      c for c in df.columns if c not in {TARGET_COL, "category_numerical"}
  ]
  num_count = sum(
      1 for c in final_feature_cols if pd.api.types.is_numeric_dtype(df[c])
  )
  non_num_count = len(final_feature_cols) - num_count
  print(
      f"[Features Summary] Tổng đặc trưng: {len(final_feature_cols)} "
      f"(Numeric: {num_count}, Non-Numeric: {non_num_count}) | Total rows: {len(df):,}"
  )

  # 6. Lưu tập dữ liệu cuối cùng và bảng ánh xạ nhãn
  out_parquet = OUT_DIR / "03_encoded_dataset.parquet"
  out_map = OUT_DIR / "03_label_mapping.json"
  df.to_parquet(out_parquet, index=False)
  out_map.write_text(
      json.dumps(label_map, indent=2, ensure_ascii=False), encoding="utf-8"
  )
  print(f"\n[Saved] {out_parquet}")
  print(f"[Saved] {out_map}")


if __name__ == "__main__":
  main()