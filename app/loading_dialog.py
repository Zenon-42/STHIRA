"""
STHIRA — loading condition editor dialog.

A modal dialog with an editable table of mass items.
Returns the updated list of items when accepted.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QLabel, QMessageBox,
    QHeaderView,
)


COLUMNS = ["Name", "Mass (kg)", "X (m)", "Y (m)", "Z (m)"]


class LoadingDialog(QDialog):
    """
    Edit the loading condition: name, mass, position for
    each item.
    """

    def __init__(self, items, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Loading Condition")
        self.resize(650, 400)

        layout = QVBoxLayout(self)

        # ---- Info label ----
        info = QLabel(
            "Edit mass items below. Masses in kg, positions in "
            "meters (model coordinate system). "
            "The vessel is in equilibrium when the total mass "
            "matches the displaced mass."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        # ---- Table ----
        self.table = QTableWidget()
        self.table.setColumnCount(len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table, stretch=1)

        self._populate(items)

        # ---- Buttons row ----
        buttons = QHBoxLayout()

        add_btn = QPushButton("Add Row")
        add_btn.clicked.connect(self._add_row)
        buttons.addWidget(add_btn)

        remove_btn = QPushButton("Remove Row")
        remove_btn.clicked.connect(self._remove_row)
        buttons.addWidget(remove_btn)

        buttons.addStretch(1)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(cancel_btn)

        apply_btn = QPushButton("Apply")
        apply_btn.setDefault(True)
        apply_btn.clicked.connect(self._on_apply)
        buttons.addWidget(apply_btn)

        layout.addLayout(buttons)

    # ------------------------------------------------------------------
    # Table population
    # ------------------------------------------------------------------

    def _populate(self, items):
        self.table.setRowCount(len(items))
        for i, item in enumerate(items):
            x, y, z = item["position"]
            self.table.setItem(i, 0, QTableWidgetItem(item["name"]))
            self.table.setItem(i, 1, QTableWidgetItem(f"{item['mass']:.6f}"))
            self.table.setItem(i, 2, QTableWidgetItem(f"{x:.6f}"))
            self.table.setItem(i, 3, QTableWidgetItem(f"{y:.6f}"))
            self.table.setItem(i, 4, QTableWidgetItem(f"{z:.6f}"))

    def _add_row(self):
        r = self.table.rowCount()
        self.table.insertRow(r)
        self.table.setItem(r, 0, QTableWidgetItem("New item"))
        self.table.setItem(r, 1, QTableWidgetItem("0.0"))
        self.table.setItem(r, 2, QTableWidgetItem("0.0"))
        self.table.setItem(r, 3, QTableWidgetItem("0.0"))
        self.table.setItem(r, 4, QTableWidgetItem("0.0"))

    def _remove_row(self):
        r = self.table.currentRow()
        if r >= 0:
            self.table.removeRow(r)

    # ------------------------------------------------------------------
    # Apply
    # ------------------------------------------------------------------

    def _on_apply(self):
        items, error = self._read_table()

        if error:
            QMessageBox.warning(self, "Invalid input", error)
            return

        if not items:
            QMessageBox.warning(
                self, "Empty loading condition",
                "At least one mass item is required."
            )
            return

        self.result_items = items
        self.accept()

    def _read_table(self):
        """
        Parse the table into a list of dicts.
        Returns (items, error_message_or_None).
        """
        items = []

        for r in range(self.table.rowCount()):
            try:
                name = self.table.item(r, 0).text().strip()
                mass = float(self.table.item(r, 1).text())
                x = float(self.table.item(r, 2).text())
                y = float(self.table.item(r, 3).text())
                z = float(self.table.item(r, 4).text())
            except (AttributeError, ValueError) as e:
                return [], f"Row {r+1}: invalid value ({e})"

            if not name:
                return [], f"Row {r+1}: name cannot be empty"

            if mass <= 0:
                return [], f"Row {r+1}: mass must be positive"

            items.append({
                "name": name,
                "mass": mass,
                "position": (x, y, z),
            })

        return items, None

    # ------------------------------------------------------------------
    # Result accessor
    # ------------------------------------------------------------------

    def get_items(self):
        """Return the edited items after the dialog is accepted."""
        return getattr(self, "result_items", None)