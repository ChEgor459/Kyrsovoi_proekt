import re
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QDialog, QFormLayout, QTextEdit, QStyledItemDelegate, QStyle
from services.ui_service import get_theme
from widgets.dialogs import FormDialog, WarningDialog


TRANSLATIONS = {
    "ru": {
        "clients": "Клиенты",
        "description": "Управление клиентской базой TattooStudio",
        "search": "Поиск по имени, телефону или электронной почте...",
        "add_client": "+ Добавить клиента",
        "name": "Имя клиента",
        "phone": "Телефон",
        "email": "Электронная почта",
        "notes": "Заметки",
        "total": "Найдено клиентов: {count}",
        "open": "Открыть",
        "edit": "Изменить",
        "delete": "Удалить",
        "save": "Сохранить",
        "cancel": "Отмена",
        "new_client": "Новый клиент",
        "edit_client": "Редактирование клиента",
        "enter_name": "Введите имя клиента",
        "email_example": "example@mail.ru",
        "additional_info": "Дополнительная информация",
        "full_name": "ФИО *:",
        "phone_label": "Телефон:",
        "email_label": "Электронная почта:",
        "notes_label": "Заметки:",
        "error": "Ошибка",
        "warning": "Внимание",
        "enter_name_error": "Введите имя клиента.",
        "phone_error": (
            "Введите корректный номер телефона.\n"
            "Формат: +7 (999) 999-99-99"
        ),
        "email_error": (
            "Введите корректный адрес электронной почты.\n"
            "Например: example@mail.ru"
        ),
        "select_client": "Сначала выберите клиента в таблице.",
        "load_error": "Не удалось загрузить клиентов:\n{error}",
        "add_error": "Не удалось добавить клиента:\n{error}",
        "edit_error": "Не удалось изменить клиента:\n{error}",
        "delete_title": "Удаление клиента",
        "delete_question": (
            "Вы действительно хотите удалить клиента "
            "«{name}»?"
        ),
        "yes": "Да",
        "no": "Нет",
        "success": "Готово",
        "deleted": "Клиент успешно удалён.",
        "delete_error": "Ошибка удаления",
        "delete_error_text": (
            "Не удалось удалить клиента.\n"
            "Возможно, у него уже есть связанные проекты.\n\n"
            "Подробности: {error}"
        )
    },

    "en": {
        "clients": "Clients",
        "description": "TattooStudio client database management",
        "search": "Search by name, phone or email...",
        "add_client": "+ Add client",
        "name": "Client name",
        "phone": "Phone",
        "email": "Email",
        "notes": "Notes",
        "total": "Clients found: {count}",
        "open": "Open",
        "edit": "Edit",
        "delete": "Delete",
        "save": "Save",
        "cancel": "Cancel",
        "new_client": "New client",
        "edit_client": "Edit client",
        "enter_name": "Enter client name",
        "email_example": "example@mail.com",
        "additional_info": "Additional information",
        "full_name": "Full name *:",
        "phone_label": "Phone:",
        "email_label": "Email:",
        "notes_label": "Notes:",
        "error": "Error",
        "warning": "Warning",
        "enter_name_error": "Enter the client's name.",
        "phone_error": (
            "Enter a valid phone number.\n"
            "Format: +7 (999) 999-99-99"
        ),
        "email_error": (
            "Enter a valid email address.\n"
            "Example: example@mail.com"
        ),
        "select_client": "Select a client in the table first.",
        "load_error": "Could not load clients:\n{error}",
        "add_error": "Could not add client:\n{error}",
        "edit_error": "Could not edit client:\n{error}",
        "delete_title": "Delete client",
        "delete_question": (
            "Are you sure you want to delete "
            "the client «{name}»?"
        ),
        "yes": "Yes",
        "no": "No",
        "success": "Done",
        "deleted": "Client successfully deleted.",
        "delete_error": "Delete error",
        "delete_error_text": (
            "Could not delete the client.\n"
            "The client may have associated projects.\n\n"
            "Details: {error}"
        )
    }
}

class NoFocusDelegate(QStyledItemDelegate):
    """Убирает рамку фокуса вокруг текста выбранной ячейки."""

    def paint(self, painter, option, index):
        option.state &= ~QStyle.StateFlag.State_HasFocus
        super().paint(painter, option, index)



