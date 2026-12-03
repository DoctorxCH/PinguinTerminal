"""Modal dialogs for glossary, parameters, custom commands, bug reports, and support."""

from __future__ import annotations

import urllib.parse
from pathlib import Path
from typing import Callable, Dict, Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from .. import DONATE_URL, ISSUES_URL  # noqa: E402
from ..catalog import CommandEntry  # noqa: E402
from ..i18n import get_language, t  # noqa: E402
from ..storage import CustomCommand  # noqa: E402
from ..sysinfo import collect_system_info  # noqa: E402


def _open_uri(window: Gtk.Window, uri: str) -> None:
    try:
        launcher = Gtk.UriLauncher(uri=uri)
        launcher.launch(window, None, None)
    except Exception:
        try:
            Gio.AppInfo.launch_default_for_uri(uri, None)
        except Exception:
            pass


class GlossaryDialog(Adw.Dialog):
    """Beginner cheat sheet explaining Linux terminal symbols and shortcuts."""

    def __init__(self, parent_window: Adw.ApplicationWindow) -> None:
        super().__init__(title=t("glossary.title"), content_width=560, content_height=560)
        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())

        scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        clamp = Adw.Clamp(maximum_size=520, margin_top=14, margin_bottom=20, margin_start=18, margin_end=18)
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        clamp.set_child(vbox)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)
        self.set_child(toolbar)

        intro = Gtk.Label(label=t("glossary.intro"), xalign=0, wrap=True)
        intro.add_css_class("dim-label")
        vbox.append(intro)

        sym_group = Adw.PreferencesGroup(title=GLib.markup_escape_text(t("glossary.symbols_title")))
        for key in (
            "glossary.sym_tilde",
            "glossary.sym_dot",
            "glossary.sym_dotdot",
            "glossary.sym_slash",
            "glossary.sym_sudo",
            "glossary.sym_pipe",
        ):
            row = Adw.ActionRow(title=GLib.markup_escape_text(t(key)))
            row.set_title_lines(3)
            sym_group.add(row)
        vbox.append(sym_group)

        key_group = Adw.PreferencesGroup(title=GLib.markup_escape_text(t("glossary.shortcuts_title")))
        for key in (
            "glossary.key_ctrl_c",
            "glossary.key_ctrl_shift_c",
            "glossary.key_tab",
            "glossary.key_up",
            "glossary.key_q",
        ):
            row = Adw.ActionRow(title=GLib.markup_escape_text(t(key)))
            row.set_title_lines(2)
            key_group.add(row)
        vbox.append(key_group)


class ParamPromptDialog(Adw.Dialog):
    """Prompt the user for command placeholders before 1-click execution."""

    def __init__(
        self,
        parent_window: Adw.ApplicationWindow,
        entry: CommandEntry,
        distro_family: str,
        on_submit: Callable[[str], None],
    ) -> None:
        super().__init__(title=t("param.title"), content_width=460, content_height=340)
        self._entry = entry
        self._distro = distro_family
        self._on_submit = on_submit
        self._inputs: Dict[str, Adw.EntryRow] = {}

        lang = get_language()
        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())

        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=14,
            margin_top=16,
            margin_bottom=18,
            margin_start=18,
            margin_end=18,
        )
        title_lbl = Gtk.Label(label=entry.title(lang), xalign=0, wrap=True)
        title_lbl.add_css_class("title-4")
        box.append(title_lbl)

        sub_lbl = Gtk.Label(label=t("param.subtitle"), xalign=0, wrap=True)
        sub_lbl.add_css_class("dim-label")
        box.append(sub_lbl)

        group = Adw.PreferencesGroup()
        for param in entry.params:
            row = Adw.EntryRow(title=GLib.markup_escape_text(param.label(lang)))
            row.set_text(param.default)
            row.connect("entry-activated", lambda _r: self._run())
            group.add(row)
            self._inputs[param.key] = row
        box.append(group)

        preview_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True)
        preview_lbl.add_css_class("monospace")
        preview_lbl.add_css_class("caption")
        preview_lbl.add_css_class("dim-label")
        self._preview_lbl = preview_lbl
        box.append(preview_lbl)

        for row in self._inputs.values():
            row.connect("changed", lambda _r: self._refresh_preview())
        self._refresh_preview()

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END)
        cancel_btn = Gtk.Button(label=t("param.cancel"))
        cancel_btn.add_css_class("pill")
        cancel_btn.connect("clicked", lambda _b: self.close())
        btn_row.append(cancel_btn)

        run_btn = Gtk.Button(label=t("param.run"))
        run_btn.add_css_class("suggested-action")
        run_btn.add_css_class("pill")
        run_btn.connect("clicked", lambda _b: self._run())
        btn_row.append(run_btn)
        box.append(btn_row)

        toolbar.set_content(box)
        self.set_child(toolbar)

    def _compose_command(self) -> str:
        template = self._entry.resolve_command(self._distro)
        values = {k: row.get_text().strip() for k, row in self._inputs.items()}
        for param in self._entry.params:
            if not values.get(param.key):
                values[param.key] = param.default
        try:
            return template.format(**values)
        except Exception:
            return template

    def _refresh_preview(self) -> None:
        self._preview_lbl.set_label(self._compose_command())

    def _run(self) -> None:
        cmd = self._compose_command()
        self.close()
        self._on_submit(cmd)


