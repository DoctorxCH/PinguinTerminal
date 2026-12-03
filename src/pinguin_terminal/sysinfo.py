"""Linux distribution detection, shell discovery, and diagnostic system info."""

from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path
from typing import Dict, Optional, Tuple

from . import APP_NAME, __version__


def detect_distro(os_release_path: Optional[Path] = None) -> Tuple[str, str]:
    """Return (distro_family, pretty_name) parsed from /etc/os-release."""
    path = os_release_path or Path("/etc/os-release")
    if not path.is_file():
        return "unknown", "Linux"

    data: Dict[str, str] = {}
    try:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            data[key.strip()] = val.strip().strip('"').strip("'")
    except OSError:
        return "unknown", "Linux"

    pretty = data.get("PRETTY_NAME") or data.get("NAME") or "Linux"
    distro_id = data.get("ID", "").lower()
    id_like = data.get("ID_LIKE", "").lower()
    tokens = f"{distro_id} {id_like}".split()

    if any(tok in tokens for tok in ("fedora", "rhel", "centos", "rocky", "alma")):
        return "fedora", pretty
    if any(tok in tokens for tok in ("debian", "ubuntu", "linuxmint", "pop", "elementary", "zorin")):
        return "debian", pretty
    if any(tok in tokens for tok in ("arch", "manjaro", "endeavouros", "cachyos")):
        return "arch", pretty
    if any(tok in tokens for tok in ("opensuse", "suse", "sles", "opensuse-tumbleweed", "opensuse-leap")):
        return "suse", pretty
    return distro_id or "unknown", pretty


def detect_user_shell() -> str:
    """Return the user's preferred interactive shell executable path."""
    env_shell = os.environ.get("SHELL", "").strip()
    if env_shell and Path(env_shell).is_file() and os.access(env_shell, os.X_OK):
        return env_shell
    for candidate in ("/bin/bash", "/usr/bin/bash", "/bin/zsh", "/usr/bin/zsh", "/bin/sh"):
        if Path(candidate).is_file() and os.access(candidate, os.X_OK):
            return candidate
    return shutil.which("bash") or shutil.which("sh") or "/bin/sh"


def collect_system_info() -> str:
    """Gather safe system diagnostic text without exposing sensitive user info."""
    distro_family, distro_pretty = detect_distro()
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "unknown")
    session = os.environ.get("XDG_SESSION_TYPE", "unknown")
    shell = detect_user_shell()

    lines = [
        f"App: {APP_NAME} {__version__}",
        f"OS: {distro_pretty} ({distro_family})",
        f"Kernel: {platform.release()} ({platform.machine()})",
        f"Desktop: {desktop} ({session})",
        f"Shell: {Path(shell).name}",
        f"Python: {platform.python_version()}",
    ]
    return "\n".join(lines)