class ClientDialog(FormDialog):

    def __init__(self, client=None, parent=None, settings=None):
        super().__init__(parent)

        self.client = client
        self.settings = dict(settings or {})

        self.language = self.settings.get("language", "ru")
        self.theme_name = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")

        self.colors = get_theme(self.theme_name)

        self.build_interface()
        self.apply_settings()

        if client:
            self.name_input.setText(client.get("full_name") or "")
            self.phone_input.setText(client.get("phone") or "")
            self.email_input.setText(client.get("email") or "")
            self.notes_input.setPlainText(client.get("notes") or "")

    def t(self, key):
        return TRANSLATIONS.get(
            self.language,
            TRANSLATIONS["ru"]
        ).get(key, key)

    def get_font_size(self):
        return {
            "small": 12,
            "normal": 14,
            "large": 16
        }.get(self.font_size, 14)

    def build_interface(self):
        self.setFixedSize(430, 400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(15)

        self.form = QFormLayout()
        self.form.setSpacing(12)

        self.name_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.notes_input = QTextEdit()

        self.name_label = QLabel()
        self.phone_label = QLabel()
        self.email_label = QLabel()
        self.notes_label = QLabel()

        self.name_input.setPlaceholderText(
            self.t("enter_name")
        )
        self.phone_input.setInputMask("+7 (999) 999-99-99;_")
        self.email_input.setPlaceholderText(
            self.t("email_example")
        )
        self.notes_input.setPlaceholderText(
            self.t("additional_info")
        )

        self.form.addRow(self.name_label, self.name_input)
        self.form.addRow(self.phone_label, self.phone_input)
        self.form.addRow(self.email_label, self.email_input)
        self.form.addRow(self.notes_label, self.notes_input)

        layout.addLayout(self.form)

        buttons = QHBoxLayout()

        self.save_button = QPushButton()
        self.cancel_button = QPushButton()

        self.save_button.clicked.connect(self.save)
        self.cancel_button.clicked.connect(self.reject)

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.cancel_button)

        layout.addLayout(buttons)

        self.update_texts()

    def update_texts(self):
        self.setWindowTitle(
            self.t("edit_client")
            if self.client
            else self.t("new_client")
        )

        self.name_label.setText(self.t("full_name"))
        self.phone_label.setText(self.t("phone_label"))
        self.email_label.setText(self.t("email_label"))
        self.notes_label.setText(self.t("notes_label"))

        self.name_input.setPlaceholderText(
            self.t("enter_name")
        )
        self.email_input.setPlaceholderText(
            self.t("email_example")
        )
        self.notes_input.setPlaceholderText(
            self.t("additional_info")
        )

        self.save_button.setText(self.t("save"))
        self.cancel_button.setText(self.t("cancel"))

    def apply_settings(self):
        c = self.colors
        font = self.get_font_size()

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c["PANEL"]};
                color: {c["WHITE"]};
            }}

            QLabel {{
                color: {c["WHITE"]};
                font-size: {font}px;
            }}

            QLineEdit, QTextEdit {{
                background-color: {c["INPUT_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 6px;
                padding: 9px;
                font-size: {font}px;
            }}

            QLineEdit:focus, QTextEdit:focus {{
                border: 1px solid {c["BLUE"]};
            }}

            QPushButton {{
                background-color: {c["BLUE"]};
                color: white;
                border: none;
                border-radius: 7px;
                padding: 10px;
                font-size: {font}px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: {c["BLUE_HOVER"]};
            }}
        """)

        self.update_texts()

    def show_message(self, title, message):
        WarningDialog.show(
            title=title,
            message=message,
            parent=self,
            language=self.language,
            theme=self.theme_name,
            font_size=self.font_size
        )

    def save(self):
        full_name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        notes = self.notes_input.toPlainText().strip()

        if not full_name:
            self.show_message(
                self.t("error"),
                self.t("enter_name_error")
            )
            return

        digits = "".join(filter(str.isdigit, phone))

        if len(digits) == 1:
            phone = ""

        elif (
            len(digits) != 11
            or not self.phone_input.hasAcceptableInput()
        ):
            self.show_message(
                self.t("error"),
                self.t("phone_error")
            )
            return

        if email:
            email_pattern = (
                r"^[A-Za-z0-9._%+-]+@"
                r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
            )

            if not re.fullmatch(email_pattern, email):
                self.show_message(
                    self.t("error"),
                    self.t("email_error")
                )
                return

        self.data = {
            "full_name": full_name,
            "phone": phone,
            "email": email,
            "notes": notes
        }

        self.accept()
