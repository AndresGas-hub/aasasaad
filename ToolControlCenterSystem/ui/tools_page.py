from datetime import date, datetime
import sqlite3
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


from repositories.tool_repository import ToolRepository
from ui.app_events import app_events
from ui.dialogs.tool_dialog import ToolDialog
from ui.dialogs.tool_detail_dialog import ToolDetailDialog

class StatusBadge(QWidget):
    COLORS = {
        "Disponible": ("#4D91FF", False),
        "Calibracion": ("#52D33A", False),
        "Mantenimiento": ("#FFA447", False),
        "Danada": ("#FF687A", False),
        "Prestada": ("#9A8DFF", False),
        "Manufactura": ("#76AFFF", True),
    }

    DISPLAY_NAMES = {
        "Calibracion": "Calibración",
        "Danada": "Baja",
    }

    def __init__(
        self,
        status: str,
        is_loaned: bool,
    ) -> None:
        super().__init__()

        effective_status = "Prestada" if is_loaned else status
        display_name = self.DISPLAY_NAMES.get(
            effective_status,
            effective_status,
        )

        color, outlined = self.COLORS.get(
            effective_status,
            ("#BDBDBD", False),
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(12)
        layout.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        indicator = QFrame()
        indicator.setFixedSize(36, 18)

        if outlined:
            indicator.setStyleSheet(
                f"""
                QFrame {{
                    background-color: transparent;
                    border: 3px solid {color};
                    border-radius: 9px;
                }}
                """
            )
        else:
            indicator.setStyleSheet(
                f"""
                QFrame {{
                    background-color: {color};
                    border: none;
                    border-radius: 9px;
                }}
                """
            )

        text_label = QLabel(display_name)
        text_label.setObjectName("statusText")
        text_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter
        )

        layout.addWidget(indicator)
        layout.addWidget(text_label, 1)


