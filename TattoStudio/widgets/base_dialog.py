from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
from services.ui_service import get_theme, get_font_scale


class BaseDialog(QDialog):
    """
    Базовый класс для всех стилизованных диалоговых окон приложения TattooStudio.
    Заменяет стандартные системные окна Windows и диалоги Qt.
    """
    def __init__(
        self,
        title="",
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal",
        width=460,
        height=None
    ):
        super().__init__(parent)

        self.title_text = title
        self.language = language
        self.theme = theme
        self.font_size = font_size
        self.colors = get_theme(theme)
        self.scale = get_font_scale(font_size)

        self._drag_pos = QPoint()

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)

        self.setFixedWidth(width)
        if height:
            self.setFixedHeight(height)

        self._setup_base_ui()

    def _setup_base_ui(self):
        c = self.colors
        s = self.scale

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.container = QFrame(self)
        self.container.setObjectName("dialogContainer")
        self.container.setStyleSheet(f"""
            QFrame#dialogContainer {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 14px;
            }}
            QLabel {{
                color: {c["WHITE"]};
                background: transparent;
                border: none;
                font-family: Arial, Segoe UI, sans-serif;
            }}
            QLineEdit, QTextEdit, QComboBox {{
                background-color: {c["INPUT_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: {s["padding"]}px;
                font-size: {s["control"]}px;
            }}
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{
                border: 1px solid {c["BORDER_FOCUS"]};
            }}
            QPushButton {{
                border-radius: 7px;
                padding: {s["padding"]}px 16px;
                font-size: {s["button"]}px;
                font-weight: bold;
                font-family: Arial, Segoe UI, sans-serif;
            }}
            QPushButton#primaryButton {{
                background-color: {c["BLUE"]};
                color: white;
                border: none;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {c["BLUE_HOVER"]};
            }}
            QPushButton#dangerButton {{
                background-color: {c["RED"]};
                color: white;
                border: none;
            }}
            QPushButton#dangerButton:hover {{
                background-color: {c["RED_HOVER"]};
            }}
            QPushButton#secondaryButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
            }}
            QPushButton#secondaryButton:hover {{
                border: 1px solid {c["BLUE"]};
            }}
            QPushButton#closeHeaderBtn {{
                background: transparent;
                color: {c["MUTED"]};
                border: none;
                font-size: 18px;
                padding: 2px 6px;
            }}
            QPushButton#closeHeaderBtn:hover {{
                color: {c["RED"]};
            }}
        """)

        outer_layout.addWidget(self.container)

        self.card_layout = QVBoxLayout(self.container)
        self.card_layout.setContentsMargins(24, 18, 24, 20)
        self.card_layout.setSpacing(14)

        # Заголовок с кнопкой закрытия
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)

        self.title_label = QLabel(self.title_text)
        self.title_label.setStyleSheet(
            f"font-size: {s['h2']}px; font-weight: bold; color: {c['WHITE']};"
        )
        header.addWidget(self.title_label)
        header.addStretch()

        self.close_btn = QPushButton("×")
        self.close_btn.setObjectName("closeHeaderBtn")
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setFixedSize(26, 26)
        self.close_btn.clicked.connect(self.reject)
        header.addWidget(self.close_btn)

        self.card_layout.addLayout(header)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and not self._drag_pos.isNull():
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def center_on_parent(self):
        if self.parent():
            parent_geo = self.parent().geometry()
            self.move(
                parent_geo.center().x() - self.width() // 2,
                parent_geo.center().y() - self.height() // 2
            )
