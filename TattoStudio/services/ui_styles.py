from pathlib import Path


DARK_THEME = {
    "BG": "#101827",
    "PANEL": "#182438",
    "TABLE_BG": "#142033",
    "BORDER": "#26364d",
    "BLUE": "#2563b9",
    "BLUE_HOVER": "#347bd5",
    "WHITE": "#F1F5F9",
    "MUTED": "#94A3B8",
    "GREEN": "#2F9E72",
    "RED": "#A83F4B",
    "RED_HOVER": "#C34C59",
    "INPUT_BG": "#142033",
    "SELECTED": "#24466f",
    "TABLE_ALT": "#182438",
    "HEADER_BG": "#1f2e47",
    "SCROLLBAR_BG": "#101827",
    "SCROLLBAR_HANDLE": "#3b4f6b",
    "CARD_BG": "#182438",
    "BORDER_FOCUS": "#398BFF",
    "LINK": "#80B6FF",
    "CHART_BG": "#182438",

    "background": "#101827",
    "card_bg": "#182438",
    "card_border": "#26364d",
    "text_primary": "#F1F5F9",
    "text_muted": "#94A3B8",
    "button_primary": "#2563b9",
    "button_primary_hover": "#347bd5",
    "button_danger": "#A83F4B",
    "button_danger_hover": "#C34C59",
    "input_bg": "#142033",
    "input_border": "#26364d",
    "table_bg": "#142033",
    "table_border": "#26364d",
    "table_alt_row": "#182438",
    "table_selected": "#24466f",
    "table_header_bg": "#1f2e47"
}


LIGHT_THEME = {
    "BG": "#F4F6F9",
    "PANEL": "#FFFFFF",
    "TABLE_BG": "#FFFFFF",
    "BORDER": "#D4DCE8",
    "BLUE": "#2563B9",
    "BLUE_HOVER": "#347BD5",
    "WHITE": "#152238",
    "MUTED": "#607289",
    "GREEN": "#23845F",
    "RED": "#C43F50",
    "RED_HOVER": "#DC495B",
    "INPUT_BG": "#FFFFFF",
    "SELECTED": "#DCE9FB",
    "TABLE_ALT": "#F9FAFC",
    "HEADER_BG": "#EBF0F7",
    "SCROLLBAR_BG": "#EEF2F7",
    "SCROLLBAR_HANDLE": "#BAC7D5",
    "CARD_BG": "#FFFFFF",
    "BORDER_FOCUS": "#2563B9",
    "LINK": "#2563B9",
    "CHART_BG": "#FFFFFF",

    "background": "#F4F6F9",
    "card_bg": "#FFFFFF",
    "card_border": "#D4DCE8",
    "text_primary": "#152238",
    "text_muted": "#607289",
    "button_primary": "#2563B9",
    "button_primary_hover": "#347BD5",
    "button_danger": "#C43F50",
    "button_danger_hover": "#DC495B",
    "input_bg": "#FFFFFF",
    "input_border": "#D4DCE8",
    "table_bg": "#FFFFFF",
    "table_border": "#D4DCE8",
    "table_alt_row": "#F9FAFC",
    "table_selected": "#DCE9FB",
    "table_header_bg": "#EBF0F7"
}


FONT_SCALES = {
    "small": {
        "base": 12,
        "title": 22,
        "subtitle": 14,
        "h1": 20,
        "h2": 16,
        "control": 12,
        "button": 12,
        "table": 12,
        "status": 11,
        "padding": 7
    },
    "normal": {
        "base": 14,
        "title": 26,
        "subtitle": 16,
        "h1": 23,
        "h2": 18,
        "control": 13,
        "button": 13,
        "table": 13,
        "status": 12,
        "padding": 9
    },
    "large": {
        "base": 16,
        "title": 30,
        "subtitle": 18,
        "h1": 26,
        "h2": 21,
        "control": 15,
        "button": 15,
        "table": 15,
        "status": 14,
        "padding": 11
    }
}


