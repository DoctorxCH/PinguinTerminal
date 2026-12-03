"""Interactive VTE terminal tab with guided autocomplete bar, live explainer, and safety guard."""

from __future__ import annotations

import re
import shlex
import urllib.parse
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Vte", "3.91")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango, Vte  # noqa: E402

from ..autocomplete import (  # noqa: E402
    AutocompleteSuggestion,
    explain_command_live,
    get_autocomplete_suggestions,
    load_shell_history,
)
from ..catalog import CommandEntry  # noqa: E402
from ..i18n import get_language, t  # noqa: E402
from ..safety import SafetyLevel, analyze_command  # noqa: E402
from ..sysinfo import detect_user_shell  # noqa: E402


THEMES: Dict[str, Tuple[str, str, Tuple[str, ...]]] = {
    "penguin_dark": (
        "#e6edf3",
        "#11151c",
        (
            "#1e2430", "#f87171", "#4ade80", "#facc15",
            "#60a5fa", "#c084fc", "#2dd4bf", "#cbd5e1",
            "#475569", "#fca5a5", "#86efac", "#fde047",
            "#93c5fd", "#d8b4fe", "#5eead4", "#f8fafc",
        ),
    ),
    "penguin_light": (
        "#1e293b",
        "#f8fafc",
        (
            "#0f172a", "#dc2626", "#16a34a", "#ca8a04",
            "#2563eb", "#9333ea", "#0d9488", "#64748b",
            "#334155", "#ef4444", "#22c55e", "#eab308",
            "#3b82f6", "#a855f7", "#14b8a6", "#f1f5f9",
        ),
    ),
    "high_contrast": (
        "#ffffff",
        "#000000",
        (
            "#000000", "#ff5555", "#50fa7b", "#f1fa8c",
            "#8be9fd", "#ff79c6", "#00e5ff", "#e5e5e5",
            "#666666", "#ff6e6e", "#69ff94", "#ffffa5",
            "#a4ffff", "#ff92df", "#66ffff", "#ffffff",
        ),
    ),
    "retro_amber": (
        "#ffb84d",
        "#16120b",
        (
            "#241d12", "#ff6b4a", "#a3d977", "#ffd166",
            "#70a9ff", "#d499ff", "#64dfdf", "#e6c79c",
            "#5c4b32", "#ff8c70", "#bfe89c", "#ffe08a",
            "#94c0ff", "#e2baff", "#8ceeee", "#fff1d6",
        ),
    ),
}


def _rgba(hex_color: str) -> Gdk.RGBA:
    color = Gdk.RGBA()
    color.parse(hex_color)
    return color


