"""Tải các file CSV thô của tập dữ liệu CSE-CIC-IDS2018 từ AWS S3 công khai."""

from pathlib import Path
import boto3
from botocore import UNSIGNED
from botocore.config import Config

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BUCKET_NAME = "cse-cic-ids2018"
REGION = "ca-central-1"
OUT_DIR = PROJECT_ROOT / "data" / "raw" / "cse_cic_ids2018"
OUT_DIR.mkdir(parents=True, exist_ok=True)

s3 = boto3.client(
    "s3", region_name=REGION, config=Config(signature_version=UNSIGNED)
)

paginator = s3.get_paginator("list_objects_v2")
csv_files = []

for page in paginator.paginate(Bucket=BUCKET_NAME):
  for obj in page.get("Contents", []):
    key = obj["Key"]
    if key.lower().endswith(".csv"):
      csv_files.append((key, round(obj["Size"] / (1024 * 1024), 2)))

for idx, (key, size_mb) in enumerate(csv_files):
  print(f"[{idx}] {key} — {size_mb} MB")

target_indices = [2]
assert max(target_indices) < len(csv_files), (
    f"Chỉ có {len(csv_files)} file CSV, không đủ chỉ số {target_indices}"
)

for idx in target_indices:
  key, size_mb = csv_files[idx]
  dest = OUT_DIR / Path(key).name
  if dest.exists():
    print(f"[{idx}] Đã tồn tại: {dest}")
    continue
  print(f"[{idx}] Đang tải {key} ({size_mb} MB)...")
  s3.download_file(BUCKET_NAME, key, str(dest))
  print(f"[{idx}] Đã lưu tại: {dest}")