class CustomCommandDialog(Adw.Dialog):
    """Create a user-defined 1-click command snippet."""

    def __init__(
        self,
        parent_window: Adw.ApplicationWindow,
        on_save: Callable[[CustomCommand], None],
    ) -> None:
        super().__init__(title=t("custom.title"), content_width=480, content_height=380)
        self._parent = parent_window
        self._on_save = on_save

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())

        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=14,
            margin_top=16,
            margin_bottom=18,
            margin_start=18,
            margin_end=18,
        )

        group = Adw.PreferencesGroup()
        self._entry_title = Adw.EntryRow(title=GLib.markup_escape_text(t("custom.name")))
        self._entry_cmd = Adw.EntryRow(title=GLib.markup_escape_text(t("custom.command")))
        self._entry_desc = Adw.EntryRow(title=GLib.markup_escape_text(t("custom.desc")))
        group.add(self._entry_title)
        group.add(self._entry_cmd)
        group.add(self._entry_desc)
        box.append(group)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END)
        cancel_btn = Gtk.Button(label=t("custom.cancel"))
        cancel_btn.add_css_class("pill")
        cancel_btn.connect("clicked", lambda _b: self.close())
        btn_row.append(cancel_btn)

        save_btn = Gtk.Button(label=t("custom.save"))
        save_btn.add_css_class("suggested-action")
        save_btn.add_css_class("pill")
        save_btn.connect("clicked", self._on_save_clicked)
        btn_row.append(save_btn)
        box.append(btn_row)

        toolbar.set_content(box)
        self.set_child(toolbar)

    def _on_save_clicked(self, _btn: Gtk.Button) -> None:
        title = self._entry_title.get_text().strip()
        cmd = self._entry_cmd.get_text().strip()
        desc = self._entry_desc.get_text().strip()
        if not title or not cmd:
            alert = Adw.AlertDialog(heading=t("custom.title"), body=t("custom.error_empty"))
            alert.add_response("ok", "OK")
            alert.present(self._parent)
            return
        import time

        custom = CustomCommand(
            id=f"custom-{int(time.time() * 1000)}",
            title=title,
            command=cmd,
            description=desc or cmd,
        )
        self.close()
        self._on_save(custom)


