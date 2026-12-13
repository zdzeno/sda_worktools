"""Native desktop UI for the document filler."""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from document_filler.models import FieldSchema, PvManifest, TemplateGroup, TemplateRef
from document_filler.responsibles_dialog import ResponsiblesDialog
from document_filler.services.context import (
    ValidationError,
    build_render_context,
    collect_settings_updates,
    field_by_key,
    initial_field_values,
    required_field_keys,
    validate_field_values,
)
from document_filler.services.filler import render_template
from document_filler.services.manifest import load_pv_manifest
from document_filler.services.paths import default_output_dir, pv_templates_root
from document_filler.services.pdf_export import PdfConversionError, convert_docx_to_pdf
from document_filler.services.preview import preview_export
from document_filler.services.print_pdf import PrintCancelled, print_pdf_file
from document_filler.services.responsibles import (
    responsible_pick_mode,
    suggestion_values_for_mode,
)
from document_filler.services.schema import date_range_subkeys, load_schema_for_template
from document_filler.services.settings import (
    get_field_defaults,
    get_last_output_dir,
    get_responsibles,
    set_last_output_dir,
    update_field_defaults,
)
from document_filler.services.validation import compose_pv_line, validate_ro_date

WARNING_STYLE = "color: #c0392b; font-weight: 600;"
INPUT_WARNING_STYLE = "border: 1px solid #c0392b;"


