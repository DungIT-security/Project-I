"""Bước 2 tiền xử lý: Thống kê giá trị null, lọc cột vượt ngưỡng và xóa dòng còn null."""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IN_PATH = PROJECT_ROOT / "outputs" / "preprocessing" / "01_cleaned_rows.parquet"
OUT_DIR = PROJECT_ROOT / "outputs" / "preprocessing"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_COL = "Label"
NULL_PCT_THRESHOLD = 11.78  # Ngưỡng tham chiếu từ luận văn 


def count_null_values(df: pd.DataFrame) -> pd.DataFrame:
  """Thống kê số lượng và tỷ lệ phần trăm giá trị null cho từng cột có null."""
  null_counts = df.isnull().sum()
  null_counts = null_counts[null_counts > 0]
  total_rows = len(df)
  null_percentages = (null_counts / total_rows * 100).round(2)

  return pd.DataFrame(
      {
          "Column Name": null_counts.index,
          "Null Count": null_counts.values,
          "Null Percentage": null_percentages.values,
      }
  ).sort_values("Null Count", ascending=False, ignore_index=True)


def main() -> None:
  assert IN_PATH.exists(), (
      f"Không tìm thấy file đầu vào: {IN_PATH}. Hãy chạy clean.py trước."
  )

  df = pd.read_parquet(IN_PATH)
  df.columns = [c.strip() for c in df.columns]
  print(f"[Loaded] {df.shape[0]:,} dòng x {df.shape[1]} cột từ {IN_PATH}")

  # 1. Thống kê giá trị null của từng cột và lưu báo cáo CSV
  null_summary = count_null_values(df)
  summary_path = OUT_DIR / "02_null_summary.csv"
  null_summary.to_csv(summary_path, index=False)

  print("\n[Null Summary]")
  if len(null_summary) > 0:
    print(null_summary.to_string(index=False))
  else:
    print("Không có cột nào chứa giá trị null.")

  # 2. Loại bỏ các cột có tỷ lệ null vượt ngưỡng (không bao giờ loại cột nhãn mục tiêu)
  cols_to_drop = [
      col
      for col in null_summary.loc[
          null_summary["Null Percentage"] > NULL_PCT_THRESHOLD, "Column Name"
      ].tolist()
      if col != TARGET_COL
  ]

  df_col_filtered = df.drop(columns=cols_to_drop).copy()
  print(
      f"\n[Drop Columns] Loại {len(cols_to_drop)} cột có null > {NULL_PCT_THRESHOLD}% "
      f"({cols_to_drop}) -> Shape: {df_col_filtered.shape[0]:,} x {df_col_filtered.shape[1]}"
  )

  # 3. Loại bỏ các dòng còn giá trị null trên tập cột đã lọc
  rows_before = len(df_col_filtered)
  df_no_null = df_col_filtered.dropna().reset_index(drop=True)
  print(
      f"[Dropna Rows] Loại {rows_before - len(df_no_null):,} dòng còn null "
      f"-> Shape: {df_no_null.shape[0]:,} x {df_no_null.shape[1]}"
  )
  print(
      "[Remaining Nulls] Tổng giá trị null còn lại:",
      int(df_no_null.isnull().sum().sum()),
  )

  if TARGET_COL in df_no_null.columns:
    print("\n[Label Distribution Sau Lọc Null]")
    print(df_no_null[TARGET_COL].value_counts())

  out_path = OUT_DIR / "02_no_null.parquet"
  df_no_null.to_parquet(out_path, index=False)
  print(f"\n[Saved] {out_path} và {summary_path}")


if __name__ == "__main__":
  main()