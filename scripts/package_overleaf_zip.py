"""Kiểm tra, chuẩn hóa UTF-8, đồng bộ ảnh và đóng gói báo cáo LaTeX thành ZIP cho Overleaf."""

import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STAGING_DIR = PROJECT_ROOT / "build" / "overleaf_report_bundle"
SRC_FIGURES_DIR = PROJECT_ROOT / "outputs" / "reports" / "figures"
ZIP_PATH = PROJECT_ROOT / "overleaf_report_cse_cic_ids2018.zip"

TEXT_EXTENSIONS = {".tex", ".bib", ".sty", ".cls"}
IMAGE_EXTENSIONS = {".png", ".pdf", ".jpg", ".jpeg", ".eps"}
JUNK_DIR_NAMES = {".git", "__pycache__", ".ipynb_checkpoints", ".pytest_cache"}
JUNK_FILE_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}
JUNK_EXTENSIONS = {
    ".aux",
    ".log",
    ".out",
    ".toc",
    ".lof",
    ".lot",
    ".synctex.gz",
    ".fdb_latexmk",
    ".fls",
    ".bbl",
    ".blg",
    ".nav",
    ".snm",
    ".vrb",
    ".pdf",
    ".zip",
    ".parquet",
    ".joblib",
}


def is_junk_path(path: Path) -> bool:
  """Kiểm tra xem đường dẫn có phải tệp/thư mục rác hoặc tạm của LaTeX/Git/Python."""
  if any(part in JUNK_DIR_NAMES for part in path.parts):
    return True
  if path.name in JUNK_FILE_NAMES:
    return True
  name_lower = path.name.lower()
  if name_lower.endswith(".synctex.gz"):
    return True
  return path.suffix.lower() in JUNK_EXTENSIONS


def clean_staging_junk(staging_dir: Path) -> list[str]:
  """Xóa mọi tệp/thư mục tạm hoặc không hợp lệ khỏi thư mục staging."""
  removed: list[str] = []
  for root, dirs, files in os.walk(staging_dir, topdown=False):
    root_path = Path(root)
    for fname in files:
      fpath = root_path / fname
      if is_junk_path(fpath):
        fpath.unlink()
        removed.append(str(fpath.relative_to(staging_dir)))
    for dname in dirs:
      dpath = root_path / dname
      if dname in JUNK_DIR_NAMES:
        shutil.rmtree(dpath)
        removed.append(str(dpath.relative_to(staging_dir)) + "/")
  return sorted(removed)


def normalize_utf8_no_bom(file_path: Path) -> dict:
  """Xác thực/chuyển đổi tệp văn bản sang UTF-8 không BOM (LF) và kiểm tra ký tự điều khiển."""
  raw = file_path.read_bytes()
  had_bom = raw.startswith(b"\xef\xbb\xbf")
  if had_bom:
    raw = raw[3:]

  try:
    text = raw.decode("utf-8")
  except UnicodeDecodeError:
    text = raw.decode("cp1258", errors="strict")

  # Chuẩn hóa xuống dòng LF cho môi trường Linux trên Overleaf
  normalized = text.replace("\r\n", "\n").replace("\r", "\n")
  if not normalized.endswith("\n"):
    normalized += "\n"

  bad_ctrl = [
      (idx, repr(ch))
      for idx, ch in enumerate(normalized)
      if (ord(ch) < 32 and ch not in ("\n", "\t")) or ord(ch) == 127
  ]

  if had_bom or normalized != text:
    file_path.write_bytes(normalized.encode("utf-8"))

  return {
      "had_bom": had_bom,
      "control_chars": bad_ctrl,
      "text": normalized,
  }


def strip_comments(line: str) -> str:
  """Loại bỏ phần chú thích LaTeX (%) nhưng giữ nguyên ký tự \\% đã escape."""
  out = []
  i = 0
  while i < len(line):
    if line[i] == "\\" and i + 1 < len(line):
      out.append(line[i : i + 2])
      i += 2
      continue
    if line[i] == "%":
      break
    out.append(line[i])
    i += 1
  return "".join(out)


