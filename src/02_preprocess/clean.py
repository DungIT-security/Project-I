from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IN_PATH = PROJECT_ROOT / "outputs" / "preprocessing" / "00_merged_raw.parquet"
OUT_DIR = PROJECT_ROOT / "outputs" / "preprocessing"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_COL = "Label"
NON_NUMERIC_COLS = {"Label", "Timestamp", "Flow ID", "Src IP", "Dst IP"}


def main() -> None:
  assert IN_PATH.exists(), (
      f"Không tìm thấy file đầu vào: {IN_PATH}. Hãy chạy file merge & view trước."
  )

  df = pd.read_parquet(IN_PATH)
  df.columns = [c.strip() for c in df.columns]
  print(f"[Loaded] {df.shape[0]:,} dòng x {df.shape[1]} cột từ {IN_PATH}")

  # 1. Loại bỏ các dòng thiếu nhãn, nhãn rỗng hoặc bị lặp header (Label == 'Label')
  before_label_clean = len(df)
  label_clean = df[TARGET_COL].astype("string").str.strip()
  valid_label_mask = (
      label_clean.notna()
      & (label_clean != "")
      & (label_clean != TARGET_COL)
      & (~label_clean.str.lower().isin({"nan", "none", "<na>"}))
  )
  if not valid_label_mask.all():
    df = df.loc[valid_label_mask].copy()
    label_clean = label_clean.loc[valid_label_mask]
  df[TARGET_COL] = label_clean
  print(
      "[Filter Label] Loại"
      f" {before_label_clean - len(df):,} dòng thiếu nhãn/lặp header -> còn"
      f" {len(df):,} dòng"
  )

  # 2. Ép kiểu số cho các cột đặc trưng số đang bị lưu dạng chuỗi/object
  converted_cols = []
  for col in df.columns:
    if col in NON_NUMERIC_COLS or pd.api.types.is_numeric_dtype(df[col]):
      continue
    numeric_series = pd.to_numeric(df[col], errors="coerce")
    if numeric_series.notna().any():
      df[col] = numeric_series
      converted_cols.append(col)
  if converted_cols:
    print(
        f"[To Numeric] Đã ép kiểu số cho {len(converted_cols)} cột:"
        f" {converted_cols}"
    )

  # 3. Chuyển inf/-inf thành NaN trên các cột số thực để bước sau tính null chính xác
  float_cols = df.select_dtypes(include=["floating"]).columns
  inf_count = 0
  for col in float_cols:
    inf_mask = df[col].isin([np.inf, -np.inf])
    col_inf = int(inf_mask.sum())
    if col_inf > 0:
      inf_count += col_inf
      df[col] = df[col].mask(inf_mask, np.nan)
  df = df.reset_index(drop=True)
  print(f"[Inf -> NaN] Đã chuyển {inf_count:,} ô inf/-inf thành NaN")

  null_cols = df.isnull().sum()
  null_cols = null_cols[null_cols > 0].sort_values(ascending=False)
  print(f"[Null Summary] Tổng ô NaN: {int(null_cols.sum()):,} trên {len(null_cols)} cột")
  if len(null_cols) > 0:
    print(null_cols.to_string())

  print("\n[Label Distribution Sau Làm Sạch Dòng]")
  vc = df[TARGET_COL].value_counts()
  pct = (vc / len(df) * 100).round(4)
  print(pd.DataFrame({"count": vc, "pct (%)": pct}).to_string())

  out_path = OUT_DIR / "01_cleaned_rows.parquet"
  df.to_parquet(out_path, index=False)
  size_mb = out_path.stat().st_size / (1024**2)
  print(
      f"\n[Saved] {out_path} ({df.shape[0]:,} dòng x {df.shape[1]} cột,"
      f" {size_mb:,.2f} MB)"
  )


if __name__ == "__main__":
  main()