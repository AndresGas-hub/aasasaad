from pathlib import Path
import sys


APP_NAME = "Tool Control Center"


def get_application_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent.parent


def get_resource_path(relative_path: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative_path

    return Path(__file__).resolve().parent.parent / relative_path


BASE_DIR = get_application_directory()
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "toolloan.db"

FONTS_DIR = get_resource_path("assets/fonts")

FONT_PATH = FONTS_DIR / "InstrumentSans-Regular.ttf"
