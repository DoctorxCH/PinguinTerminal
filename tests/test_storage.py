"""Tests for user settings and custom command persistence."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pinguin_terminal.storage import AppSettings, CustomCommand, UserStorage


class TestStorage(unittest.TestCase):
    def test_settings_and_custom_commands_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = UserStorage(config_dir=Path(tmp))
            settings = AppSettings(
                theme="retro_amber",
                font_size=14,
                show_sidebar=False,
                show_helper_bar=True,
                favorites=["sys-df", "net-ip"],
            )
            storage.save_settings(settings)
            loaded = storage.load_settings()
            self.assertEqual(loaded.theme, "retro_amber")
            self.assertEqual(loaded.font_size, 14)
            self.assertFalse(loaded.show_sidebar)
            self.assertEqual(loaded.favorites, ["sys-df", "net-ip"])

            customs = [
                CustomCommand(
                    id="c1",
                    title="My Backup",
                    command="rsync -av ~/Docs /mnt/backup",
                    description="Sync docs",
                )
            ]
            storage.save_custom_commands(customs)
            loaded_customs = storage.load_custom_commands()
            self.assertEqual(len(loaded_customs), 1)
            self.assertEqual(loaded_customs[0].title, "My Backup")


if __name__ == "__main__":
    unittest.main()
