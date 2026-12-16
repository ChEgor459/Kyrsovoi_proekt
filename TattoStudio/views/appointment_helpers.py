from services.ui_styles import get_dropdown_stylesheet
from PySide6.QtCore import QLocale


def get_appointments_style(c, s):
    return f"""
        QWidget {{
            background-color: {c["BG"]};
            color: {c["WHITE"]};
            font-family: Arial, "Segoe UI", sans-serif;
            font-size: {s["base"]}px;
        }}

        QLabel {{
            background: transparent;
            border: none;
        }}

        QFrame#section {{
            background-color: {c["PANEL"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 12px;
        }}

        QLabel#heading {{
            font-size: {s["title"]}px;
            font-weight: bold;
            color: {c["WHITE"]};
        }}

        QLabel#muted {{
            color: {c["MUTED"]};
            font-size: {s["base"]}px;
        }}

        QLineEdit, QComboBox, QDateEdit, QDateTimeEdit, QTextEdit {{
            background-color: {c["INPUT_BG"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 7px;
            padding: {s["padding"]}px;
            font-size: {s["control"]}px;
        }}

        QLineEdit:focus, QComboBox:focus,
        QDateEdit:focus, QDateTimeEdit:focus,
        QTextEdit:focus {{
            border: 1px solid {c["BORDER_FOCUS"]};
        }}

        QComboBox QAbstractItemView {{
            background-color: {c["PANEL"]};
            color: {c["WHITE"]};
            selection-background-color: {c["BLUE"]};
            border: 1px solid {c["BORDER"]};
            outline: none;
        }}

        QPushButton {{
            background-color: {c["TABLE_BG"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 7px;
            padding: {s["padding"]}px 16px;
            font-size: {s["button"]}px;
            font-weight: bold;
            font-family: Arial, "Segoe UI", sans-serif;
        }}

        QPushButton:hover {{
            border: 1px solid {c["BLUE"]};
        }}

        QPushButton#primary, QPushButton#primaryButton {{
            background-color: {c["BLUE"]};
            color: white;
            border: none;
        }}

        QPushButton#primary:hover, QPushButton#primaryButton:hover {{
            background-color: {c["BLUE_HOVER"]};
        }}

        QPushButton#danger, QPushButton#dangerButton {{
            background-color: {c["RED"]};
            color: white;
            border: none;
        }}

        QPushButton#danger:hover, QPushButton#dangerButton:hover {{
            background-color: {c["RED_HOVER"]};
        }}

        QTableWidget {{
            background-color: {c["TABLE_BG"]};
            alternate-background-color: {c["TABLE_ALT"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 8px;
            gridline-color: {c["BORDER"]};
            selection-background-color: {c["SELECTED"]};
            selection-color: {c["WHITE"]};
            font-size: {s["table"]}px;
        }}

        QHeaderView::section {{
            background-color: {c["HEADER_BG"]};
            color: {c["MUTED"]};
            border: none;
            border-bottom: 1px solid {c["BORDER"]};
            padding: {s["padding"]}px;
            font-weight: bold;
            font-size: {s["table"]}px;
        }}

        QCalendarWidget {{
            background-color: {c["PANEL"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 8px;
        }}

        QCalendarWidget QWidget#qt_calendar_navigationbar {{
            background-color: {c["HEADER_BG"]};
            border-bottom: 1px solid {c["BORDER"]};
        }}

        QCalendarWidget QToolButton {{
            background-color: transparent;
            color: {c["WHITE"]};
            font-weight: bold;
            padding: 4px;
            border: none;
            border-radius: 5px;
        }}

        QCalendarWidget QToolButton:hover {{
            background-color: {c["SELECTED"]};
        }}

        QCalendarWidget QMenu {{
            background-color: {c["PANEL"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
        }}

        QCalendarWidget QSpinBox {{
            background-color: {c["INPUT_BG"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 4px;
        }}

        QCalendarWidget QAbstractItemView:enabled {{
            alternate-background-color: {c["HEADER_BG"]};
            background-color: {c["PANEL"]};
            color: {c["WHITE"]};
            selection-background-color: {c["BLUE"]};
            selection-color: white;
        }}

        QCalendarWidget QAbstractItemView:disabled {{
            color: {c["MUTED"]};
        }}

        QScrollBar:vertical {{
            background: {c["SCROLLBAR_BG"]};
            width: 8px;
        }}

        QScrollBar::handle:vertical {{
            background: {c["SCROLLBAR_HANDLE"]};
            border-radius: 4px;
        }}

        QScrollBar::handle:vertical:hover {{
            background: {c["BLUE"]};
        }}
    """ + get_dropdown_stylesheet(c)


def get_calendar_locale(language):
    """Возвращает локаль календаря в зависимости от языка приложения."""
    if language == "en":
        return QLocale("en_US")

    return QLocale("ru_RU")


def get_date_display_format(language):
    """Формат даты для полей ввода."""
    if language == "en":
        return "MM/dd/yyyy"

    return "dd.MM.yyyy"


def get_datetime_display_format(language):
    """Формат даты и времени для полей ввода."""
    if language == "en":
        return "MM/dd/yyyy HH:mm"

    return "dd.MM.yyyy HH:mm"
