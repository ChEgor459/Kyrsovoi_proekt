from services.ui_styles import get_dropdown_stylesheet
from datetime import datetime


PROJECT_STATUSES = {
    "Новый": "New",
    "В работе": "In progress",
    "Завершён": "Completed",
    "Завершен": "Completed",
    "Отменён": "Cancelled",
    "Отменен": "Cancelled"
}


APPOINTMENT_STATUSES = {
    "Запланирована": "Planned",
    "Подтверждена": "Confirmed",
    "Завершена": "Completed",
    "Отменена": "Cancelled"
}


PAYMENT_METHODS = {
    "Наличные": "Cash",
    "Банковская карта": "Bank card",
    "Перевод": "Bank transfer",
    "Другое": "Other"
}


SESSION_STATUSES = {
    "Запланирован": "Planned",
    "В работе": "In progress",
    "Завершён": "Completed",
    "Отменён": "Cancelled",
}

def translate_value(value, translations, language):
    """Переводит значение для отображения, не меняя значение в БД."""
    if value is None:
        return "—"

    value = str(value)

    if language != "en":
        return value

    return translations.get(value, value)


def format_money(value, language="ru"):
    """Форматирует денежную сумму в зависимости от языка интерфейса."""
    try:
        amount = float(value or 0)
    except (TypeError, ValueError):
        amount = 0

    formatted = f"{amount:,.2f}".replace(",", " ")

    if language == "en":
        return f"{formatted} RUB"

    return formatted.replace(".", ",") + " ₽"


def get_date_format(language="ru", include_time=True):
    if language == "en":
        return "MM/dd/yyyy HH:mm" if include_time else "MM/dd/yyyy"

    return "dd.MM.yyyy HH:mm" if include_time else "dd.MM.yyyy"


def format_date(value, language="ru", include_time=True):
    if not value:
        return "—"

    if isinstance(value, str):
        for date_format in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%d.%m.%Y %H:%M",
            "%d.%m.%Y"
        ):
            try:
                value = datetime.strptime(value, date_format)
                break
            except ValueError:
                continue

    if not hasattr(value, "strftime"):
        return str(value)

    if language == "en":
        pattern = "%m/%d/%Y %H:%M" if include_time else "%m/%d/%Y"
    else:
        pattern = "%d.%m.%Y %H:%M" if include_time else "%d.%m.%Y"

    return value.strftime(pattern)


def get_card_dialog_style(c, s):
    return f"""
        QDialog {{
            background-color: transparent;
        }}
        QWidget {{
            color: {c["WHITE"]};
            font-family: Arial, Segoe UI, sans-serif;
            font-size: {s["base"]}px;
        }}
        QFrame#container, QFrame#dialogContainer {{
            background-color: {c["BG"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 14px;
        }}
        QFrame#section {{
            background-color: {c["PANEL"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 10px;
        }}
        QLabel {{
            color: {c["WHITE"]};
            border: none;
            background-color: transparent;
        }}
        QLabel#title {{
            font-size: {s["title"] - 3}px;
            font-weight: bold;
            color: {c["WHITE"]};
        }}
        QLabel#sectionTitle {{
            font-size: {s["h2"]}px;
            font-weight: bold;
            color: {c["BLUE_HOVER"] if c["BG"] != "#FFFFFF" else c["BLUE"]};
        }}
        QLabel#fieldLabel {{
            color: {c["MUTED"]};
            font-size: {s["base"] - 1}px;
        }}
        QLabel#fieldValue {{
            color: {c["WHITE"]};
            font-size: {s["base"]}px;
            font-weight: 500;
        }}
        QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox, QSpinBox, QDateTimeEdit {{
            background-color: {c["INPUT_BG"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 7px;
            padding: {s["padding"]}px;
            font-size: {s["control"]}px;
        }}
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus, QDateTimeEdit:focus {{
            border: 1px solid {c["BORDER_FOCUS"]};
        }}
        QComboBox QAbstractItemView {{
            background-color: {c["PANEL"]};
            color: {c["WHITE"]};
            selection-background-color: {c["BLUE"]};
            border: 1px solid {c["BORDER"]};
        }}
        QPushButton {{
            background-color: {c["PANEL"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 7px;
            padding: {s["padding"]}px 16px;
            font-size: {s["button"]}px;
            font-weight: bold;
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
        QTabWidget::pane {{
            background-color: {c["PANEL"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 9px;
        }}
        QTabBar::tab {{
            background-color: {c["PANEL"]};
            color: {c["MUTED"]};
            padding: 10px 18px;
            margin-right: 4px;
            border-top-left-radius: 7px;
            border-top-right-radius: 7px;
            font-size: {s["control"]}px;
            font-weight: bold;
        }}
        QTabBar::tab:selected {{
            background-color: {c["BLUE"]};
            color: white;
        }}
        QTabBar::tab:hover:!selected {{
            background-color: {c["SELECTED"]};
            color: {c["WHITE"]};
        }}
        QTableWidget {{
            background-color: {c["TABLE_BG"]};
            alternate-background-color: {c["TABLE_ALT"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            border-radius: 7px;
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
        QTableWidget::item {{
            padding: {s["padding"]}px;
        }}
        QScrollBar:vertical {{
            background: {c["SCROLLBAR_BG"]};
            width: 8px;
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background: {c["SCROLLBAR_HANDLE"]};
            border-radius: 4px;
            min-height: 25px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {c["BLUE"]};
        }}
    """ + get_dropdown_stylesheet(c)
