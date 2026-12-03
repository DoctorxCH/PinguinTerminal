"""Smart autocomplete, shell history reader, and live command explainer for beginners."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .catalog import CommandEntry, get_catalog
from .i18n import t
from .safety import SafetyAssessment, analyze_command


@dataclass(frozen=True)
class AutocompleteSuggestion:
    """Single autocomplete suggestion for the Guided Command Bar."""

    insert_text: str
    display_text: str
    kind: str  # "catalog", "command", "flag", "path", "history"
    description: str
    badge: str = ""


@dataclass(frozen=True)
class LiveExplanation:
    """Plain-language live breakdown of the typed command."""

    headline: str
    details: Tuple[str, ...]
    safety: SafetyAssessment


# Lightweight dictionary of popular Linux commands + common flags for live autocomplete & explainer
COMMAND_KNOWLEDGE: Dict[str, Dict[str, object]] = {
    "ls": {
        "de": "Dateien und Ordner auflisten",
        "en": "List files and folders",
        "flags": {
            "-l": ("Ausführliche Liste (Rechte, Größe, Datum)", "Long detailed list (permissions, size, date)"),
            "-a": ("Auch versteckte Dateien (mit .) anzeigen", "Show hidden files starting with '.'"),
            "-la": ("Alle Dateien ausführlich inkl. versteckter", "Detailed list including hidden files"),
            "-lh": ("Ausführlich mit lesbaren Größen (MB/GB)", "Detailed list with human-readable sizes"),
            "-h": ("Dateigrößen lesbar (KB/MB/GB)", "Human-readable sizes (KB/MB/GB)"),
        },
    },
    "cd": {
        "de": "In einen anderen Ordner wechseln",
        "en": "Change current working directory",
        "flags": {
            "..": ("Einen Ordner nach oben wechseln", "Go up to parent folder"),
            "~": ("Ins Home-Verzeichnis wechseln", "Go to Home directory"),
            "-": ("Zum vorherigen Ordner zurückspringen", "Switch back to previous folder"),
        },
    },
    "pwd": {"de": "Aktuellen Ordnerpfad anzeigen", "en": "Print current working directory", "flags": {}},
    "mkdir": {
        "de": "Neuen Ordner erstellen",
        "en": "Create a new directory",
        "flags": {
            "-p": ("Fehlende übergeordnete Ordner mit erstellen", "Create missing parent folders automatically"),
        },
    },
    "cp": {
        "de": "Dateien oder Ordner kopieren",
        "en": "Copy files or folders",
        "flags": {
            "-r": ("Ordner samt Inhalt rekursiv kopieren", "Copy folders recursively"),
            "-i": ("Vor Überschreiben nachfragen", "Ask before overwriting"),
            "-v": ("Kopierte Dateien anzeigen", "Show copied files (verbose)"),
        },
    },
    "mv": {
        "de": "Dateien/Ordner verschieben oder umbenennen",
        "en": "Move or rename files/folders",
        "flags": {
            "-i": ("Vor Überschreiben nachfragen", "Ask before overwriting"),
            "-v": ("Aktionen anzeigen", "Verbose output"),
        },
    },
    "rm": {
        "de": "Dateien oder Ordner dauerhaft löschen (ohne Papierkorb!)",
        "en": "Delete files or folders permanently (no Trash!)",
        "flags": {
            "-i": ("Vor jeder Datei bestätigen (sicherer)", "Prompt before every removal (safer)"),
            "-r": ("Ordner samt Inhalt rekursiv löschen", "Delete folders recursively"),
            "-f": ("Ohne Rückfrage erzwingen (Vorsicht!)", "Force without prompting (Caution!)"),
            "-rf": ("Ordner sofort & ohne Rückfrage löschen (Gefährlich!)", "Delete folders immediately without asking (Danger!)"),
        },
    },
    "cat": {"de": "Dateiinhalt direkt im Terminal ausgeben", "en": "Print file contents to terminal", "flags": {}},
    "less": {"de": "Große Datei seitenweise lesen (Q zum Beenden)", "en": "Read file page by page (press Q to quit)", "flags": {}},
    "head": {"de": "Erste Zeilen einer Datei anzeigen", "en": "Show first lines of a file", "flags": {"-n": ("Anzahl Zeilen wählen", "Specify line count")}},
    "tail": {"de": "Letzte Zeilen einer Datei anzeigen", "en": "Show last lines of a file", "flags": {"-f": ("Live weiterlesen (Strg+C zum Stoppen)", "Follow live updates (Ctrl+C to stop)")}},
    "grep": {
        "de": "Text oder Muster in Dateien/Ausgaben suchen",
        "en": "Search for text patterns in files or output",
        "flags": {
            "-i": ("Groß-/Kleinschreibung ignorieren", "Case-insensitive search"),
            "-r": ("Alle Unterordner durchsuchen", "Search recursively in subfolders"),
            "-n": ("Zeilennummern mit anzeigen", "Show line numbers"),
        },
    },
    "find": {
        "de": "Dateien und Ordner nach Namen/Typ suchen",
        "en": "Search for files and directories",
        "flags": {
            "-iname": ("Nach Name suchen (Groß/Klein egal)", "Match filename (case-insensitive)"),
            "-name": ("Nach exaktem Namen suchen", "Match exact filename"),
            "-type": ("Nach Typ filtern (f = Datei, d = Ordner)", "Filter by type (f = file, d = directory)"),
        },
    },
    "df": {"de": "Freien Festplattenspeicher anzeigen", "en": "Show disk space usage", "flags": {"-h": ("Lesbare Größen (GB/MB)", "Human-readable sizes")}},
    "du": {"de": "Größe von Ordnern & Dateien berechnen", "en": "Estimate folder and file space usage", "flags": {"-sh": ("Gesamtgröße lesbar anzeigen", "Summary in human-readable units")}},
    "free": {"de": "Arbeitsspeicher (RAM) & Swap anzeigen", "en": "Show RAM & Swap usage", "flags": {"-h": ("Lesbare Einheiten (GiB/MiB)", "Human-readable units")}},
    "ps": {"de": "Laufende Prozesse auflisten", "en": "List running processes", "flags": {"aux": ("Alle Prozesse detailliert anzeigen", "All users' processes in detail")}},
    "top": {"de": "Live-Prozessmonitor (Q zum Beenden)", "en": "Live process monitor (Q to quit)", "flags": {}},
    "htop": {"de": "Komfortabler Live-Prozessmonitor", "en": "Interactive process viewer", "flags": {}},
    "kill": {"de": "Laufendes Programm per PID beenden", "en": "Terminate a process by PID", "flags": {"-9": ("Sofort hart abbrechen", "Force kill immediately")}},
    "sudo": {"de": "Befehl mit Administrator-Rechten ausführen", "en": "Run command with administrator privileges", "flags": {}},
    "dnf": {
        "de": "Fedora-Paketmanager (Programme installieren/aktualisieren)",
        "en": "Fedora package manager (install/update software)",
        "flags": {
            "upgrade": ("Alle installierten Pakete aktualisieren", "Upgrade all installed packages"),
            "install": ("Neues Paket installieren", "Install a new package"),
            "search": ("Nach Paketen suchen", "Search for packages"),
            "remove": ("Paket deinstallieren", "Remove a package"),
        },
    },
    "apt": {
        "de": "Debian/Ubuntu-Paketmanager",
        "en": "Debian/Ubuntu package manager",
        "flags": {
            "update": ("Paketlisten neu laden", "Refresh package lists"),
            "upgrade": ("Installierte Pakete aktualisieren", "Upgrade installed packages"),
            "install": ("Paket installieren", "Install a package"),
            "search": ("Nach Paketen suchen", "Search for packages"),
        },
    },
    "pacman": {
        "de": "Arch-Linux-Paketmanager",
        "en": "Arch Linux package manager",
        "flags": {
            "-Syu": ("System komplett aktualisieren", "Full system upgrade"),
            "-Ss": ("Nach Paketen suchen", "Search packages"),
            "-S": ("Paket installieren", "Install package"),
        },
    },
    "flatpak": {
        "de": "Flatpak-Apps verwalten",
        "en": "Manage Flatpak apps",
        "flags": {
            "list": ("Installierte Flatpaks anzeigen", "List installed Flatpaks"),
            "update": ("Alle Flatpaks aktualisieren", "Update all Flatpaks"),
            "search": ("Auf Flathub suchen", "Search Flathub"),
        },
    },
    "git": {
        "de": "Versionsverwaltung Git",
        "en": "Git version control",
        "flags": {
            "status": ("Geänderte Dateien anzeigen", "Show working tree status"),
            "log": ("Commit-Verlauf anzeigen", "Show commit history"),
            "pull": ("Änderungen vom Server holen", "Fetch and merge from remote"),
            "push": ("Lokale Commits hochladen", "Upload local commits"),
            "clone": ("Repository herunterladen", "Clone a repository"),
        },
    },
    "ip": {"de": "Netzwerk & IP-Adressen anzeigen", "en": "Show network interfaces & IPs", "flags": {"-br": ("Kompakte Tabellenansicht", "Brief table view")}},
    "ping": {"de": "Netzwerk-Erreichbarkeit testen", "en": "Test network reachability", "flags": {"-c": ("Anzahl Testpakete begrenzen", "Limit number of packets")}},
    "curl": {"de": "Daten oder Webseiten im Terminal abrufen", "en": "Fetch URLs or APIs from terminal", "flags": {"-I": ("Nur HTTP-Header anzeigen", "Fetch HTTP headers only")}},
    "chmod": {"de": "Dateirechte (Ausführbar/Lesen/Schreiben) ändern", "en": "Change file permissions", "flags": {"+x": ("Datei ausführbar machen", "Make file executable")}},
    "tar": {"de": "Archive (.tar.gz / .tar.xz) packen oder entpacken", "en": "Create or extract .tar archives", "flags": {"-xzf": ("tar.gz entpacken", "Extract tar.gz archive"), "-czf": ("tar.gz erstellen", "Create tar.gz archive")}},
    "clear": {"de": "Terminal-Bildschirm leeren", "en": "Clear the terminal screen", "flags": {}},
    "man": {"de": "Offizielles Handbuch zu einem Befehl öffnen (Q zum Beenden)", "en": "Open manual page for a command (Q to quit)", "flags": {}},
    "xdg-open": {"de": "Datei oder Ordner mit Standard-App öffnen", "en": "Open file or folder with default desktop app", "flags": {}},
    "systemctl": {"de": "Systemdienste prüfen oder steuern", "en": "Inspect or control systemd services", "flags": {"status": ("Status eines Dienstes zeigen", "Show service status"), "--failed": ("Fehlgeschlagene Dienste zeigen", "Show failed services")}},
    "journalctl": {"de": "System-Protokolle (Logs) durchsuchen", "en": "View system journal logs", "flags": {"-p": ("Nach Dringlichkeit filtern (3 = Error)", "Filter by priority (3 = Error)"), "-xb": ("Aktueller Start mit Erklärungen", "Current boot with explanations")}},
}


def load_shell_history(max_items: int = 150) -> List[str]:
    """Read recent unique commands from bash/zsh/fish history files."""
    home = Path.home()
    candidates = [
        home / ".bash_history",
        home / ".zsh_history",
        home / ".local/share/fish/fish_history",
    ]
    seen: set[str] = set()
    recent: List[str] = []

    for path in candidates:
        if not path.is_file():
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for raw in reversed(lines[-500:]):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            # Handle zsh extended history ": 1700000000:0;cmd"
            if line.startswith(":") and ";" in line:
                line = line.split(";", 1)[1].strip()
            # Handle fish yaml "- cmd: ..."
            if path.name == "fish_history":
                if not line.startswith("- cmd:"):
                    continue
                line = line[6:].strip()
            if line and line not in seen:
                seen.add(line)
                recent.append(line)
                if len(recent) >= max_items:
                    return recent
    return recent


def _list_cwd_matches(prefix: str, cwd: Path, limit: int = 8) -> List[Tuple[str, bool]]:
    """Return (entry_name_with_trailing_slash, is_dir) matching prefix inside cwd."""
    if not cwd.is_dir():
        return []
    raw_prefix = prefix
    base_dir = cwd
    dir_part = ""
    name_prefix = raw_prefix

    if "/" in raw_prefix:
        idx = raw_prefix.rfind("/")
        dir_part = raw_prefix[: idx + 1]
        name_prefix = raw_prefix[idx + 1 :]
        expanded = Path(dir_part).expanduser()
        base_dir = expanded if expanded.is_absolute() else (cwd / dir_part)

    if not base_dir.is_dir():
        return []

    matches: List[Tuple[str, bool]] = []
    try:
        entries = sorted(base_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except OSError:
        return []

    for entry in entries:
        if entry.name.startswith(".") and not name_prefix.startswith("."):
            continue
        if name_prefix and not entry.name.lower().startswith(name_prefix.lower()):
            continue
        is_dir = entry.is_dir()
        display_rel = f"{dir_part}{entry.name}{'/' if is_dir else ''}"
        matches.append((display_rel, is_dir))
        if len(matches) >= limit:
            break
    return matches


def get_autocomplete_suggestions(
    text: str,
    cwd: Optional[Path] = None,
    lang: str = "en",
    distro_family: str = "fedora",
    catalog_entries: Optional[List[CommandEntry]] = None,
    history: Optional[List[str]] = None,
    limit: int = 10,
) -> List[AutocompleteSuggestion]:
    """Generate smart context-aware autocomplete suggestions for the typed input."""
    raw = text.lstrip()
    current_dir = cwd or Path.home()
    entries = catalog_entries if catalog_entries is not None else get_catalog(distro_family)
    hist = history if history is not None else load_shell_history(80)

    suggestions: List[AutocompleteSuggestion] = []
    seen_inserts: set[str] = set()

    def add_item(item: AutocompleteSuggestion) -> None:
        if item.insert_text not in seen_inserts and len(suggestions) < limit:
            seen_inserts.add(item.insert_text)
            suggestions.append(item)

    if not raw:
        # Show top helpful starter commands + recent history
        for entry in entries[:6]:
            resolved = entry.resolve_command(distro_family)
            add_item(
                AutocompleteSuggestion(
                    insert_text=resolved,
                    display_text=resolved,
                    kind="catalog",
                    description=entry.title(lang),
                    badge=t("ac.badge_collection"),
                )
            )
        for h in hist[:4]:
            add_item(
                AutocompleteSuggestion(
                    insert_text=h,
                    display_text=h,
                    kind="history",
                    description=t("ac.from_history"),
                    badge=t("ac.badge_history"),
                )
            )
        return suggestions

    has_trailing_space = text.endswith(" ")
    parts = raw.split()
    first_token = parts[0] if parts else ""
    effective_cmd = parts[1] if (first_token == "sudo" and len(parts) > 1) else first_token

    # Case 1: Typing the first command (or right after "sudo ")
    completing_command = (len(parts) == 1 and not has_trailing_space) or (
        first_token == "sudo" and ((len(parts) == 1 and has_trailing_space) or (len(parts) == 2 and not has_trailing_space))
    )

    if completing_command:
        query_tok = "" if (first_token == "sudo" and has_trailing_space) else effective_cmd.lower()

        # 1a. Catalog matches (by command or German/English title/keywords)
        for entry in entries:
            resolved = entry.resolve_command(distro_family)
            haystack = f"{resolved} {entry.title_de} {entry.title_en} {' '.join(entry.keywords)}".lower()
            if not query_tok or query_tok in haystack:
                add_item(
                    AutocompleteSuggestion(
                        insert_text=resolved,
                        display_text=resolved,
                        kind="catalog",
                        description=entry.title(lang),
                        badge=t("ac.badge_collection"),
                    )
                )

        # 1b. Known Linux commands
        for cmd_name, meta in sorted(COMMAND_KNOWLEDGE.items()):
            desc = str(meta["de"] if lang == "de" else meta["en"])
            if not query_tok or cmd_name.startswith(query_tok) or query_tok in desc.lower():
                insert = f"sudo {cmd_name}" if (first_token == "sudo" and cmd_name != "sudo") else cmd_name
                add_item(
                    AutocompleteSuggestion(
                        insert_text=insert,
                        display_text=insert,
                        kind="command",
                        description=desc,
                        badge=t("ac.badge_command"),
                    )
                )

        # 1c. Shell history matches
        for h in hist:
            if query_tok and query_tok in h.lower():
                add_item(
                    AutocompleteSuggestion(
                        insert_text=h,
                        display_text=h,
                        kind="history",
                        description=t("ac.from_history"),
                        badge=t("ac.badge_history"),
                    )
                )
        return suggestions

    # Case 2: Command already typed + space/arguments -> suggest flags, catalog variants, and local files/folders
    last_token = "" if has_trailing_space else parts[-1]
    base_prefix = raw if has_trailing_space else raw[: len(raw) - len(last_token)]

    # 2a. Known flags/subcommands for effective_cmd
    cmd_meta = COMMAND_KNOWLEDGE.get(effective_cmd)
    if cmd_meta:
        flags: Dict[str, Tuple[str, str]] = cmd_meta.get("flags", {})  # type: ignore[assignment]
        for flag, (de_desc, en_desc) in flags.items():
            if not last_token or flag.startswith(last_token):
                full_cmd = f"{base_prefix}{flag}"
                add_item(
                    AutocompleteSuggestion(
                        insert_text=full_cmd,
                        display_text=flag,
                        kind="flag",
                        description=de_desc if lang == "de" else en_desc,
                        badge=t("ac.badge_flag"),
                    )
                )

    # 2b. Matching catalog recipes starting with effective_cmd
    for entry in entries:
        resolved = entry.resolve_command(distro_family)
        if resolved.startswith(effective_cmd) and raw.lower() in resolved.lower():
            add_item(
                AutocompleteSuggestion(
                    insert_text=resolved,
                    display_text=resolved,
                    kind="catalog",
                    description=entry.title(lang),
                    badge=t("ac.badge_collection"),
                )
            )

    # 2c. Local filesystem path completion in current working directory
    if not last_token.startswith("-"):
        for rel_path, is_dir in _list_cwd_matches(last_token, current_dir, limit=6):
            quoted = f'"{rel_path}"' if " " in rel_path else rel_path
            add_item(
                AutocompleteSuggestion(
                    insert_text=f"{base_prefix}{quoted}",
                    display_text=rel_path,
                    kind="path",
                    description=t("ac.folder_item") if is_dir else t("ac.file_item"),
                    badge=t("ac.badge_folder") if is_dir else t("ac.badge_file"),
                )
            )

    # 2d. History matching full typed prefix
    for h in hist:
        if h.lower().startswith(raw.lower()) and h != raw:
            add_item(
                AutocompleteSuggestion(
                    insert_text=h,
                    display_text=h,
                    kind="history",
                    description=t("ac.from_history"),
                    badge=t("ac.badge_history"),
                )
            )

    return suggestions


def explain_command_live(
    command: str,
    lang: str = "en",
    distro_family: str = "fedora",
    catalog_entries: Optional[List[CommandEntry]] = None,
) -> LiveExplanation:
    """Return a plain-language explanation of what the typed command will do."""
    cmd = command.strip()
    safety = analyze_command(cmd)
    if not cmd:
        return LiveExplanation(
            headline=t("explain.empty_hint"),
            details=(),
            safety=safety,
        )

    entries = catalog_entries if catalog_entries is not None else get_catalog(distro_family)
    # Exact match in curated catalog gives richest explanation
    for entry in entries:
        if entry.resolve_command(distro_family) == cmd:
            flag_notes = [f"{flg}: {desc}" for flg, desc in entry.flags(lang)]
            return LiveExplanation(
                headline=f"{entry.title(lang)} — {entry.summary(lang)}",
                details=tuple(flag_notes),
                safety=safety,
            )

    try:
        tokens = shlex.split(cmd)
    except ValueError:
        tokens = cmd.split()

    if not tokens:
        return LiveExplanation(headline=t("explain.empty_hint"), details=(), safety=safety)

    details: List[str] = []
    idx = 0
    if tokens[0] == "sudo":
        details.append(t("explain.sudo_prefix"))
        idx = 1

    if idx >= len(tokens):
        return LiveExplanation(headline=t("explain.sudo_only"), details=tuple(details), safety=safety)

    base_cmd = Path(tokens[idx]).name
    meta = COMMAND_KNOWLEDGE.get(base_cmd)
    if meta:
        base_desc = str(meta["de"] if lang == "de" else meta["en"])
        headline = f"{base_cmd}: {base_desc}"
        known_flags: Dict[str, Tuple[str, str]] = meta.get("flags", {})  # type: ignore[assignment]
        for tok in tokens[idx + 1 :]:
            if tok in known_flags:
                de_d, en_d = known_flags[tok]
                details.append(f"{tok} → {de_d if lang == 'de' else en_d}")
            elif tok.startswith("-") and len(tok) > 2 and not tok.startswith("--"):
                # Explain combined short flags like -la -> -l, -a
                for ch in tok[1:]:
                    single = f"-{ch}"
                    if single in known_flags:
                        de_d, en_d = known_flags[single]
                        details.append(f"{single} → {de_d if lang == 'de' else en_d}")
    else:
        headline = t("explain.generic_cmd", cmd=base_cmd)

    if "|" in tokens:
        details.append(t("explain.pipe_hint"))
    if "&&" in tokens:
        details.append(t("explain.and_hint"))

    return LiveExplanation(headline=headline, details=tuple(details), safety=safety)
