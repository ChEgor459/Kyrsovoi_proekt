from services.ui_styles import get_dropdown_stylesheet

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QLineEdit, QPushButton, QCheckBox
)
from widgets.dropdown import DropdownComboBox
from PySide6.QtCore import Qt, QThread

from services.auth_service import authenticate
from services.settings_service import get_user_settings, save_user_settings
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import WarningDialog


class AuthenticationWorker(QThread):
    def __init__(self, username, password, parent=None):
        super().__init__(parent)
        self.username, self.password = username, password
        self.user, self.error = None, None

    def run(self):
        try:
            self.user = authenticate(self.username, self.password)
        except Exception as error:
            self.error = str(error)
        finally:
            self.password = None


class LoginWindow(QDialog):

    def __init__(self, settings=None):
        super().__init__()

        self.user = None
        self._auth_worker = None

        # Получаем сохранённые настройки до отображения окна.
        if settings is not None:
            self.settings = dict(settings)
        else:
            self.settings = dict(get_user_settings(None) or {})

        self.settings.setdefault("language", "ru")
        self.settings.setdefault("theme", "dark")
        self.settings.setdefault("font_size", "normal")

        self.language = self.settings.get("language", "ru")
        self.colors = get_theme(self.settings.get("theme", "dark"))
        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        self.setFixedSize(440, 550)

        self.build_ui()
        self.apply_theme()

    # -----------------------------------------------------
    # ПРИМЕНЕНИЕ НАСТРОЕК
    # -----------------------------------------------------

    def apply_settings(self, settings):
        self.settings = dict(settings or {})

        self.settings.setdefault("language", "ru")
        self.settings.setdefault("theme", "dark")
        self.settings.setdefault("font_size", "normal")

        self.language = self.settings.get("language", "ru")

        self.colors = get_theme(
            self.settings.get("theme", "dark")
        )

        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        self.update_texts()
        self.apply_theme()

    # -----------------------------------------------------
    # ПОСТРОЕНИЕ ИНТЕРФЕЙСА
    # -----------------------------------------------------

    def build_ui(self):
        self.setWindowTitle(
            tr(self.language, "auth_window_title")
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(45, 35, 45, 35)
        layout.setSpacing(14)

        self.title_label = QLabel()
        self.title_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.subtitle_label = QLabel()
        self.subtitle_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.login_label = QLabel()

        self.login_input = QLineEdit()

        self.password_label = QLabel()

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.show_password = QCheckBox()
        self.show_password.toggled.connect(
            self.toggle_password
        )

        self.login_button = QPushButton()
        self.login_button.clicked.connect(self.login)

        self.login_input.returnPressed.connect(self.login)
        self.password_input.returnPressed.connect(self.login)

        layout.addWidget(self.title_label)
        layout.addWidget(self.subtitle_label)
        self.language_combo = DropdownComboBox()
        self.language_combo.addItem("Русский", "ru")
        self.language_combo.addItem("English", "en")
        self.language_combo.setCurrentIndex(max(0, self.language_combo.findData(self.language)))
        self.language_combo.currentIndexChanged.connect(self.change_language)
        layout.addWidget(self.language_combo)
        layout.addSpacing(15)
        layout.addWidget(self.login_label)
        layout.addWidget(self.login_input)
        layout.addWidget(self.password_label)
        layout.addWidget(self.password_input)
        layout.addWidget(self.show_password)
        layout.addSpacing(8)
        layout.addWidget(self.login_button)
        layout.addStretch()

        self.footer = QLabel()
        self.footer.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(self.footer)

        self.update_texts()

    # -----------------------------------------------------
    # ОБНОВЛЕНИЕ ТЕКСТОВ
    # -----------------------------------------------------

    def change_language(self):
        self.language = self.language_combo.currentData()
        self.settings["language"] = self.language
        self.update_texts()
        try:
            save_user_settings(None, self.settings)
        except OSError as error:
            self.show_warning(tr(self.language, "auth_error_title"), str(error))

    def update_texts(self):
        self.setWindowTitle(
            tr(self.language, "auth_window_title")
        )

        self.title_label.setText(
            tr(self.language, "auth_app_title")
        )

        self.subtitle_label.setText(
            tr(self.language, "auth_subtitle")
        )

        self.login_label.setText(
            tr(self.language, "auth_login_label")
        )

        self.login_input.setPlaceholderText(
            tr(self.language, "auth_login_placeholder")
        )

        self.password_label.setText(
            tr(self.language, "auth_password_label")
        )

        self.password_input.setPlaceholderText(
            tr(self.language, "auth_password_placeholder")
        )

        self.show_password.setText(
            tr(self.language, "auth_show_password")
        )

        self.login_button.setText(
            tr(self.language, "auth_button")
        )

        self.footer.setText(
            tr(self.language, "auth_footer")
        )

    # -----------------------------------------------------
    # ТЕМА И РАЗМЕР ШРИФТА
    # -----------------------------------------------------

    def apply_theme(self):
        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c['BG']};
            }}

            QLabel {{
                color: {c['WHITE']};
                background: transparent;
                border: none;
                font-family: Arial, Segoe UI, sans-serif;
                font-size: {s['base']}px;
            }}

            QLineEdit, QComboBox {{
                background-color: {c['INPUT_BG']};
                color: {c['WHITE']};
                border: 1px solid {c['BORDER']};
                border-radius: 8px;
                padding: {s['padding']}px;
                font-size: {s['control']}px;
            }}

            QLineEdit:focus {{
                border: 1px solid {c['BORDER_FOCUS']};
            }}

            QPushButton {{
                background-color: {c['BLUE']};
                color: white;
                border: none;
                border-radius: 8px;
                padding: {s['padding']}px;
                font-size: {s['button'] + 1}px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: {c['BLUE_HOVER']};
            }}

            QCheckBox {{
                color: {c['MUTED']};
                spacing: 8px;
                font-size: {s['base'] - 1}px;
            }}
        """ + get_dropdown_stylesheet(c))

        self.title_label.setStyleSheet(f"""
            font-size: {s['title'] + 6}px;
            font-weight: bold;
            color: {c['BLUE']};
        """)

        self.subtitle_label.setStyleSheet(f"""
            color: {c['MUTED']};
            font-size: {s['base'] - 2}px;
        """)

        self.footer.setStyleSheet(f"""
            color: {c['MUTED']};
            font-size: {s['base'] - 2}px;
        """)

    # -----------------------------------------------------
    # ПОКАЗ / СКРЫТИЕ ПАРОЛЯ
    # -----------------------------------------------------

    def toggle_password(self, checked):
        if checked:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Normal
            )
        else:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Password
            )

    # -----------------------------------------------------
    # ОТОБРАЖЕНИЕ ПРЕДУПРЕЖДЕНИЙ
    # -----------------------------------------------------

    def show_warning(self, title, message):
        WarningDialog.show(
            title=title,
            message=message,
            parent=self,
            language=self.language,
            theme=self.settings.get("theme", "dark"),
            font_size=self.settings.get("font_size", "normal")
        )

    # -----------------------------------------------------
    # АВТОРИЗАЦИЯ
    # -----------------------------------------------------

    def login(self):
        if self._auth_worker is not None and self._auth_worker.isRunning():
            return
        username = self.login_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            self.show_warning(tr(self.language, "auth_error_title"), tr(self.language, "auth_empty_fields"))
            return
        self.language_combo.setEnabled(False)
        self.login_button.setEnabled(False)
        self.login_button.setText("Вход…" if self.language == "ru" else "Signing in…")
        self._auth_worker = AuthenticationWorker(username, password, self)
        self._auth_worker.finished.connect(self.finish_login)
        self._auth_worker.start()

    def finish_login(self):
        worker = self._auth_worker
        self._auth_worker = None
        self.language_combo.setEnabled(True)
        self.login_button.setEnabled(True)
        self.login_button.setText(tr(self.language, "auth_button"))
        if worker.error:
            self.show_warning(tr(self.language, "auth_error_title"), worker.error)
        elif worker.user:
            self.user = worker.user
            self.accept()
        else:
            self.show_warning(tr(self.language, "auth_error_title"), tr(self.language, "auth_invalid_credentials"))
            self.password_input.clear()
            self.password_input.setFocus()
        worker.deleteLater()

    def reject(self):
        if self._auth_worker is not None and self._auth_worker.isRunning():
            return
        super().reject()

    def closeEvent(self, event):
        if self._auth_worker is not None and self._auth_worker.isRunning():
            event.ignore()
        else:
            super().closeEvent(event)
