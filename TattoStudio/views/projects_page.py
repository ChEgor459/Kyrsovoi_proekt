from services.ui_styles import get_dropdown_stylesheet
from PySide6.QtWidgets import QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
from widgets.dropdown import DropdownComboBox
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from .project_helpers import format_money
from views.project_card import ProjectCardDialog
from services.project_service import get_projects, count_projects, delete_project
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import InfoDialog, WarningDialog, ErrorDialog, ConfirmDialog
from .project_editor import ProjectDialog

class ProjectsPage(QWidget):

    back_requested = Signal()

    def __init__(self, parent=None, settings=None):
        super().__init__(parent)

        self.setObjectName("projectsPage")
        self.projects = []
        self.page_size = 100
        self.page = 0
        self.filter_signature = None
        self.settings = dict(settings or {})
        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.build_ui()
        self.apply_theme()
        self.load_projects()

    def t(self, key, **kwargs):
        return tr(self.language, key, **kwargs)

    def apply_settings(self, settings):
        self.settings = dict(settings or {})
        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.apply_theme()
        self.update_texts()
        self.load_projects()

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(16)

        # Заголовок
        header = QHBoxLayout()

        self.title_label = QLabel()
        self.title_label.setObjectName("headingTitle")

        self.count_label = QLabel()
        self.count_label.setObjectName("countMuted")

        header.addWidget(self.title_label)
        header.addStretch()
        header.addWidget(self.count_label)

        layout.addLayout(header)

        # Поиск и фильтр
        filters = QHBoxLayout()
        filters.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.textChanged.connect(self.load_projects)

        self.status_filter = DropdownComboBox()
        self.status_filter.setCursor(Qt.PointingHandCursor)
        self.status_filter.currentTextChanged.connect(self.load_projects)

        filters.addWidget(self.search_input, 3)
        filters.addWidget(self.status_filter, 1)

        layout.addLayout(filters)

        # Кнопки действий
        actions = QHBoxLayout()
        actions.setSpacing(10)

        self.add_button = QPushButton()
        self.add_button.setObjectName("primaryButton")
        self.add_button.setCursor(Qt.PointingHandCursor)
        self.add_button.clicked.connect(self.add_project)

        self.open_button = QPushButton()
        self.open_button.setObjectName("secondaryButton")
        self.open_button.setCursor(Qt.PointingHandCursor)
        self.open_button.clicked.connect(self.open_project)

        self.edit_button = QPushButton()
        self.edit_button.setObjectName("secondaryButton")
        self.edit_button.setCursor(Qt.PointingHandCursor)
        self.edit_button.clicked.connect(self.edit_project)

        self.delete_button = QPushButton()
        self.delete_button.setObjectName("dangerButton")
        self.delete_button.setCursor(Qt.PointingHandCursor)
        self.delete_button.clicked.connect(self.remove_project)

        self.back_button = QPushButton()
        self.back_button.setObjectName("secondaryButton")
        self.back_button.clicked.connect(self.back_requested.emit)

        actions.addWidget(self.add_button)
        actions.addStretch()
        actions.addWidget(self.open_button)
        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        actions.addWidget(self.back_button)

        layout.addLayout(actions)

        # Таблица проектов
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setColumnHidden(0, True)

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(46)
        self.table.setAlternatingRowColors(True)

        self.table.cellDoubleClicked.connect(
            lambda row, column: self.open_project()
        )

        layout.addWidget(self.table)
        pager = QHBoxLayout()
        self.previous_button = QPushButton()
        self.next_button = QPushButton()
        self.page_label = QLabel()
        self.previous_button.setObjectName("secondaryButton")
        self.next_button.setObjectName("secondaryButton")
        self.previous_button.clicked.connect(lambda: self.change_page(-1))
        self.next_button.clicked.connect(lambda: self.change_page(1))
        pager.addWidget(self.previous_button); pager.addWidget(self.page_label)
        pager.addWidget(self.next_button); pager.addStretch()
        layout.addLayout(pager)
        self.update_texts()

    def change_page(self, delta):
        self.page = max(0, self.page + delta)
        self.load_projects()

    def update_texts(self):
        self.previous_button.setText("Предыдущая" if self.language == "ru" else "Previous")
        self.next_button.setText("Следующая" if self.language == "ru" else "Next")
        self.title_label.setText(self.t("projects_heading"))
        self.search_input.setPlaceholderText(self.t("projects_search_placeholder"))

        current_filter = self.status_filter.currentIndex()
        self.status_filter.blockSignals(True)
        self.status_filter.clear()
        self.status_filter.addItems([
            self.t("all_statuses"),
            self.t("status_new"),
            self.t("status_in_progress"),
            self.t("status_completed"),
            self.t("status_cancelled")
        ])
        if current_filter >= 0:
            self.status_filter.setCurrentIndex(current_filter)
        self.status_filter.blockSignals(False)

        self.add_button.setText(self.t("projects_add_button"))
        self.open_button.setText(self.t("open"))
        self.edit_button.setText(self.t("edit"))
        self.delete_button.setText(self.t("delete"))
        self.back_button.setText(self.t("back"))

        self.table.setHorizontalHeaderLabels([
            "ID",
            self.t("projects_col_name"),
            self.t("col_client"),
            self.t("projects_col_location"),
            self.t("projects_col_price"),
            self.t("col_status"),
            self.t("col_date_time")
        ])

    def apply_theme(self):
        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QWidget#projectsPage {{
                background-color: {c["BG"]};
                color: {c["WHITE"]};
                font-family: Arial, Segoe UI, sans-serif;
            }}

            QLabel {{ background-color: transparent; }}

            QLabel#headingTitle {{
                font-size: {s["title"]}px;
                font-weight: bold;
                color: {c["WHITE"]};
            }}

            QLabel#countMuted {{
                color: {c["MUTED"]};
                font-size: {s["base"]}px;
            }}

            QLineEdit, QComboBox {{
                background-color: {c["INPUT_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: {s["padding"]}px;
                font-size: {s["control"]}px;
            }}

            QLineEdit:focus, QComboBox:focus {{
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

            QPushButton#dangerButton {{
                background-color: {c["RED"]};
                color: white;
                border: none;
            }}

            QPushButton#dangerButton:hover {{
                background-color: {c["RED_HOVER"]};
            }}

            QTableWidget {{
                background-color: {c["TABLE_BG"]};
                alternate-background-color: {c["TABLE_ALT"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 8px;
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
            }}

            QScrollBar::handle:vertical {{
                background: {c["SCROLLBAR_HANDLE"]};
                border-radius: 4px;
            }}

            QScrollBar::handle:vertical:hover {{
                background: {c["BLUE"]};
            }}
        """ + get_dropdown_stylesheet(c))

    def load_projects(self):
        try:
            status_filter_text = self.status_filter.currentText()
            # Если выбран "Все" или "All statuses", передаем пустую строку
            if status_filter_text in (self.t("all_statuses"), "Все", "Все статусы", "All", "All statuses", ""):
                query_status = ""
            else:
                # Маппинг английских фильтров в базу данных
                status_map = {
                    self.t("status_new"): "Новый",
                    self.t("status_in_progress"): "В работе",
                    self.t("status_completed"): "Завершён",
                    self.t("status_cancelled"): "Отменён"
                }
                query_status = status_map.get(status_filter_text, status_filter_text)

            signature = (self.search_input.text().strip(), query_status)
            if signature != self.filter_signature:
                self.page = 0; self.filter_signature = signature
            total = count_projects(*signature)
            pages = max(1, (total + self.page_size - 1) // self.page_size)
            self.page = min(self.page, pages - 1)
            projects = get_projects(*signature, limit=self.page_size, offset=self.page * self.page_size)
            self.projects = projects
            for control in (self.previous_button, self.next_button, self.page_label):
                control.setVisible(pages > 1)
            self.previous_button.setEnabled(self.page > 0)
            self.next_button.setEnabled(self.page + 1 < pages)
            self.page_label.setText(("Страница" if self.language == "ru" else "Page") + f" {self.page + 1} / {pages}")

            self.table.setRowCount(0)
            self.table.setRowCount(len(projects))

            self.count_label.setText(
                self.t("projects_total", count=total)
            )

            for row, project in enumerate(projects):
                # Локализация отображения статуса
                raw_status = project.get("status") or ""
                disp_status = raw_status
                if self.language == "en":
                    disp_map = {
                        "Новый": "New",
                        "В работе": "In progress",
                        "Завершён": "Completed",
                        "Отменён": "Cancelled"
                    }
                    disp_status = disp_map.get(raw_status, raw_status)

                values = [
                    project["id"],
                    project["name"],
                    project["client"],
                    project["tattoo_location"] or "—",
                    format_money(project["total_price"], self.language),
                    disp_status,
                    project["created_at"]
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignVCenter |
                        Qt.AlignmentFlag.AlignLeft
                    )

                    if column == 5:
                        if raw_status == "Завершён":
                            item.setForeground(QColor(self.colors["GREEN"]))
                        elif raw_status == "Отменён":
                            item.setForeground(QColor(self.colors["RED"]))
                        elif raw_status == "В работе":
                            item.setForeground(QColor(self.colors["BLUE_HOVER"]))

                    self.table.setItem(row, column, item)

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                self.t("load_error", error=error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )

    def get_selected_project_data(self):
        row = self.table.currentRow() if self.table.selectedItems() else -1
        if row < 0:
            WarningDialog.show(
                self.t("warning"),
                self.t("projects_select_warning"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return None, None

        id_item = self.table.item(row, 0)
        name_item = self.table.item(row, 1)

        if id_item is None:
            return None, None

        try:
            return int(id_item.text()), name_item.text() if name_item else ""
        except (ValueError, TypeError):
            return None, None

    def add_project(self):
        dialog = ProjectDialog(self, settings=self.settings)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved:
            self.load_projects()

    def edit_project(self):
        project_id, _ = self.get_selected_project_data()
        if project_id is None:
            return

        project = next(
            (item for item in self.projects if item["id"] == project_id),
            None
        )

        if project is None:
            WarningDialog.show(
                self.t("warning"),
                self.t("no_projects_found"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            self.load_projects()
            return

        dialog = ProjectDialog(self, project, settings=self.settings)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved:
            self.load_projects()

    def open_project(self):
        project_id, _ = self.get_selected_project_data()
        if project_id is None:
            return

        dialog = ProjectCardDialog(project_id, self, settings=self.settings)
        dialog.exec()
        self.load_projects()

    def remove_project(self):
        project_id, project_name = self.get_selected_project_data()
        if project_id is None:
            return

        if self.settings.get("confirm_delete", True):
            confirm = ConfirmDialog.ask(
                title=self.t("project_delete_title"),
                message=self.t("project_delete_confirm", name=project_name or project_id),
                is_danger=True,
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            if not confirm:
                return

        try:
            delete_project(project_id)
            self.load_projects()
            InfoDialog.show(
                self.t("success"),
                self.t("project_deleted"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                self.t("project_delete_error", error=error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
