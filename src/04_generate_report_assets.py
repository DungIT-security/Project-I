"""Sinh 3 ảnh minh họa phục vụ báo cáo khoa học vào outputs/reports/figures/."""

from pathlib import Path
import joblib
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "outputs" / "preprocessing" / "03_encoded_dataset.parquet"
RAW_PATH = PROJECT_ROOT / "outputs" / "preprocessing" / "00_merged_raw.parquet"
MODEL_PATH = PROJECT_ROOT / "outputs" / "models" / "best_rf_model.joblib"
FIG_DIR = PROJECT_ROOT / "outputs" / "reports" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str = "",
    facecolor: str = "#EFF6FF",
    edgecolor: str = "#2563EB",
    title_color: str = "#1E3A8A",
    subtitle_color: str = "#334155",
    title_size: float = 10.5,
    subtitle_size: float = 8.5,
    lw: float = 1.6,
) -> None:
  """Vẽ hộp bo góc có tiêu đề và mô tả phụ."""
  box = patches.FancyBboxPatch(
      (x, y),
      w,
      h,
      boxstyle="round,pad=0.010,rounding_size=0.022",
      facecolor=facecolor,
      edgecolor=edgecolor,
      linewidth=lw,
      zorder=2,
  )
  ax.add_patch(box)
  cx = x + w / 2
  if subtitle:
    ax.text(
        cx,
        y + h * 0.65,
        title,
        ha="center",
        va="center",
        fontsize=title_size,
        fontweight="bold",
        color=title_color,
        zorder=3,
    )
    ax.text(
        cx,
        y + h * 0.30,
        subtitle,
        ha="center",
        va="center",
        fontsize=subtitle_size,
        color=subtitle_color,
        linespacing=1.25,
        zorder=3,
    )
  else:
    ax.text(
        cx,
        y + h / 2,
        title,
        ha="center",
        va="center",
        fontsize=title_size,
        fontweight="bold",
        color=title_color,
        zorder=3,
    )


def draw_arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = "#475569",
    lw: float = 1.6,
    rad: float = 0.0,
) -> None:
  """Vẽ mũi tên nối hai khối."""
  arrow = patches.FancyArrowPatch(
      (x1, y1),
      (x2, y2),
      connectionstyle=f"arc3,rad={rad}",
      arrowstyle="-|>,head_length=7,head_width=4",
      color=color,
      linewidth=lw,
      zorder=1,
  )
  ax.add_patch(arrow)


