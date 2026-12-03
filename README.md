**English** · [Deutsch](README.de.md)

# PinguinTerminal

**The Linux Terminal for Dummies — real shell power with smart autocomplete, live explanations, and 1-click commands.**

PinguinTerminal is a modern **GTK4 + Libadwaita + VTE** terminal emulator designed for Linux beginners and everyday productivity. You get a genuine interactive bash/zsh terminal paired with a guided assistant that explains commands before you run them and lets you launch common tasks with a single click.

Created by **Martin Kurka ([DoctorxCH](https://github.com/DoctorxCH/PinguinTerminal))** · [☕ Buy Me a Coffee](https://buymeacoffee.com/doctorxch)

---

## Key Features

- **1-Click Command Collection (Sidebar):** Searchable library of curated everyday Linux commands (Files, System, Network, Processes, Packages, Git) with plain-language explanations and flag breakdowns (`-l`, `-a`, `-h`, etc.).
- **Smart Guided Command Bar + Autocomplete:** Type a command or even a keyword (like `disk` or `ip`) to get context-aware suggestions from the command collection, Linux flags, your shell history, and files/folders in your current directory.
- **Live Command Explainer:** See a human-readable explanation of what a command and its flags do *before* pressing Enter.
- **Beginner Safety Guard:** Detects risky or destructive commands (like `rm -rf /`, `mkfs`, `dd of=/dev/...`, or `curl ... | bash`) and asks for confirmation with a clear warning.
- **Distro-Aware Commands:** Automatically detects Fedora (`dnf`), Ubuntu/Debian (`apt`), Arch (`pacman`), and openSUSE (`zypper`).
- **Custom 1-Click Snippets & Favorites:** Save your own recurring commands and star favorites.
- **Beginner Toolbar & Multi-Tab VTE:** Clickable current-folder picker (`cd` without typing paths), visible **Stop (Ctrl+C)** button, **Clear**, Copy/Paste, Scrollback Search, Font Zoom, 4 Terminal Color Themes, and a built-in **Linux Cheat Sheet**.
- **Bilingual UI (EN / DE):** Instant language switching via the flag button in the HeaderBar.

---

## How to Get & Install PinguinTerminal

### Option A: Download ZIP from GitHub (no `git` required)
1. Open [https://github.com/DoctorxCH/PinguinTerminal](https://github.com/DoctorxCH/PinguinTerminal).
2. Click **Code → Download ZIP**.
3. Extract the ZIP into any folder (e.g. `~/Downloads/PinguinTerminal`).

### Option B: Clone via Terminal
```bash
git clone https://github.com/DoctorxCH/PinguinTerminal.git
cd PinguinTerminal
```

### System Requirements

- **Fedora Workstation:**
  ```bash
  sudo dnf install python3-gobject gtk4 libadwaita vte291-gtk4
  ```
- **Ubuntu / Debian:**
  ```bash
  sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-vte-3.91
  ```
- **Arch Linux:**
  ```bash
  sudo pacman -S python-gobject gtk4 libadwaita vte4
  ```

### User Installation (no `sudo` needed)
```bash
chmod +x install.sh uninstall.sh
./install.sh
```
This installs PinguinTerminal into `~/.local/share/pinguin-terminal`, `~/.local/bin/pinguin-terminal`, and adds the desktop launcher + SVG icon so it appears in your app grid and Wayland dock.

To uninstall later:
```bash
./uninstall.sh
```

---

## Development & Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
desktop-file-validate data/io.github.doctorxch.PinguinTerminal.desktop
appstreamcli validate --no-net data/io.github.doctorxch.PinguinTerminal.metainfo.xml
```

---

## More Pinguin Apps by DoctorxCH

| App | Description | Repository |
| --- | --- | --- |
| **PinguinInstaller** | Drag & drop installer for archives, AppImages, `.deb`, and `.exe` | [GitHub](https://github.com/DoctorxCH/PinguinInstaller) |
| **PinguinManager** | Task Manager, performance graphs, and logical storage analyzer | [GitHub](https://github.com/DoctorxCH/PinguinManager) |
| **PinguinTerminal** | Beginner-friendly terminal with live explanations and 1-click commands | [GitHub](https://github.com/DoctorxCH/PinguinTerminal) |
| **PinguinPhone** | Android screen mirroring, control, and USB file transfer | [GitHub](https://github.com/DoctorxCH/PinguinPhone) |
| **PinguinShot** | Screenshot studio, annotation editor, and system shortcut manager | [GitHub](https://github.com/DoctorxCH/PinguinShot) |

---

## Support

PinguinTerminal is free and open source. If it makes the Linux terminal easier for you, feel free to support its development at [buymeacoffee.com/doctorxch](https://buymeacoffee.com/doctorxch) or via the QR code:

<a href="https://buymeacoffee.com/doctorxch"><img src="src/pinguin_terminal/assets/buymeacoffee_qr.png" alt="Buy Me a Coffee QR Code" width="130" /></a>

---

## Author & License

- **Author:** Martin Kurka ([DoctorxCH](https://github.com/DoctorxCH/PinguinTerminal))
- **License:** MIT — see [LICENSE](LICENSE).
