"""CLI & GUI entrypoint for PinguinTerminal."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Optional

from . import APP_ID, APP_NAME, __version__
from .i18n import set_language


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pinguin-terminal",
        description="Beginner-friendly Linux terminal with autocomplete, explanations, and 1-click commands.",
    )
    parser.add_argument(
        "working_dir",
        nargs="?",
        help="Optional starting directory to open in the terminal.",
    )
    parser.add_argument(
        "--lang",
        help="Override UI language code (e.g. 'de' or 'en').",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_NAME} {__version__}",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.lang:
        set_language(args.lang)

    from gi.repository import GLib
    from .ui.app import PinguinTerminalApp

    GLib.set_prgname(APP_ID)
    GLib.set_application_name(APP_NAME)

    initial_dir: Optional[Path] = None
    if args.working_dir:
        candidate = Path(args.working_dir).expanduser().resolve()
        if candidate.is_dir():
            initial_dir = candidate
        elif candidate.is_file():
            initial_dir = candidate.parent

    app = PinguinTerminalApp(initial_dir=initial_dir)
    return app.run([APP_ID])


if __name__ == "__main__":
    raise SystemExit(main())