FONT_MULTIPLIERS = {
    "small": 0.88,
    "normal": 1.0,
    "large": 1.15
}

def normalize_theme(theme="dark"):
    """Нормализует название темы."""
    if isinstance(theme, str):
        theme = theme.lower().strip()

    return theme if theme in ("dark", "light") else "dark"


def normalize_font_size(font_size="normal"):
    """Нормализует размер шрифта."""
    if isinstance(font_size, str):
        font_size = font_size.lower().strip()

    return font_size if font_size in FONT_SCALES else "normal"


def get_theme(theme="dark"):
    """Возвращает цветовую палитру выбранной темы."""
    theme = normalize_theme(theme)

    if theme == "light":
        return LIGHT_THEME.copy()

    return DARK_THEME.copy()


def get_font_scale(font_size="normal"):
    """Возвращает размеры шрифтов и отступов."""
    font_size = normalize_font_size(font_size)

    return FONT_SCALES[font_size].copy()


def get_app_stylesheet(theme="dark", font_size="normal"):
    """
    Генерирует базовый стиль приложения
    для выбранной темы и размера шрифта.
    """
    theme = normalize_theme(theme)
    font_size = normalize_font_size(font_size)

    c = get_theme(theme)
    s = get_font_scale(font_size)

    return f"""
        QWidget {{
            background-color: {c["BG"]};
            color: {c["WHITE"]};
            font-family: Arial, "Segoe UI", sans-serif;
            font-size: {s["base"]}px;
        }}

        QScrollBar:vertical {{
            background: {c["SCROLLBAR_BG"]};
            width: 9px;
            margin: 0;
            border-radius: 4px;
        }}

        QScrollBar::handle:vertical {{
            background: {c["SCROLLBAR_HANDLE"]};
            border-radius: 4px;
            min-height: 25px;
        }}

        QScrollBar::handle:vertical:hover {{
            background: {c["BLUE"]};
        }}

        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{
            height: 0;
        }}

        QScrollBar:horizontal {{
            background: {c["SCROLLBAR_BG"]};
            height: 9px;
            margin: 0;
            border-radius: 4px;
        }}

        QScrollBar::handle:horizontal {{
            background: {c["SCROLLBAR_HANDLE"]};
            border-radius: 4px;
            min-width: 25px;
        }}

        QScrollBar::handle:horizontal:hover {{
            background: {c["BLUE"]};
        }}

        QScrollBar::add-line:horizontal,
        QScrollBar::sub-line:horizontal {{
            width: 0;
        }}

        QToolTip {{
            background-color: {c["PANEL"]};
            color: {c["WHITE"]};
            border: 1px solid {c["BORDER"]};
            padding: 5px 8px;
            border-radius: 5px;
            font-size: {max(9, s["base"] - 1)}px;
        }}
    """


DROPDOWN_BUTTON_WIDTH = 26


def get_dropdown_stylesheet(colors):
    """Style only controls with a list or calendar popup."""
    return f"""
        QComboBox, QDateTimeEdit[calendarPopup="true"] {{
            padding-right: {DROPDOWN_BUTTON_WIDTH + 4}px;
        }}
        QComboBox::drop-down, QDateTimeEdit[calendarPopup="true"]::drop-down {{
            subcontrol-origin: border;
            subcontrol-position: top right;
            width: {DROPDOWN_BUTTON_WIDTH}px;
            margin: 1px;
            border: none;
            border-left: 1px solid {colors["BORDER"]};
            border-top-right-radius: 5px;
            border-bottom-right-radius: 5px;
            background: {colors["INPUT_BG"]};
        }}
        QComboBox::drop-down:hover, QDateTimeEdit[calendarPopup="true"]::drop-down:hover {{
            background: {colors["SELECTED"]};
        }}
        QComboBox::down-arrow, QDateTimeEdit[calendarPopup="true"]::down-arrow {{
            image: none;
            width: 0px;
            height: 0px;
        }}
        QDateTimeEdit[calendarPopup="false"]::up-button,
        QDateTimeEdit[calendarPopup="false"]::down-button {{
            border: none;
            width: 0px;
            height: 0px;
        }}
    """


