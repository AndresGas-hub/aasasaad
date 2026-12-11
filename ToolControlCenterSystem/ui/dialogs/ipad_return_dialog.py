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


class IpadReturnDialog(QDialog):
    def __init__(self, parent=None, initial_serial: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Devolver iPad")
        self.setModal(True)
        self.setMinimumWidth(430)
        self.setup_ui(initial_serial)

    def setup_ui(self, initial_serial: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(18)

        title = QLabel("Devolver iPad")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        self.serial_input = QLineEdit(initial_serial)
        self.serial_input.setObjectName("dialogInput")
        self.serial_input.setPlaceholderText("Escanee o escriba el número de serie")
        self.serial_input.returnPressed.connect(self.return_ipad)
        form.addRow("Número de serie:", self.serial_input)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel_button = QPushButton("Cancelar")
        cancel_button.setObjectName("secondaryButton")
        cancel_button.clicked.connect(self.reject)

        return_button = QPushButton("Devolver")
        return_button.setObjectName("primaryButton")
        return_button.clicked.connect(self.return_ipad)

        buttons.addWidget(cancel_button)
        buttons.addWidget(return_button)
        layout.addLayout(buttons)

        self.serial_input.setFocus()
        self.serial_input.selectAll()

    def return_ipad(self) -> None:
        serial_number = self.serial_input.text().strip()
        if not serial_number:
            QMessageBox.warning(self, "Dato incompleto", "Ingrese el número de serie del iPad.")
            return

        try:
            IpadLoanRepository.return_ipad(serial_number)
        except ValueError as error:
            QMessageBox.warning(self, "No se pudo devolver", str(error))
            return
        except Exception as error:
            QMessageBox.critical(self, "Error", f"No se pudo devolver el iPad.\n\n{error}")
            return

        self.accept()
