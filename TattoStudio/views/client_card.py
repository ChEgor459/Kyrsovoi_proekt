from PySide6.QtWidgets import (
    QDialog, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Qt, Signal, QPoint

from services.client_service import get_client_details
from .project_helpers import APPOINTMENT_STATUSES, translate_value, format_money, format_date
from services.ui_service import get_theme, get_font_scale, tr


class ClientCardDialog(QDialog):
    edit_requested = Signal()

    def __init__(self, client_id, parent=None, settings=None):
        super().__init__(parent)

        self.client_id = client_id
        self.settings = dict(settings or {})
        self.drag_position = QPoint()

        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")

        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Dialog
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.resize(1050, 680)
        self.setMinimumSize(850, 600)

        self.setup_ui()
        self.apply_theme()
        self.load_data()

    def t(self, key, **kwargs):
        return tr(self.language, key, **kwargs)

    def translate_project_status(self, status):
        status = str(status or "—")
        if self.language != "en":
            return status

        status_map = {
            "Новый": "New",
            "В работе": "In progress",
            "Завершён": "Completed",
            "Отменён": "Cancelled"
        }
        return status_map.get(status, status)

    def apply_settings(self, settings):
        self.settings = dict(settings or {})
        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.apply_theme()
        self.update_texts()
        self.load_data()

    def setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        self.container = QWidget()
        self.container.setObjectName("mainContainer")
        outer_layout.addWidget(self.container)

        main_layout = QVBoxLayout(self.container)
        main_layout.setContentsMargins(22, 14, 22, 18)
        main_layout.setSpacing(14)

        # Верхняя панель (Header)
        title_bar = QWidget()
        title_bar.setFixedHeight(44)

        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(0, 0, 0, 0)

        self.title_label = QLabel()
        self.title_label.setObjectName("cardTitle")

        title_layout.addWidget(self.title_label)
        title_layout.addStretch()

        self.min_button = QPushButton("—")
        self.min_button.setObjectName("minButton")
        self.min_button.setFixedSize(36, 30)
        self.min_button.setCursor(Qt.PointingHandCursor)
        self.min_button.clicked.connect(self.showMinimized)

        self.close_button = QPushButton("×")
        self.close_button.setObjectName("closeButton")
        self.close_button.setFixedSize(36, 30)
        self.close_button.setCursor(Qt.PointingHandCursor)
        self.close_button.clicked.connect(self.close)

        title_layout.addWidget(self.min_button)
        title_layout.addWidget(self.close_button)

        main_layout.addWidget(title_bar)

        title_bar.mousePressEvent = self.title_mouse_press
        title_bar.mouseMoveEvent = self.title_mouse_move

        # 1. Основная информация
        self.info_section = QFrame()
        self.info_section.setObjectName("section")

        info_layout = QVBoxLayout(self.info_section)
        info_layout.setContentsMargins(18, 14, 18, 14)
        info_layout.setSpacing(10)

        self.section_title = QLabel()
        self.section_title.setObjectName("sectionTitle")
        info_layout.addWidget(self.section_title)

        fields_layout = QHBoxLayout()
        fields_layout.setSpacing(30)

        self.name_title_label, self.name_label = self.create_field(fields_layout)
        self.phone_title_label, self.phone_label = self.create_field(fields_layout)
        self.email_title_label, self.email_label = self.create_field(fields_layout)

        info_layout.addLayout(fields_layout)

        self.notes_label = QLabel()
        self.notes_label.setObjectName("fieldValue")
        self.notes_label.setWordWrap(True)
        info_layout.addWidget(self.notes_label)

        main_layout.addWidget(self.info_section)

        # 2. Проекты клиента
        self.projects_section = QFrame()
        self.projects_section.setObjectName("section")

        projects_layout = QVBoxLayout(self.projects_section)
        projects_layout.setContentsMargins(18, 14, 18, 14)
        projects_layout.setSpacing(10)

        self.projects_title = QLabel()
        self.projects_title.setObjectName("sectionTitle")
        projects_header = QHBoxLayout()
        projects_header.addWidget(self.projects_title)
        projects_header.addStretch()
        self.add_project_button = QPushButton()
        self.add_project_button.setCursor(Qt.PointingHandCursor)
        from services.security_context import current_user
        active = current_user.get()
        self.add_project_button.setVisible(not active or "projects.write" in active.get("permissions", ()))
        self.add_project_button.clicked.connect(self.add_project)
        projects_header.addWidget(self.add_project_button)
        projects_layout.addLayout(projects_header)

        self.projects_table = self.create_table(3)
        self.projects_table.doubleClicked.connect(self.open_selected_project)
        self.add_project_button.setObjectName("editButton")
        projects_layout.addWidget(self.projects_table)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.projects_section, self.t("projects"))

        # 3. История записей
        self.appointments_section = QFrame()
        self.appointments_section.setObjectName("section")

        appointments_layout = QVBoxLayout(self.appointments_section)
        appointments_layout.setContentsMargins(18, 14, 18, 14)
        appointments_layout.setSpacing(10)

        self.appointments_title = QLabel()
        self.appointments_title.setObjectName("sectionTitle")
        appointments_layout.addWidget(self.appointments_title)

        self.appointments_table = self.create_table(4)
        appointments_layout.addWidget(self.appointments_table, 1)

        self.tabs.addTab(self.appointments_section, self.t("appointments"))
        self.history_table = self.create_table(4)
        self.tabs.addTab(self.history_table, "История работы" if self.language == "ru" else "Work history")
        for table in (self.appointments_table, self.history_table):
            table.doubleClicked.connect(self.open_selected_project)
        main_layout.addWidget(self.tabs, 1)

        # Нижняя панель действий
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        self.edit_button = QPushButton()
        self.edit_button.setObjectName("editButton")
        self.edit_button.setCursor(Qt.PointingHandCursor)
        self.edit_button.setMinimumWidth(160)
        self.edit_button.clicked.connect(self.request_edit)

        self.back_button = QPushButton()
        self.back_button.setObjectName("backButton")
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.setMinimumWidth(110)
        self.back_button.clicked.connect(self.close)

        buttons_layout.addWidget(self.edit_button)
        buttons_layout.addWidget(self.back_button)

        main_layout.addLayout(buttons_layout)
        self.update_texts()

    def update_texts(self):
        self.title_label.setText(self.t("client_card_title"))
        self.section_title.setText(self.t("client_main_info"))

        self.name_title_label.setText(self.t("client_full_name"))
        self.phone_title_label.setText(self.t("client_phone"))
        self.email_title_label.setText(self.t("client_email"))

        self.projects_title.setText(self.t("client_projects"))
        self.add_project_button.setText("+ " + self.t("project_new"))
        self.projects_table.setHorizontalHeaderLabels([
            self.t("col_project"),
            self.t("col_cost"),
            self.t("col_status")
        ])

        self.appointments_title.setText(self.t("client_appointments"))
        self.appointments_table.setHorizontalHeaderLabels([
            self.t("col_date_time"),
            self.t("col_project"),
            self.t("col_status"),
            self.t("client_notes")
        ])

        self.history_table.setHorizontalHeaderLabels([
            self.t("col_date_time"), self.t("col_project"), "№",
            "Выполненная работа" if self.language == "ru" else "Work performed"])
        self.tabs.setTabText(0, self.t("projects"))
        self.tabs.setTabText(1, self.t("appointments"))
        self.tabs.setTabText(2, "История работы" if self.language == "ru" else "Work history")
        self.edit_button.setText(self.t("edit"))
        self.back_button.setText(self.t("back"))

    def create_field(self, layout):
        field = QVBoxLayout()
        field.setSpacing(4)

        title_label = QLabel()
        title_label.setObjectName("fieldLabel")

        value_label = QLabel("—")
        value_label.setObjectName("fieldValue")
        value_label.setWordWrap(True)

        field.addWidget(title_label)
        field.addWidget(value_label)
        layout.addLayout(field)

        return title_label, value_label

    def create_table(self, column_count):
        table = QTableWidget()
        table.setColumnCount(column_count)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setAlternatingRowColors(True)
        return table

    def apply_theme(self):
        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QDialog {{
                background-color: transparent;
            }}

            QWidget#mainContainer {{
                background-color: {c["BG"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 14px;
            }}

            QLabel {{
                color: {c["WHITE"]};
                font-family: Arial, Segoe UI, sans-serif;
                background-color: transparent;
                border: none;
            }}

            QLabel#cardTitle {{
                font-size: {s["title"] - 4}px;
                font-weight: bold;
                color: {c["WHITE"]};
            }}

            QLabel#sectionTitle {{
                font-size: {s["h2"]}px;
                font-weight: bold;
                color: {c["BLUE_HOVER"] if self.theme == "dark" else c["BLUE"]};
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

            QTabWidget::pane {{ border: 0; }}
            QTabBar::tab {{ background: {c['PANEL']}; color: {c['WHITE']}; padding: 10px 20px;
                border-radius: 6px; margin-right: 6px; margin-bottom: 6px; }}
            QTabBar::tab:selected {{ background: {c['BLUE']}; color: white; }}
            QFrame#section {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 10px;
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

            QPushButton {{
                border-radius: 7px;
                padding: {s["padding"]}px 16px;
                font-size: {s["button"]}px;
                font-weight: bold;
                font-family: Arial, Segoe UI, sans-serif;
            }}

            QPushButton#editButton {{
                background-color: {c["BLUE"]};
                color: white;
                border: none;
            }}

            QPushButton#editButton:hover {{
                background-color: {c["BLUE_HOVER"]};
            }}

            QPushButton#backButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
            }}

            QPushButton#backButton:hover {{
                border: 1px solid {c["BLUE"]};
            }}

            QPushButton#minButton, QPushButton#closeButton {{
                padding: 0;
                background-color: transparent;
                color: {c["MUTED"]};
                border: none;
                font-size: 18px;
            }}

            QPushButton#minButton:hover {{
                color: {c["WHITE"]};
                background-color: {c["SELECTED"]};
            }}

            QPushButton#closeButton:hover {{
                background-color: {c["RED"]};
                color: white;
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

            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}
        """)

    def load_data(self):
        data = get_client_details(self.client_id)
        if not data:
            return

        client = data
        self.name_label.setText(str(client.get("full_name") or "—"))
        self.phone_label.setText(str(client.get("phone") or "—"))
        self.email_label.setText(str(client.get("email") or "—"))

        notes = client.get("notes")
        notes_prefix = self.t("client_notes")
        self.notes_label.setText(f"{notes_prefix}: {notes}" if notes else f"{notes_prefix}: —")

        # Проекты
        projects = data.get("projects", [])
        if not projects:
            self.projects_table.setRowCount(1)
            empty_item = QTableWidgetItem(self.t("client_no_projects"))
            empty_item.setForeground(Qt.GlobalColor.gray)
            self.projects_table.setItem(0, 0, empty_item)
            for col in range(1, 3):
                self.projects_table.setItem(0, col, QTableWidgetItem(""))
        else:
            self.projects_table.setRowCount(len(projects))
            for row, project in enumerate(projects):
                project_items = [
                    QTableWidgetItem(str(project.get("name") or "—")),
                    QTableWidgetItem(format_money(project.get("price"), self.language)),
                ]
                project_status = self.translate_project_status(project.get("status"))
                project_items.append(QTableWidgetItem(project_status))
                for column, item in enumerate(project_items):
                    item.setData(Qt.ItemDataRole.UserRole, project.get("id"))
                    self.projects_table.setItem(row, column, item)

        # Записи
        appointments = data.get("appointments", [])
        if not appointments:
            self.appointments_table.setRowCount(1)
            empty_item = QTableWidgetItem(self.t("client_no_appointments"))
            empty_item.setForeground(Qt.GlobalColor.gray)
            self.appointments_table.setItem(0, 0, empty_item)
            for col in range(1, 4):
                self.appointments_table.setItem(0, col, QTableWidgetItem(""))
        else:
            self.appointments_table.setRowCount(len(appointments))
            for row, appointment in enumerate(appointments):
                values = [
                    format_date(appointment.get("date"), self.language),
                    appointment.get("project", "—"),
                    translate_value(appointment.get("status"), APPOINTMENT_STATUSES, self.language),
                    appointment.get("notes", "—")
                ]
                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value or "—"))
                    item.setData(Qt.ItemDataRole.UserRole, appointment.get("project_id"))
                    self.appointments_table.setItem(row, column, item)

        history = data.get("history", [])
        self.history_table.setRowCount(len(history))
        for row, (date, pid, name, number, notes) in enumerate(history):
            for col, value in enumerate((format_date(date, self.language), name, number or "—", notes or "—")):
                item = QTableWidgetItem(str(value))
                item.setData(Qt.UserRole, pid)
                item.setToolTip(str(value))
                self.history_table.setItem(row, col, item)

    def open_selected_project(self):
        table = (self.projects_table, self.appointments_table, self.history_table)[self.tabs.currentIndex()]
        row = table.currentRow()
        if row < 0:
            return
        item = table.item(row, 0)
        project_id = item.data(Qt.ItemDataRole.UserRole) if item else None
        if not project_id:
            return
        from views.project_card import ProjectCardDialog
        dialog = ProjectCardDialog(project_id, self, settings=self.settings)
        dialog.exec()
        self.load_data()

    def add_project(self):
        from views.project_editor import ProjectDialog

        dialog = ProjectDialog(
            self,
            settings=self.settings,
            client_id=self.client_id,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved:
            self.load_data()

    def request_edit(self):
        self.edit_requested.emit()
        self.load_data()

    def title_mouse_press(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )
            event.accept()

    def title_mouse_move(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and not self.drag_position.isNull():
            self.move(
                event.globalPosition().toPoint()
                - self.drag_position
            )
            event.accept()
