[English](README.md) · **Deutsch**

# PinguinTerminal

**Das Linux-Terminal für Dummies — echtes Terminal mit intelligentem Autocomplete, Live-Erklärungen und 1-Klick-Befehlssammlung.**

PinguinTerminal ist ein moderner **GTK4 + Libadwaita + VTE** Terminal-Emulator speziell für Linux-Einsteiger und den schnellen Alltag. Du erhältst ein vollwertiges interaktives Terminal kombiniert mit einem smarten Helfer, der Befehle erklärt, bevor du sie abschickst, und wichtige Aufgaben per 1-Klick startet.

Erstellt von **Martin Kurka ([DoctorxCH](https://github.com/DoctorxCH/PinguinTerminal))** · [☕ Buy Me a Coffee](https://buymeacoffee.com/doctorxch)

---

## Funktionen im Überblick

- **Befehlssammlung mit 1-Klick-Ausführung (Seitenleiste):** Durchsuchbare Sammlung wichtiger Linux-Befehle (Dateien, System, Netzwerk, Prozesse, Pakete, Git) inklusive verständlicher Erklärung und Flag-Aufschlüsselung (`-l`, `-a`, `-h`, usw.).
- **Smarte Eingabeleiste mit Live-Autocomplete:** Tippe einen Befehl oder einfach ein deutsches/englisches Stichwort (z. B. `speicher`, `wlan`, `update`) und erhalte passende Vorschläge aus der Sammlung, Linux-Optionen, deinem Verlauf sowie Dateien/Ordnern im aktuellen Verzeichnis.
- **Live-Befehlserklärung („Was macht dieser Befehl?“):** Zeigt in Klartext an, was der eingetippte Befehl und seine Optionen tun, *bevor* du Enter drückst.
- **Schutz vor gefährlichen Befehlen:** Erkennt riskante Eingaben (z. B. `rm -rf /`, `mkfs`, `dd of=/dev/...`, `curl ... | bash`) und warnt vorab mit einem Bestätigungsdialog.
- **Erkennt deine Linux-Distribution:** Passt Paketbefehle automatisch für Fedora (`dnf`), Ubuntu/Debian (`apt`), Arch (`pacman`) und openSUSE (`zypper`) an.
- **Eigene 1-Klick-Befehle & Favoriten:** Speichere eigene häufig genutzte Befehle und markiere Favoriten mit einem Stern.
- **Einsteiger-Werkzeugleiste & Tabs:** Klickbarer Ordner-Wechsler (`cd` ohne Pfad-Tipperei), sichtbarer **Stopp (Strg+C)**-Button, **Leeren**, Kopieren/Einfügen, Verlaufssuche, Schriftgröße, 4 Farbschemata und ein integrierter **Linux-Spickzettel**.
- **Zweisprachige Oberfläche (DE / EN):** Sofortiger Sprachwechsel über den Flaggen-Button in der Titelleiste.

---

## Download & Installation

### Option A: ZIP von GitHub laden (ohne `git`)
1. Öffne [https://github.com/DoctorxCH/PinguinTerminal](https://github.com/DoctorxCH/PinguinTerminal).
2. Klicke auf **Code → Download ZIP**.
3. Entpacke das Archiv in einen beliebigen Ordner (z. B. `~/Downloads/PinguinTerminal`).

### Option B: Per Git klonen
```bash
git clone https://github.com/DoctorxCH/PinguinTerminal.git
cd PinguinTerminal
```

### Systemvoraussetzungen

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

### Benutzer-Installation (ohne `sudo`)
```bash
chmod +x install.sh uninstall.sh
./install.sh
```
Damit wird PinguinTerminal sauber nach `~/.local/share/pinguin-terminal` und `~/.local/bin/pinguin-terminal` inklusive Desktop-Starter und SVG-Icon installiert.

Zum Deinstallieren:
```bash
./uninstall.sh
```

---

## Entwicklung & Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
desktop-file-validate data/io.github.doctorxch.PinguinTerminal.desktop
appstreamcli validate --no-net data/io.github.doctorxch.PinguinTerminal.metainfo.xml
```

---

## Weitere Pinguin-Apps von DoctorxCH

| App | Beschreibung | Repository |
| --- | --- | --- |
| **PinguinInstaller** | Drag-&-Drop-Installer für Archive, AppImages, `.deb` und `.exe` | [GitHub](https://github.com/DoctorxCH/PinguinInstaller) |
| **PinguinManager** | Task-Manager, Leistungsdiagramme und logische Speicheranalyse | [GitHub](https://github.com/DoctorxCH/PinguinManager) |
| **PinguinTerminal** | Einsteigerfreundliches Terminal mit Live-Erklärungen und 1-Klick-Befehlen | [GitHub](https://github.com/DoctorxCH/PinguinTerminal) |
| **PinguinPhone** | Android-Bildschirmspiegelung, Steuerung und USB-Dateitransfer | [GitHub](https://github.com/DoctorxCH/PinguinPhone) |
| **PinguinShot** | Screenshot-Studio, Anmerkungs-Editor und Tastenkürzel-Manager | [GitHub](https://github.com/DoctorxCH/PinguinShot) |

---

## Unterstützung

PinguinTerminal ist kostenlos und Open Source. Wenn es dir den Einstieg ins Linux-Terminal erleichtert, kannst du das Projekt optional über [buymeacoffee.com/doctorxch](https://buymeacoffee.com/doctorxch) oder den QR-Code unterstützen:

<a href="https://buymeacoffee.com/doctorxch"><img src="src/pinguin_terminal/assets/buymeacoffee_qr.png" alt="Buy Me a Coffee QR Code" width="130" /></a>

---

## Autor & Lizenz

- **Autor:** Martin Kurka ([DoctorxCH](https://github.com/DoctorxCH/PinguinTerminal))
- **Lizenz:** MIT — siehe [LICENSE](LICENSE).
