from __future__ import annotations

import os
import shutil
import zipfile
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "KRYPTOMAN_SOURCE.zip"
SKIP_PARTS = {
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".git", ".github", ".venv", "venv", "node_modules",
    "data", "logs", "secrets", "credentials", "backups",
}
ALLOWED_SUFFIXES = {".py", ".md", ".txt", ".yml", ".yaml", ".toml", ".ini", ".sql"}
ALLOWED_NAMES = {".gitignore", ".env.example"}
SENSITIVE_NAME_MARKERS = ("secret", "credential", "password", "token", "private")
MAX_ARCHIVE_FILES = 5000
MAX_UNCOMPRESSED_BYTES = 250 * 1024 * 1024


def safe_target(name: str) -> Path | None:
    """Return a destination only for safe, source-like archive paths."""
    normalized = str(name).replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
        return None
    if any(part.lower() in SKIP_PARTS for part in path.parts):
        return None
    filename = path.name
    lowered = filename.lower()
    if lowered == "kryptoman_source.zip" or any(marker in lowered for marker in SENSITIVE_NAME_MARKERS):
        return None
    if lowered.startswith(".env") and filename != ".env.example":
        return None
    if filename not in ALLOWED_NAMES and path.suffix.lower() not in ALLOWED_SUFFIXES:
        return None
    return ROOT.joinpath(*path.parts)


def main() -> None:
    if not ARCHIVE.is_file():
        raise SystemExit("KRYPTOMAN_SOURCE.zip was not found in repository root")

    with TemporaryDirectory(prefix="kryptoman-import-") as tmp:
        tmp_path = Path(tmp)
        with zipfile.ZipFile(ARCHIVE) as archive:
            members = [info for info in archive.infolist() if not info.is_dir() and safe_target(info.filename)]
            if len(members) > MAX_ARCHIVE_FILES:
                raise SystemExit(f"Archive contains too many eligible files: {len(members)}")
            total_size = sum(info.file_size for info in members)
            if total_size > MAX_UNCOMPRESSED_BYTES:
                raise SystemExit("Archive exceeds the 250 MiB uncompressed import limit")

            for info in members:
                relative = PurePosixPath(info.filename.replace("\\", "/"))
                extracted = tmp_path.joinpath(*relative.parts)
                extracted.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, extracted.open("wb") as target:
                    shutil.copyfileobj(source, target)

        imported = 0
        skipped_existing = 0
        overwrite = os.getenv("KRYPTOMAN_IMPORT_OVERWRITE", "").strip() == "1"
        for source in tmp_path.rglob("*"):
            if not source.is_file():
                continue
            relative = source.relative_to(tmp_path)
            target = safe_target(relative.as_posix())
            if target is None:
                continue
            if target.exists() and not overwrite:
                skipped_existing += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            imported += 1

    # Preserve the original archive as a recoverable source/backup.
    print(
        f"Imported {imported} sanitized KRYPTOMAN source files; "
        f"skipped {skipped_existing} existing files; original archive preserved. "
        "Set KRYPTOMAN_IMPORT_OVERWRITE=1 to replace existing files."
    )


if __name__ == "__main__":
    main()
