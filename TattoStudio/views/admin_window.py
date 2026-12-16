from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QStackedWidget, QAbstractItemView, QDialog, QLineEdit
from PySide6.QtCore import Qt, QItemSelectionModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import engine
from models.user import User, Role
from services.settings_service import get_user_settings
from services.ui_service import get_controls_stylesheet, get_theme, get_font_scale
from views.settings_page import SettingsPage, ConfirmLeaveDialog
from widgets.dialogs import ErrorDialog, InfoDialog
from services.authorization_service import has_permission
from .admin_pages import AdminPagesMixin
from .admin_users import AdminUsersMixin
from .admin_dialogs import UserDialog
from widgets.confirmation_dialogs import AdminConfirmDialog

NAVIGATION = [
    ("Главная", "home"),
    ("Пользователи", "users"),
    ("Роли и права", "roles"),
    ("Журнал действий", "logs"),
    ("Резервное копирование", "backups"),
    ("Статистика", "statistics"),
    ("Настройки", "settings")
]

class ToggleSelectionTableWidget(QTableWidget):

    def selectionCommand(self, index, event=None):
        if not index.isValid():
            return super().selectionCommand(index, event)

        selected_rows = {
            selected_index.row()
            for selected_index in self.selectionModel().selectedRows()
        }

        if index.row() in selected_rows:
            return (
                QItemSelectionModel.SelectionFlag.Toggle
                | QItemSelectionModel.SelectionFlag.Rows
            )

        return (
            QItemSelectionModel.SelectionFlag.ClearAndSelect
            | QItemSelectionModel.SelectionFlag.Rows
        )

