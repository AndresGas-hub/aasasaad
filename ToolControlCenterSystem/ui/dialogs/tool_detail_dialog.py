from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from repositories.tool_repository import ToolRepository


class ToolDetailDialog(QDialog):
    STATUS_DISPLAY_NAMES = {
        "Disponible": "Disponible",
        "Mantenimiento": "Mantenimiento",
        "Calibracion": "Calibración",
        "Danada": "Baja",
    }

    def __init__(
        self,
        tool_id: int,
        parent=None,
    ) -> None:
        super().__init__(parent)

        self.tool_id = tool_id
        self.tool: dict | None = None

        self.setObjectName("toolDetailDialog")
        self.setWindowTitle("Detalle de herramienta")
        self.setModal(True)
        self.setMinimumWidth(620)

        self.setup_ui()
        self.load_tool()
        
    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(36, 30, 36, 28)
        main_layout.setSpacing(18)

        title = QLabel("Detalle de herramienta")
        title.setObjectName("dialogTitle")

        self.information_card = QFrame()
        self.information_card.setObjectName(
            "detailInformationCard"
        )

        information_layout = QVBoxLayout(
            self.information_card
        )
        information_layout.setContentsMargins(
            22,
            20,
            22,
            20,
        )
        information_layout.setSpacing(16)

        self.tool_name_label = QLabel()
        self.tool_name_label.setObjectName(
            "detailToolName"
        )
        self.tool_name_label.setWordWrap(True)
        self.tool_name_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        self.details_layout = QGridLayout()
        self.details_layout.setHorizontalSpacing(24)
        self.details_layout.setVerticalSpacing(12)
        self.details_layout.setColumnStretch(1, 1)

        self.serial_value = self.create_value_label()
        self.description_value = self.create_value_label(
            word_wrap=True
        )
        self.status_value = self.create_value_label()
        self.loaned_value = self.create_value_label()
        self.last_calibration_value = (
            self.create_value_label()
        )
        self.next_calibration_value = (
            self.create_value_label()
        )

        self.add_detail_row(
            0,
            "Número de serie:",
            self.serial_value,
        )
        self.add_detail_row(
            1,
            "Descripción:",
            self.description_value,
        )
        self.add_detail_row(
            2,
            "Estado:",
            self.status_value,
        )
        self.add_detail_row(
            3,
            "Préstamo:",
            self.loaned_value,
        )
        self.add_detail_row(
            4,
            "Última calibración:",
            self.last_calibration_value,
        )
        self.add_detail_row(
            5,
            "Próxima calibración:",
            self.next_calibration_value,
        )

        information_layout.addWidget(
            self.tool_name_label
        )
        information_layout.addLayout(
            self.details_layout
        )

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        close_button = QPushButton("Cerrar")
        close_button.setObjectName(
            "dialogSecondaryButton"
        )
        close_button.setMinimumSize(110, 42)
        close_button.clicked.connect(self.accept)

        buttons_layout.addWidget(close_button)

        main_layout.addWidget(title)
        main_layout.addWidget(
            self.information_card
        )
        main_layout.addLayout(buttons_layout)
        
    def create_value_label(
        self,
        word_wrap: bool = False,
    ) -> QLabel:
        label = QLabel()
        label.setObjectName("detailValue")
        label.setWordWrap(word_wrap)
        label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        return label
    
    def add_detail_row(
        self,
        row: int,
        title: str,
        value_label: QLabel,
    ) -> None:
        title_label = QLabel(title)
        title_label.setObjectName("detailLabel")
        title_label.setAlignment(
            Qt.AlignmentFlag.AlignTop
            | Qt.AlignmentFlag.AlignLeft
        )

        self.details_layout.addWidget(
            title_label,
            row,
            0,
        )
        self.details_layout.addWidget(
            value_label,
            row,
            1,
        )
    
    def load_tool(self) -> None:
        self.tool = ToolRepository.get_by_id(
            self.tool_id
        )

        if self.tool is None:
            self.tool_name_label.setText(
                "Herramienta no encontrada"
            )
            self.information_card.setEnabled(False)
            return

        effective_status = (
            "Prestada"
            if bool(self.tool["is_loaned"])
            else self.STATUS_DISPLAY_NAMES.get(
                self.tool["status"],
                self.tool["status"],
            )
        )

        self.tool_name_label.setText(
            self.tool["name"]
        )
        self.serial_value.setText(
            self.tool["serial_number"]
        )
        self.description_value.setText(
            self.tool["description"]
            or "Sin descripción"
        )
        self.status_value.setText(
            effective_status
        )
        self.loaned_value.setText(
            "Actualmente prestada"
            if bool(self.tool["is_loaned"])
            else "No prestada"
        )
        self.last_calibration_value.setText(
            self.format_date(
                self.tool.get(
                    "last_calibration_date"
                )
            )
        )
        self.next_calibration_value.setText(
            self.format_date(
                self.tool.get(
                    "next_calibration_date"
                )
            )
        )
    @staticmethod
    def format_date(
        date_text: str | None,
    ) -> str:
        if not date_text:
            return "Sin fecha"

        try:
            date_value = datetime.strptime(
                date_text,
                "%Y-%m-%d",
            )

            return date_value.strftime(
                "%m/%d/%Y"
            )
        except ValueError:
            return date_text