"""Searchable, categorized 1-click command collection sidebar for beginners."""

from __future__ import annotations

from typing import Callable, List

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk, Pango  # noqa: E402

from ..catalog import CATEGORIES, CommandEntry, get_catalog, search_catalog  # noqa: E402
from ..i18n import get_language, t  # noqa: E402
from ..safety import SafetyLevel, analyze_command  # noqa: E402
from ..storage import CustomCommand  # noqa: E402
from .dialogs import CustomCommandDialog, ParamPromptDialog  # noqa: E402


class CatalogSidebar(Gtk.Box):
    """Right/left sidebar containing explained Linux commands with 1-click execution."""

    def __init__(
        self,
        parent_window: Adw.ApplicationWindow,
        distro_family: str,
        distro_pretty: str,
        favorites: List[str],
        custom_commands: List[CustomCommand],
        on_execute: Callable[[str], None],
        on_insert: Callable[[str], None],
        on_toggle_favorite: Callable[[str], None],
        on_add_custom: Callable[[CustomCommand], None],
        on_delete_custom: Callable[[str], None],
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add_css_class("catalog-sidebar")
        self.set_size_request(340, -1)

        self._parent = parent_window
        self._distro = distro_family
        self._distro_pretty = distro_pretty
        self._favorites = favorites
        self._custom_commands = custom_commands
        self._on_execute = on_execute
        self._on_insert = on_insert
        self._on_toggle_favorite = on_toggle_favorite
        self._on_add_custom = on_add_custom
        self._on_delete_custom = on_delete_custom

        self._active_category = "all"
        self._cat_buttons: dict[str, Gtk.ToggleButton] = {}

        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        # Header area inside sidebar
        top_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        top_box.set_margin_top(10)
        top_box.set_margin_start(12)
        top_box.set_margin_end(12)

        title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
        title_lbl = Gtk.Label(label=t("sidebar.title"), xalign=0)
        title_lbl.add_css_class("title-4")
        title_col.append(title_lbl)

        sub_lbl = Gtk.Label(label=t("sidebar.subtitle"), xalign=0)
        sub_lbl.add_css_class("dim-label")
        sub_lbl.add_css_class("caption")
        title_col.append(sub_lbl)
        title_row.append(title_col)

        add_btn = Gtk.Button(tooltip_text=t("sidebar.add_custom"))
        add_btn.add_css_class("pill")
        add_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        add_inner.append(Gtk.Image.new_from_icon_name("list-add-symbolic"))
        add_inner.append(Gtk.Label(label=t("sidebar.add_custom")))
        add_btn.set_child(add_inner)
        add_btn.connect("clicked", self._on_open_add_custom)
        title_row.append(add_btn)
        top_box.append(title_row)

        distro_lbl = Gtk.Label(
            label=t("sidebar.distro_badge", distro=self._distro_pretty),
            xalign=0,
            ellipsize=Pango.EllipsizeMode.END,
        )
        distro_lbl.add_css_class("caption")
        distro_lbl.add_css_class("dim-label")
        top_box.append(distro_lbl)

        self._search_entry = Gtk.SearchEntry(placeholder_text=t("sidebar.search_placeholder"))
        self._search_entry.connect("search-changed", lambda _e: self.refresh())
        top_box.append(self._search_entry)

        # Category Filter FlowBox
        cat_flow = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            row_spacing=4,
            column_spacing=4,
            max_children_per_line=5,
        )
        for cat in CATEGORIES:
            btn = Gtk.ToggleButton(label=t(f"cat.{cat}"))
            btn.add_css_class("cat-chip")
            btn.set_active(cat == self._active_category)
            btn.connect("toggled", self._on_cat_toggled, cat)
            self._cat_buttons[cat] = btn
            cat_flow.append(btn)
        top_box.append(cat_flow)

        self.append(top_box)

        # Scrollable list of command cards
        scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        self._list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._list_box.set_margin_top(4)
        self._list_box.set_margin_bottom(14)
        self._list_box.set_margin_start(12)
        self._list_box.set_margin_end(12)
        scroll.set_child(self._list_box)
        self.append(scroll)

    def _on_cat_toggled(self, btn: Gtk.ToggleButton, category: str) -> None:
        if not btn.get_active():
            if self._active_category == category:
                btn.set_active(True)
            return
        self._active_category = category
        for cat, other in self._cat_buttons.items():
            if cat != category and other.get_active():
                other.set_active(False)
        self.refresh()

    def update_state(self, favorites: List[str], custom_commands: List[CustomCommand]) -> None:
        self._favorites = favorites
        self._custom_commands = custom_commands
        self.refresh()

    def get_all_entries(self) -> List[CommandEntry]:
        return get_catalog(self._distro, self._custom_commands)

    def refresh(self) -> None:
        while True:
            child = self._list_box.get_first_child()
            if child is None:
                break
            self._list_box.remove(child)

        lang = get_language()
        entries = self.get_all_entries()
        filtered = search_catalog(
            entries=entries,
            query=self._search_entry.get_text(),
            category=self._active_category,
            favorites=self._favorites,
            distro_family=self._distro,
            lang=lang,
        )

        if not filtered:
            empty = Gtk.Label(label=t("sidebar.empty"), wrap=True, justify=Gtk.Justification.CENTER)
            empty.add_css_class("dim-label")
            empty.set_margin_top(28)
            self._list_box.append(empty)
            return

        for entry in filtered:
            self._list_box.append(self._build_command_card(entry, lang))

    def _build_command_card(self, entry: CommandEntry, lang: str) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.add_css_class("card")
        card.add_css_class("cmd-card")

        resolved = entry.resolve_command(self._distro)
        assessment = analyze_command(resolved)
        is_fav = entry.id in self._favorites

        # Top row: Title + Fav / Delete buttons
        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title_lbl = Gtk.Label(label=entry.title(lang), xalign=0, wrap=True, hexpand=True)
        title_lbl.add_css_class("heading")
        header_row.append(title_lbl)

        fav_btn = Gtk.Button(
            label="★" if is_fav else "☆",
            tooltip_text=t("sidebar.fav_tooltip"),
            valign=Gtk.Align.START,
        )
        fav_btn.add_css_class("flat")
        fav_btn.add_css_class("fav-star")
        if is_fav:
            fav_btn.add_css_class("fav-active")
        fav_btn.connect("clicked", lambda _b, eid=entry.id: self._on_toggle_favorite(eid))
        header_row.append(fav_btn)

        if entry.is_custom:
            del_btn = Gtk.Button(
                icon_name="user-trash-symbolic",
                tooltip_text=t("sidebar.delete_custom_tooltip"),
                valign=Gtk.Align.START,
            )
            del_btn.add_css_class("flat")
            del_btn.connect("clicked", lambda _b, eid=entry.id: self._on_delete_custom(eid))
            header_row.append(del_btn)

        card.append(header_row)

        # Command code box + safety pill
        cmd_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        cmd_lbl = Gtk.Label(label=resolved, xalign=0, wrap=True, selectable=True, hexpand=True)
        cmd_lbl.add_css_class("monospace")
        cmd_lbl.add_css_class("cmd-code-pill")
        cmd_row.append(cmd_lbl)

        safety_lbl = Gtk.Label()
        safety_lbl.add_css_class("compat-pill")
        if assessment.level == SafetyLevel.SUDO:
            safety_lbl.set_label("sudo")
            safety_lbl.add_css_class("compat-update")
        elif assessment.level == SafetyLevel.CAUTION:
            safety_lbl.set_label("!")
            safety_lbl.add_css_class("compat-warn")
        elif assessment.level == SafetyLevel.DANGER:
            safety_lbl.set_label("!!")
            safety_lbl.add_css_class("compat-danger")
        else:
            safety_lbl.set_label("✓")
            safety_lbl.add_css_class("compat-ok")
        safety_lbl.set_tooltip_text(assessment.reason)
        cmd_row.append(safety_lbl)
        card.append(cmd_row)

        # Plain-language explanation
        desc_lbl = Gtk.Label(label=entry.summary(lang), xalign=0, wrap=True)
        desc_lbl.add_css_class("caption")
        desc_lbl.add_css_class("dim-label")
        card.append(desc_lbl)

        # Flags breakdown if available
        flags = entry.flags(lang)
        if flags:
            flags_text = "\n".join(f"• {flg} : {desc}" for flg, desc in flags)
            flags_lbl = Gtk.Label(label=flags_text, xalign=0, wrap=True)
            flags_lbl.add_css_class("caption")
            flags_lbl.add_css_class("flag-notes")
            card.append(flags_lbl)

        # Action buttons: Insert + 1-Click Run
        actions_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        actions_row.set_margin_top(2)

        insert_btn = Gtk.Button(label=t("sidebar.fill_btn"), tooltip_text=t("sidebar.fill_tooltip"))
        insert_btn.add_css_class("pill")
        insert_btn.connect("clicked", lambda _b, c=resolved: self._on_insert(c))
        actions_row.append(insert_btn)

        run_btn = Gtk.Button(hexpand=True)
        run_btn.add_css_class("suggested-action")
        run_btn.add_css_class("pill")
        run_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5, halign=Gtk.Align.CENTER)
        run_inner.append(Gtk.Image.new_from_icon_name("media-playback-start-symbolic"))
        run_inner.append(Gtk.Label(label=t("sidebar.run_1click")))
        run_btn.set_child(run_inner)
        run_btn.connect("clicked", lambda _b, e=entry: self._handle_run_clicked(e))
        actions_row.append(run_btn)

        card.append(actions_row)
        return card

    def _handle_run_clicked(self, entry: CommandEntry) -> None:
        if entry.params:
            dlg = ParamPromptDialog(
                self._parent,
                entry=entry,
                distro_family=self._distro,
                on_submit=self._on_execute,
            )
            dlg.present(self._parent)
            return
        self._on_execute(entry.resolve_command(self._distro))

    def _on_open_add_custom(self, _btn: Gtk.Button) -> None:
        dlg = CustomCommandDialog(self._parent, on_save=self._on_add_custom)
        dlg.present(self._parent)
