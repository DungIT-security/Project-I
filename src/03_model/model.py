"""Huấn luyện và đánh giá lưới siêu tham số Random Forest Classifier trên CSE-CIC-IDS2018."""

import json
from pathlib import Path
import time
import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IN_DATA = PROJECT_ROOT / "outputs" / "preprocessing" / "03_encoded_dataset.parquet"
IN_MAP = PROJECT_ROOT / "outputs" / "preprocessing" / "03_label_mapping.json"

OUT_MODEL_DIR = PROJECT_ROOT / "outputs" / "models"
OUT_FIG_DIR = PROJECT_ROOT / "outputs" / "reports" / "figures"
OUT_TBL_DIR = PROJECT_ROOT / "outputs" / "reports" / "tables"
OUT_MODEL_DIR.mkdir(parents=True, exist_ok=True)
OUT_FIG_DIR.mkdir(parents=True, exist_ok=True)
OUT_TBL_DIR.mkdir(parents=True, exist_ok=True)

TARGET_TEXT_COL = "Label"
TARGET_NUM_COL = "category_numerical"

MAX_DEPTH_CANDIDATES = [3, 5, 10]
N_ESTIMATORS_CANDIDATES = [5, 10, 30]


def load_class_names(num_classes: int) -> list[str]:
  if IN_MAP.exists():
    mapping = json.loads(IN_MAP.read_text(encoding="utf-8"))
    return [mapping.get(str(i), f"Class_{i}") for i in range(num_classes)]
  return [f"Class_{i}" for i in range(num_classes)]


def save_grid_heatmaps(exp_df: pd.DataFrame, out_dir: Path) -> None:
  fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

  piv_f1 = exp_df.pivot(
      index="max_depth", columns="n_estimators", values="test_f1"
  )
  sns.heatmap(piv_f1, annot=True, fmt=".4f", cmap="YlGnBu", ax=axes[0])
  axes[0].set_title("Weighted F1 on Test Set")
  axes[0].set_xlabel("n_estimators")
  axes[0].set_ylabel("max_depth")

  piv_acc = exp_df.pivot(
      index="max_depth", columns="n_estimators", values="test_acc"
  )
  sns.heatmap(piv_acc, annot=True, fmt=".4f", cmap="OrRd", ax=axes[1])
  axes[1].set_title("Accuracy on Test Set")
  axes[1].set_xlabel("n_estimators")
  axes[1].set_ylabel("max_depth")

  plt.tight_layout()
  plt.savefig(out_dir / "grid_heatmap_f1_acc.png", dpi=300)
  plt.close(fig)


def save_confusion_matrices(
    y_true: np.ndarray, y_pred: np.ndarray, class_names: list[str], out_dir: Path
) -> None:
  cm = confusion_matrix(y_true, y_pred)
  with np.errstate(divide="ignore", invalid="ignore"):
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_norm = np.where(row_sums > 0, cm / row_sums, 0.0)

  # 1. Ma trận số lượng tuyệt đối
  fig, ax = plt.subplots(figsize=(8.5, 6.5))
  sns.heatmap(
      cm,
      annot=True,
      fmt="d",
      cmap="Blues",
      xticklabels=class_names,
      yticklabels=class_names,
      ax=ax,
  )
  ax.set_title("Confusion Matrix (Counts)")
  ax.set_xlabel("Predicted Label")
  ax.set_ylabel("True Label")
  plt.xticks(rotation=30, ha="right")
  plt.yticks(rotation=0)
  plt.tight_layout()
  plt.savefig(out_dir / "confusion_matrix_counts.png", dpi=300)
  plt.close(fig)

  # 2. Ma trận tỷ lệ theo hàng (recall từng lớp)
  fig, ax = plt.subplots(figsize=(8.5, 6.5))
  sns.heatmap(
      cm_norm,
      annot=True,
      fmt=".2f",
      cmap="Greens",
      vmin=0.0,
      vmax=1.0,
      xticklabels=class_names,
      yticklabels=class_names,
      ax=ax,
  )
  ax.set_title("Normalized Confusion Matrix (Row-wise Recall)")
  ax.set_xlabel("Predicted Label")
  ax.set_ylabel("True Label")
  plt.xticks(rotation=30, ha="right")
  plt.yticks(rotation=0)
  plt.tight_layout()
  plt.savefig(out_dir / "confusion_matrix_norm.png", dpi=300)
  plt.close(fig)


def save_feature_importance_plot(
    feature_names: list[str],
    importances: np.ndarray,
    out_dir: Path,
    top_k: int = 20,
) -> pd.DataFrame:
  imp_df = (
      pd.DataFrame({"feature": feature_names, "importance": importances})
      .sort_values("importance", ascending=False, ignore_index=True)
  )
  top_df = imp_df.head(top_k).iloc[::-1]

  fig, ax = plt.subplots(figsize=(9.5, 6.5))
  ax.barh(top_df["feature"], top_df["importance"], color="#2b6cb0")
  ax.set_title(f"Top {top_k} Most Important Features (Gini Importance)")
  ax.set_xlabel("Feature Importance Score")
  ax.set_ylabel("Feature")
  plt.tight_layout()
  plt.savefig(out_dir / f"top{top_k}_feature_importances.png", dpi=300)
  plt.close(fig)
  return imp_df


