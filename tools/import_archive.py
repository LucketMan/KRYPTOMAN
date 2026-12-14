from __future__ import annotations

import shutil
import zipfile
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "KRYPTOMAN_SOURCE.zip"
SKIP_PARTS = {"__pycache__", ".pytest_cache", "data", ".git", ".venv", "venv"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".sqlite", ".sqlite3", ".db", ".pem", ".key"}
ALLOWED_SUFFIXES = {".py", ".md", ".txt", ".yml", ".yaml", ".toml", ".ini"}
ALLOWED_NAMES = {".gitignore", ".env.example"}

def safe_target(name: str) -> Path | None:
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or any(part in SKIP_PARTS for part in p.parts):
        return None
    if p.name == "KRYPTOMAN_SOURCE.zip" or p.suffix.lower() in SKIP_SUFFIXES:
        return None
    if p.name not in ALLOWED_NAMES and p.suffix.lower() not in ALLOWED_SUFFIXES:
        return None
    return ROOT.joinpath(*p.parts)

def main() -> None:
    if not ARCHIVE.is_file():
        raise SystemExit("KRYPTOMAN_SOURCE.zip was not found in repository root")
    with TemporaryDirectory(prefix="kryptoman-import-") as tmp:
        tmp_path = Path(tmp)
        with zipfile.ZipFile(ARCHIVE) as zf:
            for info in zf.infolist():
                target = safe_target(info.filename)
                if target is None or info.is_dir():
                    continue
                extracted = tmp_path / PurePosixPath(info.filename)
                extracted.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, extracted.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        for src in tmp_path.rglob("*"):
            if not src.is_file():
                continue
            rel = src.relative_to(tmp_path)
            target = safe_target(rel.as_posix())
            if target is None:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
    ARCHIVE.unlink()
    print("Imported sanitized KRYPTOMAN source files; archive removed.")

if __name__ == "__main__":
    main()
