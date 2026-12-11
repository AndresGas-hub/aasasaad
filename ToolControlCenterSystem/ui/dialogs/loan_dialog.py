import sqlite3
from datetime import datetime

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QCompleter,
    QDateEdit,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from repositories.loan_repository import LoanRepository
from ui.app_events import app_events


class LoanDialog(QDialog):
    def __init__(
        self,
        parent=None,
        initial_serial: str = "",
    ) -> None:
        super().__init__(parent)

        self.current_tool: dict | None = None
        self.current_loan: dict | None = None

        self.setObjectName("loanDialog")
        self.setWindowTitle("Registro de préstamo")
        self.setModal(True)
        self.setMinimumWidth(620)
        self.resize(620, 820)

        self.setup_ui()
        self.setup_employee_completer()

        if initial_serial:
            self.serial_input.setText(initial_serial)
            self.search_tool()

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(42, 30, 42, 30)
        main_layout.setSpacing(12)

        self.title_label = QLabel("Registro de préstamo")
        self.title_label.setObjectName("dialogTitle")

        serial_label = QLabel(
            "Número de serie de la herramienta:"
        )
        serial_label.setObjectName("dialogFieldLabel")

        serial_layout = QHBoxLayout()
        serial_layout.setSpacing(10)

        self.serial_input = QLineEdit()
        self.serial_input.setObjectName("dialogInput")
        self.serial_input.setPlaceholderText(
            "Ingresa o escanea el número de serie"
        )
        self.serial_input.setMinimumHeight(44)
        self.serial_input.returnPressed.connect(
            self.search_tool
        )

        self.search_button = QPushButton("Buscar")
        self.search_button.setObjectName(
            "dialogPrimaryButton"
        )
        self.search_button.setMinimumSize(100, 44)
        self.search_button.clicked.connect(
            self.search_tool
        )

        serial_layout.addWidget(self.serial_input, 1)
        serial_layout.addWidget(self.search_button)

        # Información de la herramienta.
        self.tool_information = QFrame()
        self.tool_information.setObjectName(
            "loanInformationCard"
        )
        self.tool_information.setMinimumHeight(100)
        self.tool_information.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )
        self.tool_information.setVisible(False)

        information_layout = QVBoxLayout(
            self.tool_information
        )
        information_layout.setContentsMargins(
            18,
            14,
            18,
            14,
        )
        information_layout.setSpacing(3)

        self.tool_name_label = QLabel()
        self.tool_name_label.setObjectName(
            "loanInformationTitle"
        )
        self.tool_name_label.setWordWrap(True)
        self.tool_name_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.tool_name_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )

        self.tool_serial_label = QLabel()
        self.tool_status_label = QLabel()
        self.loan_employee_label = QLabel()
        self.loan_date_label = QLabel()

        for label in (
            self.tool_serial_label,
            self.tool_status_label,
            self.loan_employee_label,
            self.loan_date_label,
        ):
            label.setObjectName("loanInformationText")
            label.setWordWrap(True)
            label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            label.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum,
            )

        self.loan_employee_label.setVisible(False)
        self.loan_date_label.setVisible(False)

        information_layout.addWidget(
            self.tool_name_label
        )
        information_layout.addWidget(
            self.tool_serial_label
        )
        information_layout.addWidget(
            self.tool_status_label
        )
        information_layout.addWidget(
            self.loan_employee_label
        )
        information_layout.addWidget(
            self.loan_date_label
        )

        # Sección de empleado.
        # Sección de empleado
        self.employee_container = QWidget()
        self.employee_container.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )

        employee_layout = QVBoxLayout(
            self.employee_container
        )
        employee_layout.setContentsMargins(0, 0, 0, 0)
        employee_layout.setSpacing(8)

        employee_label = QLabel(
            "Empleado (Número o Nombre):"
        )
        employee_label.setObjectName("dialogFieldLabel")

        self.employee_input = QLineEdit()
        self.employee_input.setObjectName("dialogInput")
        self.employee_input.setPlaceholderText(
            "Escribe para buscar por número o nombre..."
        )
        self.employee_input.setMinimumHeight(44)
        self.employee_input.returnPressed.connect(
            self.search_employee
        )
        self.employee_input.editingFinished.connect(
            self.search_employee
        )

        # Tarjeta de información del empleado
        self.employee_information = QFrame()
        self.employee_information.setObjectName(
            "loanInformationCard"
        )
        self.employee_information.setMinimumHeight(112)
        self.employee_information.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )
        self.employee_information.setVisible(False)

        employee_information_layout = QVBoxLayout(
            self.employee_information
        )
        employee_information_layout.setContentsMargins(
            18,
            14,
            18,
            14,
        )
        employee_information_layout.setSpacing(2)

        self.employee_name_label = QLabel()
        self.employee_name_label.setObjectName(
            "loanInformationTitle"
        )
        self.employee_name_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        self.employee_number_label = QLabel()
        self.employee_area_label = QLabel()
        self.employee_leader_label = QLabel()
        self.employee_warning_label = QLabel()

        for label in (
            self.employee_number_label,
            self.employee_area_label,
            self.employee_leader_label,
        ):
            label.setObjectName("loanInformationText")
            label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )

        self.employee_warning_label.setObjectName(
            "loanWarningText"
        )
        self.employee_warning_label.setWordWrap(True)
        self.employee_warning_label.setVisible(False)

        employee_information_layout.addWidget(
            self.employee_name_label
        )
        employee_information_layout.addWidget(
            self.employee_number_label
        )
        employee_information_layout.addWidget(
            self.employee_area_label
        )
        employee_information_layout.addWidget(
            self.employee_leader_label
        )
        employee_information_layout.addWidget(
            self.employee_warning_label
        )

        self.chk_due_date = QCheckBox(
            "Establecer fecha límite de devolución"
        )
        self.chk_due_date.setObjectName("dialogCheckBox")
        self.chk_due_date.toggled.connect(
            self.toggle_due_date
        )

        self.date_due = QDateEdit()
        self.date_due.setObjectName("dialogDateEdit")
        self.date_due.setCalendarPopup(True)
        self.date_due.setDisplayFormat("MM/dd/yyyy")
        self.date_due.setDate(
            QDate.currentDate().addDays(7)
        )
        self.date_due.setMinimumHeight(40)
        self.date_due.setEnabled(False)

        employee_layout.addWidget(employee_label)
        employee_layout.addWidget(self.employee_input)
        employee_layout.addWidget(
            self.employee_information
        )
        employee_layout.addWidget(self.chk_due_date)
        employee_layout.addWidget(self.date_due)

        observations_label = QLabel(
            "Observaciones:"
        )
        observations_label.setObjectName(
            "dialogFieldLabel"
        )

        self.observations_input = QTextEdit()
        self.observations_input.setObjectName(
            "dialogTextArea"
        )
        self.observations_input.setPlaceholderText(
            "Escribe alguna observación (opcional)"
        )
        self.observations_input.setFixedHeight(95)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(16)
        buttons_layout.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.action_button = QPushButton(
            "Prestar y cerrar"
        )
        self.action_button.setObjectName(
            "dialogPrimaryButton"
        )
        self.action_button.setMinimumSize(145, 48)
        self.action_button.setEnabled(False)
        self.action_button.clicked.connect(
            self.execute_action
        )

        self.continue_button = QPushButton(
            "Prestar y continuar"
        )
        self.continue_button.setObjectName(
            "dialogPrimaryButton"
        )
        self.continue_button.setMinimumSize(150, 48)
        self.continue_button.setEnabled(False)
        self.continue_button.clicked.connect(
            self.execute_and_continue
        )

        close_button = QPushButton("Cerrar")
        close_button.setObjectName(
            "dialogSecondaryButton"
        )
        close_button.setMinimumSize(110, 48)
        close_button.clicked.connect(self.reject)

        buttons_layout.addWidget(
            self.action_button
        )
        buttons_layout.addWidget(
            self.continue_button
        )
        buttons_layout.addWidget(close_button)

        main_layout.addWidget(self.title_label)
        main_layout.addSpacing(4)
        main_layout.addWidget(serial_label)
        main_layout.addLayout(serial_layout)
        main_layout.addWidget(
            self.tool_information
        )
        main_layout.addWidget(
            self.employee_container
        )
        main_layout.addWidget(
            observations_label
        )
        main_layout.addWidget(
            self.observations_input
        )
        main_layout.addStretch()
        main_layout.addLayout(buttons_layout)

        self.employee_container.setVisible(False)

    def setup_employee_completer(self) -> None:
        """Carga los empleados en un QCompleter para autocompletado."""
        try:
            employees = LoanRepository.get_all_active_employees()
            options = [
                f"{emp['employee_number']} - {emp['full_name']}"
                for emp in employees
            ]
            completer = QCompleter(options, self)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            self.employee_input.setCompleter(completer)
        except sqlite3.Error:
            pass

    def toggle_due_date(self, checked: bool) -> None:
        self.date_due.setEnabled(checked)
        
    def clear_employee_information(self) -> None:
        self.employee_name_label.clear()
        self.employee_number_label.clear()
        self.employee_area_label.clear()
        self.employee_leader_label.clear()
        self.employee_warning_label.clear()

        self.employee_warning_label.setVisible(False)
        self.employee_information.setVisible(False)
        
    def search_employee(self) -> None:
        employee_text = (
            self.employee_input.text().strip()
        )

        if not employee_text:
            self.clear_employee_information()
            return

        try:
            employee = (
                LoanRepository
                .find_employee_by_number_or_name(
                    employee_text
                )
            )
        except sqlite3.Error as error:
            QMessageBox.critical(
                self,
                "Error de base de datos",
                str(error),
            )
            return

        self.clear_employee_information()

        if employee is None:
            self.employee_name_label.setText(
                "Empleado no encontrado"
            )
            self.employee_number_label.setText(
                "Se registrará con el número capturado."
            )
            self.employee_information.setVisible(True)
            self.adjust_dialog_height()
            return

        if not bool(employee["is_active"]):
            self.employee_name_label.setText(
                "Empleado inactivo"
            )
            self.employee_number_label.setText(
                "El empleado no está disponible."
            )
            self.employee_information.setVisible(True)
            self.adjust_dialog_height()
            return

        try:
            active_count = (
                LoanRepository
                .get_active_loans_count_by_employee(
                    employee["id"]
                )
            )
        except sqlite3.Error as error:
            QMessageBox.critical(
                self,
                "Error de base de datos",
                str(error),
            )
            return

        full_name = (
            employee.get("full_name")
            or employee["employee_number"]
        )
        employee_number = employee.get(
            "employee_number",
            "",
        )
        area = (
            employee.get("area")
            or employee.get("department")
            or "Sin área"
        )
        leader = (
            employee.get("leader")
            or employee.get("supervisor")
            or "Sin líder asignado"
        )

        self.employee_name_label.setText(full_name)
        self.employee_number_label.setText(
            f"Número de empleado: {employee_number}"
        )
        self.employee_area_label.setText(
            f"Área: {area}"
        )
        self.employee_leader_label.setText(
            f"Líder: {leader}"
        )

        if active_count > 0:
            self.employee_warning_label.setText(
                f"Posee {active_count} préstamo(s) activo(s)."
            )
            self.employee_warning_label.setVisible(True)

        self.employee_information.setVisible(True)
        self.adjust_dialog_height()
        
    def adjust_dialog_height(self) -> None:
        self.employee_information.updateGeometry()
        self.employee_container.updateGeometry()

        current_layout = self.layout()

        if current_layout is not None:
            current_layout.activate()

        required_height = max(
            720,
            min(self.sizeHint().height(), 900),
        )

        self.resize(
            max(self.width(), 620),
            required_height,
        )

    def search_tool(self) -> None:
        serial_number = self.serial_input.text().strip()

        if not serial_number:
            QMessageBox.warning(
                self,
                "Número de serie requerido",
                "Capture el número de serie de la herramienta.",
            )
            self.serial_input.setFocus()
            return

        try:
            tool = LoanRepository.find_tool_by_serial(
                serial_number
            )
        except sqlite3.Error as error:
            QMessageBox.critical(
                self,
                "Error de base de datos",
                str(error),
            )
            return

        if tool is None:
            self.clear_tool_information()

            QMessageBox.warning(
                self,
                "Herramienta no encontrada",
                "No existe una herramienta con ese número de serie.",
            )

            self.serial_input.selectAll()
            self.serial_input.setFocus()
            return

        self.current_tool = tool

        try:
            self.current_loan = (
                LoanRepository.get_active_loan_by_tool(
                    tool["id"]
                )
            )
        except sqlite3.Error as error:
            QMessageBox.critical(
                self,
                "Error de base de datos",
                str(error),
            )
            return

        self.show_tool_information()

    def show_tool_information(self) -> None:
        if self.current_tool is None:
            return

        tool = self.current_tool

        self.tool_name_label.setText(
            tool["name"]
        )
        self.tool_serial_label.setText(
            f"Número de serie: {tool['serial_number']}"
        )

        if self.current_loan is not None:
            loan = self.current_loan

            self.setWindowTitle(
                "Registro de devolución"
            )
            self.title_label.setText(
                "Registro de devolución"
            )

            self.tool_status_label.setText(
                "Estado: Prestada"
            )
            self.loan_employee_label.setText(
                f"Número de empleado: "
                f"{loan['employee_number']}"
            )
            self.loan_date_label.setText(
                f"Fecha de préstamo: "
                f"{self.format_datetime(loan['checkout_at'])}"
            )

            self.loan_employee_label.setVisible(True)
            self.loan_date_label.setVisible(True)
            self.employee_container.setVisible(False)

            self.action_button.setText(
                "Devolver y cerrar"
            )
            self.continue_button.setText(
                "Devolver y continuar"
            )
            self.action_button.setEnabled(True)
            self.continue_button.setEnabled(True)

        else:
            self.setWindowTitle(
                "Registro de préstamo"
            )
            self.title_label.setText(
                "Registro de préstamo"
            )

            self.tool_status_label.setText(
                f"Estado: "
                f"{self.format_status(tool['status'])}"
            )

            self.loan_employee_label.clear()
            self.loan_date_label.clear()
            self.loan_employee_label.setVisible(False)
            self.loan_date_label.setVisible(False)

            can_be_loaned = (
                bool(tool["is_active"])
                and not bool(tool["is_loaned"])
                and tool["status"] == "Disponible"
            )

            self.employee_container.setVisible(
                can_be_loaned
            )
            self.action_button.setText(
                "Prestar y cerrar"
            )
            self.continue_button.setText(
                "Prestar y continuar"
            )
            self.action_button.setEnabled(
                can_be_loaned
            )
            self.continue_button.setEnabled(
                can_be_loaned
            )

            if can_be_loaned:
                self.employee_input.setFocus()
            elif not bool(tool["is_active"]):
                self.tool_status_label.setText(
                    "Estado: Herramienta inactiva"
                )
            elif bool(tool["is_loaned"]):
                self.tool_status_label.setText(
                    "Estado: Préstamo inconsistente"
                )

        self.tool_information.setVisible(True)
        self.adjust_tool_information()


    def adjust_tool_information(self) -> None:
        self.tool_name_label.updateGeometry()
        self.tool_serial_label.updateGeometry()
        self.tool_status_label.updateGeometry()
        self.loan_employee_label.updateGeometry()
        self.loan_date_label.updateGeometry()

        self.tool_information.updateGeometry()
        self.tool_information.adjustSize()

        current_layout = self.layout()

        if current_layout is not None:
            current_layout.activate()

        required_height = max(
            720,
            min(self.sizeHint().height(), 900),
        )

        self.resize(
            max(self.width(), 620),
            required_height,
        )    

    
    def execute_action(self) -> None:
        if self.process_action():
            self.accept()

    def execute_and_continue(self) -> None:
        if not self.process_action():
            return

        self.reset_form()
        self.serial_input.setFocus()

    def process_action(self) -> bool:
        if self.current_tool is None:
            QMessageBox.warning(
                self,
                "Herramienta requerida",
                "Primero busque una herramienta.",
            )
            return False

        observations = self.observations_input.toPlainText().strip()

        try:
            if self.current_loan is not None:
                LoanRepository.return_tool(
                    loan_id=self.current_loan["id"],
                    observations=observations,
                )
                app_events.tools_changed.emit()
                app_events.loans_changed.emit()
                app_events.history_changed.emit()
                app_events.dashboard_changed.emit()

                QMessageBox.information(
                    self,
                    "Devolución registrada",
                    "La devolución se registró correctamente.",
                )
            else:
                employee_text = self.employee_input.text().strip()

                if not employee_text:
                    QMessageBox.warning(
                        self,
                        "Empleado requerido",
                        "Capture o busque un empleado.",
                    )
                    self.employee_input.setFocus()
                    return False

                due_date = None
                if self.chk_due_date.isChecked():
                    due_date = self.date_due.date().toString("yyyy-MM-dd")

                LoanRepository.create_loan(
                    tool_id=self.current_tool["id"],
                    employee_number=employee_text,
                    observations=observations,
                    due_date=due_date,
                )
                app_events.tools_changed.emit()
                app_events.loans_changed.emit()
                app_events.dashboard_changed.emit()

                QMessageBox.information(
                    self,
                    "Préstamo registrado",
                    "El préstamo se registró correctamente.",
                )

        except (sqlite3.Error, ValueError) as error:
            QMessageBox.critical(
                self,
                "No se pudo completar la operación",
                str(error),
            )
            return False

        return True

    def reset_form(self) -> None:
        self.current_tool = None
        self.current_loan = None

        self.serial_input.clear()
        self.employee_input.clear()
        self.observations_input.clear()

        self.chk_due_date.setChecked(False)
        self.date_due.setDate(
            QDate.currentDate().addDays(7)
        )

        self.clear_employee_information()

        self.tool_name_label.clear()
        self.tool_serial_label.clear()
        self.tool_status_label.clear()
        self.loan_employee_label.clear()
        self.loan_date_label.clear()

        self.tool_information.setVisible(False)
        self.employee_container.setVisible(False)

        self.action_button.setEnabled(False)
        self.continue_button.setEnabled(False)

        self.setWindowTitle(
            "Registro de préstamo"
        )
        self.title_label.setText(
            "Registro de préstamo"
        )   

    def clear_tool_information(self) -> None:
        self.current_tool = None
        self.current_loan = None

        self.tool_name_label.clear()
        self.tool_serial_label.clear()
        self.tool_status_label.clear()
        self.loan_employee_label.clear()
        self.loan_date_label.clear()

        self.clear_employee_information()

        self.tool_information.setVisible(False)
        self.employee_container.setVisible(False)

        self.action_button.setEnabled(False)
        self.continue_button.setEnabled(False)

    @staticmethod
    def format_datetime(value: str | None) -> str:
        if not value:
            return ""
        try:
            date_value = datetime.fromisoformat(value)
            return date_value.strftime("%d/%m/%Y %H:%M")
        except ValueError:
            return value

    @staticmethod
    def format_date(value: str | None) -> str:
        if not value:
            return ""
        try:
            date_value = datetime.strptime(value, "%Y-%m-%d")
            return date_value.strftime("%d/%m/%Y")
        except ValueError:
            return value

    @staticmethod
    def format_status(status: str) -> str:
        display_names = {
            "Calibracion": "Calibración",
            "Danada": "Dañada",
        }
        return display_names.get(status, status)