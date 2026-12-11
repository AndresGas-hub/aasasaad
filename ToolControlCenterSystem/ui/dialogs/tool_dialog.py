import sqlite3
from ui.app_events import app_events
from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from repositories.tool_repository import ToolRepository


class ToolDialog(QDialog):
    tool_saved = Signal()

    def __init__(
        self,
        parent=None,
        tool: dict | None = None,
    ) -> None:
        super().__init__(parent)

        self.tool = tool
        self.is_editing = tool is not None

        self.setObjectName("toolDialog")
        self.setWindowTitle(
            "Editar herramienta"
            if self.is_editing
            else "Registrar herramienta"
        )
        self.setModal(True)
        self.setMinimumSize(600, 820)

        self.setup_ui()

        if self.is_editing:
            self.load_tool_data()

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(42, 34, 42, 32)
        main_layout.setSpacing(10)

        title = QLabel(
            "Editar herramienta"
            if self.is_editing
            else "Registro de herramienta"
        )
        title.setObjectName("dialogTitle")

        main_layout.addWidget(title)
        main_layout.addSpacing(8)

        serial_label = QLabel("Número de serie:")
        serial_label.setObjectName("dialogFieldLabel")

        self.txt_serial = QLineEdit()
        self.txt_serial.setObjectName("dialogInput")
        self.txt_serial.setPlaceholderText(
            "Ingresa el número de serie"
        )
        self.txt_serial.setMinimumHeight(44)

        name_label = QLabel("Nombre de herramienta:")
        name_label.setObjectName("dialogFieldLabel")

        self.txt_name = QLineEdit()
        self.txt_name.setObjectName("dialogInput")
        self.txt_name.setPlaceholderText(
            "Ingresa el nombre de la herramienta"
        )
        self.txt_name.setMinimumHeight(44)

        description_label = QLabel("Descripción:")
        description_label.setObjectName("dialogFieldLabel")

        self.txt_description = QTextEdit()
        self.txt_description.setObjectName("dialogTextArea")
        self.txt_description.setPlaceholderText(
            "Escribe una descripción de la herramienta"
        )
        self.txt_description.setFixedHeight(105)

        status_label = QLabel("Estado:")
        status_label.setObjectName("dialogFieldLabel")

        self.cmb_status = QComboBox()
        self.cmb_status.setObjectName("dialogComboBox")
        self.cmb_status.setMinimumHeight(44)

        self.cmb_status.addItem(
            "Disponible",
            "Disponible",
        )
        self.cmb_status.addItem(
            "Calibración",
            "Calibracion",
        )
        self.cmb_status.addItem(
            "Mantenimiento",
            "Mantenimiento",
        )
        self.cmb_status.addItem(
            "Dañada",
            "Danada",
        )

        self.chk_calibration_dates = QCheckBox(
            "Registrar fechas de calibración"
        )
        self.chk_calibration_dates.setObjectName(
            "dialogCheckBox"
        )
        self.chk_calibration_dates.toggled.connect(
            self.toggle_calibration_dates
        )

        last_calibration_label = QLabel(
            "Fecha de última calibración:"
        )
        last_calibration_label.setObjectName(
            "dialogFieldLabel"
        )

        self.date_last_calibration = QDateEdit()
        self.date_last_calibration.setObjectName(
            "dialogDateEdit"
        )
        self.date_last_calibration.setCalendarPopup(True)
        self.date_last_calibration.setDisplayFormat(
            "MM/dd/yyyy"
        )
        self.date_last_calibration.setDate(
            QDate.currentDate()
        )
        self.date_last_calibration.setMinimumHeight(44)
        self.date_last_calibration.setEnabled(False)

        next_calibration_label = QLabel(
            "Fecha de próxima calibración:"
        )
        next_calibration_label.setObjectName(
            "dialogFieldLabel"
        )

        self.date_next_calibration = QDateEdit()
        self.date_next_calibration.setObjectName(
            "dialogDateEdit"
        )
        self.date_next_calibration.setCalendarPopup(True)
        self.date_next_calibration.setDisplayFormat(
            "MM/dd/yyyy"
        )
        self.date_next_calibration.setDate(
            QDate.currentDate()
        )
        self.date_next_calibration.setMinimumHeight(44)
        self.date_next_calibration.setEnabled(False)

        main_layout.addWidget(serial_label)
        main_layout.addWidget(self.txt_serial)

        main_layout.addWidget(name_label)
        main_layout.addWidget(self.txt_name)

        main_layout.addWidget(description_label)
        main_layout.addWidget(self.txt_description)

        main_layout.addWidget(status_label)
        main_layout.addWidget(self.cmb_status)


        main_layout.addWidget(
            self.chk_calibration_dates
        )
        main_layout.addWidget(
            last_calibration_label
        )
        main_layout.addWidget(
            self.date_last_calibration
        )
        main_layout.addWidget(
            next_calibration_label
        )
        main_layout.addWidget(
            self.date_next_calibration
        )

        main_layout.addStretch()

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(16)
        buttons_layout.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        btn_save_close = QPushButton(
            "Guardar\ny cerrar"
        )
        btn_save_close.setObjectName("dialogPrimaryButton")
        btn_save_close.setMinimumSize(125, 48)
        btn_save_close.clicked.connect(
            self.save_and_close
        )

        btn_save_continue = QPushButton(
            "Guardar\ny continuar"
        )
        btn_save_continue.setObjectName(
            "dialogPrimaryButton"
        )
        btn_save_continue.setMinimumSize(125, 48)
        btn_save_continue.clicked.connect(
            self.save_and_continue
        )

        btn_cancel = QPushButton("Cerrar")
        btn_cancel.setObjectName("dialogSecondaryButton")
        btn_cancel.setMinimumSize(110, 48)
        btn_cancel.clicked.connect(self.reject)

        buttons_layout.addWidget(btn_save_close)

        if not self.is_editing:
            buttons_layout.addWidget(btn_save_continue)

        buttons_layout.addWidget(btn_cancel)

        main_layout.addLayout(buttons_layout)

    def load_tool_data(self) -> None:
        if self.tool is None:
            return

        self.txt_serial.setText(
            self.tool["serial_number"]
        )
        self.txt_name.setText(
            self.tool["name"]
        )
        self.txt_description.setPlainText(
            self.tool["description"] or ""
        )

        status_index = self.cmb_status.findData(
            self.tool["status"]
        )

        if status_index >= 0:
            self.cmb_status.setCurrentIndex(
                status_index
            )

        last_calibration_date = self.tool.get(
            "last_calibration_date"
        )
        next_calibration_date = self.tool.get(
            "next_calibration_date"
        )

        has_calibration_dates = bool(
            last_calibration_date
            or next_calibration_date
        )

        self.chk_calibration_dates.setChecked(
            has_calibration_dates
        )

        if last_calibration_date:
            last_date = QDate.fromString(
                last_calibration_date,
                "yyyy-MM-dd",
            )   

            if last_date.isValid():
                self.date_last_calibration.setDate(
                    last_date
                )

        if next_calibration_date:
            next_date = QDate.fromString(
                next_calibration_date,
                "yyyy-MM-dd",
            )

            if next_date.isValid():
                self.date_next_calibration.setDate(
                    next_date
                )

        if bool(self.tool["is_loaned"]):
            self.cmb_status.setEnabled(False)
            self.cmb_status.setToolTip(
                "No se puede cambiar el estado mientras "
                "la herramienta esté prestada."
            )

    def toggle_calibration_dates(
        self,
        checked: bool,
    ) -> None:
        self.date_last_calibration.setEnabled(
            checked
        )
        self.date_next_calibration.setEnabled(
            checked
        )

    def get_form_data(self) -> dict | None:
        serial_number = self.txt_serial.text().strip()
        name = self.txt_name.text().strip()
        description = (
            self.txt_description.toPlainText().strip()
        )
        status = self.cmb_status.currentData()

        if not serial_number:
            QMessageBox.warning(
                self,
                "Datos incompletos",
                "Capture el número de serie.",
            )
            self.txt_serial.setFocus()
            return None

        if not name:
            QMessageBox.warning(
                self,
                "Datos incompletos",
                "Capture el nombre de la herramienta.",
            )
            self.txt_name.setFocus()
            return None

        last_calibration_date = None
        next_calibration_date = None

        if self.chk_calibration_dates.isChecked():
            last_date = (
                self.date_last_calibration.date()
            )
            next_date = (
                self.date_next_calibration.date()
            )

            if next_date < last_date:
                QMessageBox.warning(
                    self,
                    "Fechas incorrectas",
                    "La fecha de próxima calibración no "
                    "puede ser anterior a la fecha de "
                    "última calibración.",
                )
                self.date_next_calibration.setFocus()
                return None

            last_calibration_date = (
                last_date.toString("yyyy-MM-dd")
            )
            next_calibration_date = (
                next_date.toString("yyyy-MM-dd")
            )

        if (
            self.is_editing
            and self.tool is not None
            and bool(self.tool["is_loaned"])
        ):
            status = self.tool["status"]

        return {
            "serial_number": serial_number,
            "name": name,
            "description": description,
            "status": status,
            "last_calibration_date": (
                last_calibration_date
            ),
            "next_calibration_date": (
                next_calibration_date
            ),
        }

    def save_tool(self) -> bool:
        form_data = self.get_form_data()

        if form_data is None:
            return False

        try:
            if self.is_editing and self.tool is not None:
                ToolRepository.update(
                    tool_id=self.tool["id"],
                    **form_data,
                )
            else:
                ToolRepository.create(**form_data)

            self.tool_saved.emit()
            app_events.tools_changed.emit()
            app_events.dashboard_changed.emit()
            return True

        except sqlite3.IntegrityError:
            QMessageBox.warning(
                self,
                "Número de serie duplicado",
                "Ya existe una herramienta con ese "
                "número de serie.",
            )
            self.txt_serial.setFocus()
            return False

        except sqlite3.Error as error:
            QMessageBox.critical(
                self,
                "Error de base de datos",
                f"No se pudo guardar la herramienta.\n\n{error}",
            )
            return False

    def save_and_close(self) -> None:
        if self.save_tool():
            self.accept()

    def save_and_continue(self) -> None:
        if not self.save_tool():
            return

        self.clear_form()

        QMessageBox.information(
            self,
            "Herramienta registrada",
            "La herramienta se registró correctamente.",
        )

    def clear_form(self) -> None:
        self.txt_serial.clear()
        self.txt_name.clear()
        self.txt_description.clear()
        self.cmb_status.setCurrentIndex(0)

        self.chk_calibration_dates.setChecked(
            False
        )

        self.date_last_calibration.setDate(
            QDate.currentDate()
        )
        self.date_next_calibration.setDate(
            QDate.currentDate()
        )

        self.txt_serial.setFocus()