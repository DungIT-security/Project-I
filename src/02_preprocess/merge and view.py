from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "cse_cic_ids2018"
OUT_DIR = PROJECT_ROOT / "outputs" / "preprocessing"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_COL = "Label"
NON_NUMERIC_COLS = {"Label", "Timestamp", "Flow ID", "Src IP", "Dst IP"}


def clean_loaded_dataframe(
    df: pd.DataFrame, target_col: str, file_name: str
) -> pd.DataFrame:
  """Chuẩn hóa tên cột, xóa dòng header lặp trong CSV và ép kiểu cột số."""
  df.columns = [c.strip() for c in df.columns]

  if target_col in df.columns:
    label_str = df[target_col].astype("string").str.strip()
    header_mask = label_str == target_col
    n_header_rows = int(header_mask.sum())
    if n_header_rows > 0:
      df = df.loc[~header_mask].reset_index(drop=True)
      print(
          f"  [Clean] {file_name}: Đã xóa {n_header_rows:,} dòng header lặp"
          " trong dữ liệu"
      )
    df[target_col] = df[target_col].astype("string").str.strip()

  if "Timestamp" in df.columns:
    df["Timestamp"] = df["Timestamp"].astype("string").str.strip()

  coerced_cols = 0
  for col in df.columns:
    if col in NON_NUMERIC_COLS:
      continue
    if not pd.api.types.is_numeric_dtype(df[col]):
      df[col] = pd.to_numeric(df[col], errors="coerce")
      coerced_cols += 1
  if coerced_cols > 0:
    print(f"  [Clean] {file_name}: Đã ép kiểu số cho {coerced_cols} cột")

  return df


def view_dataframe(
    df: pd.DataFrame, target_col: str = "Label", n_head: int = 5
) -> None:
  """In thông tin tổng quan (view) của DataFrame trước khi xử lý sâu."""
  print("=" * 70)
  mem_mb = df.memory_usage(deep=True).sum() / (1024**2)
  print(f"Shape        : {df.shape[0]:,} dòng x {df.shape[1]} cột")
  print(f"Bộ nhớ (RAM) : {mem_mb:,.2f} MB")
  print("5 cột đầu    :", df.columns[:5].tolist())
  print("5 cột cuối   :", df.columns[-5:].tolist())

  print("\nThống kê kiểu dữ liệu (dtypes):")
  print(df.dtypes.value_counts().to_string())

  if "Timestamp" in df.columns:
    ts = pd.to_datetime(
        df["Timestamp"], format="%d/%m/%Y %H:%M:%S", errors="coerce"
    )
    if ts.notna().any():
      print(f"\nKhoảng thời gian Timestamp: {ts.min()} -> {ts.max()}")

  if target_col in df.columns:
    vc = df[target_col].value_counts(dropna=False)
    pct = (vc / len(df) * 100).round(4)
    label_summary = pd.DataFrame({"count": vc, "pct (%)": pct})
    print(f"\nPhân bố nhãn '{target_col}' ({len(vc)} nhãn):")
    print(label_summary.to_string())

  num_df = df.select_dtypes(include=[np.number])

  # Thống kê inf / -inf trên các cột số
  pos_inf_series = np.isinf(num_df) & (num_df > 0)
  neg_inf_series = np.isinf(num_df) & (num_df < 0)
  inf_per_col = pos_inf_series.sum() + neg_inf_series.sum()
  inf_cols = inf_per_col[inf_per_col > 0].sort_values(ascending=False)
  print(f"\nTổng ô inf/-inf: {int(inf_per_col.sum()):,}")
  if len(inf_cols) > 0:
    inf_summary = pd.DataFrame(
        {
            "+inf": pos_inf_series.sum()[inf_cols.index],
            "-inf": neg_inf_series.sum()[inf_cols.index],
            "total_inf": inf_cols,
            "inf_pct (%)": (inf_cols / len(df) * 100).round(4),
        },
        index=inf_cols.index,
    )
    print(inf_summary.to_string())

  # Thống kê null (NaN)
  null_series = df.isnull().sum()
  null_cols = null_series[null_series > 0].sort_values(ascending=False)
  print(f"\nTổng ô null (NaN): {int(null_series.sum()):,}")
  print(f"Số cột có null   : {len(null_cols)}")
  if len(null_cols) > 0:
    null_pct = (null_cols / len(df) * 100).round(4)
    summary = pd.DataFrame(
        {"null_count": null_cols.values, "null_pct (%)": null_pct.values},
        index=null_cols.index,
    )
    print(summary.to_string())

  # Thống kê dòng trùng lặp và cột hằng số (1 giá trị duy nhất)
  dup_count = int(df.duplicated().sum())
  print(f"\nSố dòng trùng lặp hoàn toàn: {dup_count:,} ({dup_count / len(df) * 100:.4f}%)")

  const_cols = [c for c in num_df.columns if num_df[c].nunique(dropna=True) <= 1]
  print(f"Số cột số hằng số (nunique <= 1): {len(const_cols)}")
  if const_cols:
    print("  Các cột hằng số:", const_cols)

  print(f"\nXem {n_head} dòng đầu:")
  print(df.head(n_head))
  print("=" * 70)


def main() -> None:
  csv_paths = sorted(RAW_DIR.glob("*.csv"))
  assert csv_paths, f"Không tìm thấy file CSV nào trong {RAW_DIR}"

  dfs = []
  file_col_sets = {}
  for p in csv_paths:
    df = pd.read_csv(p, low_memory=False)
    df = clean_loaded_dataframe(df, target_col=TARGET_COL, file_name=p.name)
    labels_preview = (
        df[TARGET_COL].value_counts().to_dict() if TARGET_COL in df.columns else {}
    )
    print(
        f"[Loaded] {p.name}: {df.shape[0]:,} dòng x {df.shape[1]} cột"
        f" | Labels: {labels_preview}"
    )
    file_col_sets[p.name] = set(df.columns)
    dfs.append(df)

  common_cols = sorted(set.intersection(*file_col_sets.values()))
  all_cols = sorted(set.union(*file_col_sets.values()))
  dropped_cols = sorted(set(all_cols) - set(common_cols))
  print(f"\n[Common Columns] {len(common_cols)} cột chung giữa {len(dfs)} file")
  if dropped_cols:
    print(f"[Dropped Columns] {len(dropped_cols)} cột không chung: {dropped_cols}")

  merged = pd.concat([d[common_cols] for d in dfs], axis=0, ignore_index=True)

  # Đảm bảo kiểu dữ liệu nhất quán trước khi ghi Parquet
  for col in merged.columns:
    if col in NON_NUMERIC_COLS:
      merged[col] = merged[col].astype("string")
    elif not pd.api.types.is_numeric_dtype(merged[col]):
      merged[col] = pd.to_numeric(merged[col], errors="coerce")

  view_dataframe(merged, target_col=TARGET_COL, n_head=5)

  # Lưu báo cáo cột và bản merged thô để các công đoạn sau dùng lại
  common_csv = OUT_DIR / "00_common_columns.csv"
  pd.Series(common_cols, name="column_name").to_csv(common_csv, index=False)

  out_parquet = OUT_DIR / "00_merged_raw.parquet"
  merged.to_parquet(out_parquet, index=False)
  size_mb = out_parquet.stat().st_size / (1024**2)
  print(f"[Saved] {common_csv}")
  print(f"[Saved] {out_parquet} ({size_mb:,.2f} MB)")


if __name__ == "__main__":
  main()