class DocumentFillerWindow(QMainWindow):
    """PV template picker, dynamic field form, and Word export."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SDA Document Filler")
        self.setMinimumSize(560, 480)

        self._manifest: PvManifest = load_pv_manifest()
        self._pv_root = pv_templates_root()
        self._groups: list[TemplateGroup] = list(self._manifest.groups_with_converted())
        self._current_template: TemplateRef | None = None
        self._current_schema: FieldSchema | None = None
        self._field_widgets: dict[str, QWidget] = {}
        self._field_labels: dict[str, QLabel] = {}
        self._pv_preview: QLabel | None = None
        self._pv_preview_serial_key: str | None = None
        self._last_form_values: dict[str, str] = {}
        self._last_export_path: Path | None = None

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        intro = QLabel(
            "Select a PV group and template, complete the fields, then export Word or PDF "
            "or print. Values marked for settings are remembered for the next document."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        settings_row = QHBoxLayout()
        settings_row.addStretch(1)
        self.responsibles_btn = QPushButton("Responsibles…")
        self.responsibles_btn.setToolTip(
            "Manage prenume, nume, and funcție for PV signatories and commission members."
        )
        self.responsibles_btn.clicked.connect(self._open_responsibles)
        settings_row.addWidget(self.responsibles_btn)
        layout.addLayout(settings_row)

        form_box = QGroupBox("Template")
        form = QFormLayout(form_box)

        self.category_label = QLabel(f"{self._manifest.label} ({self._manifest.category})")
        form.addRow("Category", self.category_label)

        self.group_combo = QComboBox()
        self.group_combo.currentIndexChanged.connect(self._on_group_changed)
        form.addRow("Group", self.group_combo)

        self.template_combo = QComboBox()
        self.template_combo.currentIndexChanged.connect(self._on_template_changed)
        form.addRow("Template", self.template_combo)

        layout.addWidget(form_box)

        fields_box = QGroupBox("Fields")
        fields_outer = QVBoxLayout(fields_box)
        self.fields_scroll = QScrollArea()
        self.fields_scroll.setWidgetResizable(True)
        self.fields_host = QWidget()
        self.fields_form = QFormLayout(self.fields_host)
        self.fields_form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow
        )
        self.fields_scroll.setWidget(self.fields_host)
        fields_outer.addWidget(self.fields_scroll)
        self.fields_placeholder = QLabel("Select a template to load fields.")
        self.fields_placeholder.setStyleSheet("color: palette(mid);")
        fields_outer.addWidget(self.fields_placeholder)
        layout.addWidget(fields_box, stretch=1)

        export_box = QGroupBox("Export")
        export_layout = QHBoxLayout(export_box)

        self.export_docx = QPushButton("Export Word (.docx)")
        self.export_docx.clicked.connect(self._export_docx)
        export_layout.addWidget(self.export_docx)

        self.export_pdf = QPushButton("Export PDF")
        self.export_pdf.clicked.connect(self._export_pdf)
        export_layout.addWidget(self.export_pdf)

        self.print_btn = QPushButton("Print")
        self.print_btn.clicked.connect(self._print_document)
        export_layout.addWidget(self.print_btn)

        self.preview_btn = QPushButton("Preview last export")
        self.preview_btn.setEnabled(False)
        self.preview_btn.setToolTip(
            "Open the last exported file (in-app PDF preview when available)"
        )
        self.preview_btn.clicked.connect(self._preview_last_export)
        export_layout.addWidget(self.preview_btn)

        layout.addWidget(export_box)

        options_row = QHBoxLayout()
        self.open_after_export = QCheckBox("Open after export")
        self.open_after_export.setToolTip(
            "Open the exported file when Word or PDF export completes"
        )
        options_row.addWidget(self.open_after_export)
        options_row.addStretch()
        layout.addLayout(options_row)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: palette(mid);")
        layout.addWidget(self.status_label)

        self._populate_groups()
        self._update_export_state()

    def _populate_groups(self) -> None:
        self.group_combo.blockSignals(True)
        self.group_combo.clear()
        if not self._groups:
            self.group_combo.addItem("(no converted templates)")
            self.group_combo.setEnabled(False)
        else:
            for group in self._groups:
                self.group_combo.addItem(group.label, group.id)
            self.group_combo.setEnabled(True)
        self.group_combo.blockSignals(False)
        if self._groups:
            self._on_group_changed(0)

    def _group_at_index(self, index: int) -> TemplateGroup | None:
        if index < 0 or index >= len(self._groups):
            return None
        return self._groups[index]

    def _on_group_changed(self, index: int) -> None:
        group = self._group_at_index(index)
        self.template_combo.blockSignals(True)
        self.template_combo.clear()
        if group is None:
            self.template_combo.setEnabled(False)
        else:
            converted = group.converted_templates()
            for template in converted:
                self.template_combo.addItem(template.label, template.id)
            self.template_combo.setEnabled(bool(converted))
        self.template_combo.blockSignals(False)
        if self.template_combo.count() > 0:
            self._on_template_changed(0)
        else:
            self._clear_fields()
            self._current_template = None
            self._current_schema = None
            self._update_export_state()

    def _on_template_changed(self, index: int) -> None:
        group = self._group_at_index(self.group_combo.currentIndex())
        if group is None or index < 0:
            self._clear_fields()
            return
        converted = group.converted_templates()
        if index >= len(converted):
            self._clear_fields()
            return
        template = converted[index]
        schema_path = template.directory(self._pv_root) / "fields.schema.yaml"
        try:
            schema = load_schema_for_template(template.directory(self._pv_root))
        except (OSError, ValueError) as exc:
            self._clear_fields()
            self._show_status(f"Could not load schema for {template.id}: {exc}")
            return

        self._current_template = template
        self._current_schema = schema
        defaults = get_field_defaults()
        values = initial_field_values(schema, defaults)
        self._build_field_form(schema, values)
        self._show_status(f"Loaded {len(schema.fields)} fields from {schema_path.name}.")
        self._update_export_state()
        self._refresh_field_warnings()

    def _clear_fields(self) -> None:
        while self.fields_form.rowCount() > 0:
            self.fields_form.removeRow(0)
        self._field_widgets.clear()
        self._field_labels.clear()
        self._pv_preview = None
        self._pv_preview_serial_key = None
        self.fields_placeholder.setVisible(True)
        self.fields_scroll.setVisible(False)

    def _make_date_edit(self, value: str) -> QDateEdit:
        edit = QDateEdit()
        edit.setCalendarPopup(True)
        edit.setDisplayFormat("dd.MM.yyyy")
        edit.setDate(self._parse_date_value(value))
        edit.dateChanged.connect(self._on_any_field_changed)
        return edit

    @staticmethod
    def _parse_date_value(value: str) -> QDate:
        text = value.strip()
        if text:
            parts = text.split(".")
            if len(parts) == 3:
                try:
                    day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
                    qd = QDate(year, month, day)
                    if qd.isValid():
                        return qd
                except ValueError:
                    pass
        return QDate.currentDate()

    @staticmethod
    def _date_to_text(edit: QDateEdit) -> str:
        qd = edit.date()
        if not qd.isValid():
            return ""
        return f"{qd.day():02d}.{qd.month():02d}.{qd.year()}"

    def _build_field_form(self, schema: FieldSchema, values: dict[str, str]) -> None:
        self._clear_fields()
        self.fields_placeholder.setVisible(False)
        self.fields_scroll.setVisible(True)
        self._last_form_values = dict(values)

        people = get_responsibles()
        for field in schema.fields:
            if field.type == "mirror":
                continue

            label = QLabel(field.label)
            if field.required:
                label.setText(f"{field.label} *")
            self._field_labels[field.key] = label

            if field.type == "date":
                widget = self._make_date_edit(values.get(field.key, ""))
                self._field_widgets[field.key] = widget
                self.fields_form.addRow(label, widget)

            elif field.type == "date_range":
                start_key, end_key = date_range_subkeys(field.key)
                row = QWidget()
                row_layout = QHBoxLayout(row)
                row_layout.setContentsMargins(0, 0, 0, 0)
                start_edit = self._make_date_edit(values.get(start_key, ""))
                end_edit = self._make_date_edit(values.get(end_key, ""))
                row_layout.addWidget(QLabel("de la"))
                row_layout.addWidget(start_edit)
                row_layout.addWidget(QLabel("până la"))
                row_layout.addWidget(end_edit)
                self._field_widgets[start_key] = start_edit
                self._field_widgets[end_key] = end_edit
                self._field_labels[start_key] = label
                self.fields_form.addRow(label, row)

            elif field.type == "pv_serial":
                container = QWidget()
                col = QVBoxLayout(container)
                col.setContentsMargins(0, 0, 0, 0)
                serial_edit = QLineEdit(values.get(field.key, ""))
                if field.sample and field.pv_serial:
                    serial_edit.setPlaceholderText("ex. număr serial")
                self._connect_field_change(serial_edit)
                col.addWidget(serial_edit)
                preview = QLabel("")
                preview.setWordWrap(True)
                preview.setStyleSheet("color: palette(mid);")
                col.addWidget(preview)
                self._field_widgets[field.key] = serial_edit
                self._pv_preview = preview
                self._pv_preview_serial_key = field.key
                self.fields_form.addRow(label, container)

            else:
                initial = values.get(field.key, "")
                pick_mode = responsible_pick_mode(field)
                hint_parts: list[str] = []
                widget: QWidget
                if pick_mode is not None:
                    combo = QComboBox()
                    combo.setEditable(True)
                    combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
                    for text in suggestion_values_for_mode(people, pick_mode):
                        combo.addItem(text)
                    combo.setCurrentText(initial)
                    if field.sample:
                        line_edit = combo.lineEdit()
                        if line_edit is not None:
                            line_edit.setPlaceholderText(field.sample)
                    hint_parts.append("pick from responsibles")
                    widget = combo
                else:
                    edit = QLineEdit(initial)
                    if field.sample:
                        edit.setPlaceholderText(field.sample)
                    if field.type == "amount":
                        hint_parts.append("sumă în lei")
                    widget = edit
                if field.default_from_settings:
                    hint_parts.append("default from settings")
                if field.required:
                    hint_parts.append("required")
                if hint_parts:
                    widget.setToolTip(", ".join(hint_parts))
                self._connect_field_change(widget)
                self._field_widgets[field.key] = widget
                self.fields_form.addRow(label, widget)

        self._update_pv_preview()

    def _connect_field_change(self, widget: QWidget) -> None:
        if isinstance(widget, QLineEdit):
            widget.textChanged.connect(self._on_any_field_changed)
        elif isinstance(widget, QDateEdit):
            widget.dateChanged.connect(self._on_any_field_changed)
        elif isinstance(widget, QComboBox):
            widget.currentTextChanged.connect(self._on_any_field_changed)

    def _on_any_field_changed(self, *_args: object) -> None:
        self._update_pv_preview()
        self._refresh_field_warnings()

    def _update_pv_preview(self) -> None:
        if (
            self._pv_preview is None
            or self._current_schema is None
            or self._pv_preview_serial_key is None
        ):
            return
        field = field_by_key(self._current_schema, self._pv_preview_serial_key)
        if field is None or not field.pv_serial:
            return
        serial_widget = self._field_widgets.get(field.key)
        if not isinstance(serial_widget, QLineEdit):
            return
        serial = serial_widget.text().strip()
        date_widget = self._field_widgets.get(field.pv_serial.date_field)
        date_text = ""
        if isinstance(date_widget, QDateEdit):
            date_text = self._date_to_text(date_widget)
        elif isinstance(date_widget, QLineEdit):
            date_text = date_widget.text().strip()

        if serial and date_text:
            formatted, _ = validate_ro_date(date_text)
            if formatted:
                line = compose_pv_line(serial, formatted, field.pv_serial.pattern)
                self._pv_preview.setText(f"În document: {line}")
                return
        self._pv_preview.setText(
            "În document: numărul PV va include data convocării automat."
        )

    @staticmethod
    def _widget_text(widget: QWidget) -> str:
        if isinstance(widget, QComboBox):
            return widget.currentText()
        if isinstance(widget, QLineEdit):
            return widget.text()
        if isinstance(widget, QDateEdit):
            return DocumentFillerWindow._date_to_text(widget)
        return ""

    def _collect_form_values(self) -> dict[str, str]:
        return {
            key: self._widget_text(widget) for key, widget in self._field_widgets.items()
        }

    def _refresh_field_warnings(self) -> None:
        schema = self._current_schema
        if schema is None:
            return
        values = self._collect_form_values()
        required = required_field_keys(schema)
        issues = validate_field_values(schema, values, require_filled=True)
        issue_keys = {issue.key for issue in issues}

        for key, label in self._field_labels.items():
            field = field_by_key(schema, key)
            empty_required = key in required and self._widget_is_empty(key)
            warn = empty_required or key in issue_keys
            base = field.label if field else key
            if field and field.required:
                label.setText(f"{'⚠ ' if warn else ''}{base} *")
            else:
                label.setText(f"{'⚠ ' if warn else ''}{base}")
            if warn:
                label.setStyleSheet(WARNING_STYLE)
            else:
                label.setStyleSheet("")

        for key, widget in self._field_widgets.items():
            warn = key in issue_keys or (key in required and self._widget_is_empty(key))
            style = INPUT_WARNING_STYLE if warn else ""
            if isinstance(widget, QLineEdit | QDateEdit | QComboBox):
                widget.setStyleSheet(style)

    def _widget_is_empty(self, key: str) -> bool:
        widget = self._field_widgets.get(key)
        if isinstance(widget, QLineEdit):
            return not widget.text().strip()
        if isinstance(widget, QComboBox):
            return not widget.currentText().strip()
        if isinstance(widget, QDateEdit):
            return False
        return False

    def _open_responsibles(self) -> None:
        dialog = ResponsiblesDialog(self)
        dialog.exec()
        if self._current_schema is not None:
            current = self._collect_form_values()
            merged = {**self._last_form_values, **current}
            self._build_field_form(self._current_schema, merged)

    def _update_export_state(self) -> None:
        enabled = self._current_template is not None and self._current_schema is not None
        self.export_docx.setEnabled(enabled)
        self.export_pdf.setEnabled(enabled)
        self.print_btn.setEnabled(enabled)
        self.preview_btn.setEnabled(self._last_export_path is not None)

    def _show_status(self, message: str) -> None:
        self.status_label.setText(message)

    def _pick_output_dir(self) -> Path | None:
        start = get_last_output_dir() or default_output_dir()
        chosen = QFileDialog.getExistingDirectory(
            self,
            "Choose output folder",
            str(start),
        )
        if not chosen:
            return None
        directory = Path(chosen)
        set_last_output_dir(directory)
        return directory

    def _prepare_export(
        self,
    ) -> tuple[dict[str, str], dict[str, str], Path] | None:
        if self._current_template is None or self._current_schema is None:
            return None

        values = self._collect_form_values()
        self._refresh_field_warnings()
        try:
            context = build_render_context(self._current_schema, values)
        except ValidationError as exc:
            QMessageBox.warning(self, "Câmpuri incomplete", str(exc))
            return None

        output_dir = self._pick_output_dir()
        if output_dir is None:
            self._show_status("Export cancelled.")
            return None

        return values, context, output_dir

    def _finish_export(
        self,
        values: dict[str, str],
        output_path: Path,
        output_dir: Path,
        *,
        format_label: str,
    ) -> None:
        assert self._current_schema is not None
        updates = collect_settings_updates(self._current_schema, values)
        update_field_defaults(updates)
        self._last_export_path = output_path
        self._update_export_state()
        self._show_status(f"Saved {output_path.name} ({format_label}) to {output_dir}")
        QMessageBox.information(
            self,
            "Export complete",
            f"Document saved to:\n{output_path}",
        )
        if self.open_after_export.isChecked():
            self._open_preview(output_path)

    def _render_docx(self, context: dict[str, str], output_dir: Path) -> Path:
        assert self._current_template is not None
        return render_template(
            self._current_template,
            self._current_template.directory(self._pv_root),
            context,
            output_dir,
        )

    def _open_preview(self, path: Path) -> None:
        try:
            preview_export(path, self)
        except RuntimeError as exc:
            QMessageBox.warning(self, "Preview", str(exc))

    def _export_docx(self) -> None:
        prepared = self._prepare_export()
        if prepared is None:
            return
        values, context, output_dir = prepared

        try:
            output_path = self._render_docx(context, output_dir)
        except (OSError, FileNotFoundError) as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
            return

        self._finish_export(values, output_path, output_dir, format_label="Word")

    def _export_pdf(self) -> None:
        prepared = self._prepare_export()
        if prepared is None:
            return
        values, context, output_dir = prepared

        try:
            docx_path = self._render_docx(context, output_dir)
            pdf_path = convert_docx_to_pdf(docx_path)
        except (OSError, FileNotFoundError) as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        except PdfConversionError as exc:
            QMessageBox.critical(self, "PDF export failed", str(exc))
            return

        self._finish_export(values, pdf_path, output_dir, format_label="PDF")

    def _print_document(self) -> None:
        if self._current_template is None or self._current_schema is None:
            return

        values = self._collect_form_values()
        self._refresh_field_warnings()
        try:
            context = build_render_context(self._current_schema, values)
        except ValidationError as exc:
            QMessageBox.warning(self, "Câmpuri incomplete", str(exc))
            return

        try:
            with tempfile.TemporaryDirectory() as tmp:
                docx_path = self._render_docx(context, Path(tmp))
                pdf_path = convert_docx_to_pdf(docx_path)
                print_pdf_file(pdf_path, self)
        except PrintCancelled:
            self._show_status("Print cancelled.")
            return
        except (OSError, FileNotFoundError, RuntimeError) as exc:
            QMessageBox.critical(self, "Print failed", str(exc))
            return
        except PdfConversionError as exc:
            QMessageBox.critical(
                self,
                "Print failed",
                f"Could not prepare a PDF for printing.\n\n{exc}",
            )
            return

        updates = collect_settings_updates(self._current_schema, values)
        update_field_defaults(updates)
        self._show_status("Sent document to printer.")

    def _preview_last_export(self) -> None:
        if self._last_export_path is None:
            return
        self._open_preview(self._last_export_path)