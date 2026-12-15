from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton, QFrame, QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox
from PySide6.QtCore import Qt
from sqlalchemy.orm import Session
from database.connection import engine
from models.project import Project
from services.project_service import get_clients_for_project
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import WarningDialog, ErrorDialog
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton, QLineEdit, QComboBox, QTextEdit, QDoubleSpinBox, QFrame
from services.project_service import get_clients_for_project, add_project, update_project
from .project_helpers import (PROJECT_STATUSES, APPOINTMENT_STATUSES, PAYMENT_METHODS, SESSION_STATUSES, translate_value, format_money, get_date_format, format_date, get_card_dialog_style)

class ProjectEditDialog(QDialog):

    def __init__(self, project, parent=None, settings=None):
        super().__init__(parent)

        self.project = project
        self.settings = dict(settings or {})
        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedSize(580, 660)
        self.setStyleSheet(get_card_dialog_style(self.colors, self.scale))

        self.build_ui()

    def t(self, key, **kwargs):
        return tr(self.language, key, **kwargs)

    def build_ui(self):
        c = self.colors
        s = self.scale

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        container = QFrame()
        container.setObjectName("container")
        outer.addWidget(container)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel(self.t("project_edit"))
        title.setStyleSheet(
            f"font-size: {s['h1']}px; font-weight: bold; color: {c['WHITE']};"
        )
        header.addWidget(title)
        header.addStretch()

        close_btn = QPushButton("×")
        close_btn.setObjectName("closeBtn")
        close_btn.setFixedSize(26, 26)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            "border: none; background: transparent; font-size: 18px;"
        )
        close_btn.clicked.connect(self.reject)
        header.addWidget(close_btn)

        layout.addLayout(header)

        form = QFormLayout()
        form.setSpacing(12)

        self.client = QComboBox()
        self.client.setCursor(Qt.PointingHandCursor)

        clients = get_clients_for_project()
        for client in clients:
            self.client.addItem(client["full_name"], client["id"])

        index = self.client.findData(self.project["client_id"])
        if index >= 0:
            self.client.setCurrentIndex(index)

        self.name = QLineEdit(self.project.get("name") or "")

        self.description = QTextEdit()
        self.description.setPlainText(self.project.get("description") or "")
        self.description.setFixedHeight(85)

        self.location = QLineEdit(
            self.project.get("tattoo_location") or ""
        )
        self.size = QLineEdit(
            self.project.get("tattoo_size") or ""
        )

        self.price = QDoubleSpinBox()
        self.price.setRange(0, 99999999)
        self.price.setDecimals(2)
        self.price.setSuffix(" RUB" if self.language == "en" else " ₽")
        self.price.setValue(float(self.project.get("total_price") or 0))

        self.status = QComboBox()
        self.status.setCursor(Qt.PointingHandCursor)

        for status in PROJECT_STATUSES:
            self.status.addItem(
                translate_value(status, PROJECT_STATUSES, self.language),
                status
            )

        status_index = self.status.findData(
            self.project.get("status") or "Новый"
        )
        if status_index >= 0:
            self.status.setCurrentIndex(status_index)

        form.addRow(self.t("project_select_client"), self.client)
        form.addRow(self.t("project_name_label"), self.name)
        form.addRow(self.t("project_desc_label"), self.description)
        form.addRow(self.t("project_location_label"), self.location)
        form.addRow(self.t("project_size_label"), self.size)
        form.addRow(self.t("project_price_label"), self.price)
        form.addRow(self.t("project_status_label"), self.status)

        layout.addLayout(form)
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel_button = QPushButton(self.t("cancel"))
        cancel_button.setCursor(Qt.PointingHandCursor)
        cancel_button.clicked.connect(self.reject)

        save_button = QPushButton(self.t("save"))
        save_button.setObjectName("primary")
        save_button.setCursor(Qt.PointingHandCursor)
        save_button.clicked.connect(self.save)

        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

    def save(self):
        if not self.name.text().strip():
            WarningDialog.show(
                self.t("warning"),
                self.t("project_enter_name_error"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            self.name.setFocus()
            return

        if self.client.currentData() is None:
            WarningDialog.show(
                self.t("warning"),
                self.t("project_select_client_error"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return

        try:
            with Session(engine) as session:
                project = session.get(Project, self.project["id"])
                if project is None:
                    raise ValueError(self.t("no_projects_found"))

                project.client_id = self.client.currentData()
                project.name = self.name.text().strip()
                project.description = (
                    self.description.toPlainText().strip() or None
                )
                project.tattoo_location = (
                    self.location.text().strip() or None
                )
                project.tattoo_size = self.size.text().strip() or None
                project.total_price = self.price.value()

                # В БД сохраняется исходное русское значение.
                project.status = self.status.currentData()

                session.commit()

            self.accept()

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                str(error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )

class ProjectDialog(QDialog):

    def __init__(self, parent=None, project=None, settings=None):
        super().__init__(parent)

        self.project = project
        self.settings = dict(settings or {})
        self.setObjectName("projectsPage")
        self.saved = False

        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedSize(600, 680)

        self.build_ui()
        self.apply_theme()

    def t(self, key, **kwargs):
        return tr(self.language, key, **kwargs)

    def build_ui(self):
        c = self.colors
        s = self.scale

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        self.container = QFrame(self)
        self.container.setObjectName("dialogContainer")
        outer_layout.addWidget(self.container)

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(14)

        header = QHBoxLayout()
        self.title_label = QLabel(
            self.t("project_edit") if self.project else self.t("project_new")
        )
        self.title_label.setStyleSheet(
            f"font-size: {s['h1']}px; font-weight: bold; color: {c['WHITE']};"
        )
        header.addWidget(self.title_label)
        header.addStretch()

        close_btn = QPushButton("×")
        close_btn.setObjectName("closeBtn")
        close_btn.setFixedSize(26, 26)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.reject)
        header.addWidget(close_btn)

        layout.addLayout(header)

        # Форма ввода
        form = QFormLayout()
        form.setSpacing(12)

        self.client_combo = QComboBox()
        self.client_combo.setCursor(Qt.PointingHandCursor)
        self.load_clients()

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText(self.t("project_name_label"))

        self.description_input = QTextEdit()
        self.description_input.setMaximumHeight(85)

        self.location_input = QLineEdit()
        self.size_input = QLineEdit()

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 99999999)
        self.price_input.setDecimals(2)
        self.price_input.setSuffix(" ₽")

        self.status_combo = QComboBox()
        self.status_combo.setCursor(Qt.PointingHandCursor)
        # В интерфейсе показываем статус на выбранном языке,
        # а в качестве данных храним русское значение для базы данных.
        self.status_combo.addItem(self.t("status_new"), "Новый")
        self.status_combo.addItem(self.t("status_in_progress"), "В работе")
        self.status_combo.addItem(self.t("status_completed"), "Завершён")
        self.status_combo.addItem(self.t("status_cancelled"), "Отменён")

        self.lbl_client = QLabel(self.t("project_select_client"))
        self.lbl_name = QLabel(self.t("project_name_label"))
        self.lbl_desc = QLabel(self.t("project_desc_label"))
        self.lbl_loc = QLabel(self.t("project_location_label"))
        self.lbl_size = QLabel(self.t("project_size_label"))
        self.lbl_price = QLabel(self.t("project_price_label"))
        self.lbl_status = QLabel(self.t("project_status_label"))

        form.addRow(self.lbl_client, self.client_combo)
        form.addRow(self.lbl_name, self.name_input)
        form.addRow(self.lbl_desc, self.description_input)
        form.addRow(self.lbl_loc, self.location_input)
        form.addRow(self.lbl_size, self.size_input)
        form.addRow(self.lbl_price, self.price_input)
        form.addRow(self.lbl_status, self.status_combo)

        layout.addLayout(form)
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch()

        self.cancel_button = QPushButton(self.t("cancel"))
        self.cancel_button.setObjectName("secondaryButton")
        self.cancel_button.setCursor(Qt.PointingHandCursor)
        self.cancel_button.clicked.connect(self.reject)

        self.save_button = QPushButton(self.t("save"))
        self.save_button.setObjectName("primaryButton")
        self.save_button.setCursor(Qt.PointingHandCursor)
        self.save_button.clicked.connect(self.save_project)

        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.save_button)

        layout.addLayout(buttons)

        if self.project:
            self.fill_data()

    def load_clients(self):
        self.client_combo.clear()
        clients = get_clients_for_project()

        for client in clients:
            self.client_combo.addItem(
                client["full_name"],
                client["id"]
            )

    def fill_data(self):
        project = self.project
        index = self.client_combo.findData(project["client_id"])
        if index >= 0:
            self.client_combo.setCurrentIndex(index)

        self.name_input.setText(project.get("name") or "")
        self.description_input.setPlainText(project.get("description") or "")
        self.location_input.setText(project.get("tattoo_location") or "")
        self.size_input.setText(project.get("tattoo_size") or "")
        self.price_input.setValue(float(project.get("total_price") or 0))

        index = self.status_combo.findData(project.get("status") or "")
        if index >= 0:
            self.status_combo.setCurrentIndex(index)

    def apply_theme(self):
        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QDialog {{
                background-color: transparent;
            }}
            QFrame#dialogContainer {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 14px;
            }}
            QLabel {{
                color: {c["WHITE"]};
                font-family: Arial, Segoe UI, sans-serif;
                font-size: {s["control"]}px;
            }}
            QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox {{
                background-color: {c["INPUT_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: {s["padding"]}px;
                font-size: {s["control"]}px;
            }}
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {{
                border: 1px solid {c["BORDER_FOCUS"]};
            }}
            QComboBox QAbstractItemView {{
                background-color: {c["PANEL"]};
                color: {c["WHITE"]};
                selection-background-color: {c["BLUE"]};
                border: 1px solid {c["BORDER"]};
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
            QPushButton#secondaryButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
            }}
            QPushButton#secondaryButton:hover {{
                border: 1px solid {c["BLUE"]};
            }}
            QPushButton#closeBtn {{
                background: transparent;
                color: {c["MUTED"]};
                border: none;
                font-size: 18px;
            }}
            QPushButton#closeBtn:hover {{
                color: {c["RED"]};
            }}
        """)

    def save_project(self):
        client_id = self.client_combo.currentData()
        name = self.name_input.text().strip()

        if client_id is None:
            WarningDialog.show(
                self.t("warning"),
                self.t("project_select_client_error"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return

        if not name:
            WarningDialog.show(
                self.t("warning"),
                self.t("project_enter_name_error"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return

        try:
            values = (
                client_id,
                name,
                self.description_input.toPlainText().strip(),
                self.location_input.text().strip(),
                self.size_input.text().strip(),
                self.price_input.value(),
                self.status_combo.currentData() or self.status_combo.currentText()
            )

            if self.project:
                update_project(self.project["id"], *values)
            else:
                add_project(*values)

            self.saved = True
            self.accept()

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                str(error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