class TerminalTab(Gtk.Box):
    """A single terminal tab with toolbar, Vte.Terminal, search bar, and Guided Command Bar."""

    def __init__(
        self,
        parent_window: Adw.ApplicationWindow,
        distro_family: str,
        initial_dir: Optional[Path] = None,
        theme_name: str = "penguin_dark",
        font_size: int = 12,
        show_helper_bar: bool = True,
        get_catalog_cb: Optional[Callable[[], List[CommandEntry]]] = None,
        on_toast: Optional[Callable[[str], None]] = None,
        on_title_changed: Optional[Callable[[str], None]] = None,
        on_font_size_changed: Optional[Callable[[int], None]] = None,
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._parent = parent_window
        self._distro = distro_family
        self._cwd = initial_dir if (initial_dir and initial_dir.is_dir()) else Path.home()
        self._theme_name = theme_name
        self._font_size = font_size
        self._get_catalog_cb = get_catalog_cb
        self._on_toast = on_toast
        self._on_title_changed = on_title_changed
        self._on_font_size_changed = on_font_size_changed

        self._history_cache = load_shell_history(120)
        self._current_suggestions: List[AutocompleteSuggestion] = []
        self._selected_ac_index = 0
        self._suppress_entry_change = False

        self._build_toolbar()
        self._build_search_bar()
        self._build_terminal()
        self._build_helper_bar(show_helper_bar)

        self.apply_theme(self._theme_name)
        self.set_font_size(self._font_size)
        self._spawn_shell()
        self._refresh_explanation("")

    def _build_toolbar(self) -> None:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bar.add_css_class("term-toolbar")

        self._cwd_btn = Gtk.Button(tooltip_text=t("toolbar.cwd_tooltip"))
        self._cwd_btn.add_css_class("flat")
        self._cwd_btn.add_css_class("cwd-pill")
        cwd_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        cwd_inner.append(Gtk.Image.new_from_icon_name("folder-symbolic"))
        self._cwd_label = Gtk.Label(label=self._format_cwd(self._cwd), ellipsize=Pango.EllipsizeMode.START)
        self._cwd_label.set_max_width_chars(32)
        cwd_inner.append(self._cwd_label)
        self._cwd_btn.set_child(cwd_inner)
        self._cwd_btn.connect("clicked", self._on_pick_folder)
        bar.append(self._cwd_btn)

        spacer = Gtk.Box(hexpand=True)
        bar.append(spacer)

        stop_btn = Gtk.Button(tooltip_text=t("toolbar.stop_tooltip"))
        stop_btn.add_css_class("flat")
        stop_btn.add_css_class("stop-btn")
        stop_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        stop_box.append(Gtk.Image.new_from_icon_name("process-stop-symbolic"))
        self._stop_label = Gtk.Label(label=t("toolbar.stop"))
        stop_box.append(self._stop_label)
        stop_btn.set_child(stop_box)
        stop_btn.connect("clicked", lambda _b: self.send_interrupt())
        bar.append(stop_btn)

        clear_btn = Gtk.Button(tooltip_text=t("toolbar.clear_tooltip"))
        clear_btn.add_css_class("flat")
        clear_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        clear_box.append(Gtk.Image.new_from_icon_name("edit-clear-all-symbolic"))
        self._clear_label = Gtk.Label(label=t("toolbar.clear"))
        clear_box.append(self._clear_label)
        clear_btn.set_child(clear_box)
        clear_btn.connect("clicked", lambda _b: self.clear_terminal())
        bar.append(clear_btn)

        copy_btn = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=t("toolbar.copy"))
        copy_btn.add_css_class("flat")
        copy_btn.connect("clicked", lambda _b: self.copy_selection())
        bar.append(copy_btn)

        paste_btn = Gtk.Button(icon_name="edit-paste-symbolic", tooltip_text=t("toolbar.paste"))
        paste_btn.add_css_class("flat")
        paste_btn.connect("clicked", lambda _b: self.paste_clipboard())
        bar.append(paste_btn)

        search_btn = Gtk.ToggleButton(icon_name="system-search-symbolic", tooltip_text=t("toolbar.search"))
        search_btn.add_css_class("flat")
        self._search_toggle = search_btn
        bar.append(search_btn)

        zoom_out_btn = Gtk.Button(icon_name="zoom-out-symbolic", tooltip_text=t("toolbar.zoom_out"))
        zoom_out_btn.add_css_class("flat")
        zoom_out_btn.connect("clicked", lambda _b: self.change_font_size(-1))
        bar.append(zoom_out_btn)

        zoom_in_btn = Gtk.Button(icon_name="zoom-in-symbolic", tooltip_text=t("toolbar.zoom_in"))
        zoom_in_btn.add_css_class("flat")
        zoom_in_btn.connect("clicked", lambda _b: self.change_font_size(1))
        bar.append(zoom_in_btn)

        self.append(bar)

    def _build_search_bar(self) -> None:
        self._search_bar = Gtk.SearchBar()
        self._search_toggle.bind_property(
            "active",
            self._search_bar,
            "search-mode-enabled",
            0x01,  # BIDIRECTIONAL
        )
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._search_entry = Gtk.SearchEntry(placeholder_text=t("search.placeholder"))
        self._search_entry.set_hexpand(True)
        self._search_entry.connect("search-changed", self._on_search_changed)
        self._search_entry.connect("activate", lambda _e: self._terminal.search_find_next())
        row.append(self._search_entry)

        prev_btn = Gtk.Button(icon_name="go-up-symbolic", tooltip_text=t("search.prev"))
        prev_btn.connect("clicked", lambda _b: self._terminal.search_find_previous())
        row.append(prev_btn)

        next_btn = Gtk.Button(icon_name="go-down-symbolic", tooltip_text=t("search.next"))
        next_btn.connect("clicked", lambda _b: self._terminal.search_find_next())
        row.append(next_btn)

        self._search_bar.set_child(row)
        self._search_bar.connect_entry(self._search_entry)
        self.append(self._search_bar)

    def _build_terminal(self) -> None:
        self._terminal = Vte.Terminal()
        self._terminal.set_vexpand(True)
        self._terminal.set_hexpand(True)
        self._terminal.set_scrollback_lines(10000)
        self._terminal.set_scroll_on_output(True)
        self._terminal.set_scroll_on_keystroke(True)
        self._terminal.set_mouse_autohide(True)
        self._terminal.set_audible_bell(False)
        self._terminal.search_set_wrap_around(True)

        self._terminal.connect("current-directory-uri-changed", self._on_cwd_uri_changed)
        self._terminal.connect("window-title-changed", self._on_term_title_changed)
        self._terminal.connect("child-exited", self._on_child_exited)

        # Keyboard shortcuts inside VTE terminal
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_terminal_key_pressed)
        self._terminal.add_controller(key_ctrl)

        scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        scroll.set_child(self._terminal)
        self.append(scroll)

    def _build_helper_bar(self, visible: bool) -> None:
        self._helper_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self._helper_box.add_css_class("helper-panel")
        self._helper_box.set_visible(visible)

        # Inline Autocomplete Revealer (never steals Entry focus on Wayland!)
        self._ac_revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        self._ac_revealer.set_reveal_child(False)
        self._ac_listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self._ac_listbox.add_css_class("ac-list")
        self._ac_listbox.connect("row-activated", self._on_ac_row_activated)
        ac_scroll = Gtk.ScrolledWindow(max_content_height=210, propagate_natural_height=True)
        ac_scroll.add_css_class("card")
        ac_scroll.set_child(self._ac_listbox)
        self._ac_revealer.set_child(ac_scroll)
        self._helper_box.append(self._ac_revealer)

        # Live Command Explanation Banner
        explain_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        explain_card.add_css_class("explain-card")

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._safety_pill = Gtk.Label(label=t("safety.safe"))
        self._safety_pill.add_css_class("compat-pill")
        self._safety_pill.add_css_class("compat-ok")
        top_row.append(self._safety_pill)

        self._explain_headline = Gtk.Label(xalign=0, wrap=True, hexpand=True)
        self._explain_headline.add_css_class("caption-heading")
        top_row.append(self._explain_headline)
        explain_card.append(top_row)

        self._explain_details = Gtk.Label(xalign=0, wrap=True, visible=False)
        self._explain_details.add_css_class("caption")
        self._explain_details.add_css_class("dim-label")
        explain_card.append(self._explain_details)

        self._helper_box.append(explain_card)

        # Guided Input Row
        input_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        prompt_badge = Gtk.Label(label="❯_")
        prompt_badge.add_css_class("monospace")
        prompt_badge.add_css_class("accent")
        input_row.append(prompt_badge)

        self._cmd_entry = Gtk.Entry(placeholder_text=t("helper.placeholder"), hexpand=True)
        self._cmd_entry.add_css_class("monospace")
        self._cmd_entry.connect("changed", self._on_cmd_entry_changed)
        self._cmd_entry.connect("activate", lambda _e: self._submit_guided_command())

        entry_key = Gtk.EventControllerKey()
        entry_key.connect("key-pressed", self._on_entry_key_pressed)
        self._cmd_entry.add_controller(entry_key)
        input_row.append(self._cmd_entry)

        self._tab_btn = Gtk.Button(label=t("helper.complete_btn"), tooltip_text=t("helper.complete_tooltip"))
        self._tab_btn.add_css_class("pill")
        self._tab_btn.connect("clicked", lambda _b: self._accept_selected_autocomplete())
        input_row.append(self._tab_btn)

        run_btn = Gtk.Button(tooltip_text=t("helper.run_tooltip"))
        run_btn.add_css_class("suggested-action")
        run_btn.add_css_class("pill")
        run_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        run_inner.append(Gtk.Image.new_from_icon_name("media-playback-start-symbolic"))
        self._run_label = Gtk.Label(label=t("helper.run_btn"))
        run_inner.append(self._run_label)
        run_btn.set_child(run_inner)
        run_btn.connect("clicked", lambda _b: self._submit_guided_command())
        input_row.append(run_btn)

        self._helper_box.append(input_row)
        self.append(self._helper_box)

    def _spawn_shell(self) -> None:
        shell = detect_user_shell()
        self._terminal.spawn_async(
            Vte.PtyFlags.DEFAULT,
            str(self._cwd),
            [shell],
            None,
            GLib.SpawnFlags.DEFAULT,
            None,
            None,
            -1,
            None,
            self._on_spawn_done,
        )

    def _on_spawn_done(self, _term: Vte.Terminal, pid: int, error: Optional[GLib.Error]) -> None:
        if error is not None and self._on_toast:
            self._on_toast(error.message)

    def _on_child_exited(self, _term: Vte.Terminal, _status: int) -> None:
        if self._on_toast:
            self._on_toast(t("toast.tab_exited"))

    def _on_cwd_uri_changed(self, term: Vte.Terminal) -> None:
        uri = term.get_current_directory_uri()
        if not uri:
            return
        parsed = urllib.parse.urlparse(uri)
        if parsed.scheme == "file" and parsed.path:
            path = Path(urllib.parse.unquote(parsed.path))
            if path.is_dir():
                self._cwd = path
                self._cwd_label.set_label(self._format_cwd(path))
                if self._on_title_changed:
                    self._on_title_changed(self._format_cwd(path))
                if self._cmd_entry.get_text().strip():
                    self._refresh_autocomplete(self._cmd_entry.get_text())

    def _on_term_title_changed(self, term: Vte.Terminal) -> None:
        if self._on_title_changed:
            self._on_title_changed(self._format_cwd(self._cwd))

    @staticmethod
    def _format_cwd(path: Path) -> str:
        home = Path.home()
        try:
            rel = path.relative_to(home)
            return "~" if str(rel) == "." else f"~/{rel}"
        except ValueError:
            return str(path)

    def _on_terminal_key_pressed(
        self,
        _ctrl: Gtk.EventControllerKey,
        keyval: int,
        _keycode: int,
        state: Gdk.ModifierType,
    ) -> bool:
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(state & Gdk.ModifierType.SHIFT_MASK)
        if ctrl and shift and keyval in (Gdk.KEY_C, Gdk.KEY_c):
            self.copy_selection()
            return True
        if ctrl and shift and keyval in (Gdk.KEY_V, Gdk.KEY_v):
            self.paste_clipboard()
            return True
        if ctrl and keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
            self.change_font_size(1)
            return True
        if ctrl and keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
            self.change_font_size(-1)
            return True
        if ctrl and shift and keyval in (Gdk.KEY_F, Gdk.KEY_f):
            self._search_toggle.set_active(not self._search_toggle.get_active())
            return True
        return False

    def _on_entry_key_pressed(
        self,
        _ctrl: Gtk.EventControllerKey,
        keyval: int,
        _keycode: int,
        _state: Gdk.ModifierType,
    ) -> bool:
        if keyval == Gdk.KEY_Tab:
            if self._current_suggestions:
                self._accept_selected_autocomplete()
                return True
        elif keyval == Gdk.KEY_Escape:
            self._ac_revealer.set_reveal_child(False)
            return True
        elif keyval == Gdk.KEY_Down and self._current_suggestions:
            self._move_ac_selection(1)
            return True
        elif keyval == Gdk.KEY_Up and self._current_suggestions:
            self._move_ac_selection(-1)
            return True
        return False

    def _move_ac_selection(self, delta: int) -> None:
        if not self._current_suggestions:
            return
        self._selected_ac_index = (self._selected_ac_index + delta) % len(self._current_suggestions)
        row = self._ac_listbox.get_row_at_index(self._selected_ac_index)
        if row is not None:
            self._ac_listbox.select_row(row)

    def _on_cmd_entry_changed(self, entry: Gtk.Entry) -> None:
        if self._suppress_entry_change:
            return
        text = entry.get_text()
        self._refresh_explanation(text)
        self._refresh_autocomplete(text)

    def _refresh_autocomplete(self, text: str) -> None:
        while True:
            child = self._ac_listbox.get_first_child()
            if child is None:
                break
            self._ac_listbox.remove(child)

        if not text.strip():
            self._current_suggestions = []
            self._ac_revealer.set_reveal_child(False)
            return

        catalog = self._get_catalog_cb() if self._get_catalog_cb else None
        suggestions = get_autocomplete_suggestions(
            text=text,
            cwd=self._cwd,
            lang=get_language(),
            distro_family=self._distro,
            catalog_entries=catalog,
            history=self._history_cache,
            limit=8,
        )
        self._current_suggestions = suggestions
        self._selected_ac_index = 0

        if not suggestions:
            self._ac_revealer.set_reveal_child(False)
            return

        for idx, item in enumerate(suggestions):
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            row_box.set_margin_top(4)
            row_box.set_margin_bottom(4)
            row_box.set_margin_start(8)
            row_box.set_margin_end(8)

            badge = Gtk.Label(label=item.badge)
            badge.add_css_class("format-pill")
            row_box.append(badge)

            cmd_lbl = Gtk.Label(label=item.display_text, xalign=0)
            cmd_lbl.add_css_class("monospace")
            row_box.append(cmd_lbl)

            desc_lbl = Gtk.Label(label=item.description, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
            desc_lbl.add_css_class("dim-label")
            desc_lbl.add_css_class("caption")
            row_box.append(desc_lbl)

            list_row = Gtk.ListBoxRow()
            list_row.set_child(row_box)
            self._ac_listbox.append(list_row)
            if idx == 0:
                self._ac_listbox.select_row(list_row)

        self._ac_revealer.set_reveal_child(True)

    def _on_ac_row_activated(self, _listbox: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        idx = row.get_index()
        if 0 <= idx < len(self._current_suggestions):
            self._apply_suggestion(self._current_suggestions[idx])

    def _accept_selected_autocomplete(self) -> None:
        if not self._current_suggestions:
            return
        idx = min(self._selected_ac_index, len(self._current_suggestions) - 1)
        self._apply_suggestion(self._current_suggestions[idx])

    def _apply_suggestion(self, suggestion: AutocompleteSuggestion) -> None:
        self._suppress_entry_change = True
        self._cmd_entry.set_text(suggestion.insert_text)
        self._cmd_entry.set_position(-1)
        self._suppress_entry_change = False
        self._ac_revealer.set_reveal_child(False)
        self._refresh_explanation(suggestion.insert_text)
        self._cmd_entry.grab_focus()

    def _refresh_explanation(self, text: str) -> None:
        catalog = self._get_catalog_cb() if self._get_catalog_cb else None
        info = explain_command_live(
            command=text,
            lang=get_language(),
            distro_family=self._distro,
            catalog_entries=catalog,
        )
        self._explain_headline.set_label(info.headline)
        if info.details:
            self._explain_details.set_label("  •  ".join(info.details))
            self._explain_details.set_visible(True)
        else:
            self._explain_details.set_visible(False)

        for cls in ("compat-ok", "compat-warn", "compat-update", "compat-danger"):
            self._safety_pill.remove_css_class(cls)

        lvl = info.safety.level
        if lvl == SafetyLevel.DANGER:
            self._safety_pill.set_label(t("safety.danger"))
            self._safety_pill.add_css_class("compat-danger")
        elif lvl == SafetyLevel.CAUTION:
            self._safety_pill.set_label(t("safety.caution"))
            self._safety_pill.add_css_class("compat-warn")
        elif lvl == SafetyLevel.SUDO:
            self._safety_pill.set_label(t("safety.sudo"))
            self._safety_pill.add_css_class("compat-update")
        else:
            self._safety_pill.set_label(t("safety.safe"))
            self._safety_pill.add_css_class("compat-ok")

    def _submit_guided_command(self) -> None:
        cmd = self._cmd_entry.get_text().strip()
        if not cmd:
            return
        self._ac_revealer.set_reveal_child(False)
        self.execute_command(cmd, clear_entry=True)

    def insert_command(self, command: str) -> None:
        """Fill command into the Guided Command Bar without running it yet."""
        self.set_helper_visible(True)
        self._suppress_entry_change = True
        self._cmd_entry.set_text(command)
        self._cmd_entry.set_position(-1)
        self._suppress_entry_change = False
        self._ac_revealer.set_reveal_child(False)
        self._refresh_explanation(command)
        self._cmd_entry.grab_focus()

    def execute_command(self, command: str, clear_entry: bool = False) -> None:
        """Analyze safety and run a command inside the VTE terminal."""
        cmd = command.strip()
        if not cmd:
            return

        assessment = analyze_command(cmd)
        if assessment.requires_confirmation:
            dlg = Adw.AlertDialog(
                heading=t("safety.confirm_title"),
                body=t("safety.confirm_body", reason=assessment.reason, cmd=cmd),
            )
            dlg.add_response("cancel", t("safety.confirm_cancel"))
            dlg.add_response("run", t("safety.confirm_run"))
            dlg.set_response_appearance("run", Adw.ResponseAppearance.DESTRUCTIVE)
            dlg.set_default_response("cancel")
            dlg.set_close_response("cancel")
            dlg.connect("response", lambda _d, resp: self._on_safety_response(resp, cmd, clear_entry))
            dlg.present(self._parent)
            return

        self._send_to_terminal(cmd, clear_entry)

    def _on_safety_response(self, response: str, cmd: str, clear_entry: bool) -> None:
        if response == "run":
            self._send_to_terminal(cmd, clear_entry)

    def _send_to_terminal(self, cmd: str, clear_entry: bool) -> None:
        if cmd not in self._history_cache:
            self._history_cache.insert(0, cmd)
        self._terminal.feed_child((cmd + "\n").encode("utf-8"))
        self._terminal.grab_focus()
        if clear_entry:
            self._suppress_entry_change = True
            self._cmd_entry.set_text("")
            self._suppress_entry_change = False
            self._refresh_explanation("")
        if self._on_toast:
            self._on_toast(t("toast.executed", cmd=cmd))

    def _on_pick_folder(self, _btn: Gtk.Button) -> None:
        dialog = Gtk.FileDialog(title=t("toolbar.pick_folder"))
        if self._cwd.is_dir():
            dialog.set_initial_folder(Gio.File.new_for_path(str(self._cwd)))
        dialog.select_folder(self._parent, None, self._on_folder_picked)

    def _on_folder_picked(self, dialog: Gtk.FileDialog, res: Gio.AsyncResult) -> None:
        try:
            gfile = dialog.select_folder_finish(res)
        except GLib.Error:
            return
        if gfile and gfile.get_path():
            target = Path(gfile.get_path())
            self._send_to_terminal(f"cd {shlex.quote(str(target))}", clear_entry=False)
            self._cwd = target
            self._cwd_label.set_label(self._format_cwd(target))
            if self._on_toast:
                self._on_toast(t("toast.cwd_changed", path=self._format_cwd(target)))

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        query = entry.get_text()
        if not query:
            self._terminal.search_set_regex(None, 0)
            return
        try:
            # PCRE2_CASELESS (0x8) | PCRE2_MULTILINE (0x400)
            regex = Vte.Regex.new_for_search(re.escape(query), -1, 0x0408)
            self._terminal.search_set_regex(regex, 0)
            self._terminal.search_find_previous()
        except Exception:
            pass

    def send_interrupt(self) -> None:
        """Send Ctrl+C (ETX) to abort the foreground process."""
        self._terminal.feed_child(b"\x03")
        self._terminal.grab_focus()
        if self._on_toast:
            self._on_toast(t("toast.stopped"))

    def clear_terminal(self) -> None:
        """Send clear to the active terminal."""
        self._terminal.feed_child(b"clear\n")
        self._terminal.grab_focus()

    def copy_selection(self) -> None:
        self._terminal.copy_clipboard_format(Vte.Format.TEXT)
        if self._on_toast:
            self._on_toast(t("toast.copied"))

    def paste_clipboard(self) -> None:
        self._terminal.paste_clipboard()
        self._terminal.grab_focus()

    def apply_theme(self, theme_name: str) -> None:
        self._theme_name = theme_name if theme_name in THEMES else "penguin_dark"
        fg_hex, bg_hex, palette_hex = THEMES[self._theme_name]
        palette = [_rgba(c) for c in palette_hex]
        self._terminal.set_colors(_rgba(fg_hex), _rgba(bg_hex), palette)

    def set_font_size(self, size: int) -> None:
        self._font_size = max(8, min(28, size))
        desc = Pango.FontDescription.from_string(f"Monospace {self._font_size}")
        self._terminal.set_font(desc)

    def change_font_size(self, delta: int) -> None:
        self.set_font_size(self._font_size + delta)
        if self._on_font_size_changed:
            self._on_font_size_changed(self._font_size)

    def set_helper_visible(self, visible: bool) -> None:
        self._helper_box.set_visible(visible)

    def get_helper_visible(self) -> bool:
        return self._helper_box.get_visible()

    def get_tab_title(self) -> str:
        return self._format_cwd(self._cwd)

    def get_cwd(self) -> Path:
        return self._cwd

    def focus_terminal(self) -> None:
        self._terminal.grab_focus()

    def refresh_translations(self) -> None:
        """Update localized labels in place after a language switch."""
        self._stop_label.set_label(t("toolbar.stop"))
        self._clear_label.set_label(t("toolbar.clear"))
        self._search_entry.set_placeholder_text(t("search.placeholder"))
        self._cmd_entry.set_placeholder_text(t("helper.placeholder"))
        self._tab_btn.set_label(t("helper.complete_btn"))
        self._run_label.set_label(t("helper.run_btn"))
        self._refresh_explanation(self._cmd_entry.get_text())
        if self._cmd_entry.get_text().strip():
            self._refresh_autocomplete(self._cmd_entry.get_text())
