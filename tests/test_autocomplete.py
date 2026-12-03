"""Tests for smart autocomplete and live command explanation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pinguin_terminal.autocomplete import explain_command_live, get_autocomplete_suggestions
from pinguin_terminal.i18n import set_language
from pinguin_terminal.safety import SafetyLevel


class TestAutocomplete(unittest.TestCase):
    def setUp(self) -> None:
        set_language("de")

    def tearDown(self) -> None:
        set_language("en")

    def test_command_autocomplete_with_keyword(self) -> None:
        hits = get_autocomplete_suggestions(
            text="ls",
            lang="de",
            distro_family="fedora",
            history=[],
        )
        self.assertTrue(any(h.insert_text.startswith("ls") for h in hits))

    def test_flag_and_path_autocomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Dokumente").mkdir()
            (root / "notiz.txt").write_text("hi", encoding="utf-8")

            flag_hits = get_autocomplete_suggestions(
                text="ls -",
                cwd=root,
                lang="de",
                history=[],
            )
            self.assertTrue(any(h.kind == "flag" and "-la" in h.insert_text for h in flag_hits))

            path_hits = get_autocomplete_suggestions(
                text="cat no",
                cwd=root,
                lang="de",
                history=[],
            )
            self.assertTrue(any(h.kind == "path" and h.display_text == "notiz.txt" for h in path_hits))

    def test_live_explainer_handles_combined_flags_and_sudo(self) -> None:
        info = explain_command_live("sudo ls -al", lang="de", distro_family="fedora")
        self.assertEqual(info.safety.level, SafetyLevel.SUDO)
        self.assertIn("ls", info.headline)
        joined = " ".join(info.details)
        self.assertIn("sudo", joined)
        self.assertIn("-l", joined)
        self.assertIn("-a", joined)


if __name__ == "__main__":
    unittest.main()