def generate_dataset_preview() -> Path:
  """Sinh ảnh bảng preview dữ liệu thực tế kèm kích thước tổng và phân bố nhãn."""
  assert DATA_PATH.exists(), f"Không tìm thấy {DATA_PATH}"

  preview_cols = [
      "Dst Port",
      "Protocol",
      "Flow Duration",
      "Tot Fwd Pkts",
      "Init Fwd Win Byts",
      "Pkt Len Var",
      "Flow Byts/s",
      "Label",
      "category_numerical",
  ]

  pf = pq.ParquetFile(DATA_PATH)
  total_rows = pf.metadata.num_rows
  total_cols = pf.metadata.num_columns
  sample_df = pf.read_row_group(0, columns=preview_cols).to_pandas().head(7)

  # Đọc riêng cột Label để thống kê phân bố chính xác trên toàn tập
  label_series = pd.read_parquet(DATA_PATH, columns=["Label"])["Label"]
  vc = label_series.value_counts()

  # Định dạng giá trị hiển thị gọn trong bảng
  display_df = sample_df.copy()
  display_df["Flow Duration"] = display_df["Flow Duration"].map(lambda v: f"{int(v):,}")
  display_df["Pkt Len Var"] = display_df["Pkt Len Var"].map(lambda v: f"{v:,.2f}")
  display_df["Flow Byts/s"] = display_df["Flow Byts/s"].map(lambda v: f"{v:,.1f}")
  display_df = display_df.rename(
      columns={
          "Init Fwd Win Byts": "Init Fwd Win",
          "category_numerical": "Target ID",
      }
  )

  fig = plt.figure(figsize=(15.5, 6.8), dpi=300)
  gs = fig.add_gridspec(2, 1, height_ratios=[2.3, 1.05], hspace=0.22)

  # Phần trên: Bảng preview 7 dòng x 9 cột
  ax_tbl = fig.add_subplot(gs[0])
  ax_tbl.axis("off")
  ax_tbl.set_title(
      "Dataset Preview: CSE-CIC-IDS2018 Sau Tiền Xử Lý & Mã Hóa"
      f" ({total_rows:,} dòng × {total_cols} cột; 78 đặc trưng số)",
      fontsize=13,
      fontweight="bold",
      color="#0F172A",
      pad=12,
  )

  tbl = ax_tbl.table(
      cellText=display_df.values,
      colLabels=display_df.columns,
      loc="center",
      cellLoc="center",
      colLoc="center",
  )
  tbl.auto_set_font_size(False)
  tbl.set_fontsize(9.5)
  tbl.scale(1.0, 1.85)

  for (r, c), cell in tbl.get_celld().items():
    cell.set_edgecolor("#CBD5E1")
    if r == 0:
      cell.set_facecolor("#1E3A8A")
      cell.set_text_props(color="white", fontweight="bold")
    else:
      cell.set_facecolor("#F8FAFC" if r % 2 == 1 else "#FFFFFF")
      if c >= len(display_df.columns) - 2:
        cell.set_facecolor("#ECFDF5" if r % 2 == 1 else "#F0FDF4")
        cell.set_text_props(color="#065F46", fontweight="bold")

  # Phần dưới: Thanh phân bố nhãn thực tế & tóm tắt kích thước
  ax_bar = fig.add_subplot(gs[1])
  labels = vc.index.astype(str).tolist()
  counts = vc.to_numpy(dtype=np.int64)
  pcts = counts / total_rows * 100
  colors = [
      "#2563EB",
      "#DC2626",
      "#EA580C",
      "#D97706",
      "#7C3AED",
      "#0D9488",
      "#BE185D",
  ][: len(labels)]

  y_pos = np.arange(len(labels))[::-1]
  bars = ax_bar.barh(y_pos, counts, color=colors, height=0.62, edgecolor="#334155", linewidth=0.5)
  ax_bar.set_yticks(y_pos)
  ax_bar.set_yticklabels(labels, fontsize=9.0, fontweight="bold")
  ax_bar.set_xscale("log")
  ax_bar.set_xlim(1, counts.max() * 35)
  ax_bar.set_xlabel("Số lượng mẫu (thang logarit)", fontsize=10.0, color="#334155")
  ax_bar.set_title(
      "Phân bố 7 lớp nhãn thực tế trên 03_encoded_dataset.parquet (Tổng: 3,135,966 mẫu)",
      fontsize=11.0,
      fontweight="bold",
      color="#0F172A",
      pad=8,
  )
  ax_bar.grid(axis="x", linestyle="--", alpha=0.35)
  ax_bar.spines["top"].set_visible(False)
  ax_bar.spines["right"].set_visible(False)

  for bar, cnt, pct in zip(bars, counts, pcts):
    ax_bar.text(
        cnt * 1.18,
        bar.get_y() + bar.get_height() / 2,
        f"{cnt:,} ({pct:.4f}%)",
        va="center",
        ha="left",
        fontsize=8.5,
        color="#1E293B",
        fontweight="bold",
    )

  fig.subplots_adjust(left=0.16, right=0.97, top=0.91, bottom=0.10)
  out_path = FIG_DIR / "dataset_preview.png"
  fig.savefig(out_path, dpi=300)
  plt.close(fig)
  return out_path