def check_tex_escapes(rel_path: str, text: str) -> list[str]:
  """Kiểm tra nhanh lỗi escape (_, %, #, ^) ngoài math mode, lstlisting và bảng."""
  warnings: list[str] = []
  in_lstlisting = False
  in_tabular = False
  in_display_math = False

  for lineno, raw_line in enumerate(text.splitlines(), start=1):
    stripped = raw_line.strip()
    if "\\begin{lstlisting}" in stripped:
      in_lstlisting = True
      continue
    if "\\end{lstlisting}" in stripped:
      in_lstlisting = False
      continue
    if in_lstlisting:
      continue

    if "\\begin{tabular" in stripped:
      in_tabular = True
    if "\\end{tabular" in stripped:
      in_tabular = False

    if "\\begin{equation}" in stripped or "\\[" in stripped:
      in_display_math = True
    if "\\end{equation}" in stripped or "\\]" in stripped:
      in_display_math = False
      continue
    if in_display_math:
      continue

    code_line = strip_comments(raw_line)
    # Bỏ qua nội dung trong inline math $...$
    no_math = re.sub(r"(?<!\\)\$.*?(?<!\\)\$", "", code_line)
    # Bỏ qua nội dung trong \label{...}, \ref{...}, \cite{...}, \includegraphics{...}, \input{...}
    no_refs = re.sub(
        r"\\(?:label|ref|cite|includegraphics(?:\[[^\]]*\])?|input|graphicspath|url|nolinkurl)\{[^}]*\}",
        "",
        no_math,
    )

    if re.search(r"(?<!\\)_", no_refs):
      warnings.append(f"{rel_path}:{lineno}: phát hiện '_' chưa escape")
    if re.search(r"(?<!\\)#", no_refs):
      warnings.append(f"{rel_path}:{lineno}: phát hiện '#' chưa escape")
    if re.search(r"(?<!\\)\^", no_refs):
      warnings.append(f"{rel_path}:{lineno}: phát hiện '^' chưa escape")
    if not in_tabular and re.search(r"(?<!\\)&", no_refs):
      warnings.append(f"{rel_path}:{lineno}: phát hiện '&' ngoài môi trường tabular")

  return warnings


def extract_graphics_info(text: str) -> tuple[list[str], list[str]]:
  """Trích xuất danh sách thư mục trong \\graphicspath và tên ảnh trong \\includegraphics."""
  gpaths: list[str] = []
  for match in re.finditer(r"\\graphicspath\{(.*?)\}", text, flags=re.DOTALL):
    for inner in re.findall(r"\{([^}]+)\}", match.group(1)):
      gpaths.append(inner.strip())

  images: list[str] = []
  for match in re.finditer(
      r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", text
  ):
    images.append(match.group(1).strip())
  return gpaths, images


def extract_inputs(text: str) -> list[str]:
  """Trích xuất các tệp được nạp qua \\input{...}."""
  inputs: list[str] = []
  for match in re.finditer(r"\\input\{([^}]+)\}", text):
    target = match.group(1).strip()
    if not target.endswith(".tex"):
      target += ".tex"
    inputs.append(target)
  return inputs


def resolve_case_sensitive(base_dir: Path, rel_target: str) -> Path | None:
  """Kiểm tra tệp tồn tại với tên khớp chính xác hoa/thường (tương thích Linux Overleaf)."""
  parts = Path(rel_target).parts
  cur = base_dir
  for part in parts:
    if not cur.is_dir():
      return None
    entries = {p.name: p for p in cur.iterdir()}
    if part not in entries:
      return None
    cur = entries[part]
  return cur if cur.is_file() else None


