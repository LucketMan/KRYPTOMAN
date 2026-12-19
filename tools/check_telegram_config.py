#!/usr/bin/env python3
"""Safe preflight for the dedicated KRYPTOMAN Telegram configuration.

Never prints the bot token, chat ID, or any secret value. Use --live to verify
the configured token against @KRYPTOMAN_AI_bot and the configured private chat.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
SECRETS_ENV_FILE = Path("/secrets/.env")
sys.path.insert(0, str(ROOT))


def env_file_candidates() -> list[Path]:
    paths = []
    explicit_path = os.getenv("KRYPTOMAN_ENV_FILE", "").strip()
    if explicit_path:
        paths.append(Path(explicit_path).expanduser())
    paths.extend((ENV_FILE, SECRETS_ENV_FILE))
    unique = []
    seen = set()
    for path in paths:
        identity = str(path.expanduser().resolve(strict=False))
        if identity not in seen:
            seen.add(identity)
            unique.append(path.expanduser())
    return unique


def local_env_keys() -> tuple[set[str], list[str]]:
    found: set[str] = set()
    duplicates: list[str] = []
    seen: set[str] = set()
    for env_path in env_file_candidates():
        if not env_path.is_file():
            continue
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            if key in seen:
                duplicates.append(key)
            seen.add(key)
            if value:
                found.add(key)
    return found, duplicates


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true",
                        help="make read-only Telegram getMe/getChat checks")
    args = parser.parse_args()

    try:
        import telegram as telegram_component
    except Exception as exc:
        print(f"ERROR: cannot import the project telegram.py: {type(exc).__name__}: {exc}")
        return 2

    status = telegram_component.get_status()
    file_keys, duplicates = local_env_keys()
    required = ("KRYPTOMAN_TELEGRAM_BOT_TOKEN", "KRYPTOMAN_TELEGRAM_CHAT_ID")

    print("KRYPTOMAN TELEGRAM CONFIGURATION PREFLIGHT")
    print(f"Project directory: {ROOT}")
    existing_env_files = [path for path in env_file_candidates() if path.is_file()]
    print("Environment files checked: " + (", ".join(str(path) for path in existing_env_files) if existing_env_files else "none"))
    for env_path in existing_env_files:
        try:
            mode = env_path.stat().st_mode & 0o777
            print(f"Environment file permissions ({env_path}): {mode:04o}")
            if os.name == "posix" and mode & 0o077:
                print(f"WARNING: {env_path} is readable by group/others; recommended permissions are 0600.")
        except OSError:
            pass

    failed = False
    for key in required:
        process_present = bool(os.getenv(key))
        file_present = key in file_keys
        module_present = bool(status.get("token_present" if key.endswith("BOT_TOKEN") else "chat_id_present"))
        print(f"{key}: {'PRESENT' if module_present else 'MISSING'} "
              f"(process={'yes' if process_present else 'no'}, env-file={'yes' if file_present else 'no'})")
        if not module_present:
            failed = True

    if duplicates:
        print("WARNING: duplicate environment-file keys found: " + ", ".join(sorted(set(duplicates))))
    if failed or not status.get("configured"):
        print("RESULT: NOT CONFIGURED.")
        print("Required names must be present in the process environment, KRYPTOMAN_ENV_FILE, the project .env, or /secrets/.env.")
        print("Do not paste token values into chat. Restart the terminal/Codespace after changing Codespaces Secrets.")
        return 2

    print(f"Telegram polling enabled: {'YES' if status.get('polling_enabled') else 'NO'}")
    if args.live:
        try:
            identity = telegram_component.verify_identity("KRYPTOMAN_AI_bot")
        except Exception as exc:
            print(f"LIVE IDENTITY CHECK: FAILED ({type(exc).__name__}: {exc})")
            return 3
        print("LIVE IDENTITY CHECK: PASS")
        print(f"Bot username: @{identity.get('bot_username')}")
        print(f"Private destination verified: {'YES' if identity.get('chat_id_verified') else 'NO'}")
    else:
        print("Live identity not checked. Re-run with --live for read-only Telegram verification.")

    print("RESULT: CONFIGURATION PREFLIGHT PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