def generate_training_pipeline() -> Path:
  """Sinh sơ đồ pipeline huấn luyện đầu-cuối từ 3 file CSV đến đánh giá."""
  fig, ax = plt.subplots(figsize=(16, 7.6), dpi=300)
  ax.set_xlim(0, 1)
  ax.set_ylim(0, 1)
  ax.axis("off")

  ax.text(
      0.5,
      0.95,
      "Sơ Đồ Pipeline Tiền Xử Lý & Huấn Luyện Mô Hình (CSE-CIC-IDS2018)",
      ha="center",
      va="center",
      fontsize=15,
      fontweight="bold",
      color="#0F172A",
  )
  ax.text(
      0.5,
      0.905,
      "Quy trình xử lý dữ liệu lưu lượng mạng và huấn luyện Random Forest Classifier trên 3 ngày thu thập (02/03, 16/02, 23/02/2018)",
      ha="center",
      va="center",
      fontsize=10.5,
      color="#475569",
  )

  # Khung nhóm 1: Tiền xử lý
  grp1 = patches.FancyBboxPatch(
      (0.025, 0.50),
      0.95,
      0.34,
      boxstyle="round,pad=0.01,rounding_size=0.02",
      facecolor="#F8FAFC",
      edgecolor="#94A3B8",
      linestyle="--",
      linewidth=1.2,
      zorder=0,
  )
  ax.add_patch(grp1)
  ax.text(
      0.04,
      0.815,
      "GIAI ĐOẠN 1: THU THẬP & TIỀN XỬ LÝ DỮ LIỆU (src/01_download_aws.py & src/02_preprocess/)",
      fontsize=9.5,
      fontweight="bold",
      color="#1E40AF",
      va="center",
  )

  # Khung nhóm 2: Huấn luyện & Đánh giá
  grp2 = patches.FancyBboxPatch(
      (0.025, 0.06),
      0.95,
      0.36,
      boxstyle="round,pad=0.01,rounding_size=0.02",
      facecolor="#F0FDF4",
      edgecolor="#86EFAC",
      linestyle="--",
      linewidth=1.2,
      zorder=0,
  )
  ax.add_patch(grp2)
  ax.text(
      0.20,
      0.395,
      "GIAI ĐOẠN 2: MÃ HÓA, HUẤN LUYỆN & ĐÁNH GIÁ MÔ HÌNH (encoded.py & src/03_model/model.py)",
      fontsize=9.5,
      fontweight="bold",
      color="#166534",
      va="center",
  )

  w, h = 0.195, 0.21
  y_top = 0.545
  y_bot = 0.115
  xs = [0.045, 0.280, 0.515, 0.750]

  # Hàng 1 (trái -> phải)
  draw_box(
      ax,
      xs[0],
      y_top,
      w,
      h,
      "1. Dữ liệu CSV thô",
      "3 file AWS S3 (1.07 GB)\n3,145,725 dòng × 80 cột\n7 nhãn lưu lượng mạng",
      facecolor="#EFF6FF",
      edgecolor="#3B82F6",
  )
  draw_box(
      ax,
      xs[1],
      y_top,
      w,
      h,
      "2. Merge & View",
      "merge and view.py\nXóa 1 dòng header lặp\n→ 00_merged_raw.parquet",
      facecolor="#EFF6FF",
      edgecolor="#3B82F6",
  )
  draw_box(
      ax,
      xs[2],
      y_top,
      w,
      h,
      "3. Clean Rows / Inf→NaN",
      "clean.py\nChuyển 13,204 ô inf/-inf → NaN\n→ 01_cleaned_rows.parquet",
      facecolor="#EFF6FF",
      edgecolor="#3B82F6",
  )
  draw_box(
      ax,
      xs[3],
      y_top,
      w,
      h,
      "4. Filter Nulls",
      "filter_nun.py (ngưỡng 11.78%)\nXóa 9,758 dòng null (0.31%)\n→ 3,135,966 dòng sạch",
      facecolor="#EFF6FF",
      edgecolor="#3B82F6",
  )

  # Hàng 2 (trái -> phải)
  draw_box(
      ax,
      xs[0],
      y_bot,
      w,
      h,
      "5. Encode Labels",
      "encoded.py\nBỏ Timestamp, OrdinalEncoder\n→ 78 đặc trưng + 7 lớp (0..6)",
      facecolor="#ECFDF5",
      edgecolor="#10B981",
      title_color="#065F46",
  )
  draw_box(
      ax,
      xs[1],
      y_bot,
      w,
      h,
      "6. Stratified Split 80:20",
      "train_test_split (seed=42)\nTrain: 2,508,772 mẫu\nTest : 627,194 mẫu",
      facecolor="#ECFDF5",
      edgecolor="#10B981",
      title_color="#065F46",
  )
  draw_box(
      ax,
      xs[2],
      y_bot,
      w,
      h,
      "7. Grid Search RF",
      "max_depth in [3, 5, 10]\nn_estimators in [5, 10, 30]\nTối ưu Weighted F1 (9 cấu hình)",
      facecolor="#FEF3C7",
      edgecolor="#D97706",
      title_color="#92400E",
  )
  draw_box(
      ax,
      xs[3],
      y_bot,
      w,
      h,
      "8. Evaluate & Save",
      "Best: depth=10, trees=5\nAcc: 0.9996 | F1: 0.9996\nLưu model, bảng CSV & biểu đồ",
      facecolor="#FCE7F3",
      edgecolor="#DB2777",
      title_color="#9D174D",
  )

  # Mũi tên hàng 1
  for i in range(3):
    draw_arrow(ax, xs[i] + w + 0.012, y_top + h / 2, xs[i + 1] - 0.012, y_top + h / 2)

  # Đường nối tầng 1 -> tầng 2 đi gọn trong khe giữa hai khối
  x_start = xs[3] + w / 2
  y_start = y_top - 0.012
  y_mid = 0.462
  x_end = xs[0] + w / 2
  y_end = y_bot + h + 0.014
  ax.plot(
      [x_start, x_start, x_end],
      [y_start, y_mid, y_mid],
      color="#0F766E",
      linewidth=1.8,
      linestyle="--",
      zorder=1,
  )
  draw_arrow(ax, x_end, y_mid, x_end, y_end, color="#0F766E", lw=1.8)
  ax.text(
      0.5,
      y_mid,
      "02_no_null.parquet (3,135,966 × 80) → mã hóa thành 03_encoded_dataset.parquet",
      ha="center",
      va="center",
      fontsize=8.5,
      fontweight="bold",
      color="#0F766E",
      bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#99F6E4"),
      zorder=3,
  )

  # Mũi tên hàng 2
  for i in range(3):
    draw_arrow(ax, xs[i] + w + 0.012, y_bot + h / 2, xs[i + 1] - 0.012, y_bot + h / 2)

  plt.tight_layout()
  out_path = FIG_DIR / "training_pipeline.png"
  fig.savefig(out_path, dpi=300)
  plt.close(fig)
  return out_path