class AdminWindow(AdminPagesMixin, AdminUsersMixin, QMainWindow):

    def __init__(self, user, settings=None):
        super().__init__()

        self.user = user
        self.settings = dict(
            settings or get_user_settings(user.get("id")) or {}
        )

        self.language = self.settings.get("language", "ru")
        self.colors = get_theme(self.settings.get("theme", "dark"))
        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        self.roles = []
        self.pages = {}
        self.nav_buttons = []
        self.users_data = []

        self.setWindowTitle("TattooStudio — Admin")
        self.setMinimumSize(1100, 700)

        self.load_roles()
        self.build_interface()
        self.apply_settings(self.settings)

        self.showFullScreen()


    def text(self, ru, en):
        return ru if self.language == "ru" else en


    def load_roles(self):
        try:
            with Session(engine) as session:
                roles = session.scalars(
                    select(Role).order_by(Role.id)
                ).all()

                self.roles = [
                    (role.id, role.name) for role in roles
                ]

        except Exception as error:
            self.roles = []
            print("Ошибка загрузки ролей:", error)


    def apply_theme(self):
        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QMainWindow, QWidget#central, QWidget#adminPage {{
                background-color: {c["BG"]};
            }}
            QLabel {{
                color: {c["WHITE"]};
                font-family: Arial, Segoe UI, sans-serif;
            }}
            QFrame#sidebar {{
                background-color: {c["PANEL"]};
                border-right: 1px solid {c["BORDER"]};
            }}
            QFrame#topbar {{
                background-color: {c["PANEL"]};
                border-bottom: 1px solid {c["BORDER"]};
            }}
            QFrame#contentCard {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 12px;
            }}
            QPushButton#navButton {{
                background-color: transparent;
                color: {c["MUTED"]};
                border: none;
                border-radius: 8px;
                text-align: left;
                padding: 13px 16px;
                font-size: {s["button"]}px;
            }}
            QPushButton#navButton:hover {{
                background-color: {c["SELECTED"]};
                color: {c["WHITE"]};
            }}
            QPushButton#navButton:checked {{
                background-color: {c["BLUE"]};
                color: white;
                font-weight: bold;
            }}
            QPushButton#actionButton {{
                background-color: {c["BLUE"]};
                color: white;
                border: none;
                border-radius: 7px;
                padding: 10px 15px;
                font-size: {s["button"]}px;
                font-weight: bold;
            }}
            QPushButton#actionButton:hover {{
                background-color: {c["BLUE_HOVER"]};
            }}
            QPushButton#secondaryButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: 10px 15px;
                font-size: {s["button"]}px;
            }}
            QPushButton#secondaryButton:hover {{
                background-color: {c["SELECTED"]};
            }}
            QPushButton#dangerButton {{
                background-color: {c["RED"]};
                color: white;
                border: none;
                border-radius: 7px;
                padding: 10px 15px;
                font-size: {s["button"]}px;
            }}
            QPushButton#dangerButton:hover {{
                background-color: {c["RED_HOVER"]};
            }}
            QLineEdit {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: 10px;
                font-size: {s["base"]}px;
            }}
            QLineEdit:focus {{
                border: 1px solid {c["BLUE"]};
            }}
            QTableWidget {{
                background-color: {c["PANEL"]};
                alternate-background-color: {c["TABLE_ALT"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                gridline-color: {c["BORDER"]};
                selection-background-color: {c["SELECTED"]};
                selection-color: {c["WHITE"]};
                font-size: {s["table"]}px;
            }}
            QTableWidget::item {{
                padding: {s["padding"]}px;
            }}
            QHeaderView::section {{
                background-color: {c["TABLE_BG"]};
                color: {c["MUTED"]};
                border: 1px solid {c["BORDER"]};
                padding: {s["padding"] + 2}px;
                font-weight: bold;
                font-size: {s["table"]}px;
            }}
            QTableCornerButton::section {{
                background-color: {c["TABLE_BG"]};
                border: 1px solid {c["BORDER"]};
            }}
        """)
        self.setStyleSheet(self.styleSheet() + get_controls_stylesheet(c, s))

        self.logo.setStyleSheet(f"""
            color: {c["LINK"]};
            font-size: {s["title"]}px;
            font-weight: bold;
            padding: 5px;
        """)

        self.page_label.setStyleSheet(
            f"font-size: {s['h2']}px; font-weight: bold;"
        )
        self.user_label.setStyleSheet(
            f"color: {c['LINK']}; font-size: {s['base']}px;"
        )
        self.section_title.setStyleSheet(
            f"font-size: {s['title']}px; font-weight: bold;"
        )


    def build_interface(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(235)

        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(15, 25, 15, 20)
        sidebar_layout.setSpacing(8)

        self.logo = QLabel("TattooStudio")
        sidebar_layout.addWidget(self.logo)

        self.admin_label = QLabel(
            self.text("ПАНЕЛЬ АДМИНИСТРАТОРА", "ADMIN PANEL")
        )
        sidebar_layout.addWidget(self.admin_label)
        sidebar_layout.addSpacing(20)

        self.stack = QStackedWidget()

        for title, key in NAVIGATION:
            button = QPushButton()
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, t=title: self.navigate(t)
            )
            required = {"users": "users.manage", "roles": "roles.manage", "logs": "audit.read", "backups": "backups.manage", "statistics": "statistics.read"}.get(key)
            summary_denied = key == "statistics" and self.user.get("role") != "Администратор"
            if summary_denied or (required and required not in self.user.get("permissions", [])):
                button.setVisible(False)

            sidebar_layout.addWidget(button)
            self.nav_buttons.append(button)

            if key == "home":
                page = self.create_home_page()
            elif key == "users":
                page = self.create_users_page()
            elif summary_denied or (required and not has_permission(self.user, required)):
                page = QWidget()
            elif key == "roles":
                page = self.create_roles_page()
            elif key == "settings":
                page = SettingsPage(
                    user_id=self.user["id"],
                    on_settings_saved=self.apply_settings,
                    on_back=lambda: self.navigate("Главная"),
                    show_upcoming_setting=False
                )
            else:
                page = self.create_admin_page(key)

            self.stack.addWidget(page)
            self.pages[title] = page

        sidebar_layout.addStretch()

        self.exit_button = QPushButton()
        self.exit_button.setObjectName("dangerButton")
        self.exit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.exit_button.clicked.connect(self.confirm_exit)
        sidebar_layout.addWidget(self.exit_button)

        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("topbar")
        topbar.setFixedHeight(75)

        topbar_layout = QHBoxLayout(topbar)
        topbar_layout.setContentsMargins(30, 10, 30, 10)

        self.page_label = QLabel()
        topbar_layout.addWidget(self.page_label)
        topbar_layout.addStretch()

        role = (
            "Администратор" if self.language == "ru" else "Administrator"
        )
        self.user_label = QLabel(
            f"{self.user.get('full_name', '')}  |  {role}"
        )
        topbar_layout.addWidget(self.user_label)

        right_layout.addWidget(topbar)
        right_layout.addWidget(self.stack)

        main_layout.addWidget(self.sidebar)
        main_layout.addLayout(right_layout)

        self.apply_theme()
        self.navigate("Главная")


    def create_users_page(self):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(18)

        self.section_title = QLabel()
        layout.addWidget(self.section_title)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            self.text(
                "Поиск по логину или ФИО...",
                "Search by username or name..."
            )
        )
        self.search_input.textChanged.connect(self.filter_users)

        self.add_button = QPushButton()
        self.add_button.setObjectName("actionButton")
        self.add_button.clicked.connect(self.add_user)

        self.edit_button = QPushButton()
        self.edit_button.setObjectName("secondaryButton")
        self.edit_button.clicked.connect(self.edit_user)

        self.block_button = QPushButton()
        self.block_button.setObjectName("dangerButton")
        self.block_button.clicked.connect(self.toggle_user_status)

        self.refresh_button = QPushButton()
        self.refresh_button.setObjectName("secondaryButton")
        self.refresh_button.clicked.connect(self.load_users)
        self.open_user_button = QPushButton(self.text("Открыть", "Open")); self.open_user_button.setObjectName("secondaryButton"); self.open_user_button.clicked.connect(self.open_selected_user)
        self.back_users_button = QPushButton(self.text("Назад", "Back")); self.back_users_button.setObjectName("secondaryButton"); self.back_users_button.clicked.connect(lambda: self.navigate("Главная"))

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(self.refresh_button)
        toolbar.addWidget(self.add_button)
        self.delete_user_button = QPushButton(self.text("Удалить", "Delete"))
        self.delete_user_button.setObjectName("dangerButton")
        self.delete_user_button.clicked.connect(self.delete_user)


        layout.addLayout(toolbar)

        card = QFrame()
        card.setObjectName("contentCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(15, 15, 15, 15)

        self.users_table = ToggleSelectionTableWidget()
        self.users_table.setColumnCount(4)
        self.users_table.setHorizontalHeaderLabels([
            "Логин", "ФИО", "Роль", "Статус"
        ])

        self.users_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.users_table.verticalHeader().setVisible(False)
        self.users_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.users_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.users_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.users_table.setAlternatingRowColors(True)
        self.users_table.setShowGrid(False)
        self.users_table.verticalHeader().setDefaultSectionSize(42)

        card_layout.addWidget(self.users_table)
        layout.addWidget(card, 1)

        self.users_count_label = QLabel()
        actions = QHBoxLayout()
        actions.addWidget(self.users_count_label, 1)
        for button in (self.open_user_button, self.edit_button, self.block_button,
                       self.delete_user_button, self.back_users_button):
            actions.addWidget(button)
        layout.addLayout(actions)
        self.users_table.itemSelectionChanged.connect(self.update_user_actions)
        self.users_table.cellDoubleClicked.connect(lambda *_: self.open_selected_user())
        page.refresh_data = self.load_users

        self.load_users()
        return page


    def load_users(self):
        if not has_permission(self.user, "users.manage"):
            self.users_data = []
            self.filter_users()
            return
        try:
            with Session(engine) as session:
                users = session.scalars(
                    select(User).order_by(User.id)
                ).all()

                self.users_data = [
                    {
                        "id": user.id,
                        "username": user.username,
                        "full_name": user.full_name,
                        "role_id": user.role_id,
                        "role": user.role.name,
                        "is_active": user.is_active
                    }
                    for user in users
                ]

            self.filter_users()

        except Exception as error:
            self.show_error(
                self.text(
                    "Не удалось загрузить пользователей",
                    "Failed to load users"
                ),
                str(error)
            )


    def open_selected_user(self):
        user = self.get_selected_user()
        if not user: return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.text("Карточка пользователя", "User card"))
        dialog.setMinimumWidth(390)
        dialog.setStyleSheet(f"QDialog {{background: {self.colors['BG']};}}")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        row = self.users_table.selectionModel().selectedRows()[0].row()
        for column in (1, 0, 2, 3):
            title = self.users_table.horizontalHeaderItem(column).text()
            value = self.users_table.item(row, column).text()
            label = QLabel(f"{title}   {value}")
            label.setTextFormat(Qt.PlainText)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            label.setWordWrap(True)
            layout.addWidget(label)
        back = QPushButton(self.text("Закрыть", "Close"))
        back.clicked.connect(dialog.accept)
        layout.addWidget(back)
        dialog.exec()
        dialog.deleteLater()

    def update_user_actions(self):
        selected = self.get_selected_user()
        self.open_user_button.setEnabled(bool(selected))
        self.edit_button.setEnabled(bool(selected))
        other = bool(selected and selected["id"] != self.user["id"])
        self.delete_user_button.setEnabled(other)
        self.block_button.setEnabled(other)
        blocked = selected and not selected["is_active"]
        self.block_button.setText(self.text("Разблокировать", "Unblock") if blocked
                                  else self.text("Заблокировать", "Block"))

    def filter_users(self):
        if not hasattr(self, "users_data"):
            return

        query = self.search_input.text().strip().lower()

        filtered = [
            user for user in self.users_data
            if query in user["username"].lower()
            or query in user["full_name"].lower()
        ]

        self.users_table.clearSelection()
        self.users_table.setRowCount(len(filtered))

        for row, user in enumerate(filtered):
            role_name = user["role"]

            if self.language == "en":
                role_name = {
                    "Мастер": "Master",
                    "Администратор": "Administrator"
                }.get(role_name, role_name)

            status = (
                self.text("Активен", "Active")
                if user["is_active"]
                else self.text("Заблокирован", "Blocked")
            )

            values = [
                user["username"],
                user["full_name"],
                role_name,
                status
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setData(Qt.ItemDataRole.UserRole, user["id"])
                item.setToolTip(str(value))
                self.users_table.setItem(row, column, item)

        for button in (self.edit_button, self.open_user_button, self.block_button, self.delete_user_button):
            button.setStyleSheet(f"QPushButton:disabled {{background: {self.colors['PANEL']}; color: {self.colors['MUTED']};}}")
        self.update_user_actions()
        self.users_count_label.setText(
            self.text(
                f"Всего пользователей: {len(self.users_data)}",
                f"Total users: {len(self.users_data)}"
            )
        )


    def get_selected_user(self):
        selected = self.users_table.selectionModel().selectedRows()

        if not selected:
            return None

        row = selected[0].row()
        item = self.users_table.item(row, 0)

        if not item:
            return None

        user_id = item.data(Qt.ItemDataRole.UserRole)

        return next(
            (user for user in self.users_data if user["id"] == user_id),
            None
        )


    def navigate(self, title):
        if title not in self.pages:
            return

        current_page = self.stack.currentWidget()
        settings_page = self.pages.get("Настройки")

        if current_page is settings_page and title != "Настройки":
            if settings_page.has_unsaved_changes():
                dialog = ConfirmLeaveDialog(
                    self.settings.get("language", "ru"),
                    self.settings.get("theme", "dark"),
                    self
                )

                if dialog.exec() != QDialog.DialogCode.Accepted:
                    self.update_navigation_selection("Настройки")
                    return

                settings_page.reset_changes()

        required = dict((name, {"users": "users.manage", "roles": "roles.manage", "logs": "audit.read", "backups": "backups.manage", "statistics": "statistics.read"}.get(key)) for name, key in NAVIGATION).get(title)
        if required and not has_permission(self.user, required):
            return
        self.stack.setCurrentWidget(self.pages[title])
        if hasattr(self.pages[title], "refresh_data"):
            self.pages[title].refresh_data()
        self.page_label.setText(self.get_page_title(title))
        self.update_navigation_selection(title)


    def get_page_title(self, title):
        translations = {
            "Главная": ("Главная", "Home"),
            "Пользователи": ("Пользователи", "Users"),
            "Роли и права": ("Роли и права", "Roles and permissions"),
            "Журнал действий": ("Журнал действий", "Action log"),
            "Резервное копирование": (
                "Резервное копирование", "Backup and restore"
            ),
            "Статистика": ("Статистика", "Statistics"),
            "Настройки": ("Настройки", "Settings")
        }

        ru, en = translations.get(title, (title, title))
        return self.text(ru, en)


    def update_navigation_selection(self, selected_title):
        for button, (title, key) in zip(self.nav_buttons, NAVIGATION):
            button.setChecked(title == selected_title)


    def apply_settings(self, settings):
        previous_settings = dict(self.settings)
        previous_language = self.language
        self.settings = dict(settings or {})
        self.language = self.settings.get("language", "ru")

        self.colors = get_theme(self.settings.get("theme", "dark"))
        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        self.apply_font_size()
        self.apply_theme()

        translations = {
            "home": ("Главная", "Home"),
            "users": ("Пользователи", "Users"),
            "roles": ("Роли и права", "Roles and permissions"),
            "logs": ("Журнал действий", "Action log"),
            "backups": ("Резервное копирование", "Backup and restore"),
            "statistics": ("Статистика", "Statistics"),
            "settings": ("Настройки", "Settings")
        }

        for button, (title, key) in zip(self.nav_buttons, NAVIGATION):
            ru, en = translations[key]
            button.setText(self.text(ru, en))

        self.admin_label.setText(self.text("ПАНЕЛЬ АДМИНИСТРАТОРА", "ADMIN PANEL"))
        self.admin_label.setStyleSheet(f"font-size: 10px; color: {self.colors['MUTED']}; padding: 5px;")
        self.exit_button.setText(self.text("Выход", "Exit"))

        role = (
            "Администратор" if self.language == "ru" else "Administrator"
        )
        self.user_label.setText(
            f"{self.user.get('full_name', '')}  |  {role}"
        )

        self.section_title.setText(
            self.text("Управление пользователями", "User management")
        )
        self.add_button.setText(self.text("Добавить", "Add"))
        self.edit_button.setText(self.text("Изменить", "Edit"))
        self.refresh_button.setText(self.text("Обновить", "Refresh"))
        self.open_user_button.setText(self.text("Открыть", "Open"))
        self.back_users_button.setText(self.text("Назад", "Back"))

        self.search_input.setPlaceholderText(
            self.text(
                "Поиск по логину или ФИО...",
                "Search by username or name..."
            )
        )

        self.users_table.setHorizontalHeaderLabels(
            ["Логин", "ФИО", "Роль", "Статус"]
            if self.language == "ru"
            else ["Username", "Full name", "Role", "Status"]
        )

        current_page = next(
            (
                title for title, page in self.pages.items()
                if page == self.stack.currentWidget()
            ),
            "Пользователи"
        )

        self.page_label.setText(self.get_page_title(current_page))
        self.update_navigation_selection(current_page)
        self.filter_users()
        self.delete_user_button.setText(self.text("Удалить", "Delete"))
        if "Настройки" in self.pages:
            self.pages["Настройки"].apply_settings(self.settings)
        if previous_settings != self.settings:
            for title, key in NAVIGATION:
                if key in {"users", "settings"} or title not in self.pages: continue
                old_page = self.pages[title]
                required = {"roles": "roles.manage", "logs": "audit.read", "backups": "backups.manage", "statistics": "statistics.read"}.get(key)
                if key == "statistics" and self.user.get("role") != "Администратор":
                    continue
                if required and not has_permission(self.user, required):
                    continue
                new_page = self.create_home_page() if key == "home" else (self.create_roles_page() if key == "roles" else self.create_admin_page(key))
                self.stack.removeWidget(old_page); old_page.deleteLater()
                self.stack.addWidget(new_page); self.pages[title] = new_page
            self.navigate(current_page)


    def apply_font_size(self):
        font_sizes = {
            "small": 12,
            "normal": 14,
            "large": 16
        }

        font_size = font_sizes.get(
            self.settings.get("font_size", "normal"), 14
        )

        app = QApplication.instance()

        if app:
            font = app.font()
            font.setPointSize(font_size)
            app.setFont(font)


    def show_info(self, title, message, **kwargs):
        kwargs.setdefault("parent", self)
        kwargs.setdefault("language", self.language)
        kwargs.setdefault("theme", self.settings.get("theme", "dark"))
        kwargs.setdefault("font_size", self.settings.get("font_size", "normal"))
        return InfoDialog.show(title, message, **kwargs)


    def show_error(self, title, message):
        ErrorDialog.show(
            title,
            message,
            parent=self,
            language=self.language,
            theme=self.settings.get("theme", "dark"),
            font_size=self.settings.get("font_size", "normal")
        )


    def confirm_exit(self):
        dialog = AdminConfirmDialog(
            self.text("Выход", "Exit"),
            self.text(
                "Вы действительно хотите завершить работу TattooStudio?",
                "Are you sure you want to exit TattooStudio?"
            ),
            language=self.language,
            colors=self.colors,
            font_size=self.settings.get("font_size", "normal"),
            parent=self
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            QApplication.quit()
