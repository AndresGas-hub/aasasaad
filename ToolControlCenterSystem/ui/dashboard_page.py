from collections import defaultdict
from datetime import date, datetime
import sqlite3

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QTextCharFormat
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCalendarWidget,
    QDateEdit,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from repositories.loan_repository import LoanRepository
from repositories.tool_repository import ToolRepository
from ui.app_events import app_events

try:
    from repositories.dashboard_repository import DashboardRepository
except ImportError:
    DashboardRepository = None


class MetricCard(QFrame):
    clicked = Signal(str)

    def __init__(
        self,
        text: str,
        start_color: str,
        end_color: str,
        border_color: str,
        key: str = "",
    ) -> None:
        super().__init__()

        self.key = key
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("metricCard")
        self.setMinimumHeight(115)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self.setStyleSheet(
            f"""
            QFrame#metricCard {{
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 {start_color},
                    stop: 1 {end_color}
                );
                border: 4px solid {border_color};
                border-radius: 20px;
            }}
            QFrame#metricCard:hover {{
                border: 4px solid #FFFFFF;
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 14)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.value_label = QLabel("0")
        self.value_label.setObjectName("metricValue")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setFixedSize(46, 46)

        text_label = QLabel(text)
        text_label.setObjectName("metricText")
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_label.setWordWrap(True)

        layout.addWidget(self.value_label, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(text_label)

    def set_value(self, value: int) -> None:
        self.value_label.setText(str(value))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.key:
            self.clicked.emit(self.key)
        super().mousePressEvent(event)


class DashboardPage(QWidget):
    filter_tools_requested = Signal(str)
    loan_selected = Signal(int)
    return_loan_requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()

        self.setObjectName("dashboardPage")
        self.metric_cards: dict[str, MetricCard] = {}
        self.highlighted_dates: set[QDate] = set()
        self.all_recent_loans: list[dict] = []
        self.recent_loans_data: list[dict] = []

        self.setup_ui()

        for event_name in ("dashboard_changed", "loans_changed", "tools_changed"):
            signal = getattr(app_events, event_name, None)
            if signal is not None:
                signal.connect(self.load_data)

        self.load_data()

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 24, 30, 24)
        main_layout.setSpacing(20)
        header_layout = QHBoxLayout()
        title_container = QVBoxLayout()

        title = QLabel("Panel de Control")
        title.setObjectName("pageTitle")

        description = QLabel("Resumen del estado general de herramientas, préstamos y calibraciones.")
        description.setObjectName("pageDescription")

        title_container.addWidget(title)
        title_container.addWidget(description)
        header_layout.addLayout(title_container)
        header_layout.addStretch()

        main_layout.addLayout(header_layout)
        main_layout.addLayout(self.create_metrics_layout())
        main_layout.addLayout(self.create_middle_layout(), 1)
        main_layout.addWidget(self.create_loans_section(), 1)

    def create_metrics_layout(self) -> QGridLayout:
        layout = QGridLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(14)
        layout.setVerticalSpacing(14)

        card_configuration = [
            ("loaned", "Herramientas\nen uso", "#806BFF", "#B3ABFF", "#8D7CFF"),
            ("available", "Herramientas\ndisponibles", "#3D91FF", "#80D3EE", "#55A9F5"),
            ("calibration", "Herramientas en\ncalibración", "#19BE08", "#92E791", "#58B65A"),
            ("maintenance", "Herramientas en\nmantenimiento", "#FF8D27", "#FFD695", "#FFAE58"),
            ("damaged", "Herramientas\ndañadas", "#FF3658", "#F69AA5", "#ED687B"),
        ]

        for column, (key, text, start_color, end_color, border_color) in enumerate(
            card_configuration
        ):
            card = MetricCard(
                text=text,
                start_color=start_color,
                end_color=end_color,
                border_color=border_color,
                key=key,
            )
            card.clicked.connect(self.filter_tools_requested.emit)
            self.metric_cards[key] = card

            layout.addWidget(card, 0, column)
            layout.setColumnStretch(column, 1)

        return layout

    def create_middle_layout(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        layout.addWidget(self.create_status_section(), 3)
        layout.addWidget(self.create_calendar_section(), 2)

        return layout

    def create_status_section(self) -> QFrame:
        section = QFrame()
        section.setObjectName("dashboardSection")
        section.setMinimumHeight(260)

        layout = QVBoxLayout(section)
        layout.setContentsMargins(22, 16, 22, 16)
        layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        icon = QLabel("▣")
        icon.setObjectName("sectionIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedSize(28, 28)

        title = QLabel("Herramientas que requieren atención")
        title.setObjectName("sectionTitle")

        self.attention_count_label = QLabel("0")
        self.attention_count_label.setObjectName("badgeCount")
        self.attention_count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        header_layout.addWidget(icon)
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(self.attention_count_label)

        separator = QFrame()
        separator.setObjectName("separator")
        separator.setFrameShape(QFrame.Shape.HLine)

        self.empty_attention_label = QLabel(
            "No hay herramientas con calibración vencida o próxima a vencer."
        )
        self.empty_attention_label.setObjectName("emptyMessage")
        self.empty_attention_label.setWordWrap(True)
        self.empty_attention_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.attention_table = QTableWidget(0, 3)
        self.attention_table.setObjectName("attentionTable")
        self.attention_table.setHorizontalHeaderLabels(
            ["Herramienta", "Próxima calibración", "Estado"]
        )
        self.attention_table.verticalHeader().setVisible(False)
        self.attention_table.setShowGrid(False)
        self.attention_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.attention_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.attention_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.attention_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        att_header = self.attention_table.horizontalHeader()
        att_header.setFixedHeight(38)
        att_header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        att_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        att_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        att_header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.attention_table.setColumnWidth(1, 165)
        self.attention_table.setColumnWidth(2, 155)

        layout.addLayout(header_layout)
        layout.addWidget(separator)
        layout.addWidget(self.empty_attention_label, 1)
        layout.addWidget(self.attention_table, 1)

        return section

    def create_calendar_section(self) -> QFrame:
        section = QFrame()
        section.setObjectName("dashboardSection")
        section.setMinimumHeight(260)

        layout = QVBoxLayout(section)
        layout.setContentsMargins(12, 12, 12, 12)

        self.calendar = QCalendarWidget()
        self.calendar.setObjectName("dashboardCalendar")
        self.calendar.setGridVisible(False)
        self.calendar.setNavigationBarVisible(True)
        self.calendar.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader
        )
        self.calendar.setHorizontalHeaderFormat(
            QCalendarWidget.HorizontalHeaderFormat.ShortDayNames
        )
        self.calendar.setSelectedDate(QDate.currentDate())
        self.calendar.setMinimumDate(QDate(2020, 1, 1))
        self.calendar.setMaximumDate(QDate(2100, 12, 31))

        weekend_format = self.calendar.weekdayTextFormat(Qt.DayOfWeek.Saturday)
        weekend_format.setForeground(QColor("#5E54D9"))
        self.calendar.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend_format)
        self.calendar.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend_format)

        self.calendar.activated.connect(self._on_calendar_date_activated)

        layout.addWidget(self.calendar)

        return section

    def create_loans_section(self) -> QFrame:
        section = QFrame()
        section.setObjectName("dashboardSection")
        section.setMinimumHeight(270)

        layout = QVBoxLayout(section)
        layout.setContentsMargins(22, 16, 22, 18)
        layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        icon = QLabel("♧")
        icon.setObjectName("sectionIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedSize(28, 28)

        title = QLabel("Préstamos recientes")
        title.setObjectName("sectionTitle")

        lbl_from = QLabel("Desde:")
        lbl_from.setObjectName("dialogFieldLabel")

        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd/MM/yyyy")
        self.date_from.setDate(QDate.currentDate().addDays(-30))

        lbl_to = QLabel("Hasta:")
        lbl_to.setObjectName("dialogFieldLabel")

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("dd/MM/yyyy")
        self.date_to.setDate(QDate.currentDate())

        self.filter_btn = QPushButton("Filtrar")
        self.filter_btn.setObjectName("secondaryButton")
        self.filter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.filter_btn.clicked.connect(self.filter_recent_loans)

        header_layout.addWidget(icon)
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(lbl_from)
        header_layout.addWidget(self.date_from)
        header_layout.addWidget(lbl_to)
        header_layout.addWidget(self.date_to)
        header_layout.addWidget(self.filter_btn)

        separator = QFrame()
        separator.setObjectName("separator")
        separator.setFrameShape(QFrame.Shape.HLine)

        self.loans_table = QTableWidget(0, 5)
        self.loans_table.setObjectName("loansTable")
        self.loans_table.setHorizontalHeaderLabels(
            ["Empleado", "Herramienta", "Fecha", "Estado", "Acción"]
        )
        self.loans_table.verticalHeader().setVisible(False)
        self.loans_table.setShowGrid(False)
        self.loans_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.loans_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.loans_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.loans_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.loans_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.loans_table.setCursor(Qt.CursorShape.PointingHandCursor)
        self.loans_table.cellDoubleClicked.connect(self._on_loan_double_clicked)

        header = self.loans_table.horizontalHeader()
        header.setFixedHeight(38)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.loans_table.setColumnWidth(2, 120)
        self.loans_table.setColumnWidth(3, 125)
        self.loans_table.setColumnWidth(4, 115)

        layout.addLayout(header_layout)
        layout.addWidget(separator)
        layout.addWidget(self.loans_table, 1)

        return section

    def reload_dashboard(self) -> None:
        self.load_data()

    def load_data(self) -> None:
        try:
            if DashboardRepository is not None:
                metrics = DashboardRepository.get_metrics()
                upcoming_tools = DashboardRepository.get_upcoming_calibrations(
                    days_ahead=30,
                    limit=20,
                )
                self.all_recent_loans = DashboardRepository.get_recent_loans(limit=200)
            else:
                raw_metrics = ToolRepository.get_dashboard_metrics()
                metrics = {
                    "loaned": raw_metrics.get("loaned_tools", 0),
                    "available": raw_metrics.get("available_tools", 0),
                    "calibration": raw_metrics.get("calibration_tools", 0),
                    "maintenance": raw_metrics.get("maintenance_tools", 0),
                    "damaged": raw_metrics.get("damaged_tools", 0),
                }
                upcoming_tools = ToolRepository.get_calibration_alerts()
                self.all_recent_loans = LoanRepository.get_recent_loans(limit=200)

            for key, card in self.metric_cards.items():
                card.set_value(metrics.get(key, 0))

            self.load_attention_tools(upcoming_tools)
            self.highlight_calibration_dates(upcoming_tools)
            self.filter_recent_loans()
        except sqlite3.Error:
            pass

    def filter_recent_loans(self) -> None:
        from_qdate = self.date_from.date()
        to_qdate = self.date_to.date()

        if from_qdate > to_qdate:
            from_qdate, to_qdate = to_qdate, from_qdate

        from_str = from_qdate.toString("yyyy-MM-dd")
        to_str = to_qdate.addDays(1).toString("yyyy-MM-dd")

        filtered: list[dict] = []
        for loan in self.all_recent_loans:
            checkout = loan.get("checkout_at") or ""
            if checkout and not (from_str <= checkout[:10] < to_str):
                continue
            filtered.append(loan)

        self.recent_loans_data = filtered
        self.load_recent_loans(self.recent_loans_data)

    def load_attention_tools(self, tools: list[dict]) -> None:
        self.attention_count_label.setText(str(len(tools)))
        has_items = len(tools) > 0

        self.empty_attention_label.setVisible(not has_items)
        self.attention_table.setVisible(has_items)
        self.attention_table.setRowCount(0)

        if not has_items:
            return

        self.attention_table.setRowCount(len(tools))
        today = date.today()

        for row, tool in enumerate(tools):
            tool_label = f"{tool.get('name', '')} ({tool.get('serial_number', '')})"
            due_str = tool.get("next_calibration_date", "")
            formatted_due = self.format_date(due_str)

            days_left = self._days_until(due_str, today)
            if days_left is None:
                badge_text = "Sin fecha"
                bg_color, fg_color = "#E5E7EB", "#374151"
            elif days_left < 0:
                badge_text = f"Vencida ({abs(days_left)}d)"
                bg_color, fg_color = "#FEE2E2", "#B91C1C"
            elif days_left == 0:
                badge_text = "Vence hoy"
                bg_color, fg_color = "#FFEDD5", "#C2410C"
            else:
                badge_text = f"En {days_left} días"
                bg_color, fg_color = "#FEF3C7", "#B45309"

            tool_item = QTableWidgetItem(tool_label)
            due_item = QTableWidgetItem(formatted_due)
            due_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
            )

            self.attention_table.setItem(row, 0, tool_item)
            self.attention_table.setItem(row, 1, due_item)

            badge = QLabel(badge_text)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFixedHeight(26)
            badge.setStyleSheet(
                f"background-color: {bg_color}; color: {fg_color}; "
                "border-radius: 10px; padding: 2px 10px; "
                "font-size: 12px; font-weight: 700;"
            )

            container = QWidget()
            badge_layout = QHBoxLayout(container)
            badge_layout.setContentsMargins(6, 4, 6, 4)
            badge_layout.addWidget(badge)

            self.attention_table.setCellWidget(row, 2, container)
            self.attention_table.setRowHeight(row, 44)

    def highlight_calibration_dates(self, tools: list[dict]) -> None:
        default_format = QTextCharFormat()
        for old_date in self.highlighted_dates:
            self.calendar.setDateTextFormat(old_date, default_format)
        self.highlighted_dates.clear()

        grouped_by_date: dict[QDate, list[str]] = defaultdict(list)
        for tool in tools:
            raw_date = tool.get("next_calibration_date")
            qdate = self._to_qdate(raw_date)
            if qdate and qdate.isValid():
                grouped_by_date[qdate].append(
                    f"• {tool.get('name', '')} ({tool.get('serial_number', '')})"
                )

        today_qdate = QDate.currentDate()

        for qdate, tool_lines in grouped_by_date.items():
            fmt = QTextCharFormat()
            font = QFont()
            font.setBold(True)
            fmt.setFont(font)

            if qdate < today_qdate:
                fmt.setBackground(QColor("#FEE2E2"))
                fmt.setForeground(QColor("#B91C1C"))
                header = "Calibración vencida:"
            else:
                fmt.setBackground(QColor("#FEF3C7"))
                fmt.setForeground(QColor("#B45309"))
                header = "Calibración programada:"

            fmt.setToolTip(f"{header}\n" + "\n".join(tool_lines))
            self.calendar.setDateTextFormat(qdate, fmt)
            self.highlighted_dates.add(qdate)

    def load_recent_loans(self, loans: list[dict]) -> None:
        self.loans_table.setRowCount(0)
        self.loans_table.setRowCount(len(loans))

        for row, loan in enumerate(loans):
            employee_name = (
                loan.get("employee_name")
                or loan.get("employee_number")
                or ""
            )
            tool_name = f"{loan.get('tool_name', '')} ({loan.get('serial_number', '')})"
            checkout_date = self.format_date(loan.get("checkout_at", ""))
            is_active = bool(loan.get("is_active"))
            status = "Activo" if is_active else "Cerrado"

            date_item = QTableWidgetItem(checkout_date)
            date_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
            )

            self.loans_table.setItem(row, 0, QTableWidgetItem(employee_name))
            self.loans_table.setItem(row, 1, QTableWidgetItem(tool_name))
            self.loans_table.setItem(row, 2, date_item)

            status_label = QLabel(status)
            status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            status_label.setFixedHeight(26)
            status_label.setObjectName("activeStatus" if is_active else "closedStatus")

            status_container = QWidget()
            status_layout = QHBoxLayout(status_container)
            status_layout.setContentsMargins(8, 4, 8, 4)
            status_layout.addWidget(status_label)
            self.loans_table.setCellWidget(row, 3, status_container)

            if is_active and loan.get("id") is not None:
                return_btn = QPushButton("Devolver")
                return_btn.setObjectName("quickReturnButton")
                return_btn.setFixedHeight(28)
                return_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                serial_number = loan.get("serial_number", "")
                return_btn.clicked.connect(
                    lambda _, serial=serial_number: (
                        self.return_loan_requested.emit(serial)
                    )
                )

                btn_container = QWidget()
                btn_layout = QHBoxLayout(btn_container)
                btn_layout.setContentsMargins(8, 4, 8, 4)
                btn_layout.addWidget(return_btn)
                self.loans_table.setCellWidget(row, 4, btn_container)
            else:
                closed_item = QTableWidgetItem("—")
                closed_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
                )
                self.loans_table.setItem(row, 4, closed_item)

            self.loans_table.setRowHeight(row, 46)

    def _on_calendar_date_activated(self, selected_date: QDate) -> None:
        if selected_date in self.highlighted_dates:
            self.filter_tools_requested.emit("calibration")

    def _on_loan_double_clicked(self, row: int, _column: int) -> None:
        if 0 <= row < len(self.recent_loans_data):
            loan_id = self.recent_loans_data[row].get("id")
            if loan_id is not None:
                self.loan_selected.emit(loan_id)

    @staticmethod
    def format_date(date_text: str) -> str:
        try:
            date_value = datetime.fromisoformat(date_text)
            return date_value.strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            return date_text or ""

    @staticmethod
    def _days_until(date_text: str, reference: date) -> int | None:
        try:
            target = datetime.fromisoformat(date_text).date()
            return (target - reference).days
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _to_qdate(date_text: str | None) -> QDate | None:
        if not date_text:
            return None
        try:
            parsed = datetime.fromisoformat(date_text).date()
            return QDate(parsed.year, parsed.month, parsed.day)
        except ValueError:
            return None

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.load_data()