"""Curated, bilingual, distro-aware Linux command collection for beginners."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .storage import CustomCommand


CATEGORIES = (
    "all",
    "favorites",
    "files",
    "system",
    "network",
    "processes",
    "packages",
    "git",
    "custom",
)


@dataclass(frozen=True)
class CommandParam:
    """Interactive placeholder parameter for parameterized 1-click commands."""

    key: str
    label_de: str
    label_en: str
    default: str = ""
    placeholder: str = ""

    def label(self, lang: str) -> str:
        return self.label_de if lang == "de" else self.label_en


@dataclass(frozen=True)
class CommandEntry:
    """Single command item in the PinguinTerminal beginner collection."""

    id: str
    category: str
    command: str | Dict[str, str]
    title_de: str
    title_en: str
    summary_de: str
    summary_en: str
    flags_de: Tuple[Tuple[str, str], ...] = ()
    flags_en: Tuple[Tuple[str, str], ...] = ()
    keywords: Tuple[str, ...] = ()
    params: Tuple[CommandParam, ...] = ()
    is_custom: bool = False

    def title(self, lang: str) -> str:
        return self.title_de if lang == "de" else self.title_en

    def summary(self, lang: str) -> str:
        return self.summary_de if lang == "de" else self.summary_en

    def flags(self, lang: str) -> Tuple[Tuple[str, str], ...]:
        return self.flags_de if lang == "de" else self.flags_en

    def resolve_command(self, distro_family: str = "fedora") -> str:
        if isinstance(self.command, str):
            return self.command
        return self.command.get(distro_family) or self.command.get("default") or next(iter(self.command.values()))


BUILTIN_COMMANDS: Tuple[CommandEntry, ...] = (
    # --- FILES & FOLDERS ---
    CommandEntry(
        id="files-ls-la",
        category="files",
        command="ls -la",
        title_de="Alle Dateien & versteckte Dateien auflisten",
        title_en="List all files including hidden ones",
        summary_de="Zeigt alle Dateien und Ordner im aktuellen Verzeichnis mit Größe, Rechten und versteckten Punkt-Dateien.",
        summary_en="Shows all files and folders in the current directory including sizes, permissions, and hidden dot-files.",
        flags_de=(("-l", "Ausführliche Liste mit Größe & Datum"), ("-a", "Auch versteckte Dateien (mit .) anzeigen")),
        flags_en=(("-l", "Long detailed list with size & date"), ("-a", "Include hidden files starting with '.'")),
        keywords=("dateien", "ordner", "list", "files", "hidden", "versteckt", "dir", "ls"),
    ),
    CommandEntry(
        id="files-pwd",
        category="files",
        command="pwd",
        title_de="Wo bin ich gerade? (Aktueller Pfad)",
        title_en="Where am I? (Current folder path)",
        summary_de="Gibt den vollständigen Pfad des Ordners aus, in dem du dich gerade im Terminal befindest.",
        summary_en="Prints the full directory path where your terminal is currently located.",
        keywords=("pfad", "ordner", "wo", "path", "folder", "current", "pwd"),
    ),
    CommandEntry(
        id="files-cd-home",
        category="files",
        command="cd ~",
        title_de="Zurück in den persönlichen Ordner (Home)",
        title_en="Go back to Home folder",
        summary_de="Wechselt direkt zurück in dein persönliches Home-Verzeichnis (/home/benutzer).",
        summary_en="Switches directly back to your personal Home directory.",
        flags_de=(("~", "Kurzform für deinen Home-Ordner"),),
        flags_en=(("~", "Shortcut for your Home directory"),),
        keywords=("home", "zurück", "cd", "ordner", "verzeichnis"),
    ),
    CommandEntry(
        id="files-cd-up",
        category="files",
        command="cd ..",
        title_de="Einen Ordner nach oben wechseln",
        title_en="Go up one parent folder",
        summary_de="Springt aus dem aktuellen Ordner eine Ebene höher in den übergeordneten Ordner.",
        summary_en="Moves up one directory level into the parent folder.",
        flags_de=(("..", "Bedeutet: übergeordneter Ordner"),),
        flags_en=(("..", "Means: parent directory"),),
        keywords=("oben", "zurück", "parent", "up", "cd"),
    ),
    CommandEntry(
        id="files-mkdir",
        category="files",
        command='mkdir -p "{folder}"',
        title_de="Neuen Ordner erstellen",
        title_en="Create a new folder",
        summary_de="Erstellt einen neuen Ordner (inkl. fehlender Unterordner).",
        summary_en="Creates a new folder (including any missing parent folders).",
        flags_de=(("-p", "Erstellt fehlende Zwischenordner automatisch ohne Fehler"),),
        flags_en=(("-p", "Creates missing parent folders automatically without error"),),
        params=(
            CommandParam("folder", "Ordnername", "Folder name", default="NeuerOrdner", placeholder="z.B. Projekte/Test"),
        ),
        keywords=("ordner", "erstellen", "neu", "folder", "create", "mkdir"),
    ),
    CommandEntry(
        id="files-find-name",
        category="files",
        command='find . -iname "*{pattern}*" 2>/dev/null',
        title_de="Datei oder Ordner nach Namen suchen",
        title_en="Search for a file or folder by name",
        summary_de="Durchsucht den aktuellen Ordner und alle Unterordner nach Dateien (Groß-/Kleinschreibung egal).",
        summary_en="Searches the current folder and all subfolders for matching names (case-insensitive).",
        flags_de=((".", "Ab aktuellem Ordner suchen"), ("-iname", "Name ohne Groß-/Kleinschreibung")),
        flags_en=((".", "Start from current directory"), ("-iname", "Case-insensitive filename match")),
        params=(
            CommandParam("pattern", "Suchbegriff im Dateinamen", "Filename search term", default="readme", placeholder="z.B. .pdf oder foto"),
        ),
        keywords=("suche", "finden", "datei", "search", "find", "file"),
    ),
    CommandEntry(
        id="files-du-top",
        category="files",
        command="du -sh * 2>/dev/null | sort -h",
        title_de="Speicherfresser im aktuellen Ordner finden",
        title_en="Find largest folders & files here",
        summary_de="Zeigt die Größe jedes Ordners/jeder Datei hier an und sortiert von klein nach groß.",
        summary_en="Shows the size of each file and subfolder here, sorted from smallest to largest.",
        flags_de=(("-s", "Nur Gesamtsumme pro Element"), ("-h", "Lesbare Einheiten (MB, GB)")),
        flags_en=(("-s", "Summary total per item"), ("-h", "Human-readable sizes (MB, GB)")),
        keywords=("größe", "speicher", "ordner", "groß", "disk", "size", "du", "space"),
    ),
    CommandEntry(
        id="files-open-gui",
        category="files",
        command="xdg-open .",
        title_de="Aktuellen Ordner im Dateimanager öffnen",
        title_en="Open current folder in File Manager",
        summary_de="Öffnet den aktuellen Terminal-Ordner direkt in deinem grafischen Dateimanager (z. B. GNOME Dateien).",
        summary_en="Opens the current terminal directory in your graphical file manager (e.g. Files / Nautilus).",
        keywords=("dateimanager", "nautilus", "gui", "öffnen", "explorer", "open", "folder"),
    ),

    # --- SYSTEM & HARDWARE ---
    CommandEntry(
        id="sys-df",
        category="system",
        command="df -h",
        title_de="Freien Festplattenspeicher anzeigen",
        title_en="Show free disk space",
        summary_de="Zeigt alle Laufwerke und Partitionen mit belegtem und freiem Speicherplatz in GB/TB.",
        summary_en="Displays all drives and partitions with used and available space in GB/TB.",
        flags_de=(("-h", "Human-readable (GB/MB statt Bytes)"),),
        flags_en=(("-h", "Human-readable units (GB/MB instead of bytes)"),),
        keywords=("festplatte", "speicher", "disk", "platz", "df", "storage", "free"),
    ),
    CommandEntry(
        id="sys-free",
        category="system",
        command="free -h",
        title_de="Arbeitsspeicher (RAM) prüfen",
        title_en="Check RAM & Swap memory usage",
        summary_de="Zeigt, wie viel RAM und Swap-Speicher aktuell genutzt wird und noch frei ist.",
        summary_en="Shows how much RAM and Swap memory is currently used and available.",
        flags_de=(("-h", "Angaben in GiB/MiB statt Kilobytes"),),
        flags_en=(("-h", "Display in GiB/MiB instead of kilobytes"),),
        keywords=("ram", "arbeitsspeicher", "memory", "swap", "free"),
    ),
    CommandEntry(
        id="sys-info",
        category="system",
        command="hostnamectl",
        title_de="System- & Linux-Version anzeigen",
        title_en="Show OS, Kernel & device info",
        summary_de="Zeigt deinen Rechnernamen, die installierte Linux-Distribution, Kernel-Version und Hardware-Architektur.",
        summary_en="Shows your computer name, Linux distribution, kernel version, and CPU architecture.",
        keywords=("system", "version", "fedora", "ubuntu", "kernel", "hardware", "hostnamectl"),
    ),
    CommandEntry(
        id="sys-cpu",
        category="system",
        command="lscpu | head -n 20",
        title_de="Prozessor-Details (CPU) anzeigen",
        title_en="Show CPU processor details",
        summary_de="Zeigt Modell, Kerne, Threads und Taktrate deines Prozessors.",
        summary_en="Displays your processor model, cores, threads, and architecture.",
        keywords=("cpu", "prozessor", "kerne", "cores", "hardware"),
    ),
    CommandEntry(
        id="sys-uptime",
        category="system",
        command="uptime",
        title_de="Wie lange läuft der PC schon?",
        title_en="How long has the PC been running?",
        summary_de="Zeigt die aktuelle Uhrzeit, Laufzeit seit dem letzten Start und die durchschnittliche Systemauslastung.",
        summary_en="Shows current time, uptime since last boot, and system load averages.",
        keywords=("laufzeit", "boot", "neustart", "uptime", "last"),
    ),
    CommandEntry(
        id="sys-usb",
        category="system",
        command="lsusb",
        title_de="Angeschlossene USB-Geräte anzeigen",
        title_en="List connected USB devices",
        summary_de="Listet alle per USB angeschlossenen Geräte auf (Sticks, Drucker, Webcams, Adapter).",
        summary_en="Lists all connected USB hardware devices (drives, printers, webcams, dongles).",
        keywords=("usb", "gerät", "stick", "hardware", "device", "lsusb"),
    ),

    # --- NETWORK & WIFI ---
    CommandEntry(
        id="net-ip",
        category="network",
        command="ip -br a",
        title_de="Eigene IP-Adressen kompakt anzeigen",
        title_en="Show local IP addresses cleanly",
        summary_de="Zeigt alle Netzwerkanschlüsse (WLAN, LAN) und deren aktuelle IP-Adressen übersichtlich an.",
        summary_en="Lists all network interfaces (Wi-Fi, Ethernet) and their current IP addresses in a compact table.",
        flags_de=(("-br", "Kurzansicht (Brief) ohne komplizierte Details"), ("a", "Adressen anzeigen")),
        flags_en=(("-br", "Brief compact table"), ("a", "Show addresses")),
        keywords=("ip", "netzwerk", "wlan", "lan", "adresse", "network", "wifi"),
    ),
    CommandEntry(
        id="net-ping",
        category="network",
        command="ping -c 4 {host}",
        title_de="Internet-Verbindung testen (Ping)",
        title_en="Test internet connection (Ping)",
        summary_de="Sendet 4 Testpakete an eine Adresse, um zu prüfen, ob das Internet funktioniert und wie schnell die Antwort ist.",
        summary_en="Sends 4 test packets to check connectivity and response latency.",
        flags_de=(("-c 4", "Nach 4 Versuchen automatisch beenden (läuft sonst endlos!)"),),
        flags_en=(("-c 4", "Stop automatically after 4 pings (otherwise runs forever!)"),),
        params=(
            CommandParam("host", "Ziel-Adresse", "Target host", default="1.1.1.1", placeholder="z.B. google.com oder 1.1.1.1"),
        ),
        keywords=("ping", "internet", "verbindung", "test", "latenz", "connection"),
    ),
    CommandEntry(
        id="net-public-ip",
        category="network",
        command="curl -s https://ifconfig.me && echo",
        title_de="Öffentliche Internet-IP abfragen",
        title_en="Check public internet IP address",
        summary_de="Fragt ab, unter welcher öffentlichen IP-Adresse dein Anschluss im Internet sichtbar ist.",
        summary_en="Queries your external public IP address visible on the internet.",
        keywords=("public", "ip", "internet", "extern", "curl"),
    ),
    CommandEntry(
        id="net-ports",
        category="network",
        command="ss -tulnp",
        title_de="Offene Netzwerk-Ports & Dienste zeigen",
        title_en="Show listening network ports",
        summary_de="Zeigt, welche Programme auf diesem Rechner gerade auf Netzwerk-Verbindungen warten.",
        summary_en="Shows which programs on this machine are currently listening on TCP/UDP ports.",
        flags_de=(("-t", "TCP"), ("-u", "UDP"), ("-l", "Lauschende (Listening) Ports"), ("-n", "Nummern statt Namen"), ("-p", "Zugehöriges Programm")),
        flags_en=(("-t", "TCP"), ("-u", "UDP"), ("-l", "Listening ports"), ("-n", "Numeric ports"), ("-p", "Process name")),
        keywords=("port", "ports", "server", "firewall", "netzwerk", "ss", "listening"),
    ),
    CommandEntry(
        id="net-wifi",
        category="network",
        command="nmcli device status",
        title_de="WLAN & Netzwerk-Status (NetworkManager)",
        title_en="Check Wi-Fi & NetworkManager status",
        summary_de="Zeigt den Verbindungsstatus deiner WLAN- und Kabel-Adapter auf einen Blick.",
        summary_en="Shows connection status of your Wi-Fi and wired adapters at a glance.",
        keywords=("wlan", "wifi", "nmcli", "netzwerk", "status", "ethernet"),
    ),

    # --- PROCESSES & TROUBLESHOOTING ---
    CommandEntry(
        id="proc-top-mem",
        category="processes",
        command="ps aux --sort=-%mem | head -n 16",
        title_de="Welche Programme brauchen am meisten RAM?",
        title_en="Top 15 programs using the most RAM",
        summary_de="Listet die 15 laufenden Programme auf, die aktuell am meisten Arbeitsspeicher verbrauchen.",
        summary_en="Lists the top 15 running processes sorted by memory usage.",
        flags_de=(("aux", "Alle Prozesse aller Benutzer"), ("--sort=-%mem", "Nach RAM-Verbrauch absteigend sortieren")),
        flags_en=(("aux", "All processes"), ("--sort=-%mem", "Sort descending by memory %")),
        keywords=("ram", "prozess", "langsam", "programm", "speicher", "process", "memory", "ps"),
    ),
    CommandEntry(
        id="proc-top-cpu",
        category="processes",
        command="ps aux --sort=-%cpu | head -n 16",
        title_de="Welche Programme brauchen am meisten CPU?",
        title_en="Top 15 programs using the most CPU",
        summary_de="Listet die 15 Prozesse mit der höchsten Prozessorlast – ideal wenn der Lüfter laut wird.",
        summary_en="Lists the top 15 processes by CPU usage — helpful when fans spin up.",
        keywords=("cpu", "lüfter", "heiß", "prozess", "last", "process", "ps"),
    ),
    CommandEntry(
        id="proc-live",
        category="processes",
        command="top",
        title_de="Live-Systemmonitor im Terminal (mit Q beenden)",
        title_en="Live process monitor (press Q to quit)",
        summary_de="Zeigt CPU, RAM und alle laufenden Prozesse live an. Drücke einfach 'q' zum Beenden!",
        summary_en="Shows live CPU, RAM, and running processes. Press 'q' anytime to exit!",
        keywords=("top", "htop", "taskmanager", "live", "monitor", "cpu", "ram"),
    ),
    CommandEntry(
        id="proc-failed",
        category="processes",
        command="systemctl --failed",
        title_de="Fehlgeschlagene Systemdienste prüfen",
        title_en="Check failed background services",
        summary_de="Prüft, ob ein Hintergrunddienst (systemd) beim Start abgestürzt ist.",
        summary_en="Checks whether any background systemd service failed to start.",
        keywords=("fehler", "dienst", "systemd", "systemctl", "failed", "service"),
    ),
    CommandEntry(
        id="proc-errors",
        category="processes",
        command="journalctl -p 3 -xb --no-pager | tail -n 35",
        title_de="Letzte System-Fehlermeldungen anzeigen",
        title_en="Show recent system error logs",
        summary_de="Zeigt die letzten 35 echten Fehlermeldungen (Priorität Error) seit dem letzten Systemstart.",
        summary_en="Displays the last 35 error-level log lines from the current boot.",
        flags_de=(("-p 3", "Nur Fehler (Priority 3 = Error)"), ("-x", "Hilfetexte ergänzen"), ("-b", "Nur aktueller Boot")),
        flags_en=(("-p 3", "Errors only"), ("-x", "Add explanatory help"), ("-b", "Current boot only")),
        keywords=("log", "fehler", "error", "journalctl", "diagnose", "crash"),
    ),

    # --- PACKAGES & UPDATES (DISTRO-AWARE) ---
    CommandEntry(
        id="pkg-update",
        category="packages",
        command={
            "fedora": "sudo dnf upgrade --refresh",
            "debian": "sudo apt update && sudo apt upgrade",
            "arch": "sudo pacman -Syu",
            "suse": "sudo zypper refresh && sudo zypper update",
            "default": "sudo dnf upgrade --refresh",
        },
        title_de="System & alle Pakete aktualisieren",
        title_en="Update system & all packages",
        summary_de="Sucht nach Updates für dein Linux-System und alle installierten Pakete (fragt nach deinem Passwort).",
        summary_en="Checks for updates and upgrades your Linux system packages (asks for your password).",
        keywords=("update", "upgrade", "aktualisieren", "dnf", "apt", "pacman", "system"),
    ),
    CommandEntry(
        id="pkg-search",
        category="packages",
        command={
            "fedora": 'dnf search "{query}"',
            "debian": 'apt search "{query}"',
            "arch": 'pacman -Ss "{query}"',
            "suse": 'zypper search "{query}"',
            "default": 'dnf search "{query}"',
        },
        title_de="Programm / Paket suchen",
        title_en="Search for an app or package",
        summary_de="Durchsucht die Paketquellen deiner Linux-Distribution nach einer App oder Bibliothek.",
        summary_en="Searches your Linux distribution repositories for an app or library.",
        params=(
            CommandParam("query", "Paket- oder Programmname", "Package or app name", default="vlc", placeholder="z.B. gimp, vlc, htop"),
        ),
        keywords=("paket", "suchen", "installieren", "app", "search", "dnf", "apt", "pacman"),
    ),
    CommandEntry(
        id="pkg-flatpak-list",
        category="packages",
        command="flatpak list --app",
        title_de="Installierte Flatpak-Apps anzeigen",
        title_en="List installed Flatpak apps",
        summary_de="Zeigt alle über Flatpak/Flathub installierten Desktop-Programme mit Version.",
        summary_en="Lists all desktop applications installed via Flatpak/Flathub.",
        keywords=("flatpak", "apps", "programme", "installiert", "list"),
    ),
    CommandEntry(
        id="pkg-flatpak-update",
        category="packages",
        command="flatpak update",
        title_de="Alle Flatpak-Apps aktualisieren",
        title_en="Update all Flatpak apps",
        summary_de="Aktualisiert alle installierten Flatpak-Programme auf die neueste Version (ohne sudo).",
        summary_en="Updates all installed Flatpak apps to their latest versions (no sudo needed).",
        keywords=("flatpak", "update", "aktualisieren", "apps"),
    ),

    # --- GIT & DEVELOPER ---
    CommandEntry(
        id="git-status",
        category="git",
        command="git status",
        title_de="Git-Status prüfen (Geänderte Dateien)",
        title_en="Check Git status (changed files)",
        summary_de="Zeigt im aktuellen Projektordner, auf welchem Branch du bist und welche Dateien geändert wurden.",
        summary_en="Shows your current branch and which files are modified or untracked in this repo.",
        keywords=("git", "status", "änderungen", "branch", "repo"),
    ),
    CommandEntry(
        id="git-log",
        category="git",
        command="git log --oneline -n 12",
        title_de="Letzte 12 Git-Commits kompakt anzeigen",
        title_en="Show last 12 Git commits",
        summary_de="Zeigt die jüngste Änderungshistorie übersichtlich als Einzeiler.",
        summary_en="Displays the recent commit history cleanly one commit per line.",
        flags_de=(("--oneline", "Jeder Commit als eine Zeile"), ("-n 12", "Nur die letzten 12 Einträge")),
        flags_en=(("--oneline", "One line per commit"), ("-n 12", "Limit to last 12 commits")),
        keywords=("git", "log", "commits", "verlauf", "history"),
    ),
    CommandEntry(
        id="git-pull",
        category="git",
        command="git pull",
        title_de="Neueste Änderungen von GitHub holen",
        title_en="Pull latest changes from remote",
        summary_de="Lädt neue Commits vom Remote-Repository (z. B. GitHub) herunter und führt sie zusammen.",
        summary_en="Downloads and integrates new commits from the remote repository (e.g. GitHub).",
        keywords=("git", "pull", "github", "update", "sync"),
    ),
    CommandEntry(
        id="dev-python-ver",
        category="git",
        command="python3 --version && pip --version 2>/dev/null || true",
        title_de="Python- & pip-Version prüfen",
        title_en="Check Python & pip versions",
        summary_de="Zeigt an, welche Python-3- und pip-Version installiert ist.",
        summary_en="Prints the installed Python 3 and pip versions.",
        keywords=("python", "pip", "version", "entwickler", "dev"),
    ),
)


def custom_to_entry(custom: CustomCommand) -> CommandEntry:
    """Convert a user-saved CustomCommand into a unified CommandEntry."""
    return CommandEntry(
        id=custom.id,
        category="custom",
        command=custom.command,
        title_de=custom.title,
        title_en=custom.title,
        summary_de=custom.description or custom.command,
        summary_en=custom.description or custom.command,
        keywords=(custom.title.lower(), custom.command.lower(), "custom", "eigen"),
        is_custom=True,
    )


def get_catalog(
    distro_family: str = "fedora",
    custom_commands: Optional[List[CustomCommand]] = None,
) -> List[CommandEntry]:
    """Return all built-in + custom commands."""
    entries = list(BUILTIN_COMMANDS)
    if custom_commands:
        entries.extend(custom_to_entry(c) for c in custom_commands)
    return entries


def search_catalog(
    entries: List[CommandEntry],
    query: str = "",
    category: str = "all",
    favorites: Optional[List[str]] = None,
    distro_family: str = "fedora",
    lang: str = "en",
) -> List[CommandEntry]:
    """Filter command entries by category, favorites, and search query."""
    fav_set = set(favorites or [])
    q = query.strip().lower()

    results: List[CommandEntry] = []
    for entry in entries:
        if category == "favorites":
            if entry.id not in fav_set:
                continue
        elif category != "all" and entry.category != category:
            continue

        if q:
            haystack = " ".join(
                [
                    entry.title_de,
                    entry.title_en,
                    entry.summary_de,
                    entry.summary_en,
                    entry.resolve_command(distro_family),
                    " ".join(entry.keywords),
                ]
            ).lower()
            if not all(part in haystack for part in q.split()):
                continue

        results.append(entry)
    return results
