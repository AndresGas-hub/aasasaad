from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from repositories.user_repository import UserRepository


class LoginDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        self.current_user: dict | None = None

        self.setObjectName("loginDialog")
        self.setWindowTitle("Inicio de sesión - Tool Control Center")
        self.setModal(True)
        # Se ajusta la altura para dar suficiente espacio a las etiquetas, inputs y márgenes
        self.setFixedWidth(370)
        self.adjustSize()

        self.setup_ui()

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(8)

        title = QLabel("Tool Control Center")
        title.setObjectName("dialogTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("Ingresa tus credenciales para continuar")
        subtitle.setObjectName("dialogFieldLabel")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        username_label = QLabel("Usuario:")
        username_label.setObjectName("dialogFieldLabel")

        self.username_input = QLineEdit()
        self.username_input.setObjectName("dialogInput")
        self.username_input.setPlaceholderText("Nombre de usuario")
        self.username_input.setMinimumHeight(38)

        password_label = QLabel("Contraseña:")
        password_label.setObjectName("dialogFieldLabel")
        

        self.password_input = QLineEdit()
        self.password_input.setObjectName("dialogInput")
        self.password_input.setPlaceholderText("Contraseña")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(40)
        self.password_input.returnPressed.connect(self.handle_login)

        login_button = QPushButton("Iniciar sesión")
        login_button.setObjectName("dialogPrimaryButton")
        login_button.setMinimumHeight(44)
        login_button.clicked.connect(self.handle_login)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(username_label)
        layout.addWidget(self.username_input)
        layout.addWidget(password_label)
        layout.addWidget(self.password_input)
        layout.addSpacing(8)
        layout.addWidget(login_button)
        layout.addSpacing(8)

    def handle_login(self) -> None:
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()

        if not username:
            QMessageBox.warning(
                self,
                "Usuario requerido",
                "Ingresa tu nombre de usuario.",
            )
            self.username_input.setFocus()
            return

        if not password:
            QMessageBox.warning(
                self,
                "Contraseña requerida",
                "Ingresa tu contraseña.",
            )
            self.password_input.setFocus()
            return

        user = UserRepository.authenticate(username, password)

        if user is None:
            QMessageBox.critical(
                self,
                "Acceso denegado",
                "Usuario o contraseña incorrectos.",
            )
            self.password_input.clear()
            self.password_input.setFocus()
            return

        self.current_user = user
        self.accept()