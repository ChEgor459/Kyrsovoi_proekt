from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QTextEdit
from services.ui_service import tr
from .base_dialog import BaseDialog

class FormDialog(QDialog):
    """Keep the editor open with its original values if saving fails."""
    on_save = None

    def accept(self):
        if self.on_save is not None:
            ru = self.language == "ru"
            try:
                if self.on_save() is False:
                    raise ValueError("Запись больше недоступна." if ru else "Record no longer available.")
            except Exception as error:
                message = str(error) if isinstance(error, (ValueError, PermissionError)) else (
                    "Проверьте данные и подключение к базе. Повторите попытку." if ru
                    else "Check your data and database connection, then try again.")
                ErrorDialog.show("Не удалось сохранить" if ru else "Could not save", message,
                                 parent=self, language=self.language, theme=self.settings.get("theme", "dark"),
                                 font_size=self.font_size)
                return
        super().accept()


class InfoDialog(BaseDialog):
    """Информационное окно для уведомлений и успешных действий."""
    def __init__(
        self,
        title,
        message,
        details=None,
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        super().__init__(
            title=title,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size,
            width=460
        )

        c = self.colors
        s = self.scale

        body_layout = QVBoxLayout()
        body_layout.setSpacing(10)

        self.msg_label = QLabel(message)
        self.msg_label.setWordWrap(True)
        self.msg_label.setStyleSheet(
            f"font-size: {s['base']}px; color: {c['WHITE']}; line-height: 1.4;"
        )
        body_layout.addWidget(self.msg_label)

        if details:
            self.details_edit = QTextEdit()
            self.details_edit.setReadOnly(True)
            self.details_edit.setPlainText(str(details))
            self.details_edit.setFixedHeight(90)
            body_layout.addWidget(self.details_edit)

        self.card_layout.addLayout(body_layout)
        self.card_layout.addSpacing(6)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        ok_btn = QPushButton(tr(self.language, "understood"))
        ok_btn.setObjectName("primaryButton")
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.setMinimumWidth(100)
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)

        self.card_layout.addLayout(btn_layout)
        self.center_on_parent()

    @staticmethod
    def show(title, message, details=None, parent=None, language="ru", theme="dark", font_size="normal"):
        dialog = InfoDialog(
            title=title,
            message=message,
            details=details,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size
        )
        return dialog.exec()


class WarningDialog(BaseDialog):
    """Окно предупреждения для некритичных проблем."""
    def __init__(
        self,
        title,
        message,
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        super().__init__(
            title=title or tr(language, "warning"),
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size,
            width=460
        )

        c = self.colors
        s = self.scale

        content = QHBoxLayout()
        content.setSpacing(14)

        badge = QLabel("⚠")
        badge.setStyleSheet(
            f"font-size: 28px; color: #E5A43B; background: transparent;"
        )
        badge.setAlignment(Qt.AlignmentFlag.AlignTop)
        content.addWidget(badge)

        self.msg_label = QLabel(message)
        self.msg_label.setWordWrap(True)
        self.msg_label.setStyleSheet(
            f"font-size: {s['base']}px; color: {c['WHITE']}; line-height: 1.4;"
        )
        content.addWidget(self.msg_label, 1)

        self.card_layout.addLayout(content)
        self.card_layout.addSpacing(6)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        ok_btn = QPushButton(tr(self.language, "understood"))
        ok_btn.setObjectName("primaryButton")
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.setMinimumWidth(100)
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)

        self.card_layout.addLayout(btn_layout)
        self.center_on_parent()

    @staticmethod
    def show(title, message, parent=None, language="ru", theme="dark", font_size="normal"):
        dialog = WarningDialog(
            title=title,
            message=message,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size
        )
        return dialog.exec()


