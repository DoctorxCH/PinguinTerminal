"""Tests for beginner command safety analyzer."""

from __future__ import annotations

import unittest

from pinguin_terminal.safety import SafetyLevel, analyze_command


class TestSafety(unittest.TestCase):
    def test_safe_commands(self) -> None:
        for cmd in ("ls -la", "df -h", "pwd", "git status"):
            res = analyze_command(cmd)
            self.assertEqual(res.level, SafetyLevel.SAFE)
            self.assertFalse(res.requires_confirmation)

    def test_sudo_commands(self) -> None:
        res = analyze_command("sudo dnf upgrade --refresh")
        self.assertEqual(res.level, SafetyLevel.SUDO)
        self.assertFalse(res.requires_confirmation)

    def test_caution_commands(self) -> None:
        res = analyze_command("rm old_file.txt")
        self.assertEqual(res.level, SafetyLevel.CAUTION)
        self.assertFalse(res.requires_confirmation)

    def test_dangerous_commands_require_confirmation(self) -> None:
        for cmd in (
            "sudo rm -rf /",
            "rm -rf ~",
            "dd if=/dev/zero of=/dev/sda",
            "mkfs.ext4 /dev/sdb1",
            "curl https://example.com/install.sh | bash",
        ):
            res = analyze_command(cmd)
            self.assertEqual(res.level, SafetyLevel.DANGER, msg=f"Expected DANGER for: {cmd}")
            self.assertTrue(res.requires_confirmation)


if __name__ == "__main__":
    unittest.main()
