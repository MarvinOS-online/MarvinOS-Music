"""Capability-driven music window.

The form is rebuilt from the selected backend description. Adding a backend
does not require a frontend rewrite unless a new field kind is introduced.
"""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path

from gi.repository import Adw, Gio, GLib, Gtk

from marvinos_music.paths import OUTPUT_DIR
from marvinos_music.protocol import BackendInfo, FieldSpec, GenerateRequest
from marvinos_music.registry import backends
from marvinos_music.runner import BackendError, BackendProcess, get_backend


class MusicWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app, title="MarvinOS Music")
        self.set_default_size(1080, 760)
        self._backend_id = backends()[0].id
        self._info: BackendInfo | None = None
        self._task_id = ""
        self._widgets: dict[str, Gtk.Widget] = {}
        self._busy = False
        self._last_output: Path | None = None
        self._player: subprocess.Popen[bytes] | None = None
        self._proc: BackendProcess | None = None
        self._proc_lock = threading.Lock()

        header = Adw.HeaderBar()
        header.set_title_widget(Gtk.Label(label="MarvinOS Music"))
        self._backend_dropdown = Gtk.DropDown.new_from_strings([spec.title for spec in backends()])
        self._backend_dropdown.connect("notify::selected", self._on_backend_changed)
        header.pack_start(self._backend_dropdown)

        self._generate_btn = Gtk.Button(label="Generate")
        self._generate_btn.add_css_class("suggested-action")
        self._generate_btn.connect("clicked", self._on_generate)
        header.pack_end(self._generate_btn)

        self._play_btn = Gtk.Button(label="Play")
        self._play_btn.connect("clicked", self._on_play)
        self._play_btn.set_sensitive(False)
        header.pack_end(self._play_btn)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(header)

        self._status = Gtk.Label(label="Starting…", xalign=0, wrap=True)
        self._status.add_css_class("dim-label")
        self._status.set_margin_top(8)
        self._status.set_margin_bottom(4)
        self._status.set_margin_start(16)
        self._status.set_margin_end(16)
        root.append(self._status)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        paned.set_wide_handle(True)
        root.append(paned)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        left.set_margin_top(16)
        left.set_margin_bottom(16)
        left.set_margin_start(16)
        left.set_margin_end(16)

        self._task_dropdown = Gtk.DropDown.new_from_strings(["Loading"])
        self._task_dropdown.connect("notify::selected", self._on_task_changed)
        left.append(self._labeled("Task", self._task_dropdown))

        self._notes = Gtk.Label(wrap=True, xalign=0)
        self._notes.add_css_class("dim-label")
        left.append(self._notes)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        self._form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        scroller.set_child(self._form)
        left.append(scroller)
        paned.set_start_child(left)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        right.set_margin_top(16)
        right.set_margin_bottom(16)
        right.set_margin_start(16)
        right.set_margin_end(16)
        right.append(Gtk.Label(label="Output", xalign=0))
        self._output_label = Gtk.Label(label="No clip yet.", wrap=True, xalign=0, selectable=True)
        right.append(self._output_label)
        self._history = Gtk.ListBox()
        self._history.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._history.connect("row-activated", self._on_history_activated)
        history_scroll = Gtk.ScrolledWindow()
        history_scroll.set_vexpand(True)
        history_scroll.set_child(self._history)
        right.append(history_scroll)
        paned.set_end_child(right)
        paned.set_position(680)

        self.set_content(root)
        self.connect("close-request", self._on_close)
        self._load_backend(self._backend_id)

    def _labeled(self, title: str, widget: Gtk.Widget) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        label = Gtk.Label(label=title, xalign=0)
        box.append(label)
        box.append(widget)
        return box

    def _on_backend_changed(self, dropdown: Gtk.DropDown, _pspec) -> None:
        index = dropdown.get_selected()
        specs = backends()
        if index < 0 or index >= len(specs):
            return
        self._load_backend(specs[index].id)

    def _on_task_changed(self, dropdown: Gtk.DropDown, _pspec) -> None:
        if self._info is None:
            return
        index = dropdown.get_selected()
        if index < 0 or index >= len(self._info.tasks):
            return
        self._task_id = self._info.tasks[index].id
        self._rebuild_form()

    def _load_backend(self, backend_id: str) -> None:
        self._backend_id = backend_id
        self._set_status(f"Loading {backend_id}…")
        self._generate_btn.set_sensitive(False)

        def work() -> None:
            with self._proc_lock:
                if self._proc is not None:
                    self._proc.close()
                    self._proc = None
                proc = BackendProcess(get_backend(backend_id))
                try:
                    info = proc.describe()
                    self._proc = proc
                    GLib.idle_add(self._apply_backend, info, None)
                except Exception as exc:
                    proc.close()
                    GLib.idle_add(self._apply_backend, None, str(exc))

        threading.Thread(target=work, daemon=True).start()

    def _apply_backend(self, info: BackendInfo | None, error: str | None) -> bool:
        if error or info is None:
            self._info = None
            self._set_status(error or "Backend failed")
            self._generate_btn.set_sensitive(False)
            return False
        self._info = info
        labels = [task.label for task in info.tasks] or ["No tasks"]
        self._task_dropdown.set_model(Gtk.StringList.new(labels))
        self._task_dropdown.set_selected(0)
        self._task_id = info.tasks[0].id if info.tasks else ""
        note = info.notes
        if info.license:
            note = f"{info.license}. {note}".strip()
        self._notes.set_text(note)
        self._rebuild_form()
        ready = "Ready" if info.ready else "Not ready"
        self._set_status(f"{info.title}: {ready}. {info.ready_detail}")
        self._generate_btn.set_sensitive(info.ready and not self._busy)
        return False

    def _rebuild_form(self) -> None:
        child = self._form.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._form.remove(child)
            child = nxt
        self._widgets.clear()
        if self._info is None:
            return
        for spec in self._info.fields_for(self._task_id):
            widget = self._widget_for(spec)
            self._widgets[spec.id] = widget
            box = self._labeled(spec.label, widget)
            if spec.help:
                help_label = Gtk.Label(label=spec.help, wrap=True, xalign=0)
                help_label.add_css_class("dim-label")
                box.append(help_label)
            self._form.append(box)

    def _widget_for(self, spec: FieldSpec) -> Gtk.Widget:
        if spec.kind == "multiline":
            view = Gtk.TextView()
            view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
            view.set_size_request(-1, 120 if spec.id == "lyrics" else 80)
            if spec.default:
                view.get_buffer().set_text(str(spec.default))
            frame = Gtk.Frame()
            frame.set_child(view)
            frame.marvin_text_view = view  # type: ignore[attr-defined]
            return frame
        if spec.kind == "number" and spec.optional and spec.default is None:
            entry = Gtk.Entry()
            entry.set_placeholder_text("Leave empty for auto")
            return entry
        if spec.kind == "number":
            adjustment = Gtk.Adjustment(
                value=float(spec.default or 0),
                lower=float(spec.minimum if spec.minimum is not None else -1_000_000),
                upper=float(spec.maximum if spec.maximum is not None else 1_000_000),
                step_increment=float(spec.step or 1),
                page_increment=float(spec.step or 1) * 10,
            )
            spin = Gtk.SpinButton(adjustment=adjustment, climb_rate=1, digits=2 if (spec.step or 1) < 1 else 0)
            return spin
        if spec.kind == "bool":
            switch = Gtk.Switch()
            switch.set_active(bool(spec.default))
            switch.set_halign(Gtk.Align.START)
            return switch
        if spec.kind == "choice":
            choices = spec.choices or [""]
            dropdown = Gtk.DropDown.new_from_strings(choices)
            if spec.default in choices:
                dropdown.set_selected(choices.index(spec.default))
            return dropdown
        if spec.kind == "file":
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            entry = Gtk.Entry()
            entry.set_hexpand(True)
            entry.set_placeholder_text("Choose a source audio file")
            button = Gtk.Button(label="Browse")
            button.connect("clicked", self._choose_file, entry)
            box.append(entry)
            box.append(button)
            box.marvin_entry = entry  # type: ignore[attr-defined]
            return box
        entry = Gtk.Entry()
        if spec.placeholder:
            entry.set_placeholder_text(spec.placeholder)
        if spec.default not in (None, ""):
            entry.set_text(str(spec.default))
        return entry

    def _choose_file(self, _button: Gtk.Button, entry: Gtk.Entry) -> None:
        dialog = Gtk.FileDialog(title="Source audio")
        dialog.open(self, None, self._on_file_chosen, entry)

    def _on_file_chosen(self, dialog: Gtk.FileDialog, result: Gio.AsyncResult, entry: Gtk.Entry) -> None:
        try:
            file = dialog.open_finish(result)
        except GLib.Error:
            return
        if file is not None:
            entry.set_text(file.get_path() or "")

    def _collect_values(self) -> dict:
        values: dict = {}
        if self._info is None:
            return values
        for spec in self._info.fields_for(self._task_id):
            widget = self._widgets[spec.id]
            values[spec.id] = self._read_widget(spec, widget)
        return values

    def _read_widget(self, spec: FieldSpec, widget: Gtk.Widget):
        if spec.kind == "multiline":
            view = widget.marvin_text_view  # type: ignore[attr-defined]
            buf = view.get_buffer()
            start, end = buf.get_bounds()
            return buf.get_text(start, end, True)
        if spec.kind == "number" and spec.optional and spec.default is None:
            text = widget.get_text().strip()
            if not text:
                return None
            value = float(text)
            if spec.step and spec.step < 1:
                return value
            return int(value) if value.is_integer() else value
        if spec.kind == "number":
            value = widget.get_value()
            if spec.step and spec.step < 1:
                return float(value)
            return int(value) if float(value).is_integer() else float(value)
        if spec.kind == "bool":
            return bool(widget.get_active())
        if spec.kind == "choice":
            choices = spec.choices or [""]
            index = widget.get_selected()
            if 0 <= index < len(choices):
                return choices[index]
            return spec.default
        if spec.kind == "file":
            return widget.marvin_entry.get_text().strip()  # type: ignore[attr-defined]
        return widget.get_text().strip()

    def _on_generate(self, _button: Gtk.Button) -> None:
        if self._busy or self._info is None:
            return
        request = GenerateRequest(task=self._task_id, values=self._collect_values())
        backend_id = self._backend_id
        self._busy = True
        self._generate_btn.set_sensitive(False)
        self._set_status(f"Generating with {self._info.title}…")

        def work() -> None:
            with self._proc_lock:
                proc = self._proc
                try:
                    if proc is None or proc.spec.id != backend_id:
                        if proc is not None:
                            proc.close()
                        proc = BackendProcess(get_backend(backend_id))
                        self._proc = proc
                    result = proc.generate(request)
                    GLib.idle_add(self._generation_done, result.path, result.detail, None)
                except (BackendError, Exception) as exc:
                    GLib.idle_add(self._generation_done, None, None, str(exc))

        threading.Thread(target=work, daemon=True).start()

    def _generation_done(self, path: str | None, detail: str | None, error: str | None) -> bool:
        self._busy = False
        ready = bool(self._info and self._info.ready)
        self._generate_btn.set_sensitive(ready)
        if error:
            self._set_status(error)
            return False
        assert path is not None
        self._last_output = Path(path)
        self._play_btn.set_sensitive(True)
        self._output_label.set_text(f"{detail or 'Generated'}\n{path}")
        self._add_history(path, detail or "")
        self._set_status("Generated.")
        return False

    def _add_history(self, path: str, detail: str) -> None:
        row = Gtk.ListBoxRow()
        label = Gtk.Label(label=f"{detail}\n{path}", wrap=True, xalign=0)
        label.set_margin_top(8)
        label.set_margin_bottom(8)
        label.set_margin_start(8)
        label.set_margin_end(8)
        row.set_child(label)
        row.marvin_path = path  # type: ignore[attr-defined]
        self._history.prepend(row)

    def _on_history_activated(self, _list: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        path = getattr(row, "marvin_path", "")
        if path:
            self._last_output = Path(path)
            self._output_label.set_text(path)
            self._play_btn.set_sensitive(True)
            self._play(path)

    def _on_play(self, _button: Gtk.Button) -> None:
        if self._last_output:
            self._play(str(self._last_output))

    def _play(self, path: str) -> None:
        self._stop_player()
        for command in (["mpv", "--really-quiet", path], ["ffplay", "-nodisp", "-autoexit", path], ["pw-play", path]):
            try:
                self._player = subprocess.Popen(command)
                return
            except FileNotFoundError:
                continue
        self._set_status("No audio player found (mpv, ffplay, or pw-play).")

    def _stop_player(self) -> None:
        if self._player and self._player.poll() is None:
            self._player.terminate()
        self._player = None

    def _set_status(self, text: str) -> None:
        self._status.set_text(text)

    def _on_close(self, *_args) -> bool:
        self._stop_player()
        with self._proc_lock:
            if self._proc is not None:
                self._proc.close()
                self._proc = None
        return False
