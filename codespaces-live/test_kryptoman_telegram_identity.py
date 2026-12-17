import unittest
from unittest.mock import patch

import telegram


class KryptomanTelegramIdentityTests(unittest.TestCase):
    def test_accepts_only_the_dedicated_bot_and_private_chat(self):
        with patch.object(telegram, "is_configured", return_value=True), patch.object(telegram, "_CHAT_ID", "12345"), \
             patch.object(telegram, "get_me", return_value={"is_bot": True, "username": "KRYPTOMAN_AI_bot"}), \
             patch.object(telegram, "_api", return_value={"ok": True, "result": {"id": 12345, "type": "private"}}):
            result = telegram.verify_identity()
        self.assertTrue(result["ok"])
        self.assertEqual(result["bot_username"], "KRYPTOMAN_AI_bot")
        self.assertEqual(result["chat_type"], "private")

    def test_rejects_a_different_bot_token(self):
        with patch.object(telegram, "is_configured", return_value=True), patch.object(telegram, "_CHAT_ID", "12345"), \
             patch.object(telegram, "get_me", return_value={"is_bot": True, "username": "OLD_BOT"}):
            with self.assertRaises(telegram.TelegramError):
                telegram.verify_identity()

    def test_rejects_a_group_destination(self):
        with patch.object(telegram, "is_configured", return_value=True), patch.object(telegram, "_CHAT_ID", "12345"), \
             patch.object(telegram, "get_me", return_value={"is_bot": True, "username": "KRYPTOMAN_AI_bot"}), \
             patch.object(telegram, "_api", return_value={"ok": True, "result": {"id": -100123, "type": "supergroup"}}):
            with self.assertRaises(telegram.TelegramError):
                telegram.verify_identity()

    def test_refuses_to_start_without_token_and_private_chat(self):
        with patch.object(telegram, "is_configured", return_value=False):
            with self.assertRaises(telegram.TelegramError):
                telegram.verify_identity()


if __name__ == "__main__":
    unittest.main()
