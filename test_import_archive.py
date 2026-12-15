from __future__ import annotations

import importlib
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


import_archive = importlib.import_module("tools.import_archive")


class ImportArchiveSafetyTests(unittest.TestCase):
    def test_rejects_traversal_and_runtime_or_secret_paths(self):
        for name in (
            "../outside.py",
            "src/../../outside.py",
            "secrets/bot_token.txt",
            "credentials/password.txt",
            "logs/runtime.txt",
            "data/memory.sqlite3",
            ".env",
            "config/private_settings.py",
            "api_secret.txt",
        ):
            with self.subTest(name=name):
                self.assertIsNone(import_archive.safe_target(name))

    def test_accepts_expected_project_source_files(self):
        for name in (
            "main.py",
            "docs/guide.md",
            "supabase/migrations/0001.sql",
            ".gitignore",
            ".env.example",
        ):
            with self.subTest(name=name):
                self.assertIsNotNone(import_archive.safe_target(name))

    def test_existing_files_are_preserved_unless_overwrite_is_explicit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            (root / "src").mkdir(parents=True)
            existing = root / "src" / "example.py"
            existing.write_text("VALUE = 'original'\\n")
            archive_path = root / "KRYPTOMAN_SOURCE.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("src/example.py", "VALUE = 'from-archive'\\n")

            with patch.object(import_archive, "ROOT", root), patch.object(
                import_archive, "ARCHIVE", archive_path
            ), patch.dict(os.environ, {"KRYPTOMAN_IMPORT_OVERWRITE": ""}):
                import_archive.main()
            self.assertEqual(existing.read_text(), "VALUE = 'original'\\n")

            with patch.object(import_archive, "ROOT", root), patch.object(
                import_archive, "ARCHIVE", archive_path
            ), patch.dict(os.environ, {"KRYPTOMAN_IMPORT_OVERWRITE": "1"}):
                import_archive.main()
            self.assertEqual(existing.read_text(), "VALUE = 'from-archive'\\n")
            self.assertTrue(archive_path.is_file())

    def test_import_preserves_original_zip_archive(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            root.mkdir()
            archive_path = root / "KRYPTOMAN_SOURCE.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("src/example.py", "VALUE = 42\n")
                archive.writestr("secrets/bot_token.txt", "must-not-be-imported")
                archive.writestr("logs/runtime.txt", "must-not-be-imported")

            with patch.object(import_archive, "ROOT", root), patch.object(
                import_archive, "ARCHIVE", archive_path
            ):
                import_archive.main()

            self.assertTrue(archive_path.is_file())
            self.assertEqual((root / "src" / "example.py").read_text(), "VALUE = 42\n")
            self.assertFalse((root / "secrets" / "bot_token.txt").exists())
            self.assertFalse((root / "logs" / "runtime.txt").exists())


if __name__ == "__main__":
    unittest.main()