def sync_figures(
    referenced_images: list[str], gpaths: list[str], staging_dir: Path
) -> tuple[list[str], list[str]]:
  """Đồng bộ ảnh từ outputs/reports/figures/ vào staging/figures/ với kiểm tra hoa/thường."""
  fig_out_dir = staging_dir / "figures"
  fig_out_dir.mkdir(parents=True, exist_ok=True)

  src_entries = (
      {p.name: p for p in SRC_FIGURES_DIR.iterdir() if p.is_file()}
      if SRC_FIGURES_DIR.exists()
      else {}
  )

  copied: list[str] = []
  missing: list[str] = []
  seen: set[str] = set()

  for img in referenced_images:
    if img in seen:
      continue
    seen.add(img)

    # Tìm ảnh theo tên file gốc trong SRC_FIGURES_DIR hoặc trong staging
    img_name = Path(img).name
    if img_name in src_entries:
      src_file = src_entries[img_name]
      dest_rel = img if img.startswith("figures/") else f"figures/{img_name}"
      dest_file = staging_dir / dest_rel
      dest_file.parent.mkdir(parents=True, exist_ok=True)
      shutil.copy2(src_file, dest_file)
      copied.append(dest_rel)
      continue

    # Nếu ảnh đã nằm sẵn trong staging theo đúng graphicspath
    found = None
    for gp in [""] + gpaths:
      candidate = f"{gp}{img}" if gp else img
      found = resolve_case_sensitive(staging_dir, candidate)
      if found is not None:
        copied.append(candidate)
        break
    if found is None:
      missing.append(img)

  return sorted(set(copied)), sorted(set(missing))


def test_compile_pdflatex(staging_dir: Path) -> tuple[bool, str]:
  """Biên dịch thử main.tex trong thư mục tạm bằng pdflatex (không làm bẩn staging)."""
  pdflatex_bin = shutil.which("pdflatex")
  if not pdflatex_bin:
    return True, "Bỏ qua biên dịch thử: máy cục bộ không có pdflatex."

  with tempfile.TemporaryDirectory() as tmp:
    tmp_bundle = Path(tmp) / "bundle"
    shutil.copytree(staging_dir, tmp_bundle)
    cmd = [pdflatex_bin, "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
    for pass_idx in range(3):
      res = subprocess.run(
          cmd,
          cwd=tmp_bundle,
          capture_output=True,
          text=True,
          encoding="utf-8",
          errors="replace",
      )
      if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-25:])
        return False, f"pdflatex pass {pass_idx + 1} lỗi:\n{tail}"
    undef_lines = [
        ln for ln in res.stdout.splitlines()
        if "undefined" in ln.lower() or "may have changed" in ln.lower()
    ]
    if undef_lines:
      return False, "Cảnh báo tham chiếu chưa hội tụ:\n" + "\n".join(undef_lines)
  return True, "Biên dịch thử pdflatex (3 pass) thành công, 0 lỗi, 0 undefined reference."


def create_overleaf_zip(staging_dir: Path, zip_path: Path) -> list[tuple[str, int]]:
  """Đóng gói staging_dir thành file ZIP không mật khẩu, đặt main.tex ở gốc archive."""
  if zip_path.exists():
    zip_path.unlink()

  entries: list[tuple[str, int]] = []
  all_files = sorted(
      p for p in staging_dir.rglob("*") if p.is_file() and not is_junk_path(p)
  )

  with zipfile.ZipFile(
      zip_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
  ) as zf:
    for fpath in all_files:
      arcname = fpath.relative_to(staging_dir).as_posix()
      zf.write(fpath, arcname=arcname)
      entries.append((arcname, fpath.stat().st_size))

  return entries


def sha256_file(path: Path) -> str:
  """Tính checksum SHA-256 của tệp."""
  h = hashlib.sha256()
  with path.open("rb") as f:
    for chunk in iter(lambda: f.read(65536), b""):
      h.update(chunk)
  return h.hexdigest()