class ErrorDialog(BaseDialog):
    """Окно ошибки для отображения сбоев и исключений."""
    def __init__(
        self,
        title,
        message,
        details=None,
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        super().__init__(
            title=title or tr(language, "error"),
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size,
            width=480
        )

        c = self.colors
        s = self.scale

        content = QHBoxLayout()
        content.setSpacing(14)

        badge = QLabel("✕")
        badge.setStyleSheet(
            f"font-size: 26px; font-weight: bold; color: {c['RED']}; background: transparent;"
        )
        badge.setAlignment(Qt.AlignmentFlag.AlignTop)
        content.addWidget(badge)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(8)

        self.msg_label = QLabel(message)
        self.msg_label.setWordWrap(True)
        self.msg_label.setStyleSheet(
            f"font-size: {s['base']}px; color: {c['WHITE']}; line-height: 1.4;"
        )
        text_layout.addWidget(self.msg_label)

        if details:
            details_edit = QTextEdit()
            details_edit.setReadOnly(True)
            details_edit.setPlainText(str(details))
            details_edit.setFixedHeight(85)
            text_layout.addWidget(details_edit)

        content.addLayout(text_layout, 1)

        self.card_layout.addLayout(content)
        self.card_layout.addSpacing(6)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        close_btn = QPushButton(tr(self.language, "close"))
        close_btn.setObjectName("secondaryButton")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setMinimumWidth(100)
        close_btn.clicked.connect(self.reject)
        btn_layout.addWidget(close_btn)

        self.card_layout.addLayout(btn_layout)
        self.center_on_parent()

    @staticmethod
    def show(title, message, details=None, parent=None, language="ru", theme="dark", font_size="normal"):
        dialog = ErrorDialog(
            title=title,
            message=message,
            details=details,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size
        )
        return dialog.exec()


class ConfirmDialog(BaseDialog):
    """
    Окно подтверждения действий (удаление, отмена, уход без сохранения).
    """
    def __init__(
        self,
        title,
        message,
        confirm_text=None,
        cancel_text=None,
        is_danger=False,
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        super().__init__(
            title=title,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size,
            width=460
        )

        c = self.colors
        s = self.scale

        self.msg_label = QLabel(message)
        self.msg_label.setWordWrap(True)
        self.msg_label.setStyleSheet(
            f"font-size: {s['base']}px; color: {c['WHITE']}; line-height: 1.4;"
        )
        self.card_layout.addWidget(self.msg_label)
        self.card_layout.addSpacing(8)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.addStretch()

        cancel_str = cancel_text or tr(self.language, "cancel")
        self.cancel_btn = QPushButton(cancel_str)
        self.cancel_btn.setObjectName("secondaryButton")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)

        confirm_str = confirm_text or tr(self.language, "confirm")
        self.confirm_btn = QPushButton(confirm_str)
        self.confirm_btn.setObjectName("dangerButton" if is_danger else "primaryButton")
        self.confirm_btn.setCursor(Qt.PointingHandCursor)
        self.confirm_btn.clicked.connect(self.accept)

        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.confirm_btn)

        self.card_layout.addLayout(btn_layout)
        self.center_on_parent()

    @staticmethod
    def ask(
        title,
        message,
        confirm_text=None,
        cancel_text=None,
        is_danger=False,
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        dialog = ConfirmDialog(
            title=title,
            message=message,
            confirm_text=confirm_text,
            cancel_text=cancel_text,
            is_danger=is_danger,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size
        )
        return dialog.exec() == QDialog.DialogCode.Accepted


class InputDialog(BaseDialog):
    """Окно ввода текстового значения."""
    def __init__(
        self,
        title,
        message,
        default_value="",
        placeholder="",
        is_password=False,
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        super().__init__(
            title=title,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size,
            width=460
        )

        c = self.colors
        s = self.scale

        self.msg_label = QLabel(message)
        self.msg_label.setWordWrap(True)
        self.msg_label.setStyleSheet(f"font-size: {s['base']}px; color: {c['WHITE']};")
        self.card_layout.addWidget(self.msg_label)

        self.input_field = QLineEdit()
        self.input_field.setText(default_value)
        self.input_field.setPlaceholderText(placeholder)
        if is_password:
            self.input_field.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_field.returnPressed.connect(self.accept)

        self.card_layout.addWidget(self.input_field)
        self.card_layout.addSpacing(6)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton(tr(self.language, "cancel"))
        cancel_btn.setObjectName("secondaryButton")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)

        ok_btn = QPushButton(tr(self.language, "save"))
        ok_btn.setObjectName("primaryButton")
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.clicked.connect(self.accept)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(ok_btn)

        self.card_layout.addLayout(btn_layout)
        self.center_on_parent()

    def get_value(self):
        return self.input_field.text().strip()

    @staticmethod
    def get_text(
        title,
        message,
        default_value="",
        placeholder="",
        is_password=False,
        parent=None,
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        dialog = InputDialog(
            title=title,
            message=message,
            default_value=default_value,
            placeholder=placeholder,
            is_password=is_password,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size
        )
        ok = (dialog.exec() == QDialog.DialogCode.Accepted)
        return dialog.get_value(), ok
