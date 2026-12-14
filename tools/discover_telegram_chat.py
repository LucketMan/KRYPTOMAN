#!/usr/bin/env python3
"""Discover the private owner chat ID for the dedicated KRYPTOMAN Telegram bot."""
from __future__ import annotations

import sys

import telegram


def main() -> int:
    try:
        me = telegram.get_me()
        username = str(me.get("username") or "").lstrip("@")
        if me.get("is_bot") is not True or username.casefold() != "kryptoman_ai_bot":
            print("ERROR: configured token is not @KRYPTOMAN_AI_bot. No chat IDs were accepted.")
            return 2
        chats = telegram.discover_chat_ids()
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}")
        return 2

    private = [item for item in chats if item.get("type") == "private"]
    if not private:
        print("No private chat updates found.")
        print("Open @KRYPTOMAN_AI_bot in Telegram, press Start, send /start, then run this script again.")
        return 1

    print("Verified bot: @KRYPTOMAN_AI_bot")
    print("Private owner chat candidates:")
    for item in private:
        print(f"chat_id={item['chat_id']} type=private username={item.get('username') or '-'}")
    print("Copy your private chat_id into KRYPTOMAN_TELEGRAM_CHAT_ID. Do not post it publicly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