def main() -> None:
  assert STAGING_DIR.exists(), f"Không tìm thấy thư mục staging: {STAGING_DIR}"
  main_tex = STAGING_DIR / "main.tex"
  assert main_tex.exists(), f"Thiếu main.tex tại gốc staging: {main_tex}"

  # 1. Dọn dẹp tệp rác/tạm trong staging
  removed_junk = clean_staging_junk(STAGING_DIR)

  # 2. Chuẩn hóa UTF-8 không BOM & kiểm tra ký tự điều khiển / escape cho mọi tệp TeX
  tex_files = sorted(
      p for p in STAGING_DIR.rglob("*")
      if p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS
  )
  bom_fixed: list[str] = []
  ctrl_issues: list[str] = []
  escape_warnings: list[str] = []
  all_gpaths: list[str] = []
  all_images: list[str] = []
  all_inputs: list[str] = []

  for tf in tex_files:
    rel = tf.relative_to(STAGING_DIR).as_posix()
    info = normalize_utf8_no_bom(tf)
    if info["had_bom"]:
      bom_fixed.append(rel)
    if info["control_chars"]:
      ctrl_issues.append(f"{rel}: {info['control_chars']}")
    if tf.suffix.lower() == ".tex":
      escape_warnings.extend(check_tex_escapes(rel, info["text"]))
      gpaths, imgs = extract_graphics_info(info["text"])
      all_gpaths.extend(gpaths)
      all_images.extend(imgs)
      all_inputs.extend(extract_inputs(info["text"]))

  # 3. Kiểm tra khớp tên file \input{} (phân biệt hoa/thường)
  missing_inputs = [
      inp for inp in sorted(set(all_inputs))
      if resolve_case_sensitive(STAGING_DIR, inp) is None
  ]

  # 4. Đồng bộ và kiểm tra ảnh tham chiếu
  copied_figs, missing_figs = sync_figures(all_images, all_gpaths, STAGING_DIR)

  # 5. Kiểm tra compiler pdflatex cục bộ trên bản sao tạm
  compile_ok, compile_msg = test_compile_pdflatex(STAGING_DIR)

  # 6. Đóng gói ZIP không mật khẩu
  zip_entries = create_overleaf_zip(STAGING_DIR, ZIP_PATH)
  digest = sha256_file(ZIP_PATH)

  print("=" * 72)
  print("BÁO CÁO ĐÓNG GÓI OVERLEAF LATEX BUNDLE")
  print("=" * 72)
  print(f"Staging dir   : {STAGING_DIR}")
  print(f"ZIP output    : {ZIP_PATH} ({ZIP_PATH.stat().st_size:,} bytes)")
  print(f"SHA-256       : {digest}")
  print(f"Junk removed  : {removed_junk if removed_junk else 'Không có'}")
  print(f"BOM stripped  : {bom_fixed if bom_fixed else 'Không có (100% UTF-8 no BOM)'}")
  print(f"Control chars : {ctrl_issues if ctrl_issues else 'Không phát hiện'}")
  print(f"Missing inputs: {missing_inputs if missing_inputs else 'Không có'}")
  print(f"Missing images: {missing_figs if missing_figs else 'Không có'}")
  print(f"Compile check : {compile_msg}")
  if escape_warnings:
    print("\n[Cảnh báo escape tiềm ẩn]:")
    for w in escape_warnings:
      print("  -", w)
  else:
    print("Escape check  : Sạch (không phát hiện ký tự đặc biệt chưa escape)")

  print(f"\nDanh sách tệp trong ZIP ({len(zip_entries)} tệp):")
  for arcname, size in zip_entries:
    print(f"  - {arcname} ({size:,} bytes)")
  print("=" * 72)

  assert not ctrl_issues, f"Phát hiện ký tự điều khiển: {ctrl_issues}"
  assert not missing_inputs, f"Thiếu file \\input: {missing_inputs}"
  assert not missing_figs, f"Thiếu ảnh tham chiếu: {missing_figs}"
  assert compile_ok, compile_msg


if __name__ == "__main__":
  main()
