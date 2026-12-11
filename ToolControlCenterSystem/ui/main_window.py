from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ui.admin_import_page import AdminImportPage
from ui.catalog_manager_page import CatalogManagerPage
from ui.dashboard_page import DashboardPage
from ui.history_page import HistoryPage
from ui.loans_page import LoansPage
from ui.tools_page import ToolsPage
from ui.dialogs.loan_dialog import LoanDialog
from ui.ipads_page import IpadsPage
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon
from pathlib import Path
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPainter, QPixmap


class MainWindow(QMainWindow):
    PAGE_DASHBOARD = 0
    PAGE_TOOLS = 1
    PAGE_LOANS = 2
    PAGE_HISTORY = 3
    PAGE_IPADS = 4
    PAGE_ADMIN = 5
    PAGE_CATALOG = 6
    LOGOUT = 7

    def __init__(
        self,
        current_user: dict | None = None,
    ) -> None:
        super().__init__()

        self.current_user = current_user or {
            "username": "Invitado",
            "role": "user",
        }

        self.is_admin = (
            self.current_user.get("role") == "admin"
        )

        self.navigation_buttons: dict[
            int,
            QPushButton,
        ] = {}

        username = self.current_user.get(
            "username",
            "Usuario",
        )

        self.setWindowTitle(
            f"Tool Control Center — ({username})"
        )
        self.setMinimumSize(1180, 720)
        self.resize(1360, 850)

        self.setup_ui()
        self.connect_signals()

        self.change_page(self.PAGE_DASHBOARD)

    def setup_ui(self) -> None:
        central_widget = QWidget()

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = self.create_sidebar()

        self.pages = QStackedWidget()
        self.pages.setObjectName("pages")

        self.dashboard_page = DashboardPage()
        self.tools_page = ToolsPage(
            is_admin=self.is_admin
        )
        self.loans_page = LoansPage()
        self.history_page = HistoryPage()

        self.ipads_page = IpadsPage()

        self.pages.addWidget(self.dashboard_page)
        self.pages.addWidget(self.tools_page)
        self.pages.addWidget(self.loans_page)
        self.pages.addWidget(self.history_page)
        self.pages.addWidget(self.ipads_page)

        if self.is_admin:
            self.admin_import_page = AdminImportPage()
            self.catalog_manager_page = CatalogManagerPage()

            self.pages.addWidget(
                self.admin_import_page
            )
            self.pages.addWidget(
                self.catalog_manager_page
            )

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.pages, 1)

        self.setCentralWidget(central_widget)

    def connect_signals(self) -> None:
        self.dashboard_page.filter_tools_requested.connect(
            self.open_tools_with_filter
        )
        self.dashboard_page.return_loan_requested.connect(
            self.handle_quick_return
        )
        self.dashboard_page.loan_selected.connect(
            self.open_loan_detail
        )
        
    def create_transparent_icon(
        self,
        icon_path: str,
        opacity: float = 0.55,
    ) -> QIcon:
        source = QPixmap(icon_path)

        if source.isNull():
            return QIcon()

        result = QPixmap(source.size())
        result.fill(Qt.GlobalColor.transparent)

        painter = QPainter(result)
        painter.setOpacity(opacity)
        painter.drawPixmap(0, 0, source)
        painter.end()

        return QIcon(result)

    def create_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(260)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(22, 20, 22, 28)
        layout.setSpacing(4)

        title = QLabel("Tool\nControl\nCenter")
        title.setObjectName("sidebarTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFixedHeight(150)

        layout.addWidget(title)
        layout.addSpacing(15)

        menu_items = [
            ("   Dashboard", self.PAGE_DASHBOARD, "dashboard.png"),
            ("   Herramientas", self.PAGE_TOOLS, "tools.png"),
            ("   Préstamos", self.PAGE_LOANS, "loan.png"),
            ("   Historial", self.PAGE_HISTORY, "history.png"),
            ("   iPads", self.PAGE_IPADS, "ipad.png"),
        ]

        if self.is_admin:
            menu_items.extend([
                (
                    "   Importar empleados",
                    self.PAGE_ADMIN,
                    "user.png",
                ),
                (
                    "   Catálogo",
                    self.PAGE_CATALOG,
                    "catalog.png",
                ),
            ])

        for text, page_index, icon_name in menu_items:
            button = self.create_navigation_button(
                text,
                page_index,
                icon_name,
            )
            self.navigation_buttons[page_index] = button
            layout.addWidget(button)

        layout.addStretch()

        close_session_button = QPushButton("     Cerrar sesión")
        logout_icon_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "icons"
            / "log-in.png"
        )

        close_session_button.setIcon(
            self.create_transparent_icon(
                str(logout_icon_path),
                opacity=1,
            )
        )
        close_session_button.setIconSize(QSize(20, 20))
        close_session_button.setObjectName("logoutButton")
        close_session_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        close_session_button.setFixedHeight(48)
        close_session_button.clicked.connect(self.close)

        layout.addWidget(close_session_button)

        return sidebar
    
    def create_navigation_button(
        self,
        text: str,
        page_index: int,
        icon_name: str,
    ) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("navigationButton")
        button.setCheckable(True)
        button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        button.setMinimumHeight(58)
        button.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        icon_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "icons"
            / icon_name
        )

        button.setIcon(
            self.create_transparent_icon(
                str(icon_path),
                opacity=0.55,
            )
        )
        button.setIconSize(QSize(22, 22))

        button.clicked.connect(
            lambda checked=False, index=page_index: (
                self.change_page(index)
            )
        )

        return button

    def create_placeholder_page(
        self,
        title_text: str,
        description_text: str,
    ) -> QWidget:
        page = QWidget()
        page.setObjectName("placeholderPage")

        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 35, 40, 35)
        layout.setSpacing(8)

        title = QLabel(title_text)
        title.setObjectName("pageTitle")

        description = QLabel(description_text)
        description.setObjectName("pageDescription")

        content = QFrame()
        content.setObjectName("contentCard")
        content.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        content_layout = QVBoxLayout(content)

        placeholder = QLabel("Contenido pendiente")
        placeholder.setObjectName("placeholderText")
        placeholder.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        content_layout.addWidget(placeholder)

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addSpacing(20)
        layout.addWidget(content)

        return page

    def open_tools_with_filter(
        self,
        status_key: str,
    ) -> None:
        self.change_page(self.PAGE_TOOLS)

        if hasattr(
            self.tools_page,
            "set_status_filter",
        ):
            self.tools_page.set_status_filter(
                status_key
            )

    def handle_quick_return(
        self,
        serial_number: str,
    ) -> None:
        if not serial_number:
            return

        dialog = LoanDialog(
            parent=self,
            initial_serial=serial_number,
        )

        dialog.exec()

    def open_loan_detail(
        self,
        loan_id: int,
    ) -> None:
        self.change_page(self.PAGE_LOANS)

        if hasattr(
            self.loans_page,
            "select_loan",
        ):
            self.loans_page.select_loan(
                loan_id
            )

    def change_page(
        self,
        page_index: int,
    ) -> None:
        if page_index < 0:
            return

        if page_index >= self.pages.count():
            return

        self.pages.setCurrentIndex(page_index)

        for index, button in (
            self.navigation_buttons.items()
        ):
            button.setChecked(index == page_index)

        if (
            self.is_admin
            and page_index == self.PAGE_CATALOG
        ):
            self.catalog_manager_page.load_catalog()