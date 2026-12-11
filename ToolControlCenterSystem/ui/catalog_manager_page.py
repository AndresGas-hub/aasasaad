from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from services.catalog_service import CatalogService


class CatalogManagerPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.selected_image_path = ""

        self.setObjectName("catalogManagerPage")
        self.setup_ui()
        self.load_catalog()

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        title = QLabel("Administración — Catálogo")
        title.setObjectName("pageTitle")

        description = QLabel(
            "Agrega o elimina herramientas del catálogo HTML. "
            "Los cambios se guardan directamente en catalog-data.js."
        )
        description.setObjectName("pageDescription")
        description.setWordWrap(True)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(18)

        form_frame = QFrame()
        form_frame.setObjectName("pageSection")
        form_frame.setFixedWidth(360)

        form_layout = QVBoxLayout(form_frame)
        form_layout.setContentsMargins(24, 20, 24, 24)
        form_layout.setSpacing(12)

        form_title = QLabel("Agregar herramienta")
        form_title.setObjectName("sectionTitle")

        name_label = QLabel("Nombre")
        name_label.setObjectName("dialogFieldLabel")

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText(
            "Nombre de la herramienta"
        )

        description_label = QLabel("Descripción")
        description_label.setObjectName("dialogFieldLabel")

        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText(
            "Descripción de la herramienta"
        )
        self.description_input.setFixedHeight(110)

        image_label = QLabel("Imagen")
        image_label.setObjectName("dialogFieldLabel")

        self.image_preview = QLabel("Sin imagen")
        self.image_preview.setObjectName("placeholderText")
        self.image_preview.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.image_preview.setFixedHeight(180)
        self.image_preview.setFrameShape(
            QFrame.Shape.StyledPanel
        )

        self.image_path_label = QLabel(
            "No se ha seleccionado una imagen"
        )
        self.image_path_label.setObjectName("placeholderText")
        self.image_path_label.setWordWrap(True)

        self.select_image_button = QPushButton(
            "Seleccionar imagen"
        )
        self.select_image_button.setObjectName(
            "secondaryButton"
        )
        self.select_image_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.select_image_button.clicked.connect(
            self.select_image
        )

        self.add_button = QPushButton(
            "Agregar al catálogo"
        )
        self.add_button.setObjectName("primaryButton")
        self.add_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.add_button.clicked.connect(
            self.add_tool
        )

        form_layout.addWidget(form_title)
        form_layout.addWidget(name_label)
        form_layout.addWidget(self.name_input)
        form_layout.addWidget(description_label)
        form_layout.addWidget(self.description_input)
        form_layout.addWidget(image_label)
        form_layout.addWidget(self.image_preview)
        form_layout.addWidget(self.image_path_label)
        form_layout.addWidget(self.select_image_button)
        form_layout.addStretch()
        form_layout.addWidget(self.add_button)

        table_frame = QFrame()
        table_frame.setObjectName("pageSection")

        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(24, 20, 24, 24)
        table_layout.setSpacing(14)

        table_header_layout = QHBoxLayout()

        table_title = QLabel("Herramientas del catálogo")
        table_title.setObjectName("sectionTitle")

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("dialogFieldLabel")

        self.delete_button = QPushButton(
            "Eliminar seleccionada"
        )
        self.delete_button.setObjectName("dangerButton")
        self.delete_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(
            self.delete_selected_tool
        )

        table_header_layout.addWidget(table_title)
        table_header_layout.addWidget(self.summary_label)
        table_header_layout.addStretch()
        table_header_layout.addWidget(self.delete_button)

        self.table = QTableWidget(0, 3)
        self.table.setObjectName("toolsTable")
        self.table.setHorizontalHeaderLabels(
            [
                "Nombre",
                "Descripción",
                "Imagen",
            ]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table.itemSelectionChanged.connect(
            self.update_delete_button
        )

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch,
        )
        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.Stretch,
        )

        table_layout.addLayout(table_header_layout)
        table_layout.addWidget(self.table)

        content_layout.addWidget(form_frame)
        content_layout.addWidget(table_frame, 1)

        main_layout.addWidget(title)
        main_layout.addWidget(description)
        main_layout.addLayout(content_layout, 1)

    def select_image(self) -> None:
        image_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de herramienta",
            "",
            (
                "Imágenes "
                "(*.png *.jpg *.jpeg *.webp *.jfif *.bmp)"
            ),
        )

        if not image_path:
            return

        self.selected_image_path = image_path
        self.image_path_label.setText(
            Path(image_path).name
        )

        pixmap = QPixmap(image_path)

        if pixmap.isNull():
            self.image_preview.setText(
                "No se pudo mostrar la imagen"
            )
            return

        preview = pixmap.scaled(
            self.image_preview.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.image_preview.setPixmap(preview)

    def load_catalog(self) -> None:
        try:
            tools = CatalogService.load_tools()

            self.table.setRowCount(0)

            for tool in tools:
                row_index = self.table.rowCount()
                self.table.insertRow(row_index)

                name_item = QTableWidgetItem(
                    tool.get("name", "")
                )
                description_item = QTableWidgetItem(
                    tool.get("description", "")
                )
                image_item = QTableWidgetItem(
                    tool.get("image", "")
                )

                self.table.setItem(
                    row_index,
                    0,
                    name_item,
                )
                self.table.setItem(
                    row_index,
                    1,
                    description_item,
                )
                self.table.setItem(
                    row_index,
                    2,
                    image_item,
                )

            self.summary_label.setText(
                f"Total: {len(tools)}"
            )
            self.delete_button.setEnabled(False)

        except Exception as error:
            self.table.setRowCount(0)
            self.summary_label.setText("")

            QMessageBox.critical(
                self,
                "Error al cargar catálogo",
                f"No se pudo leer el catálogo:\n\n{error}",
            )

    def add_tool(self) -> None:
        name = self.name_input.text().strip()
        description = (
            self.description_input.toPlainText().strip()
        )

        try:
            CatalogService.add_tool(
                name=name,
                description=description,
                source_image_path=self.selected_image_path,
            )

            QMessageBox.information(
                self,
                "Herramienta agregada",
                "La herramienta se agregó correctamente "
                "al catálogo.",
            )

            self.clear_form()
            self.load_catalog()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Error al agregar",
                f"No se pudo agregar la herramienta:\n\n{error}",
            )

    def delete_selected_tool(self) -> None:
        selected_row = self.table.currentRow()

        if selected_row < 0:
            return

        name_item = self.table.item(selected_row, 0)
        tool_name = (
            name_item.text()
            if name_item is not None
            else "la herramienta"
        )

        confirmation = QMessageBox.question(
            self,
            "Eliminar herramienta",
            (
                f"¿Deseas eliminar '{tool_name}' "
                "del catálogo?"
            ),
            (
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
            ),
            QMessageBox.StandardButton.No,
        )

        if confirmation != QMessageBox.StandardButton.Yes:
            return

        try:
            CatalogService.delete_tool(selected_row)

            QMessageBox.information(
                self,
                "Herramienta eliminada",
                "La herramienta fue eliminada "
                "correctamente del catálogo.",
            )

            self.load_catalog()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Error al eliminar",
                f"No se pudo eliminar la herramienta:\n\n{error}",
            )

    def update_delete_button(self) -> None:
        self.delete_button.setEnabled(
            self.table.currentRow() >= 0
        )

    def clear_form(self) -> None:
        self.name_input.clear()
        self.description_input.clear()

        self.selected_image_path = ""
        self.image_path_label.setText(
            "No se ha seleccionado una imagen"
        )

        self.image_preview.clear()
        self.image_preview.setText("Sin imagen")