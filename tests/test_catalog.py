"""Tests for the distro-aware bilingual command catalog."""

from __future__ import annotations

import unittest

from pinguin_terminal.catalog import get_catalog, search_catalog
from pinguin_terminal.storage import CustomCommand


class TestCatalog(unittest.TestCase):
    def test_distro_aware_package_commands(self) -> None:
        entries = get_catalog("fedora")
        update_entry = next(e for e in entries if e.id == "pkg-update")
        self.assertIn("dnf", update_entry.resolve_command("fedora"))
        self.assertIn("apt", update_entry.resolve_command("debian"))
        self.assertIn("pacman", update_entry.resolve_command("arch"))
        self.assertIn("zypper", update_entry.resolve_command("suse"))

    def test_search_german_and_english_keywords(self) -> None:
        entries = get_catalog("fedora")
        de_hits = search_catalog(entries, query="festplatte", distro_family="fedora", lang="de")
        self.assertTrue(any(e.id == "sys-df" for e in de_hits))

        en_hits = search_catalog(entries, query="disk space", distro_family="fedora", lang="en")
        self.assertTrue(any(e.id == "sys-df" for e in en_hits))

    def test_favorites_and_custom_commands(self) -> None:
        custom = CustomCommand(
            id="custom-1",
            title="Show Kernel",
            command="uname -r",
            description="Kernel version",
        )
        entries = get_catalog("fedora", [custom])
        custom_hits = search_catalog(entries, category="custom")
        self.assertEqual(len(custom_hits), 1)
        self.assertEqual(custom_hits[0].resolve_command("fedora"), "uname -r")

        fav_hits = search_catalog(entries, category="favorites", favorites=["sys-df", "custom-1"])
        self.assertEqual({e.id for e in fav_hits}, {"sys-df", "custom-1"})


if __name__ == "__main__":
    unittest.main()
