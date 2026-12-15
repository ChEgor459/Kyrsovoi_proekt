from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QDialog
from PySide6.QtCore import Qt
from services.ui_service import get_controls_stylesheet, get_theme, get_font_scale, tr
from services.ui_service import get_controls_stylesheet, get_theme, get_font_scale
from services.ui_service import get_theme


class ExitDialog(QDialog):

    def __init__(
        self,
        language="ru",
        colors=None,
        font_size="normal",
        parent=None
    ):
        super().__init__(parent)

        self.language = language
        self.colors = colors or get_theme("dark")
        self.scale = get_font_scale(font_size)

        c = self.colors
        s = self.scale

        self.setWindowTitle(tr(language, "exit"))
        self.setFixedSize(430, 260)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 18px;
            }}

            QLabel {{
                color: {c["WHITE"]};
                font-family: Arial, Segoe UI, sans-serif;
            }}

            QLabel#icon {{
                background-color: {c["RED"]};
                color: white;
                border-radius: 25px;
                font-size: {s["h1"]}px;
                font-weight: bold;
            }}

            QLabel#title {{
                font-size: {s["title"]}px;
                font-weight: bold;
            }}

            QLabel#description {{
                color: {c["MUTED"]};
                font-size: {s["base"]}px;
            }}

            QPushButton {{
                border: none;
                border-radius: 9px;
                padding: 12px 20px;
                font-size: {s["button"]}px;
                font-weight: bold;
            }}

            QPushButton#cancelButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
            }}

            QPushButton#cancelButton:hover {{
                background-color: {c["SELECTED"]};
            }}

            QPushButton#exitButton {{
                background-color: {c["RED"]};
                color: white;
            }}

            QPushButton#exitButton:hover {{
                background-color: {c["RED_HOVER"]};
            }}
        """)
        self.setStyleSheet(self.styleSheet() + get_controls_stylesheet(c, s))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 25, 28, 25)
        layout.setSpacing(12)

        icon = QLabel("!")
        icon.setObjectName("icon")
        icon.setFixedSize(50, 50)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon, alignment=Qt.AlignmentFlag.AlignCenter)

        title_text = (
            "Завершить работу?"
            if language == "ru"
            else "Exit the application?"
        )

        description_text = (
            "Вы действительно хотите выйти из TattooStudio?"
            if language == "ru"
            else "Are you sure you want to exit TattooStudio?"
        )

        title = QLabel(title_text)
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        description = QLabel(description_text)
        description.setObjectName("description")
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setWordWrap(True)
        layout.addWidget(description)

        layout.addSpacing(10)

        buttons = QHBoxLayout()
        buttons.setSpacing(12)

        cancel_text = "Остаться" if language == "ru" else "Stay"
        exit_text = "Выйти" if language == "ru" else "Exit"

        cancel_button = QPushButton(cancel_text)
        cancel_button.setObjectName("cancelButton")
        cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_button.clicked.connect(self.reject)

        exit_button = QPushButton(exit_text)
        exit_button.setObjectName("exitButton")
        exit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        exit_button.clicked.connect(self.accept)

        buttons.addWidget(cancel_button)
        buttons.addWidget(exit_button)

        layout.addLayout(buttons)

        if parent:
            center = parent.frameGeometry().center()
            self.move(
                center.x() - self.width() // 2,
                center.y() - self.height() // 2
            )

class AdminConfirmDialog(QDialog):

    def __init__(
        self,
        title,
        message,
        language="ru",
        colors=None,
        font_size="normal",
        parent=None
    ):
        super().__init__(parent)

        self.language = language
        self.colors = colors or get_theme("dark")
        self.scale = get_font_scale(font_size)

        self.setWindowTitle(title)
        self.setFixedSize(420, 210)
        self.setWindowFlags(
            Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 19px; font-weight: bold;")

        message_label = QLabel(message)
        message_label.setWordWrap(True)

        layout.addWidget(title_label)
        layout.addWidget(message_label)
        layout.addStretch()

        buttons = QHBoxLayout()

        cancel_button = QPushButton(
            "Отмена" if language == "ru" else "Cancel"
        )
        cancel_button.clicked.connect(self.reject)

        confirm_button = QPushButton(
            "Подтвердить" if language == "ru" else "Confirm"
        )
        confirm_button.setObjectName("primaryButton")
        confirm_button.clicked.connect(self.accept)

        buttons.addWidget(cancel_button)
        buttons.addWidget(confirm_button)
        layout.addLayout(buttons)

        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 14px;
            }}
            QLabel {{
                color: {c["WHITE"]};
                font-size: {s["base"]}px;
            }}
            QPushButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: none;
                border-radius: 7px;
                padding: 11px 15px;
            }}
            QPushButton:hover {{
                background-color: {c["SELECTED"]};
            }}
            QPushButton#primaryButton {{
                background-color: {c["BLUE"]};
                color: white;
                font-weight: bold;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {c["BLUE_HOVER"]};
            }}
        """)
        self.setStyleSheet(self.styleSheet() + get_controls_stylesheet(c, s))

class ConfirmLeaveDialog(QDialog):

    def __init__(self, language="ru", theme="dark", parent=None):
        super().__init__(parent)

        self.language = language
        self.colors = get_theme(theme)

        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedSize(440, 230)

        self.build_interface()

        if parent:
            self.move(parent.geometry().center() - self.rect().center())

    def build_interface(self):
        c = self.colors
        ru = self.language == "ru"

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 14px;
            }}
            QLabel {{
                color: {c["WHITE"]};
                border: none;
                font-family: Arial, Segoe UI, sans-serif;
            }}
            QPushButton {{
                border-radius: 7px;
                padding: 11px 18px;
                font-size: 13px;
                font-weight: bold;
                font-family: Arial, Segoe UI, sans-serif;
            }}
            QPushButton#stayButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
            }}
            QPushButton#stayButton:hover {{
                border: 1px solid {c["BLUE"]};
            }}
            QPushButton#leaveButton {{
                background-color: {c["RED"]};
                color: white;
                border: none;
            }}
            QPushButton#leaveButton:hover {{
                background-color: {c.get("RED_HOVER", c["RED"])};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 22)
        layout.setSpacing(16)

        title = QLabel(
            "Несохранённые изменения" if ru else "Unsaved Changes"
        )
        title.setStyleSheet("font-size: 18px; font-weight: bold;")

        description = QLabel(
            "У вас есть несохранённые параметры. "
            "Вы действительно хотите уйти без сохранения?"
            if ru else
            "You have unsaved settings. "
            "Are you sure you want to leave without saving?"
        )
        description.setWordWrap(True)
        description.setStyleSheet(
            f"font-size: 13px; color: {c['MUTED']};"
        )

        layout.addWidget(title)
        layout.addWidget(description)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)

        stay_button = QPushButton("Остаться" if ru else "Stay")
        stay_button.setObjectName("stayButton")
        stay_button.setCursor(Qt.PointingHandCursor)
        stay_button.clicked.connect(self.reject)

        leave_button = QPushButton(
            "Уйти без сохранения" if ru else "Leave without saving"
        )
        leave_button.setObjectName("leaveButton")
        leave_button.setCursor(Qt.PointingHandCursor)
        leave_button.clicked.connect(self.accept)

        buttons.addStretch()
        buttons.addWidget(stay_button)
        buttons.addWidget(leave_button)

        layout.addStretch()
        layout.addLayout(buttons)