class BugReportDialog(Adw.Dialog):
    """Contact / Bug Report form opening GitHub Issues or clipboard."""

    def __init__(
        self,
        parent_window: Adw.ApplicationWindow,
        on_toast: Optional[Callable[[str], None]] = None,
    ) -> None:
        super().__init__(title=t("bug.title"), content_width=560, content_height=600)
        self._parent = parent_window
        self._on_toast = on_toast
        self._sysinfo_text = collect_system_info()

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())

        scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        clamp = Adw.Clamp(maximum_size=540, margin_top=16, margin_bottom=20, margin_start=18, margin_end=18)
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        clamp.set_child(vbox)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)
        self.set_child(toolbar)

        sub_lbl = Gtk.Label(label=t("bug.subtitle"), xalign=0, wrap=True)
        sub_lbl.add_css_class("dim-label")
        vbox.append(sub_lbl)

        form_group = Adw.PreferencesGroup()
        self._categories = [
            t("bug.cat_bug"),
            t("bug.cat_terminal"),
            t("bug.cat_catalog"),
            t("bug.cat_feature"),
            t("bug.cat_other"),
        ]
        self._combo_cat = Adw.ComboRow(
            title=GLib.markup_escape_text(t("bug.category")),
            model=Gtk.StringList.new(self._categories),
        )
        form_group.add(self._combo_cat)

        self._entry_subject = Adw.EntryRow(title=GLib.markup_escape_text(t("bug.subject")))
        form_group.add(self._entry_subject)
        vbox.append(form_group)

        desc_lbl = Gtk.Label(label=t("bug.description"), xalign=0, wrap=True)
        desc_lbl.add_css_class("heading")
        vbox.append(desc_lbl)

        self._desc_buffer = Gtk.TextBuffer()
        desc_view = Gtk.TextView(buffer=self._desc_buffer, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        desc_view.set_margin_top(10)
        desc_view.set_margin_bottom(10)
        desc_view.set_margin_start(10)
        desc_view.set_margin_end(10)
        desc_scroll = Gtk.ScrolledWindow(min_content_height=130)
        desc_scroll.add_css_class("card")
        desc_scroll.set_child(desc_view)
        vbox.append(desc_scroll)

        diag_group = Adw.PreferencesGroup()
        self._switch_sysinfo = Adw.SwitchRow(
            title=GLib.markup_escape_text(t("bug.attach_sysinfo")),
            active=True,
        )
        diag_group.add(self._switch_sysinfo)
        vbox.append(diag_group)

        sys_lbl = Gtk.Label(label=self._sysinfo_text, xalign=0, wrap=True, selectable=True)
        sys_lbl.add_css_class("monospace")
        sys_lbl.add_css_class("caption")
        expander = Gtk.Expander(label="System Info")
        expander.set_child(sys_lbl)
        vbox.append(expander)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END)
        btn_row.set_margin_top(6)

        copy_btn = Gtk.Button(label=t("bug.copy"))
        copy_btn.add_css_class("pill")
        copy_btn.connect("clicked", self._on_copy)
        btn_row.append(copy_btn)

        gh_btn = Gtk.Button(label=t("bug.open_github"))
        gh_btn.add_css_class("suggested-action")
        gh_btn.add_css_class("pill")
        gh_btn.connect("clicked", self._on_github)
        btn_row.append(gh_btn)
        vbox.append(btn_row)

    def _compose_report(self) -> tuple[str, str]:
        cat_idx = self._combo_cat.get_selected()
        cat = self._categories[cat_idx] if 0 <= cat_idx < len(self._categories) else "Bug"
        subj = self._entry_subject.get_text().strip()
        start, end = self._desc_buffer.get_bounds()
        desc = self._desc_buffer.get_text(start, end, False).strip()

        title = f"[{cat}] {subj}".strip() if subj else f"[{cat}] PinguinTerminal Report"
        parts = [f"### Category\n{cat}"]
        if desc:
            parts.append(f"### Description\n{desc}")
        if self._switch_sysinfo.get_active():
            parts.append(f"### System Information\n{self._sysinfo_text}")
        return title, "\n\n".join(parts)

    def _has_content(self) -> bool:
        subj = self._entry_subject.get_text().strip()
        start, end = self._desc_buffer.get_bounds()
        desc = self._desc_buffer.get_text(start, end, False).strip()
        if not subj and not desc:
            dlg = Adw.AlertDialog(heading=t("bug.title"), body=t("bug.empty_error"))
            dlg.add_response("ok", "OK")
            dlg.present(self._parent)
            return False
        return True

    def _on_github(self, _btn: Gtk.Button) -> None:
        if not self._has_content():
            return
        title, body = self._compose_report()
        url = (
            f"{ISSUES_URL}/new?"
            f"title={urllib.parse.quote(title)}&"
            f"body={urllib.parse.quote(body)}"
        )
        _open_uri(self._parent, url)
        self.close()

    def _on_copy(self, _btn: Gtk.Button) -> None:
        title, body = self._compose_report()
        display = Gdk.Display.get_default()
        if display is not None:
            display.get_clipboard().set(f"# {title}\n\n{body}\n")
        if self._on_toast:
            self._on_toast(t("bug.copied_toast"))


class SupportDialog(Adw.Dialog):
    """Tasteful Buy Me a Coffee dialog with QR code and direct browser link."""

    def __init__(self, parent_window: Adw.ApplicationWindow) -> None:
        super().__init__(title=t("support.title"), content_width=380, content_height=450)
        self._parent = parent_window

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())

        scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        clamp = Adw.Clamp(maximum_size=340, margin_top=18, margin_bottom=20, margin_start=18, margin_end=18)
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, halign=Gtk.Align.CENTER)
        clamp.set_child(vbox)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)
        self.set_child(toolbar)

        body_lbl = Gtk.Label(label=t("support.body"), wrap=True, justify=Gtk.Justification.CENTER)
        body_lbl.add_css_class("dim-label")
        vbox.append(body_lbl)

        qr_path = Path(__file__).resolve().parents[1] / "assets" / "buymeacoffee_qr.png"
        if qr_path.is_file():
            qr_frame = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            qr_frame.add_css_class("qr-frame")
            qr_pic = Gtk.Picture.new_for_filename(str(qr_path))
            qr_pic.set_size_request(180, 180)
            qr_pic.set_can_shrink(True)
            qr_pic.set_content_fit(Gtk.ContentFit.CONTAIN)
            qr_frame.append(qr_pic)
            vbox.append(qr_frame)

        cap_lbl = Gtk.Label(label=t("support.qr_caption"), wrap=True, justify=Gtk.Justification.CENTER)
        cap_lbl.add_css_class("caption")
        cap_lbl.add_css_class("dim-label")
        vbox.append(cap_lbl)

        open_btn = Gtk.Button(label=t("support.open_btn"), halign=Gtk.Align.CENTER)
        open_btn.add_css_class("pill")
        open_btn.add_css_class("suggested-action")
        open_btn.connect("clicked", lambda _b: _open_uri(self._parent, DONATE_URL))
        vbox.append(open_btn)
