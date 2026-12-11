from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from repositories.ipad_loan_repository import IpadLoanRepository


class IpadLoanDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.employee: dict | None = None
        self.lookup_timer = QTimer(self)
        self.lookup_timer.setSingleShot(True)
        self.lookup_timer.setInterval(250)
        self.lookup_timer.timeout.connect(self.load_employee)

        self.setWindowTitle("Registrar préstamo de iPad")
        self.setModal(True)
        self.setMinimumWidth(470)
        self.setup_ui()

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(18)

        title = QLabel("Registrar préstamo de iPad")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(14)

        self.serial_input = QLineEdit()
        self.serial_input.setObjectName("dialogInput")
        self.serial_input.setPlaceholderText("Escanee o escriba el número de serie")
        self.serial_input.returnPressed.connect(self.employee_input_focus)

        self.employee_input = QLineEdit()
        self.employee_input.setObjectName("dialogInput")
        self.employee_input.setPlaceholderText("Escanee o escriba el número de empleado")
        self.employee_input.textChanged.connect(self.schedule_employee_lookup)
        self.employee_input.returnPressed.connect(self.load_employee)

        form.addRow("Número de serie:", self.serial_input)
        form.addRow("Número de empleado:", self.employee_input)
        layout.addLayout(form)

        self.employee_info = QLabel("Información del empleado: pendiente")
        self.employee_info.setObjectName("employeeInfoCard")
        self.employee_info.setWordWrap(True)
        self.employee_info.setMinimumHeight(90)
        self.employee_info.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.employee_info)

        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel_button = QPushButton("Cancelar")
        cancel_button.setObjectName("secondaryButton")
        cancel_button.clicked.connect(self.reject)

        self.save_button = QPushButton("Guardar préstamo")
        self.save_button.setObjectName("primaryButton")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_loan)

        buttons.addWidget(cancel_button)
        buttons.addWidget(self.save_button)
        layout.addLayout(buttons)

        self.serial_input.setFocus()

    def employee_input_focus(self) -> None:
        self.employee_input.setFocus()
        self.employee_input.selectAll()

    def schedule_employee_lookup(self) -> None:
        self.employee = None
        self.save_button.setEnabled(False)
        employee_number = self.employee_input.text().strip()

        if not employee_number:
            self.employee_info.setText("Información del empleado: pendiente")
            return

        self.employee_info.setText("Buscando empleado...")
        self.lookup_timer.start()

    def load_employee(self) -> None:
        employee_number = self.employee_input.text().strip()
        if not employee_number:
            self.employee = None
            self.save_button.setEnabled(False)
            self.employee_info.setText("Información del empleado: pendiente")
            return

        self.employee = IpadLoanRepository.get_employee(employee_number)
        if not self.employee:
            self.save_button.setEnabled(False)
            self.employee_info.setText("Empleado no encontrado o inactivo.")
            return

        details = [
            f"Nombre: {self.employee['full_name']}",
            f"Número: {self.employee['employee_number']}",
        ]
        if self.employee.get("position"):
            details.append(f"Puesto: {self.employee['position']}")
        if self.employee.get("department"):
            details.append(f"Departamento: {self.employee['department']}")
        if self.employee.get("area"):
            details.append(f"Área: {self.employee['area']}")

        self.employee_info.setText("\n".join(details))
        self.save_button.setEnabled(bool(self.serial_input.text().strip()))

    def save_loan(self) -> None:
        serial_number = self.serial_input.text().strip()
        employee_number = self.employee_input.text().strip()

        if not serial_number:
            QMessageBox.warning(self, "Datos incompletos", "Ingrese el número de serie del iPad.")
            self.serial_input.setFocus()
            return

        if not self.employee or self.employee.get("employee_number") != employee_number:
            self.load_employee()
            if not self.employee:
                QMessageBox.warning(self, "Empleado inválido", "El empleado no existe o está inactivo.")
                return

        try:
            IpadLoanRepository.create_loan(serial_number, employee_number)
        except ValueError as error:
            QMessageBox.warning(self, "No se pudo registrar", str(error))
            return
        except Exception as error:
            QMessageBox.critical(self, "Error", f"No se pudo guardar el préstamo.\n\n{error}")
            return

        self.accept()