def get_controls_stylesheet(colors, scale):
    """Shared control surfaces, leaving section containers and layout intact."""
    c, s = colors, scale
    check = (Path(__file__).resolve().parents[1] / "resources" / "icons" / "check.svg").as_posix()
    return f"""
        QLabel {{ background: transparent; border: none; font-size: {s["base"]}px; }}
        QCheckBox {{ color: {c['WHITE']}; background: transparent; border: none; spacing: 8px; font-size: {s["control"]}px; }}
        QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px;
            border: 1px solid {c["MUTED"]}; background: {c["INPUT_BG"]}; }}
        QCheckBox::indicator:checked {{ background: {c["BLUE"]}; border-color: {c["BLUE"]}; image: url("{check}"); }}
        QCheckBox:disabled {{ color: {c["MUTED"]}; }}
        QCheckBox::indicator:disabled {{ background: {c["HEADER_BG"]}; border-color: {c["BORDER"]}; }}
        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QAbstractSpinBox {{
            background: {c['INPUT_BG']}; color: {c['WHITE']};
            border: 1px solid {c['BORDER']}; border-radius: 6px;
            padding: 7px 9px; selection-background-color: {c['SELECTED']};
            selection-color: {c['WHITE']}; font-size: {s['control']}px;
        }}
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QAbstractSpinBox:focus {{ border-color: {c['BLUE']}; }}
        QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ border: none; background: transparent; width: 18px; }}
        QComboBox QAbstractItemView {{ background: {c['PANEL']}; color: {c['WHITE']};
            selection-background-color: {c['SELECTED']}; selection-color: {c['WHITE']}; }}
        QCalendarWidget QWidget {{ background: {c['PANEL']}; color: {c['WHITE']}; }}
        QCalendarWidget QToolButton {{ color: {c['WHITE']}; background: {c['PANEL']}; }}
        QCalendarWidget QAbstractItemView {{ alternate-background-color: {c['HEADER_BG']}; background: {c['PANEL']}; color: {c['WHITE']};
            selection-background-color: {c['BLUE']}; selection-color: white; }}
        QPushButton {{ background: {c['PANEL']}; color: {c['WHITE']};
            border: 1px solid {c['BORDER']}; border-radius: 6px;
            padding: 8px 12px; font-size: {s['button']}px; }}
        QPushButton:hover {{ background: {c['SELECTED']}; }}
        QPushButton:disabled {{ color: {c['MUTED']}; }}
        QTableWidget {{ background: {c['TABLE_BG']}; alternate-background-color: {c['TABLE_ALT']};
            color: {c['WHITE']}; gridline-color: {c['BORDER']};
            selection-background-color: {c['SELECTED']}; selection-color: {c['WHITE']}; }}
        QHeaderView::section {{ background: {c['HEADER_BG']}; color: {c['MUTED']};
            border: none; border-bottom: 1px solid {c['BORDER']}; padding: 9px; }}
        QTableCornerButton::section {{ background: {c['HEADER_BG']}; border: none; }}
        QScrollArea {{ border: none; background: {c['BG']}; }}
        QScrollBar:vertical {{ background: {c['SCROLLBAR_BG']}; width: 9px; border: none; }}
        QScrollBar::handle:vertical {{ background: {c['SCROLLBAR_HANDLE']}; min-height: 25px; border-radius: 4px; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QToolTip {{ background: {c['PANEL']}; color: {c['WHITE']}; border: 1px solid {c['BORDER']}; padding: 5px; }}
    """ + get_dropdown_stylesheet(c)
