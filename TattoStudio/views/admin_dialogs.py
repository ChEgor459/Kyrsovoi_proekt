from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QDialog, QLineEdit, QCheckBox, QFormLayout
from widgets.dropdown import DropdownComboBox
from PySide6.QtCore import Qt
from services.ui_service import get_controls_stylesheet, get_theme, get_font_scale


class UserDialog(QDialog):

    def __init__(
        self,
        roles,
        language="ru",
        colors=None,
        font_size="normal",
        user_data=None,
        parent=None,
        on_save=None
    ):
        super().__init__(parent)

        self.on_save = on_save
        self.roles = roles
        self.language = language
        self.colors = colors or get_theme("dark")
        self.scale = get_font_scale(font_size)
        self.user_data = user_data
        self.is_edit = user_data is not None

        self.setWindowTitle(
            self.text("Редактирование пользователя", "Edit user")
            if self.is_edit
            else self.text("Новый пользователь", "New user")
        )

        self.setFixedWidth(500)
        self.setWindowFlags(
            Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.build_interface()
        self.apply_style()

        if self.user_data:
            self.load_user_data()

    def set_error(self, message, field=None):
        self.error_label.setText(message)
        self.error_label.setVisible(bool(message))
        self.adjustSize()
        if field is not None:
            field.setFocus()

    def text(self, ru, en):
        return ru if self.language == "ru" else en

    def build_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 25, 28, 25)
        layout.setSpacing(18)

        title = QLabel(
            self.text(
                "Редактирование пользователя"
                if self.is_edit else "Создание пользователя",
                "Edit user" if self.is_edit else "Create user"
            )
        )
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(13)

        self.username_input = QLineEdit()
        self.username_input.setMaxLength(100)
        self.username_input.setPlaceholderText(
            self.text("Логин", "Username")
        )

        self.full_name_input = QLineEdit()
        self.full_name_input.setMaxLength(150)
        self.full_name_input.setPlaceholderText(
            self.text("Фамилия и имя", "Full name")
        )

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText(
            self.text("Введите пароль", "Enter password")
        )

        if self.is_edit:
            self.password_input.setPlaceholderText(
                self.text(
                    "Оставьте пустым, чтобы не менять",
                    "Leave empty to keep current password"
                )
            )

        self.role_combo = DropdownComboBox()

        for role_id, role_name in self.roles:
            display_name = role_name

            if self.language == "en":
                display_name = {
                    "Мастер": "Master",
                    "Администратор": "Administrator"
                }.get(role_name, role_name)

            self.role_combo.addItem(display_name, role_id)
            if role_name == "Мастер" and not self.is_edit:
                self.role_combo.setCurrentIndex(self.role_combo.count() - 1)

        self.active_checkbox = QCheckBox(
            self.text("Учётная запись активна", "Account is active")
        )
        self.active_checkbox.setChecked(True)

        form.addRow(self.text("Логин:", "Username:"), self.username_input)
        form.addRow(self.text("ФИО:", "Full name:"), self.full_name_input)
        form.addRow(self.text("Пароль:", "Password:"), self.password_input)
        form.addRow(self.text("Роль:", "Role:"), self.role_combo)
        form.addRow("", self.active_checkbox)

        layout.addLayout(form)
        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        error_color = "#FF969F" if self.colors["BG"] == get_theme("dark")["BG"] else self.colors["RED"]
        self.error_label.setStyleSheet(f"color: {error_color};")
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)

        cancel_button = QPushButton(self.text("Отмена", "Cancel"))
        cancel_button.clicked.connect(self.reject)

        save_button = QPushButton(self.text("Сохранить", "Save"))
        save_button.setObjectName("primaryButton")
        save_button.setDefault(True)
        save_button.clicked.connect(self.accept)

        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)
        layout.addLayout(buttons)

    def load_user_data(self):
        self.username_input.setText(self.user_data["username"])
        self.full_name_input.setText(self.user_data["full_name"])
        self.active_checkbox.setChecked(self.user_data["is_active"])

        index = self.role_combo.findData(self.user_data["role_id"])
        if index >= 0:
            self.role_combo.setCurrentIndex(index)

    def apply_style(self):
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
            QLineEdit, QComboBox {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: 10px;
                font-size: {s["base"]}px;
                min-height: 22px;
            }}
            QLineEdit:focus, QComboBox:focus {{
                border: 1px solid {c["BLUE"]};
            }}
            QCheckBox {{
                color: {c["WHITE"]};
                font-size: {s["base"]}px;
            }}
            QPushButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: none;
                border-radius: 7px;
                padding: 11px 17px;
                font-size: {s["button"]}px;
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

    def accept(self):
        data = self.get_data()
        if not data["username"]:
            return self.set_error(self.text("Введите логин.", "Enter a username."), self.username_input)
        if not data["full_name"]:
            return self.set_error(self.text("Введите ФИО.", "Enter a full name."), self.full_name_input)
        if not self.is_edit and not data["password"]:
            return self.set_error(self.text("Введите пароль.", "Enter a password."), self.password_input)
        if len(data["password"].encode("utf-8")) > 72:
            return self.set_error(self.text("Пароль слишком длинный для bcrypt (максимум 72 байта).",
                                            "Password is too long (72 bytes maximum)."), self.password_input)
        if self.on_save and not self.on_save(self, data):
            return
        super().accept()

    def get_data(self):
        return {
            "username": self.username_input.text().strip(),
            "full_name": self.full_name_input.text().strip(),
            "password": self.password_input.text(),
            "role_id": self.role_combo.currentData(),
            "is_active": self.active_checkbox.isChecked()
        }
