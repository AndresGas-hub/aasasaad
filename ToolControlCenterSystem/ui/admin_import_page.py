from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.employee_importer import EmployeeImporterService
from ui.app_events import app_events


class AdminImportPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.selected_file_path: str = ""
        self.preview_data: list[dict] = []

        self.setObjectName("adminImportPage")
        self.setup_ui()

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        # Encabezado de página
        title = QLabel("Administración — Importar Empleados")
        title.setObjectName("pageTitle")

        description = QLabel(
            "Carga masiva de empleados desde la hoja 'Budget List'. "
            "Se aplicará limpieza de datos, validación de columnas, "
            "previsualización y generación de respaldo CSV antes de actualizar."
        )
        description.setObjectName("pageDescription")
        description.setWordWrap(True)

        # Contenedor principal
        content = QFrame()
        content.setObjectName("pageSection")

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 24)
        content_layout.setSpacing(16)

        # Barra de controles y selección de archivos
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(12)

        self.select_file_btn = QPushButton("📁 Seleccionar Excel (.xlsx)")
        self.select_file_btn.setObjectName("secondaryButton")
        self.select_file_btn.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.select_file_btn.clicked.connect(self.select_file)

        self.file_label = QLabel(
            "No se ha seleccionado ningún archivo"
        )
        self.file_label.setObjectName("placeholderText")

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("dialogFieldLabel")

        self.import_btn = QPushButton("🚀 Limpiar e Importar")
        self.import_btn.setObjectName("primaryButton")
        self.import_btn.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.import_btn.setEnabled(False)
        self.import_btn.clicked.connect(self.execute_import)

        controls_layout.addWidget(self.select_file_btn)
        controls_layout.addWidget(self.file_label)
        controls_layout.addWidget(self.summary_label)
        controls_layout.addStretch()
        controls_layout.addWidget(self.import_btn)

        separator = QFrame()
        separator.setObjectName("separator")
        separator.setFrameShape(QFrame.Shape.HLine)

        # Tabla de previsualización
        self.table = QTableWidget(0, 7)
        self.table.setObjectName("toolsTable")
        self.table.setHorizontalHeaderLabels(
            [
                "N° Empleado",
                "Nombre Completo",
                "Puesto",
                "Departamento",
                "Área",
                "Supervisor",
                "Correo",
            ]
        )

        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(False)
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        header = self.table.horizontalHeader()

        for column in range(7):
            header.setSectionResizeMode(
                column,
                QHeaderView.ResizeMode.Stretch,
            )

        content_layout.addLayout(controls_layout)
        content_layout.addWidget(separator)
        content_layout.addWidget(self.table, 1)

        main_layout.addWidget(title)
        main_layout.addWidget(description)
        main_layout.addSpacing(10)
        main_layout.addWidget(content, 1)

    def select_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo de Excel con empleados",
            "",
            "Archivos de Excel (*.xlsx *.xlsm)",
        )

        if not file_path:
            return

        self.selected_file_path = file_path

        filename = Path(file_path).name
        self.file_label.setText(f"Archivo: {filename}")

        self.load_preview_data()

    def load_preview_data(self) -> None:
        """
        Lee y valida el archivo Excel, después llena la tabla
        de previsualización.
        """
        try:
            self.import_btn.setEnabled(False)
            self.table.setRowCount(0)
            self.summary_label.setText("Validando archivo...")

            dataframe = EmployeeImporterService.read_excel_file(
                self.selected_file_path
            )

            valid_count = 0
            invalid_count = 0

            for _, row in dataframe.iterrows():
                row_index = self.table.rowCount()
                self.table.insertRow(row_index)

                employee_number = self.clean_preview_value(
                    row.get("employee_number", "")
                )
                full_name = self.clean_preview_value(
                    row.get("full_name", "")
                )
                position = self.clean_preview_value(
                    row.get("position", "")
                )
                department = self.clean_preview_value(
                    row.get("department", "")
                )
                area = self.clean_preview_value(
                    row.get("area", "")
                )
                leader = self.clean_preview_value(
                    row.get("leader", "")
                )
                email = self.clean_preview_value(
                    row.get("email", "")
                )

                # Los campos indispensables son número y nombre.
                is_valid = bool(employee_number and full_name)

                if is_valid:
                    valid_count += 1
                    background_color = QColor("#ECFDF5")
                else:
                    invalid_count += 1
                    background_color = QColor("#FEF2F2")

                columns = [
                    employee_number,
                    full_name,
                    position,
                    department,
                    area,
                    leader,
                    email,
                ]

                for column_index, text_value in enumerate(columns):
                    item = QTableWidgetItem(text_value)
                    item.setBackground(background_color)
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )

                    self.table.setItem(
                        row_index,
                        column_index,
                        item,
                    )

            total = valid_count + invalid_count

            self.summary_label.setText(
                f"📊 <b>Total:</b> {total} | "
                f"<font color='#10B981'>"
                f"<b>Válidos:</b> {valid_count}"
                f"</font> | "
                f"<font color='#EF4444'>"
                f"<b>Observaciones:</b> {invalid_count}"
                f"</font>"
            )

            self.import_btn.setEnabled(valid_count > 0)

            if total == 0:
                QMessageBox.warning(
                    self,
                    "Archivo sin registros",
                    "La hoja 'Budget List' no contiene empleados "
                    "para previsualizar.",
                )

        except Exception as error:
            self.reset_preview()

            QMessageBox.critical(
                self,
                "Error al previsualizar",
                f"No se pudo leer o validar el archivo seleccionado:\n\n"
                f"{error}",
            )

    def execute_import(self) -> None:
        if not self.selected_file_path:
            return

        self.import_btn.setEnabled(False)
        self.select_file_btn.setEnabled(False)

        try:
            inserted, updated = (
                EmployeeImporterService.process_and_import(
                    self.selected_file_path
                )
            )

            # Refrescar los componentes globales.
            app_events.dashboard_changed.emit()

            QMessageBox.information(
                self,
                "Importación exitosa",
                f"Proceso finalizado correctamente.\n\n"
                f"• Empleados registrados: {inserted}\n"
                f"• Empleados actualizados: {updated}\n\n"
                f"Se guardó una copia limpia en formato CSV.",
            )

            self.selected_file_path = ""
            self.file_label.setText(
                "No se ha seleccionado ningún archivo"
            )
            self.reset_preview()

        except Exception as error:
            self.import_btn.setEnabled(True)

            QMessageBox.critical(
                self,
                "Error de importación",
                f"Ocurrió un error al procesar el archivo:\n\n"
                f"{error}",
            )

        finally:
            self.select_file_btn.setEnabled(True)

    def reset_preview(self) -> None:
        """Limpia la tabla y los indicadores de previsualización."""
        self.table.setRowCount(0)
        self.summary_label.setText("")
        self.import_btn.setEnabled(False)

    @staticmethod
    def clean_preview_value(value: object) -> str:
        """Convierte un valor del DataFrame en texto visible."""
        if value is None:
            return ""

        text_value = str(value).strip()

        if text_value.lower() == "nan":
            return ""

        return text_value