from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from repositories.ipad_loan_repository import IpadLoanRepository
from ui.dialogs.ipad_loan_dialog import IpadLoanDialog
from ui.dialogs.ipad_return_dialog import IpadReturnDialog


class IpadsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("ipadsPage")
        self.setup_ui()

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        header_layout = QHBoxLayout()
        title = QLabel("iPads")
        title.setObjectName("pageTitle")

        self.active_count_label = QLabel("0 iPads prestadas")
        self.active_count_label.setObjectName("toolsCountBadge")

        self.new_loan_button = QPushButton("+ Registrar préstamo")
        self.new_loan_button.setObjectName("primaryButton")
        self.new_loan_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_loan_button.clicked.connect(self.open_loan_dialog)

        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(self.active_count_label)
        header_layout.addWidget(self.new_loan_button)

        content = QFrame()
        content.setObjectName("pageSection")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 18, 24, 24)
        content_layout.setSpacing(14)

        section_title = QLabel("Préstamos activos de iPads")
        section_title.setObjectName("sectionTitle")

        separator = QFrame()
        separator.setObjectName("separator")
        separator.setFrameShape(QFrame.Shape.HLine)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("searchInput")
        self.search_input.setPlaceholderText("Buscar por número de serie, empleado o nombre")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.filter_table)

        self.table = QTableWidget(0, 6)
        self.table.setObjectName("ipadsTable")
        self.table.setHorizontalHeaderLabels(
            [
                "Número de serie",
                "Número de empleado",
                "Empleado",
                "Departamento",
                "Fecha préstamo",
                "Acción",
            ]
        )
        self.configure_table()

        content_layout.addWidget(section_title)
        content_layout.addWidget(separator)
        content_layout.addWidget(self.search_input)
        content_layout.addWidget(self.table)

        main_layout.addLayout(header_layout)
        main_layout.addWidget(content, 1)

    def configure_table(self) -> None:
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectItems)
        self.table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)

        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setHighlightSections(False)
        for column in range(5):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 125)

    def load_loans(self) -> None:
        loans = IpadLoanRepository.get_active_loans()
        self.table.setUpdatesEnabled(False)
        self.table.clearContents()
        self.table.setRowCount(len(loans))

        for row, loan in enumerate(loans):
            values = [
                loan["serial_number"],
                loan["employee_number"],
                loan["full_name"],
                loan.get("department") or "",
                self.format_datetime(loan["checkout_at"]),
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, item)

            return_button = QPushButton("Devolver")
            return_button.setObjectName("returnLoanButton")
            return_button.setCursor(Qt.CursorShape.PointingHandCursor)
            serial_number = loan["serial_number"]
            return_button.clicked.connect(
                lambda checked=False, serial=serial_number: self.open_return_dialog(serial)
            )

            button_container = QWidget()
            button_container.setObjectName("tableActionContainer")
            button_layout = QHBoxLayout(button_container)
            button_layout.setContentsMargins(7, 5, 7, 5)
            button_layout.setSpacing(0)
            button_layout.addWidget(return_button)
            self.table.setCellWidget(row, 5, button_container)

        self.table.setUpdatesEnabled(True)
        self.update_counter(len(loans))
        self.filter_table(self.search_input.text())

    def update_counter(self, total: int | None = None) -> None:
        if total is None:
            total = IpadLoanRepository.count_active_loans()
        label = "iPad prestada" if total == 1 else "iPads prestadas"
        self.active_count_label.setText(f"{total} {label}")

    def open_loan_dialog(self) -> None:
        dialog = IpadLoanDialog(self)
        if dialog.exec():
            self.load_loans()

    def open_return_dialog(self, serial_number: str = "") -> None:
        dialog = IpadReturnDialog(self, initial_serial=serial_number)
        if dialog.exec():
            self.load_loans()

    def filter_table(self, text: str) -> None:
        search_text = text.strip().lower()
        for row in range(self.table.rowCount()):
            values = []
            for column in range(self.table.columnCount() - 1):
                item = self.table.item(row, column)
                if item:
                    values.append(item.text().lower())
            self.table.setRowHidden(
                row,
                bool(search_text)
                and not any(search_text in value for value in values),
            )

    @staticmethod
    def format_datetime(value: str | None) -> str:
        if not value:
            return ""
        try:
            date_value = datetime.fromisoformat(value)
            return date_value.strftime("%m/%d/%Y %I:%M %p")
        except ValueError:
            return value

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.load_loans()
