from PySide6.QtCore import QObject, Signal


class AppEvents(QObject):
    tools_changed = Signal()
    loans_changed = Signal()
    history_changed = Signal()
    dashboard_changed = Signal()


app_events = AppEvents()