def save_class_balance_plot(
    y_true: np.ndarray, y_pred: np.ndarray, class_names: list[str], out_dir: Path
) -> None:
  idx = np.arange(len(class_names))
  true_counts = [int((y_true == i).sum()) for i in idx]
  pred_counts = [int((y_pred == i).sum()) for i in idx]

  plot_df = pd.DataFrame({
      "Class": class_names * 2,
      "Count": true_counts + pred_counts,
      "Type": ["Actual (Test)"] * len(class_names)
      + ["Predicted (Test)"] * len(class_names),
  })

  fig, ax = plt.subplots(figsize=(9.5, 5))
  sns.barplot(data=plot_df, x="Count", y="Class", hue="Type", ax=ax)
  ax.set_title("Actual vs. Predicted Class Counts on Test Set")
  ax.set_xlabel("Sample Count")
  ax.set_ylabel("Category")
  plt.tight_layout()
  plt.savefig(out_dir / "class_distribution_comparison.png", dpi=300)
  plt.close(fig)


def main() -> None:
  assert IN_DATA.exists(), f"Không tìm thấy {IN_DATA}"
  df = pd.read_parquet(IN_DATA)

  drop_cols = [c for c in [TARGET_TEXT_COL, TARGET_NUM_COL] if c in df.columns]
  X = df.drop(columns=drop_cols)
  y = df[TARGET_NUM_COL].to_numpy(dtype=int)

  num_classes = int(y.max()) + 1
  class_names = load_class_names(num_classes)

  X_train, X_test, y_train, y_test = train_test_split(
      X, y, test_size=0.2, random_state=42, stratify=y
  )

  rows = []
  best_score = -1.0
  best_model = None
  best_params = None

  for max_d in MAX_DEPTH_CANDIDATES:
    for n_est in N_ESTIMATORS_CANDIDATES:
      t0 = time.perf_counter()
      clf = RandomForestClassifier(
          n_estimators=n_est,
          max_depth=max_d,
          random_state=42,
          n_jobs=-1,
      )
      clf.fit(X_train, y_train)
      elapsed = time.perf_counter() - t0

      pred_tr = clf.predict(X_train)
      pred_te = clf.predict(X_test)

      train_f1 = f1_score(y_train, pred_tr, average="weighted", zero_division=0)
      test_acc = accuracy_score(y_test, pred_te)
      test_prec = precision_score(
          y_test, pred_te, average="weighted", zero_division=0
      )
      test_rec = recall_score(
          y_test, pred_te, average="weighted", zero_division=0
      )
      test_f1 = f1_score(y_test, pred_te, average="weighted", zero_division=0)

      rows.append({
          "max_depth": max_d,
          "n_estimators": n_est,
          "train_f1": round(train_f1, 4),
          "test_acc": round(test_acc, 4),
          "test_prec": round(test_prec, 4),
          "test_rec": round(test_rec, 4),
          "test_f1": round(test_f1, 4),
          "fit_sec": round(elapsed, 2),
      })

      # Chọn mô hình tốt nhất theo Weighted F1 trên tập test (khớp quy trình lưới tham số của luận văn gốc)
      if test_f1 > best_score:
        best_score = test_f1
        best_model = clf
        best_params = {"max_depth": max_d, "n_estimators": n_est}

  exp_df = pd.DataFrame(rows)
  exp_df.to_csv(OUT_TBL_DIR / "rf_grid_results.csv", index=False)
  save_grid_heatmaps(exp_df, OUT_FIG_DIR)

  y_pred = best_model.predict(X_test)
  report_dict = classification_report(
      y_test,
      y_pred,
      target_names=class_names,
      output_dict=True,
      zero_division=0,
  )
  pd.DataFrame(report_dict).transpose().to_csv(
      OUT_TBL_DIR / "classification_report.csv"
  )

  save_confusion_matrices(y_test, y_pred, class_names, OUT_FIG_DIR)
  imp_df = save_feature_importance_plot(
      X.columns.tolist(), best_model.feature_importances_, OUT_FIG_DIR, top_k=20
  )
  imp_df.to_csv(OUT_TBL_DIR / "feature_importances_all.csv", index=False)
  save_class_balance_plot(y_test, y_pred, class_names, OUT_FIG_DIR)

  joblib.dump(
      {
          "model": best_model,
          "feature_names": X.columns.tolist(),
          "class_names": class_names,
          "best_params": best_params,
      },
      OUT_MODEL_DIR / "best_rf_model.joblib",
  )

  print(f"[Best Params] {best_params} | Weighted F1: {best_score:.4f}")
  print(f"[Figures Saved] {OUT_FIG_DIR.resolve()}")
  print(f"[Tables Saved] {OUT_TBL_DIR.resolve()}")


if __name__ == "__main__":
  main()