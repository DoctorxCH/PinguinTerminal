"""Main Libadwaita window and application entrypoint for PinguinTerminal."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from .. import (  # noqa: E402
    APP_ID,
    APP_NAME,
    AUTHOR_NAME,
    DONATE_URL,
    ISSUES_URL,
    REPO_URL,
    __version__,
)
from ..catalog import CommandEntry  # noqa: E402
from ..i18n import (  # noqa: E402
    available_languages_detailed,
    get_language,
    get_language_flag,
    set_language,
    t,
)
from ..storage import CustomCommand, UserStorage  # noqa: E402
from ..sysinfo import detect_distro  # noqa: E402
from .catalog_sidebar import CatalogSidebar  # noqa: E402
from .dialogs import BugReportDialog, GlossaryDialog, SupportDialog  # noqa: E402
from .suite_dialog import PinguinAppsDialog, add_escaped_about_links  # noqa: E402
from .terminal_tab import THEMES, TerminalTab  # noqa: E402

APP_CSS = """
.term-toolbar {
    padding: 6px 10px;
    border-bottom: 1px solid alpha(@window_fg_color, 0.08);
    background-color: alpha(@headerbar_bg_color, 0.55);
}
.cwd-pill {
    font-weight: 600;
    font-size: 0.9em;
    border-radius: 999px;
    padding: 3px 10px;
    background-color: alpha(@window_fg_color, 0.06);
}
.stop-btn {
    color: @error_color;
    font-weight: 600;
}
.helper-panel {
    padding: 8px 12px 10px 12px;
    border-top: 1px solid alpha(@window_fg_color, 0.10);
    background-color: alpha(@card_bg_color, 0.92);
}
.explain-card {
    border-radius: 12px;
    padding: 7px 10px;
    background-color: alpha(@window_fg_color, 0.05);
}
.catalog-sidebar {
    border-left: 1px solid alpha(@window_fg_color, 0.08);
    background-color: @window_bg_color;
}
.cmd-card {
    padding: 10px 12px;
    border-radius: 14px;
}
.cmd-code-pill {
    background-color: alpha(@window_fg_color, 0.07);
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 0.88em;
}
.flag-notes {
    opacity: 0.82;
    padding-left: 4px;
}
.cat-chip {
    font-size: 0.82em;
    padding: 3px 9px;
    border-radius: 999px;
}
.fav-star {
    min-width: 28px;
    min-height: 28px;
    padding: 0;
    font-size: 1.1em;
}
.fav-active {
    color: #f5c211;
}
.format-pill {
    background-color: alpha(@window_fg_color, 0.08);
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 0.78em;
    font-weight: 600;
}
.compat-pill {
    border-radius: 999px;
    padding: 2px 9px;
    font-size: 0.78em;
    font-weight: 700;
}
.compat-ok {
    background-color: alpha(@success_color, 0.16);
    color: @success_color;
}
.compat-warn {
    background-color: alpha(@warning_color, 0.18);
    color: @warning_color;
}
.compat-update {
    background-color: alpha(@accent_bg_color, 0.16);
    color: @accent_color;
}
.compat-danger {
    background-color: alpha(@error_color, 0.18);
    color: @error_color;
}
.lang-pill {
    font-weight: 600;
    padding-left: 8px;
    padding-right: 8px;
}
.qr-frame {
    background: #ffffff;
    border-radius: 14px;
    padding: 10px;
}
"""


class PinguinTerminalWindow(Adw.ApplicationWindow):
    """Top-level window combining multi-tab VTE terminals with the beginner sidebar."""

    def __init__(self, app: Adw.Application, initial_dir: Optional[Path] = None) -> None:
        super().__init__(application=app, title=APP_NAME, default_width=1180, default_height=760)
        self.set_icon_name(APP_ID)

        self._storage = UserStorage()
        self._settings = self._storage.load_settings()
        self._custom_commands = self._storage.load_custom_commands()
        self._distro_family, self._distro_pretty = detect_distro()
        self._tabs: List[TerminalTab] = []

        self._toast_overlay = Adw.ToastOverlay()
        self.set_content(self._toast_overlay)

        # Window-wide shortcut controller for Ctrl+Shift+T (new tab) and Ctrl+Shift+W (close tab)
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_window_key_pressed)
        self.add_controller(key_ctrl)

        self._build_contents(initial_dir, create_initial_tab=True)

    def _build_contents(self, initial_dir: Optional[Path] = None, create_initial_tab: bool = True) -> None:
        toolbar_view = Adw.ToolbarView()

        header = Adw.HeaderBar()
        title_widget = Adw.WindowTitle(title=APP_NAME, subtitle=t("app.subtitle"))
        header.set_title_widget(title_widget)

        # Left header buttons: New Tab + Cheat Sheet
        new_tab_btn = Gtk.Button(icon_name="tab-new-symbolic", tooltip_text=t("header.new_tab"))
        new_tab_btn.connect("clicked", lambda _b: self.add_new_tab())
        header.pack_start(new_tab_btn)

        glossary_btn = Gtk.Button(icon_name="help-about-symbolic", tooltip_text=t("header.glossary"))
        glossary_btn.connect("clicked", lambda _b: self.open_glossary())
        header.pack_start(glossary_btn)

        # Right header buttons: Helper toggle, Sidebar toggle, Theme, Language Flag, Bug, Main Menu
        self._helper_toggle = Gtk.ToggleButton(
            icon_name="input-keyboard-symbolic",
            tooltip_text=t("header.toggle_helper"),
            active=self._settings.show_helper_bar,
        )
        self._helper_toggle.connect("toggled", self._on_toggle_helper)
        header.pack_end(self._build_main_menu_button())
        header.pack_end(self._build_bug_button())
        header.pack_end(self._build_suite_button())
        header.pack_end(self._build_language_button())
        header.pack_end(self._build_theme_button())

        self._sidebar_toggle = Gtk.ToggleButton(
            icon_name="sidebar-show-right-symbolic",
            tooltip_text=t("header.toggle_sidebar"),
            active=self._settings.show_sidebar,
        )
        header.pack_end(self._sidebar_toggle)
        header.pack_end(self._helper_toggle)

        toolbar_view.add_top_bar(header)

        # SplitView: Terminal tabs on the left/main, Command Collection Sidebar on the right
        self._split_view = Adw.OverlaySplitView(
            sidebar_position=Gtk.PackType.END,
            show_sidebar=self._settings.show_sidebar,
            min_sidebar_width=320,
            max_sidebar_width=440,
        )
        self._sidebar_toggle.bind_property(
            "active",
            self._split_view,
            "show-sidebar",
            0x01,  # BIDIRECTIONAL
        )
        self._split_view.connect("notify::show-sidebar", self._on_sidebar_visibility_changed)

        # Main terminal area with TabBar + TabView
        term_area = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._tab_view = Adw.TabView()
        self._tab_view.connect("close-page", self._on_close_tab_page)

        self._tab_bar = Adw.TabBar(view=self._tab_view, autohide=True)
        term_area.append(self._tab_bar)
        term_area.append(self._tab_view)

        self._sidebar = CatalogSidebar(
            parent_window=self,
            distro_family=self._distro_family,
            distro_pretty=self._distro_pretty,
            favorites=self._settings.favorites,
            custom_commands=self._custom_commands,
            on_execute=self._execute_in_active_tab,
            on_insert=self._insert_in_active_tab,
            on_toggle_favorite=self._toggle_favorite,
            on_add_custom=self._add_custom_command,
            on_delete_custom=self._delete_custom_command,
        )

        self._split_view.set_content(term_area)
        self._split_view.set_sidebar(self._sidebar)

        toolbar_view.set_content(self._split_view)
        self._toast_overlay.set_child(toolbar_view)

        if create_initial_tab and not self._tabs:
            self.add_new_tab(initial_dir)

    def _on_window_key_pressed(
        self,
        _ctrl: Gtk.EventControllerKey,
        keyval: int,
        _keycode: int,
        state: Gdk.ModifierType,
    ) -> bool:
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(state & Gdk.ModifierType.SHIFT_MASK)
        if ctrl and shift and keyval in (Gdk.KEY_T, Gdk.KEY_t):
            self.add_new_tab()
            return True
        if ctrl and shift and keyval in (Gdk.KEY_W, Gdk.KEY_w):
            page = self._tab_view.get_selected_page()
            if page is not None and self._tab_view.get_n_pages() > 1:
                self._tab_view.close_page(page)
            return True
        return False

    def add_new_tab(self, initial_dir: Optional[Path] = None) -> None:
        cwd = initial_dir
        if cwd is None:
            active = self._get_active_tab()
            if active is not None:
                cwd = active.get_cwd()

        tab = TerminalTab(
            parent_window=self,
            distro_family=self._distro_family,
            initial_dir=cwd,
            theme_name=self._settings.theme,
            font_size=self._settings.font_size,
            show_helper_bar=self._settings.show_helper_bar,
            get_catalog_cb=self._get_all_catalog_entries,
            on_toast=self._show_toast,
            on_font_size_changed=self._on_font_size_changed,
        )
        page = self._tab_view.append(tab)
        page.set_title(tab.get_tab_title())
        tab._on_title_changed = lambda title, p=page: p.set_title(title)

        self._tabs.append(tab)
        self._tab_view.set_selected_page(page)
        tab.focus_terminal()

    def _on_close_tab_page(self, _view: Adw.TabView, page: Adw.TabPage) -> bool:
        widget = page.get_child()
        if isinstance(widget, TerminalTab) and widget in self._tabs:
            self._tabs.remove(widget)
        if self._tab_view.get_n_pages() <= 1:
            self.add_new_tab()
        return False

    def _get_active_tab(self) -> Optional[TerminalTab]:
        page = self._tab_view.get_selected_page()
        if page is None:
            return None
        child = page.get_child()
        return child if isinstance(child, TerminalTab) else None

    def _get_all_catalog_entries(self) -> List[CommandEntry]:
        return self._sidebar.get_all_entries()

    def _execute_in_active_tab(self, command: str) -> None:
        tab = self._get_active_tab()
        if tab is not None:
            tab.execute_command(command)

    def _insert_in_active_tab(self, command: str) -> None:
        tab = self._get_active_tab()
        if tab is not None:
            tab.insert_command(command)

    def _toggle_favorite(self, entry_id: str) -> None:
        if entry_id in self._settings.favorites:
            self._settings.favorites.remove(entry_id)
        else:
            self._settings.favorites.append(entry_id)
        self._storage.save_settings(self._settings)
        self._sidebar.update_state(self._settings.favorites, self._custom_commands)

    def _add_custom_command(self, custom: CustomCommand) -> None:
        self._custom_commands.append(custom)
        self._storage.save_custom_commands(self._custom_commands)
        self._sidebar.update_state(self._settings.favorites, self._custom_commands)
        self._show_toast(t("custom.saved_toast", title=custom.title))

    def _delete_custom_command(self, entry_id: str) -> None:
        self._custom_commands = [c for c in self._custom_commands if c.id != entry_id]
        self._storage.save_custom_commands(self._custom_commands)
        if entry_id in self._settings.favorites:
            self._settings.favorites.remove(entry_id)
            self._storage.save_settings(self._settings)
        self._sidebar.update_state(self._settings.favorites, self._custom_commands)

    def _on_toggle_helper(self, btn: Gtk.ToggleButton) -> None:
        visible = btn.get_active()
        self._settings.show_helper_bar = visible
        self._storage.save_settings(self._settings)
        for tab in self._tabs:
            tab.set_helper_visible(visible)

    def _on_sidebar_visibility_changed(self, split: Adw.OverlaySplitView, _param: object) -> None:
        self._settings.show_sidebar = split.get_show_sidebar()
        self._storage.save_settings(self._settings)

    def _on_font_size_changed(self, new_size: int) -> None:
        self._settings.font_size = new_size
        self._storage.save_settings(self._settings)
        for tab in self._tabs:
            tab.set_font_size(new_size)

    def _build_theme_button(self) -> Gtk.MenuButton:
        btn = Gtk.MenuButton(icon_name="applications-graphics-symbolic", tooltip_text=t("header.theme"))
        btn.add_css_class("flat")

        popover = Gtk.Popover()
        pop_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        pop_box.set_margin_top(6)
        pop_box.set_margin_bottom(6)
        pop_box.set_margin_start(6)
        pop_box.set_margin_end(6)

        for theme_key in THEMES:
            row_btn = Gtk.Button()
            row_btn.add_css_class("flat")
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            inner.append(Gtk.Label(label=t(f"theme.{theme_key}"), xalign=0, hexpand=True))
            if theme_key == self._settings.theme:
                inner.append(Gtk.Image.new_from_icon_name("object-select-symbolic"))
            row_btn.set_child(inner)
            row_btn.connect("clicked", lambda _b, tk=theme_key, p=popover: self._select_theme(tk, p))
            pop_box.append(row_btn)

        popover.set_child(pop_box)
        btn.set_popover(popover)
        return btn

    def _select_theme(self, theme_key: str, popover: Gtk.Popover) -> None:
        popover.popdown()
        self._settings.theme = theme_key
        self._storage.save_settings(self._settings)
        for tab in self._tabs:
            tab.apply_theme(theme_key)

    def _build_language_button(self) -> Gtk.MenuButton:
        current_code = get_language()
        current_flag = get_language_flag(current_code)

        btn = Gtk.MenuButton(tooltip_text=t("menu.language"))
        btn.add_css_class("flat")
        btn.add_css_class("lang-pill")
        btn.set_label(f"{current_flag} {current_code.upper()}")

        popover = Gtk.Popover()
        pop_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        pop_box.set_margin_top(6)
        pop_box.set_margin_bottom(6)
        pop_box.set_margin_start(6)
        pop_box.set_margin_end(6)

        for code, flag, name in available_languages_detailed():
            row_btn = Gtk.Button()
            row_btn.add_css_class("flat")
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            inner.append(Gtk.Label(label=flag))
            inner.append(Gtk.Label(label=name, xalign=0, hexpand=True))
            if code == current_code:
                inner.append(Gtk.Image.new_from_icon_name("object-select-symbolic"))
            row_btn.set_child(inner)
            row_btn.connect("clicked", lambda _b, c=code, p=popover: self._select_language(c, p))
            pop_box.append(row_btn)

        popover.set_child(pop_box)
        btn.set_popover(popover)
        return btn

    def _select_language(self, code: str, popover: Gtk.Popover) -> None:
        popover.popdown()
        app = self.get_application()
        if app is not None:
            app.activate_action("set-language", GLib.Variant.new_string(code))

    def _build_bug_button(self) -> Gtk.Button:
        btn = Gtk.Button(
            icon_name="mail-send-symbolic",
            tooltip_text=t("menu.report_bug"),
        )
        btn.add_css_class("flat")
        btn.connect("clicked", lambda _b: self.open_bug_report())
        return btn

    def _build_suite_button(self) -> Gtk.Button:
        btn = Gtk.Button(
            icon_name="view-app-grid-symbolic",
            tooltip_text=t("suite.menu"),
        )
        btn.add_css_class("flat")
        btn.connect("clicked", lambda _b: self.open_suite())
        return btn

    def _build_main_menu_button(self) -> Gtk.MenuButton:
        menu = Gio.Menu()
        menu.append(t("menu.glossary"), "app.glossary")
        menu.append(t("suite.menu"), "app.suite")
        menu.append(t("menu.report_bug"), "app.report-bug")
        support_sec = Gio.Menu()
        support_sec.append(t("menu.support"), "app.support")
        support_sec.append(t("menu.about"), "app.about")
        menu.append_section(None, support_sec)
        menu_btn = Gtk.MenuButton(icon_name="open-menu-symbolic")
        menu_btn.set_menu_model(menu)
        return menu_btn

    def open_glossary(self) -> None:
        GlossaryDialog(self).present(self)

    def open_bug_report(self) -> None:
        BugReportDialog(self, on_toast=self._show_toast).present(self)

    def open_support(self) -> None:
        SupportDialog(self).present(self)

    def open_suite(self) -> None:
        PinguinAppsDialog(self).present(self)

    def rebuild_ui(self) -> None:
        """Rebuild UI chrome in place on language switch while preserving open terminal tabs."""
        existing_tabs = list(self._tabs)
        old_tab_view = self._tab_view
        self._tabs = []
        self._build_contents(None, create_initial_tab=not existing_tabs)

        for t_tab in existing_tabs:
            old_page = old_tab_view.get_page(t_tab)
            if old_page is not None:
                old_tab_view.transfer_page(old_page, self._tab_view, self._tab_view.get_n_pages())
                new_page = self._tab_view.get_page(t_tab)
                if new_page is not None:
                    t_tab._on_title_changed = lambda title, p=new_page: p.set_title(title)
                t_tab.refresh_translations()
                self._tabs.append(t_tab)

    def _show_toast(self, text: str) -> None:
        self._toast_overlay.add_toast(Adw.Toast(title=text))


class PinguinTerminalApp(Adw.Application):
    """Libadwaita application supporting opening a working directory."""

    def __init__(self, initial_dir: Optional[Path] = None) -> None:
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.HANDLES_OPEN,
        )
        self._initial_dir = initial_dir
        self._window: Optional[PinguinTerminalWindow] = None

    def do_startup(self) -> None:
        GLib.set_prgname(APP_ID)
        if GLib.get_application_name() != APP_NAME:
            GLib.set_application_name(APP_NAME)
        Adw.Application.do_startup(self)
        self._load_css_and_icons()

        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about)
        self.add_action(about_action)

        glossary_action = Gio.SimpleAction.new("glossary", None)
        glossary_action.connect("activate", lambda _a, _p: self._window.open_glossary() if self._window else None)
        self.add_action(glossary_action)

        bug_action = Gio.SimpleAction.new("report-bug", None)
        bug_action.connect("activate", lambda _a, _p: self._window.open_bug_report() if self._window else None)
        self.add_action(bug_action)

        support_action = Gio.SimpleAction.new("support", None)
        support_action.connect("activate", lambda _a, _p: self._window.open_support() if self._window else None)
        self.add_action(support_action)

        suite_action = Gio.SimpleAction.new("suite", None)
        suite_action.connect("activate", lambda _a, _p: self._window.open_suite() if self._window else None)
        self.add_action(suite_action)

        lang_action = Gio.SimpleAction.new_stateful(
            "set-language",
            GLib.VariantType.new("s"),
            GLib.Variant.new_string(get_language()),
        )
        lang_action.connect("activate", self._on_set_language)
        self.add_action(lang_action)

    def _load_css_and_icons(self) -> None:
        display = Gdk.Display.get_default()
        if display is None:
            return
        provider = Gtk.CssProvider()
        provider.load_from_data(APP_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            display,
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        repo_icons = Path(__file__).resolve().parents[3] / "data" / "icons"
        if repo_icons.is_dir():
            theme = Gtk.IconTheme.get_for_display(display)
            theme.add_search_path(str(repo_icons))

    def do_activate(self) -> None:
        if self._window is None:
            self._window = PinguinTerminalWindow(self, initial_dir=self._initial_dir)
            self._initial_dir = None
        self._window.present()

    def do_open(self, files: list, _n_files: int, _hint: str) -> None:
        target_dir: Optional[Path] = None
        if files and files[0].get_path():
            p = Path(files[0].get_path())
            target_dir = p if p.is_dir() else p.parent
        if self._window is None:
            self._window = PinguinTerminalWindow(self, initial_dir=target_dir)
        elif target_dir is not None:
            self._window.add_new_tab(target_dir)
        self._window.present()

    def _on_set_language(self, action: Gio.SimpleAction, param: GLib.Variant) -> None:
        code = param.get_string()
        set_language(code)
        action.set_state(GLib.Variant.new_string(get_language()))
        if self._window is not None:
            self._window.rebuild_ui()

    def _on_about(self, _action: Gio.SimpleAction, _param: object) -> None:
        dlg = Adw.AboutDialog(
            application_name=APP_NAME,
            application_icon=APP_ID,
            version=__version__,
            developer_name=AUTHOR_NAME,
            developers=[AUTHOR_NAME],
            copyright=f"© 2026 {AUTHOR_NAME}",
            license_type=Gtk.License.MIT_X11,
            comments=t("about.comments"),
            website=REPO_URL,
            issue_url=ISSUES_URL,
        )
        dlg.add_link(t("about.donate_link"), DONATE_URL)
        add_escaped_about_links(dlg)
        if self._window is not None:
            dlg.present(self._window)