class ToolsPage(QWidget):
    COLUMN_PROPORTIONS = (
        2.0,  # Número de serie
        3.2,  # Nombre
        2.6,  # Última calibración
        2.8,  # Próxima calibración
        3.0,  # Estatus
        3.2,  # Acción
    )
    HEADER_SPACING = 2

    STATUS_FILTERS = [
        ("Todos los estatus", "all"),
        ("En uso (Prestadas)", "loaned"),
        ("Disponibles", "available"),
        ("En calibración", "calibration"),
        ("En mantenimiento", "maintenance"),
        ("Dañadas / Baja", "damaged"),
    ]

    def __init__(
        self,
        is_admin: bool = False,
    ) -> None:
        super().__init__()

        self.is_admin = is_admin
        self.setObjectName("toolsPage")

        self.setup_ui()

        app_events.tools_changed.connect(
            self.load_tools
        )

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(14)

        title = QLabel("Herramientas")
        title.setObjectName("pageTitle")

        self.btn_new = QPushButton("+  Nueva herramienta")
        self.btn_new.setObjectName("primaryButton")
        self.btn_new.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new.clicked.connect(self.new_tool)

        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_new)

        content = QFrame()
        content.setObjectName("pageSection")

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 18, 24, 24)
        content_layout.setSpacing(14)

        section_header = QHBoxLayout()
        section_header.setSpacing(10)

        section_icon = QLabel("@")
        section_icon.setObjectName("sectionIcon")
        section_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        section_title = QLabel("Registro de herramientas")
        section_title.setObjectName("sectionTitle")

        self.count_label = QLabel("0 herramientas")
        self.count_label.setObjectName("toolsCountBadge")
        self.count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        section_header.addWidget(section_icon)
        section_header.addWidget(section_title)
        section_header.addStretch()
        section_header.addWidget(self.count_label)

        separator = QFrame()
        separator.setObjectName("separator")
        separator.setFrameShape(QFrame.Shape.HLine)

        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("searchInput")
        self.search_input.setPlaceholderText(
            "Buscar por número de serie, nombre o fecha"
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.apply_filters)

        self.status_filter_combo = QComboBox()
        self.status_filter_combo.setObjectName("statusFilterCombo")
        self.status_filter_combo.setMinimumWidth(210)
        self.status_filter_combo.setCursor(Qt.CursorShape.PointingHandCursor)

        for label, key in self.STATUS_FILTERS:
            self.status_filter_combo.addItem(label, key)

        self.status_filter_combo.currentIndexChanged.connect(
            self.apply_filters
        )

        self.btn_clear_filters = QPushButton("Limpiar")
        self.btn_clear_filters.setObjectName("clearFilterButton")
        self.btn_clear_filters.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_filters.clicked.connect(self.clear_filters)
        self.btn_clear_filters.setVisible(False)

        filters_layout.addWidget(self.search_input, 1)
        filters_layout.addWidget(self.status_filter_combo)
        filters_layout.addWidget(self.btn_clear_filters)


        self.table = QTableWidget(0, 6)
        self.table.setObjectName("toolsTable")
        self.configure_table()

        self.empty_label = QLabel(
            "No se encontraron herramientas con los filtros seleccionados."
        )
        self.empty_label.setObjectName("emptyMessage")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setVisible(False)

        content_layout.addLayout(section_header)
        content_layout.addWidget(separator)
        content_layout.addLayout(filters_layout)
        content_layout.addWidget(self.table, 1)
        content_layout.addWidget(self.empty_label, 1)

        main_layout.addLayout(header_layout)
        main_layout.addWidget(content, 1)

    def configure_table(self) -> None:
        self.table.setHorizontalHeaderLabels([
            "Número de serie",
            "Nombre de herramienta",
            "Última calibración",
            "Próxima calibración",
            "Estatus",
            "Acción"
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)

        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(False)
        self.table.setWordWrap(False)
        self.table.setCornerButtonEnabled(False)

        self.table.cellDoubleClicked.connect(self.edit_tool)

        self.table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def update_column_widths(self) -> None:
        viewport_width = self.table.viewport().width()

        if viewport_width <= 0:
            return

        total_proportion = sum(self.COLUMN_PROPORTIONS)

        column_widths = [
            int(viewport_width * proportion / total_proportion)
            for proportion in self.COLUMN_PROPORTIONS
        ]

        column_widths[-1] += viewport_width - sum(column_widths)

        for column, width in enumerate(column_widths):
            self.table.setColumnWidth(column, width)

    def load_tools(self) -> None:
        tools = ToolRepository.get_all()
        today = date.today()

        self.table.setUpdatesEnabled(False)
        self.table.clearContents()
        self.table.setRowCount(len(tools))

        for row, tool in enumerate(tools):
            tool_data = dict(tool)

            formatted_last_calibration = self.format_date(
                tool_data.get(
                    "last_calibration_date"
                )
            )
            formatted_next_calibration = self.format_date(
                tool_data.get(
                    "next_calibration_date"
                )
            )

            tool_data["_formatted_last_calibration"] = (
                formatted_last_calibration
            )
            tool_data["_formatted_next_calibration"] = (
                formatted_next_calibration
            )

            serial_item = self.create_table_item(
                tool_data["serial_number"],
                Qt.AlignmentFlag.AlignLeft,
            )
            serial_item.setData(
                Qt.ItemDataRole.UserRole,
                tool_data,
            )

            name_item = self.create_table_item(
                tool_data["name"],
                Qt.AlignmentFlag.AlignLeft,
            )

            last_calibration_item = (
                self.create_table_item(
                    formatted_last_calibration,
                    Qt.AlignmentFlag.AlignCenter,
                )
            )

            next_calibration_item = (
                self.create_table_item(
                    "",
                    Qt.AlignmentFlag.AlignLeft,
                )
            )

            self.table.setItem(
                row,
                0,
                serial_item,
            )
            self.table.setItem(
                row,
                1,
                name_item,
            )
            self.table.setItem(
                row,
                2,
                last_calibration_item,
            )
            self.table.setItem(
                row,
                3,
                next_calibration_item,
            )

            self.table.setCellWidget(
                row,
                3,
                self._create_calibration_cell(
                    tool_data.get(
                        "next_calibration_date"
                    ),
                    formatted_next_calibration,
                    tool_data["status"],
                    today,
                ),
            )

            status_badge = StatusBadge(
                status=tool_data["status"],
                is_loaned=bool(
                    tool_data["is_loaned"]
                ),
            )

            self.table.setCellWidget(
                row,
                4,
                status_badge,
            )

            self.table.setCellWidget(
                row,
                5,
                self._create_action_cell(
                    tool_data
                ),
            )

            self.table.setRowHeight(row, 48)

        self.table.setUpdatesEnabled(True)

        self.apply_filters()

        QTimer.singleShot(
            0,
            self.update_column_widths,
        )

    def _create_calibration_cell(
        self,
        raw_date: str | None,
        formatted_date: str,
        status: str,
        today: date,
    ) -> QWidget:
        container = QWidget()
        container.setObjectName("statusContainer")

        layout = QHBoxLayout(container)
        layout.setContentsMargins(12, 0, 6, 0)
        layout.setSpacing(8)
        layout.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        if not raw_date:
            label = QLabel("Sin fecha")
            label.setStyleSheet(
                "background: transparent; color: #999999; font-size: 13px;"
            )
            layout.addWidget(label)
            return container

        date_label = QLabel(formatted_date)
        date_label.setStyleSheet(
            "background: transparent; color: #444444; font-size: 14px;"
        )
        layout.addWidget(date_label)

        days_left = self._days_until(raw_date, today)
        if days_left is not None and status != "Danada":
            if days_left < 0:
                tag = QLabel("Vencida")
                tag.setStyleSheet(
                    "background-color: #FEE2E2; color: #B91C1C; "
                    "border-radius: 8px; padding: 2px 7px; "
                    "font-size: 11px; font-weight: 700;"
                )
                layout.addWidget(tag)
            elif days_left <= 30:
                tag = QLabel(f"{days_left}d")
                tag.setStyleSheet(
                    "background-color: #FEF3C7; color: #B45309; "
                    "border-radius: 8px; padding: 2px 7px; "
                    "font-size: 11px; font-weight: 700;"
                )
                layout.addWidget(tag)

        return container

    def _create_action_cell(
        self,
        tool_data: dict,
    ) -> QWidget:
        container = QWidget()
        container.setObjectName(
            "statusContainer"
        )

        layout = QHBoxLayout(container)
        layout.setContentsMargins(
            4,
            0,
            4,
            0,
        )
        layout.setSpacing(6)
        layout.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        detail_button = QPushButton("Ver")
        detail_button.setObjectName(
            "viewToolButton"
        )
        detail_button.setFixedSize(62, 30)
        detail_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        detail_button.clicked.connect(
            lambda _checked=False, data=tool_data: (
                self.open_tool_detail(data)
            )
        )

        edit_button = QPushButton("Editar")
        edit_button.setObjectName(
            "tableActionButton"
        )
        edit_button.setFixedSize(72, 30)
        edit_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        edit_button.clicked.connect(
            lambda _checked=False, data=tool_data: (
                self._open_tool_dialog(data)
            )
        )

        layout.addWidget(detail_button)
        layout.addWidget(edit_button)

        return container
    
    def open_tool_detail(
        self,
        tool: dict,
    ) -> None:
        tool_id = tool.get("id")

        if tool_id is None:
            return

        dialog = ToolDetailDialog(
            tool_id=int(tool_id),
            parent=self,
        )

        dialog.exec()
    
    def deactivate_tool(
        self,
        tool: dict,
    ) -> None:
        if not self.is_admin:
            QMessageBox.warning(
                self,
                "Acceso restringido",
                "Solo un administrador puede eliminar herramientas.",
            )
            return

        if bool(tool.get("is_loaned")):
            QMessageBox.warning(
                self,
                "Herramienta prestada",
                "No se puede eliminar una herramienta "
                "mientras tenga un préstamo activo.",
            )
            return

        tool_name = str(
            tool.get("name", "")
        )
        serial_number = str(
            tool.get("serial_number", "")
        )

        confirmation = QMessageBox.question(
            self,
            "Eliminar herramienta",
            (
                "¿Deseas eliminar esta herramienta?\n\n"
                f"Herramienta: {tool_name}\n"
                f"Número de serie: {serial_number}\n\n"
                "El historial de préstamos se conservará."
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (
            confirmation
            != QMessageBox.StandardButton.Yes
        ):
            return

        try:
            ToolRepository.deactivate(
                tool_id=int(tool["id"])
            )
        except (sqlite3.Error, ValueError) as error:
            QMessageBox.critical(
                self,
                "No se pudo eliminar",
                str(error),
            )
            return

        app_events.tools_changed.emit()
        app_events.dashboard_changed.emit()

        QMessageBox.information(
            self,
            "Herramienta eliminada",
            "La herramienta fue eliminada correctamente.",
        )

    @staticmethod
    def create_table_item(
        text: str,
        horizontal_alignment: Qt.AlignmentFlag,
    ) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setTextAlignment(
            horizontal_alignment
            | Qt.AlignmentFlag.AlignVCenter
        )
        return item

    def set_status_filter(self, status_key: str) -> None:
        index = self.status_filter_combo.findData(status_key)
        self.status_filter_combo.setCurrentIndex(index if index >= 0 else 0)
        self.apply_filters()

    def clear_filters(self) -> None:
        self.search_input.clear()
        self.status_filter_combo.setCurrentIndex(0)
        self.apply_filters()

    def apply_filters(self) -> None:
        search_text = (
            self.search_input.text()
            .strip()
            .lower()
        )
        selected_status = (
            self.status_filter_combo.currentData()
            or "all"
        )

        has_active_filter = (
            bool(search_text)
            or selected_status != "all"
        )

        self.btn_clear_filters.setVisible(
            has_active_filter
        )

        total_rows = self.table.rowCount()
        visible_rows = 0

        for row in range(total_rows):
            serial_item = self.table.item(
                row,
                0,
            )

            tool_data = (
                serial_item.data(
                    Qt.ItemDataRole.UserRole
                )
                if serial_item is not None
                else None
            )

            if not self._matches_status(
                tool_data,
                selected_status,
            ):
                self.table.setRowHidden(
                    row,
                    True,
                )
                continue

            if not search_text:
                self.table.setRowHidden(
                    row,
                    False,
                )
                visible_rows += 1
                continue

            searchable_values = [
                str(
                    tool_data.get(
                        "serial_number",
                        "",
                    )
                ).lower(),
                str(
                    tool_data.get(
                        "name",
                        "",
                    )
                ).lower(),
                str(
                    tool_data.get(
                        "description",
                        "",
                    )
                ).lower(),
                str(
                    tool_data.get(
                        "_formatted_last_calibration",
                        "",
                    )
                ).lower(),
                str(
                    tool_data.get(
                        "_formatted_next_calibration",
                        "",
                    )
                ).lower(),
            ]

            text_matches = any(
                search_text in value
                for value in searchable_values
            )

            self.table.setRowHidden(
                row,
                not text_matches,
            )

            if text_matches:
                visible_rows += 1

        if has_active_filter:
            self.count_label.setText(
                f"{visible_rows} de {total_rows}"
            )
        else:
            suffix = (
                "herramienta"
                if total_rows == 1
                else "herramientas"
            )
            self.count_label.setText(
                f"{total_rows} {suffix}"
            )

        has_visible = visible_rows > 0

        self.table.setVisible(has_visible)
        self.empty_label.setVisible(
            not has_visible
        )

    @staticmethod
    def _matches_status(tool_data: dict | None, filter_key: str) -> bool:
        if filter_key == "all" or not tool_data:
            return True

        is_loaned = bool(tool_data.get("is_loaned"))
        status = tool_data.get("status", "")

        if filter_key == "loaned":
            return is_loaned
        if filter_key == "available":
            return not is_loaned and status == "Disponible"
        if filter_key == "calibration":
            return status == "Calibracion"
        if filter_key == "maintenance":
            return status == "Mantenimiento"
        if filter_key == "damaged":
            return status == "Danada"

        return True

    def new_tool(self) -> None:
        dialog = ToolDialog(self)
        dialog.tool_saved.connect(self.load_tools)
        dialog.exec()

    def _open_tool_dialog(self, tool: dict) -> None:
        dialog = ToolDialog(parent=self, tool=tool)
        dialog.tool_saved.connect(self.load_tools)
        dialog.exec()

    @staticmethod
    def format_date(date_text: str | None) -> str:
        if not date_text:
            return "Sin fecha"

        try:
            date_value = datetime.fromisoformat(date_text)
            return date_value.strftime("%d/%m/%Y")
        except ValueError:
            return date_text

    @staticmethod
    def _days_until(date_text: str | None, reference: date) -> int | None:
        if not date_text:
            return None
        try:
            target = datetime.fromisoformat(date_text).date()
            return (target - reference).days
        except ValueError:
            return None

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self.update_column_widths)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.load_tools()
        QTimer.singleShot(0, self.update_column_widths)

    def edit_tool(
        self,
        row: int,
        _column: int,
    ) -> None:
        serial_item = self.table.item(
            row,
            0,
        )

        if serial_item is None:
            return

        tool = serial_item.data(
            Qt.ItemDataRole.UserRole
        )

        if isinstance(tool, dict):
            self._open_tool_dialog(tool)