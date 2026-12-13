"""Dialog to manage the local responsibles registry."""

from __future__ import annotations

import uuid

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from document_filler.models import Responsible
from document_filler.services.settings import (
    add_responsible,
    get_responsibles,
    remove_responsible,
    update_responsible,
)


class _ResponsibleForm(QDialog):
    def __init__(
        self,
        parent: QWidget | None,
        *,
        person: Responsible | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Responsible")
        self._person_id = person.id if person else ""

        layout = QFormLayout(self)
        self.prenume = QLineEdit(person.prenume if person else "")
        self.nume = QLineEdit(person.nume if person else "")
        self.functie = QLineEdit(person.functie if person else "")
        layout.addRow("Prenume", self.prenume)
        layout.addRow("Nume", self.nume)
        layout.addRow("Funcție", self.functie)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _accept(self) -> None:
        has_value = (
            self.prenume.text().strip()
            or self.nume.text().strip()
            or self.functie.text().strip()
        )
        if not has_value:
            QMessageBox.warning(self, "Incomplete", "Enter at least prenume, nume, or funcție.")
            return
        self.accept()

    def to_responsible(self) -> Responsible:
        person_id = self._person_id or uuid.uuid4().hex
        return Responsible(
            id=person_id,
            prenume=self.prenume.text().strip(),
            nume=self.nume.text().strip(),
            functie=self.functie.text().strip(),
        )


class ResponsiblesDialog(QDialog):
    """Add, edit, or remove responsibles stored in settings JSON."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Responsibles registry")
        self.setMinimumSize(520, 360)

        layout = QVBoxLayout(self)
        hint = QLabel(
            "People who sign PV documents or sit on the commission. "
            "Data is saved locally on this computer."
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Prenume", "Nume", "Funcție"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        header = self.table.horizontalHeader()
        if header is not None:
            header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, stretch=1)

        buttons = QHBoxLayout()
        self.add_btn = QPushButton("Add…")
        self.add_btn.clicked.connect(self._add)
        self.edit_btn = QPushButton("Edit…")
        self.edit_btn.clicked.connect(self._edit)
        self.remove_btn = QPushButton("Remove")
        self.remove_btn.clicked.connect(self._remove)
        buttons.addWidget(self.add_btn)
        buttons.addWidget(self.edit_btn)
        buttons.addWidget(self.remove_btn)
        buttons.addStretch(1)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)

        self._people: list[Responsible] = []
        self._reload_table()

    def _reload_table(self) -> None:
        self._people = list(get_responsibles())
        self.table.setRowCount(len(self._people))
        for row, person in enumerate(self._people):
            self.table.setItem(row, 0, QTableWidgetItem(person.prenume))
            self.table.setItem(row, 1, QTableWidgetItem(person.nume))
            self.table.setItem(row, 2, QTableWidgetItem(person.functie))
            for col in range(3):
                item = self.table.item(row, col)
                if item is not None:
                    item.setData(Qt.ItemDataRole.UserRole, person.id)

    def _selected_row(self) -> int:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return -1
        return rows[0].row()

    def _person_at_row(self, row: int) -> Responsible | None:
        if row < 0 or row >= len(self._people):
            return None
        return self._people[row]

    def _add(self) -> None:
        dialog = _ResponsibleForm(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        add_responsible(dialog.to_responsible())
        self._reload_table()

    def _edit(self) -> None:
        row = self._selected_row()
        person = self._person_at_row(row)
        if person is None:
            QMessageBox.information(self, "Select row", "Choose a responsible to edit.")
            return
        dialog = _ResponsibleForm(self, person=person)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        update_responsible(dialog.to_responsible())
        self._reload_table()

    def _remove(self) -> None:
        row = self._selected_row()
        person = self._person_at_row(row)
        if person is None:
            QMessageBox.information(self, "Select row", "Choose a responsible to remove.")
            return
        answer = QMessageBox.question(
            self,
            "Remove responsible",
            f"Remove {person.prenume} {person.nume}?".strip(),
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        remove_responsible(person.id)
        self._reload_table()