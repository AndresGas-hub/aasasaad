from datetime import datetime
from ui.app_events import app_events
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from repositories.loan_repository import LoanRepository


class HistoryPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.setObjectName("historyPage")
        self.setup_ui()
        app_events.history_changed.connect(
            self.load_history
        )

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        title = QLabel("Historial")
        title.setObjectName("pageTitle")

        content = QFrame()
        content.setObjectName("pageSection")

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 18, 24, 24)
        content_layout.setSpacing(14)

        section_title = QLabel("Historial de préstamos")
        section_title.setObjectName("sectionTitle")

        separator = QFrame()
        separator.setObjectName("separator")
        separator.setFrameShape(QFrame.Shape.HLine)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("searchInput")
        self.search_input.setPlaceholderText(
            "Buscar por empleado, herramienta o número de serie"
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(
            self.filter_table
        )

        self.table = QTableWidget(0, 6)
        self.table.setObjectName("historyTable")
        self.table.setHorizontalHeaderLabels(
            [
                "Empleado",
                "Número de serie",
                "Herramienta",
                "Fecha préstamo",
                "Fecha devolución",
                "Estado",
            ]
        )

        self.configure_table()

        content_layout.addWidget(section_title)
        content_layout.addWidget(separator)
        content_layout.addWidget(self.search_input)
        content_layout.addWidget(self.table)

        main_layout.addWidget(title)
        main_layout.addWidget(content, 1)

    def configure_table(self) -> None:
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)

        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectItems
        )
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.ExtendedSelection
        )

        header = self.table.horizontalHeader()

        for column in range(6):
            header.setSectionResizeMode(
                column,
                header.ResizeMode.Stretch,
            )

    def load_history(self) -> None:
        loans = LoanRepository.get_loan_history()

        self.table.clearContents()
        self.table.setRowCount(len(loans))

        for row, loan in enumerate(loans):
            values = [
                loan["employee_number"],
                loan["serial_number"],
                loan["tool_name"],
                self.format_datetime(loan["checkout_at"]),
                self.format_datetime(loan["returned_at"]),
                loan["return_status"] or "Devuelta",
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )
                self.table.setItem(row, column, item)

    def filter_table(self, text: str) -> None:
        search_text = text.strip().lower()

        for row in range(self.table.rowCount()):
            matches = not search_text

            for column in range(self.table.columnCount()):
                item = self.table.item(row, column)

                if (
                    item is not None
                    and search_text in item.text().lower()
                ):
                    matches = True
                    break

            self.table.setRowHidden(row, not matches)

    @staticmethod
    def format_datetime(value: str | None) -> str:
        if not value:
            return ""

        try:
            date_value = datetime.fromisoformat(value)
            return date_value.strftime(
                "%m/%d/%Y %I:%M %p"
            )
        except ValueError:
            return value

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.load_history()
