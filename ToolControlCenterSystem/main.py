import sys

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QMessageBox,
)

from config.settings import APP_NAME, DATABASE_PATH, DATA_DIR, FONT_PATH, FONTS_DIR
from database.schema import initialize_database
from ui.dialogs.login_dialog import LoginDialog
from ui.main_window import MainWindow


def load_application_font(app: QApplication) -> None:
    QFontDatabase.addApplicationFont(
        str(FONTS_DIR / "InstrumentSans-Regular.ttf")
    )

    QFontDatabase.addApplicationFont(
        str(FONTS_DIR / "InstrumentSans-SemiBold.ttf")
    )

    QFontDatabase.addApplicationFont(
        str(FONTS_DIR / "InstrumentSans-Bold.ttf")
    )

    font_id = QFontDatabase.addApplicationFont(
        str(FONT_PATH)
    )

    if font_id == -1:
        app.setFont(QFont("Segoe UI", 11))
        return

    families = QFontDatabase.applicationFontFamilies(
        font_id
    )



    app.setFont(
        QFont(families[0], 11)
    )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    load_application_font(app)

    with open(
        "ui/styles/app.qss",
        "r",
        encoding="utf-8"
    ) as file:
        app.setStyleSheet(file.read())

    try:
        initialize_database()
    except Exception as error:
        print(type(error))
        print(error)
        raise

    # Diálogo de Inicio de Sesión
    login = LoginDialog()
    if login.exec() == QDialog.DialogCode.Accepted:
        user_info = login.current_user
        window = MainWindow(current_user=user_info)
        window.show()
        return app.exec()

    return 0


if __name__ == "__main__":
    sys.exit(main())