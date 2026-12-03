"""User settings, favorites, and custom 1-click commands persistence."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "pinguin-terminal"


@dataclass
class CustomCommand:
    """User-defined 1-click command entry."""

    id: str
    title: str
    command: str
    description: str
    category: str = "custom"


@dataclass
class AppSettings:
    """Persistent UI and terminal preferences."""

    theme: str = "penguin_dark"
    font_size: int = 12
    show_sidebar: bool = True
    show_helper_bar: bool = True
    favorites: List[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.favorites is None:
            self.favorites = []


class UserStorage:
    """Read/write settings and custom commands cleanly as JSON."""

    def __init__(self, config_dir: Optional[Path] = None) -> None:
        self.config_dir = config_dir or DEFAULT_CONFIG_DIR
        self.settings_file = self.config_dir / "settings.json"
        self.custom_file = self.config_dir / "custom_commands.json"

    def load_settings(self) -> AppSettings:
        if not self.settings_file.is_file():
            return AppSettings()
        try:
            raw: Dict[str, Any] = json.loads(self.settings_file.read_text(encoding="utf-8"))
        except Exception:
            return AppSettings()
        return AppSettings(
            theme=str(raw.get("theme", "penguin_dark")),
            font_size=max(8, min(28, int(raw.get("font_size", 12)))),
            show_sidebar=bool(raw.get("show_sidebar", True)),
            show_helper_bar=bool(raw.get("show_helper_bar", True)),
            favorites=[str(x) for x in raw.get("favorites", []) if isinstance(x, str)],
        )

    def save_settings(self, settings: AppSettings) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.settings_file.write_text(
            json.dumps(asdict(settings), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def load_custom_commands(self) -> List[CustomCommand]:
        if not self.custom_file.is_file():
            return []
        try:
            raw = json.loads(self.custom_file.read_text(encoding="utf-8"))
        except Exception:
            return []
        if not isinstance(raw, list):
            return []
        items: List[CustomCommand] = []
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            cmd = str(entry.get("command", "")).strip()
            title = str(entry.get("title", "")).strip()
            if not cmd or not title:
                continue
            items.append(
                CustomCommand(
                    id=str(entry.get("id") or f"custom-{len(items) + 1}"),
                    title=title,
                    command=cmd,
                    description=str(entry.get("description", "")).strip(),
                    category="custom",
                )
            )
        return items

    def save_custom_commands(self, commands: List[CustomCommand]) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        payload = [asdict(c) for c in commands]
        self.custom_file.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