def generate_model_pipeline() -> Path:
  """Sinh sơ đồ kiến trúc bên trong của Random Forest Classifier cho bài toán."""
  best_params = {"max_depth": 10, "n_estimators": 5}
  if MODEL_PATH.exists():
    bundle = joblib.load(MODEL_PATH)
    best_params = bundle.get("best_params", best_params)

  n_est = best_params["n_estimators"]
  max_d = best_params["max_depth"]

  fig, ax = plt.subplots(figsize=(16, 7.8), dpi=300)
  ax.set_xlim(0, 1)
  ax.set_ylim(0, 1)
  ax.axis("off")

  ax.text(
      0.5,
      0.95,
      "Kiến Trúc Bên Trong Mô Hình Random Forest Classifier (CSE-CIC-IDS2018)",
      ha="center",
      va="center",
      fontsize=15,
      fontweight="bold",
      color="#0F172A",
  )
  ax.text(
      0.5,
      0.905,
      f"Cấu hình tối ưu: n_estimators = {n_est}, max_depth = {max_d}, criterion = Gini, random_state = 42",
      ha="center",
      va="center",
      fontsize=10.5,
      color="#475569",
  )

  # 1. Input Vector X
  draw_box(
      ax,
      0.03,
      0.34,
      0.18,
      0.38,
      "Input Vector X",
      "78 đặc trưng số\n(CICFlowMeter)\n\n• Init Fwd Win Byts\n• Pkt Len Var\n• Fwd Header Len\n• Fwd Seg Size Min\n• Dst Port, ...",
      facecolor="#EFF6FF",
      edgecolor="#2563EB",
      title_size=11.5,
      subtitle_size=8.8,
  )

  # 2. Bootstrap & Random Feature Subsets + N Decision Trees
  tree_ys = [0.69, 0.52, 0.35, 0.12]
  tree_labels = [
      ("Bootstrap D1 + √78 đặc trưng", f"Decision Tree #1 (depth ≤ {max_d})"),
      ("Bootstrap D2 + √78 đặc trưng", f"Decision Tree #2 (depth ≤ {max_d})"),
      ("Bootstrap D3 + √78 đặc trưng", f"Decision Tree #3 (depth ≤ {max_d})"),
      (f"Bootstrap D{n_est} + √78 đặc trưng", f"Decision Tree #{n_est} (depth ≤ {max_d})"),
  ]

  for ty, (sub_t, tree_t) in zip(tree_ys, tree_labels):
    # Box Bootstrap
    draw_box(
        ax,
        0.25,
        ty,
        0.18,
        0.115,
        sub_t,
        "Lấy mẫu có hoàn lại & chọn ngẫu nhiên",
        facecolor="#F0FDFA",
        edgecolor="#0D9488",
        title_color="#115E59",
        title_size=9.2,
        subtitle_size=7.8,
    )
    # Box Decision Tree
    draw_box(
        ax,
        0.47,
        ty,
        0.19,
        0.115,
        tree_t,
        "Tách nút theo Gini Impurity → y_k",
        facecolor="#FEFCE8",
        edgecolor="#CA8A04",
        title_color="#854D0E",
        title_size=9.2,
        subtitle_size=7.8,
    )
    draw_arrow(ax, 0.215, 0.53, 0.245, ty + 0.058, color="#2563EB")
    draw_arrow(ax, 0.435, ty + 0.058, 0.465, ty + 0.058, color="#0D9488")
    draw_arrow(ax, 0.665, ty + 0.058, 0.725, 0.58, color="#CA8A04")

  ax.text(
      0.565,
      0.292,
      f"• • •   (Tổng N = {n_est} cây trong mô hình tốt nhất)   • • •",
      ha="center",
      va="center",
      fontsize=8.5,
      color="#64748B",
      fontweight="bold",
  )

  # 3. Majority Voting
  draw_box(
      ax,
      0.73,
      0.46,
      0.24,
      0.22,
      "Majority Voting (Tổng hợp)",
      "Kết hợp phiếu bầu / xác suất\ntrung bình từ N cây quyết định\n(Giảm phương sai & chống overfitting)",
      facecolor="#F5F3FF",
      edgecolor="#7C3AED",
      title_color="#5B21B6",
      title_size=10.2,
      subtitle_size=8.2,
  )

  # 4. Output lớp 0..6
  draw_box(
      ax,
      0.73,
      0.73,
      0.24,
      0.135,
      "Dự đoán lớp nhãn (0..6)",
      "Benign | Bot | Brute Force (Web/XSS)\nDoS (Hulk / SlowHTTPTest) | SQLi",
      facecolor="#ECFDF5",
      edgecolor="#059669",
      title_color="#065F46",
      title_size=10.0,
      subtitle_size=7.8,
  )
  draw_arrow(ax, 0.85, 0.685, 0.85, 0.725, color="#7C3AED", lw=1.8)

  # 5. Feature Importance extraction
  draw_box(
      ax,
      0.73,
      0.12,
      0.24,
      0.24,
      "Trích xuất Feature Importance",
      "Mean Decrease in Impurity (Gini)\nTop 3 đặc trưng (91,62% ở Top 20):\n1. Init Fwd Win Byts (0.1105)\n2. Pkt Len Var (0.1047)\n3. Fwd Header Len (0.0690)",
      facecolor="#FFF1F2",
      edgecolor="#E11D48",
      title_color="#9F1239",
      title_size=9.5,
      subtitle_size=7.8,
  )
  draw_arrow(ax, 0.665, 0.18, 0.725, 0.24, color="#E11D48", lw=1.6)

  plt.tight_layout()
  out_path = FIG_DIR / "model_pipeline.png"
  fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.15)
  plt.close(fig)
  return out_path


def main() -> None:
  p1 = generate_dataset_preview()
  print(f"[Saved] {p1}")
  p2 = generate_training_pipeline()
  print(f"[Saved] {p2}")
  p3 = generate_model_pipeline()
  print(f"[Saved] {p3}")


if __name__ == "__main__":
  main()