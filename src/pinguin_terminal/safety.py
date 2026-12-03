"""Safety analyzer for Linux shell commands to protect beginners from mistakes."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple

from .i18n import t


class SafetyLevel(str, Enum):
    """Risk classification for shell commands."""

    SAFE = "safe"
    SUDO = "sudo"
    CAUTION = "caution"
    DANGER = "danger"


@dataclass(frozen=True)
class SafetyAssessment:
    """Result of analyzing a shell command before execution."""

    level: SafetyLevel
    reason: str
    requires_confirmation: bool


# Patterns ordered from highest severity to lowest
_DANGER_RULES: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r":\(\)\s*\{.*:\|:.*\}"), "safety.danger_fork_bomb"),
    (re.compile(r"\brm\s+[^\n]*-[^\s]*r[^\s]*f[^\s]*\s+(/\*|/|~|\$HOME)(?=\s|$)"), "safety.danger_rm_root"),
    (re.compile(r"\brm\s+[^\n]*-[^\s]*f[^\s]*r[^\s]*\s+(/\*|/|~|\$HOME)(?=\s|$)"), "safety.danger_rm_root"),
    (re.compile(r"\brm\s+[^\n]*(--no-preserve-root)\b"), "safety.danger_rm_root"),
    (re.compile(r"\bmkfs(\.[a-z0-9]+)?\b"), "safety.danger_mkfs"),
    (re.compile(r"\bdd\b[^\n]*\bof=/dev/"), "safety.danger_dd"),
    (re.compile(r">\s*/dev/(sd[a-z]|nvme|vd[a-z]|hd[a-z])"), "safety.danger_raw_disk"),
    (re.compile(r"\bwipefs\b|\bshred\b"), "safety.danger_wipe"),
    (re.compile(r"\bchmod\s+[^\n]*-R[^\n]*\b777\b\s+(/|/etc|/usr|/home)?"), "safety.danger_chmod_777"),
    (re.compile(r"\b(curl|wget)\b[^\n]*\|\s*(sudo\s+)?(ba|z)?sh\b"), "safety.danger_pipe_shell"),
]

_CAUTION_RULES: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\brm\b"), "safety.caution_rm"),
    (re.compile(r"\bkill\s+-9\b|\bpkill\b|\bkillall\b"), "safety.caution_kill"),
    (re.compile(r"\b(fdisk|parted|cfdisk|gdisk)\b"), "safety.caution_disk"),
    (re.compile(r"\bsystemctl\s+(stop|disable|mask|reboot|poweroff)\b"), "safety.caution_systemctl"),
    (re.compile(r"\b(reboot|poweroff|shutdown)\b"), "safety.caution_power"),
    (re.compile(r"\bchmod\b|\bchown\b"), "safety.caution_perms"),
    (re.compile(r"\bmv\b"), "safety.caution_mv"),
]


def analyze_command(command: str) -> SafetyAssessment:
    """Classify a shell command by beginner safety risk."""
    cmd = command.strip()
    if not cmd:
        return SafetyAssessment(SafetyLevel.SAFE, "", False)

    for pattern, key in _DANGER_RULES:
        if pattern.search(cmd):
            return SafetyAssessment(SafetyLevel.DANGER, t(key), True)

    for pattern, key in _CAUTION_RULES:
        if pattern.search(cmd):
            return SafetyAssessment(SafetyLevel.CAUTION, t(key), False)

    if re.search(r"(^|[;&|]\s*)sudo\b", cmd):
        return SafetyAssessment(SafetyLevel.SUDO, t("safety.sudo_note"), False)

    return SafetyAssessment(SafetyLevel.SAFE, t("safety.safe_note"), False)
