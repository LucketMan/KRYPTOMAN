#!/usr/bin/env python3
"""Conservative cleanup for the persistent KRYPTOMAN self-hosted Actions runner.

Never deletes the active project, Git metadata, secrets, databases, logs, artifacts,
virtual environments, tool caches, or the runner installation itself.
"""
from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

PROJECT = Path(os.environ.get("KRYPTOMAN_ROOT", "/workspaces/KRYPTOMAN")).resolve()
_workspace_env = Path(os.environ["RUNNER_WORKSPACE"]).resolve() if os.environ.get("RUNNER_WORKSPACE") else None
# Only treat a directory literally named _work as the runner workspace root.
# If GitHub changes the environment layout, skip workspace deletion entirely.
WORKSPACE = None
if _workspace_env:
    WORKSPACE = next((p for p in (_workspace_env, *_workspace_env.parents) if p.name == "_work"), None)
CURRENT = Path(os.environ.get("GITHUB_WORKSPACE", "")).resolve() if os.environ.get("GITHUB_WORKSPACE") else None
RUNNER_TEMP = Path(os.environ.get("RUNNER_TEMP", "")).resolve() if os.environ.get("RUNNER_TEMP") else None
RUNNER_ROOT = WORKSPACE.parent if WORKSPACE else None
NOW = time.time()
WORKSPACE_TTL = 24 * 60 * 60
TEMP_TTL = 24 * 60 * 60
DIAG_TTL = 14 * 24 * 60 * 60
STALE_RESIDUE_WARNING_BYTES = 50 * 1024 * 1024
PROTECTED_PROJECT_PARTS = {
    ".git", ".venv", "venv", "env", "data", "logs", "artifacts",
    "backups", "secrets", "credentials", "supabase_data",
}

def inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False

def latest_mtime(path: Path) -> float:
    newest = path.stat().st_mtime
    try:
        for item in path.rglob("*"):
            try:
                newest = max(newest, item.lstat().st_mtime)
            except OSError:
                continue
    except OSError:
        pass
    return newest

def remove_tree(path: Path, allowed_root: Path, label: str) -> int:
    if path.is_symlink() or not path.is_dir():
        return 0
    resolved = path.resolve()
    if resolved == allowed_root or not inside(resolved, allowed_root):
        print(f"SKIP unsafe {label}: {path}")
        return 0
    size = 0
    try:
        size = sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink())
        shutil.rmtree(path)
        print(f"REMOVED {label}: {path} ({size} bytes)")
        return size
    except OSError as exc:
        print(f"SKIP {label}: {path}: {type(exc).__name__}: {exc}")
        return 0

def clean_project_caches() -> int:
    if not PROJECT.is_dir() or PROJECT.is_symlink():
        print(f"PROJECT_NOT_FOUND: {PROJECT}")
        return 0
    removed = 0
    cache_names = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    for root, dirs, files in os.walk(PROJECT, topdown=True, followlinks=False):
        base = Path(root)
        rel = base.relative_to(PROJECT)
        if any(part in PROTECTED_PROJECT_PARTS for part in rel.parts):
            dirs[:] = []
            continue
        for name in list(dirs):
            if name in cache_names:
                removed += remove_tree(base / name, PROJECT, "regenerable project cache")
                dirs.remove(name)
        dirs[:] = [d for d in dirs if d not in PROTECTED_PROJECT_PARTS]
        for name in files:
            if name.endswith(".pyc"):
                p = base / name
                try:
                    size = p.stat().st_size
                    p.unlink()
                    removed += size
                except OSError:
                    pass
    print(f"PROJECT_CACHE_BYTES_REMOVED={removed}")
    return removed

def clean_stale_workspaces() -> int:
    if not WORKSPACE or not WORKSPACE.is_dir() or WORKSPACE.is_symlink():
        print("RUNNER_WORKSPACE_UNAVAILABLE; skipping workspace cleanup")
        return 0
    removed = 0
    stale_candidates = []
    for child in WORKSPACE.iterdir():
        if child.name in {"_tool", "_temp"} or child.is_symlink() or not child.is_dir():
            continue
        resolved = child.resolve()
        if CURRENT and (inside(CURRENT, resolved) or inside(resolved, CURRENT)):
            print(f"PRESERVED_ACTIVE_WORKSPACE: {child}")
            continue
        try:
            age = NOW - latest_mtime(child)
            if age >= WORKSPACE_TTL:
                size = sum(p.stat().st_size for p in child.rglob("*") if p.is_file() and not p.is_symlink())
                stale_candidates.append((child, size))
        except OSError:
            continue
    stale_total = sum(size for _, size in stale_candidates)
    print(f"STALE_WORKSPACE_BYTES_BEFORE_CLEANUP={stale_total}")
    if stale_total > STALE_RESIDUE_WARNING_BYTES:
        print("WARNING: stale disposable runner residue exceeded the 50 MiB review threshold.")
    for child, _ in stale_candidates:
        removed += remove_tree(child, WORKSPACE, "stale runner workspace")
    print(f"STALE_WORKSPACE_BYTES_REMOVED={removed}")
    return removed

def clean_old_temp() -> int:
    # GitHub Actions manages RUNNER_TEMP; its layout varies by runner version.
    # Never recursively clean it from a project maintenance script.
    print("RUNNER_TEMP_PRESERVED; GitHub Actions owns this directory")
    return 0

def clean_old_runner_diagnostics() -> int:
    if not RUNNER_ROOT:
        print("RUNNER_ROOT_UNAVAILABLE; skipping diagnostic cleanup")
        return 0
    diag = RUNNER_ROOT / "_diag"
    if not diag.is_dir() or diag.is_symlink():
        return 0
    removed = 0
    cutoff = NOW - DIAG_TTL
    for p in diag.glob("*.log"):
        if p.is_symlink() or not p.is_file():
            continue
        try:
            if p.stat().st_mtime < cutoff:
                size = p.stat().st_size
                p.unlink()
                removed += size
                print(f"REMOVED old runner diagnostic log: {p.name} ({size} bytes)")
        except OSError:
            continue
    print(f"OLD_RUNNER_DIAGNOSTIC_BYTES_REMOVED={removed}")
    return removed

def main() -> None:
    print("=== KRYPTOMAN RUNNER MAINTENANCE ===")
    print(f"PROJECT={PROJECT}")
    print(f"RUNNER_WORKSPACE={WORKSPACE}")
    print("POLICY: project caches each successful run; stale job workspaces after 24h; runner diagnostic logs after 14d.")
    print("PRESERVED: active project, .git, secrets, Supabase/database data, project logs/artifacts, virtualenvs, runner installation and _tool cache.")
    total = 0
    total += clean_project_caches()
    total += clean_stale_workspaces()
    total += clean_old_temp()
    total += clean_old_runner_diagnostics()
    print(f"TOTAL_BYTES_REMOVED={total}")
    print("RUNNER_MAINTENANCE=COMPLETE")

if __name__ == "__main__":
    main()
