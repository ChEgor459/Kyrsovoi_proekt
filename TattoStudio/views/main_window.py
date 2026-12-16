from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QStackedWidget, QDialog
from PySide6.QtCore import Qt
from services.settings_service import get_user_settings
from services.ui_service import get_controls_stylesheet, get_theme, get_font_scale, tr
from views.clients_page import ClientsPage
from views.projects_page import ProjectsPage
from views.appointments_page import AppointmentsPage
from views.statistics_page import StatisticsPage
from views.settings_page import SettingsPage, ConfirmLeaveDialog
from .main_dashboard import DashboardMixin, ToggleSelectionTableWidget
from widgets.confirmation_dialogs import ExitDialog

NAVIGATION_KEYS = [
    ("Главная", "dashboard"),
    ("Клиенты", "clients"),
    ("Записи", "appointments"),
    ("Проекты", "projects"),
    ("Статистика", "statistics"),
    ("Настройки", "settings")
]

class MainWindow(DashboardMixin, QMainWindow):

    def __init__(self, user):
        super().__init__()

        self.user = user
        self.settings = get_user_settings(self.user["id"])

        self.colors = get_theme(
            self.settings.get("theme", "dark")
        )

        self.language = self.settings.get("language", "ru")
        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        self.setWindowTitle("TattooStudio")
        self.setMinimumSize(1100, 700)

        self.build_interface()
        self.apply_settings(self.settings)

        self.showFullScreen()


    def text(self, key):
        return tr(self.language, key)


    def translate_navigation(self, russian_title):
        keys = dict(NAVIGATION_KEYS)
        key = keys.get(russian_title)

        if key:
            return self.text(key)

        return russian_title


    def apply_theme(self):
        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QMainWindow, QWidget#central {{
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

            QFrame#topbar {{
                background-color: {c["PANEL"]};
                border-bottom: 1px solid {c["BORDER"]};
            }}

            QFrame#statCard, QFrame#contentCard {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 12px;
            }}

            QLabel#statValue {{
                color: {c["WHITE"]};
                font-size: {s["title"]}px;
                font-weight: bold;
            }}

            QLabel#statTitle {{
                color: {c["MUTED"]};
                font-size: {s["base"]}px;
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

        self.logo.setStyleSheet(
            f"""
            color: {c['LINK']};
            font-size: {s['title']}px;
            font-weight: bold;
            padding: 5px;
            """
        )

        self.user_label.setStyleSheet(
            f"""
            color: {c['LINK']};
            font-size: {s['base']}px;
            """
        )

        self.page_label.setStyleSheet(
            f"""
            font-size: {s['h2']}px;
            font-weight: bold;
            """
        )

        self.dashboard_heading.setStyleSheet(
            f"""
            font-size: {s['title']}px;
            font-weight: bold;
            """
        )

        self.dashboard_description.setStyleSheet(
            f"font-size: {s['base']}px;"
        )

        self.appointments_title.setStyleSheet(
            f"font-size: {s['h2']}px; font-weight: bold;"
        )

        self.projects_title.setStyleSheet(
            f"font-size: {s['h2']}px; font-weight: bold;"
        )

        self.exit_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {c["RED"]};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 13px 16px;
                text-align: left;
                font-size: {s["button"]}px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: {c["RED_HOVER"]};
            }}
        """)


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
        sidebar_layout.addSpacing(25)

        self.stack = QStackedWidget()
        self.nav_buttons = []
        self.pages = {}
        self.page_factories = {}

        self.dashboard_page = self.create_dashboard_page()
        self.stack.addWidget(self.dashboard_page)
        self.pages["Главная"] = self.dashboard_page

        for title, key in NAVIGATION_KEYS:

            button = QPushButton(self.text(key))
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            button.clicked.connect(
                lambda checked=False, t=title: self.navigate(t)
            )

            sidebar_layout.addWidget(button)
            self.nav_buttons.append(button)

            permission = {"Клиенты": "clients.read", "Записи": "appointments.read", "Проекты": "projects.read", "Статистика": "statistics.read", "Настройки": "settings.write"}.get(title)
            if permission and permission not in self.user.get("permissions", ()):
                button.hide()
                continue
            if title == "Главная":
                continue

            factories = {"Клиенты": ClientsPage, "Записи": AppointmentsPage,
                         "Проекты": ProjectsPage, "Статистика": StatisticsPage}
            if title == "Настройки":
                self.page_factories[title] = lambda: SettingsPage(
                    user_id=self.user["id"], on_settings_saved=self.apply_settings,
                    on_back=lambda: self.navigate("Главная"))
            elif title in factories:
                self.page_factories[title] = lambda cls=factories[title]: cls(settings=self.settings)
            page = QWidget()
            self.stack.addWidget(page)
            self.pages[title] = page

        sidebar_layout.addStretch()

        self.exit_button = QPushButton(self.text("exit"))
        self.exit_button.setObjectName("navButton")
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

        self.page_label = QLabel(self.text("dashboard"))

        topbar_layout.addWidget(self.page_label)
        topbar_layout.addStretch()

        role = self.user["role"]

        if self.language == "en":
            role = {
                "Мастер": "Master",
                "Администратор": "Administrator"
            }.get(role, role)

        self.user_label = QLabel(
            f"{self.user['full_name']}  |  {role}"
        )

        topbar_layout.addWidget(self.user_label)

        right_layout.addWidget(topbar)
        right_layout.addWidget(self.stack)

        main_layout.addWidget(self.sidebar)
        main_layout.addLayout(right_layout)

        self.apply_theme()
        self.navigate("Главная")


    def create_placeholder_page(self, title):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(35, 35, 35, 35)

        heading = QLabel(self.translate_navigation(title))

        description = QLabel(
            "Раздел будет реализован в соответствии с техническим заданием."
            if self.language == "ru"
            else "This section will be implemented according to the technical specification."
        )

        layout.addWidget(heading)
        layout.addWidget(description)
        layout.addStretch()

        return page


    def navigate(self, title):
        if title not in self.pages:
            return

        current_widget = self.stack.currentWidget()
        settings_page = self.pages.get("Настройки")

        if current_widget == settings_page and title != "Настройки":

            if (
                hasattr(settings_page, "has_unsaved_changes")
                and settings_page.has_unsaved_changes()
            ):
                dialog = ConfirmLeaveDialog(
                    self.settings.get("language", "ru"),
                    self.settings.get("theme", "dark"),
                    self
                )

                if dialog.exec() != QDialog.DialogCode.Accepted:
                    for button, (russian_title, key) in zip(
                        self.nav_buttons, NAVIGATION_KEYS
                    ):
                        button.setChecked(
                            russian_title == "Настройки"
                        )
                    return

                settings_page.reset_changes()

        if title in self.page_factories:
            factory = self.page_factories[title]
            page = factory()
            if title == "Настройки" and hasattr(page, "apply_settings"):
                page.apply_settings(self.settings)
            if hasattr(page, "back_requested"):
                page.back_requested.connect(lambda: self.navigate("Главная"))
            old = self.pages[title]
            self.stack.removeWidget(old); old.deleteLater()
            self.pages[title] = page
            self.stack.addWidget(page)
            del self.page_factories[title]
        elif title == "Главная":
            self.load_dashboard_data()
        elif title == "Проекты":
            self.pages[title].load_projects()
        elif title == "Записи":
            self.pages[title].refresh_data()
        elif title == "Статистика":
            self.pages[title].update_statistics()
        self.page_label.setText(self.translate_navigation(title))
        self.stack.setCurrentWidget(self.pages[title])

        for button, (russian_title, key) in zip(
            self.nav_buttons, NAVIGATION_KEYS
        ):
            button.setChecked(russian_title == title)


    def apply_settings(self, settings):
        self.settings = dict(settings or {})

        self.language = self.settings.get("language", "ru")

        self.colors = get_theme(
            self.settings.get("theme", "dark")
        )

        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        self.apply_font_size()
        self.apply_theme()
        self.translate_dashboard()
        self.load_dashboard_data()

        self.appointments_card.setVisible(
            self.settings.get(
                "show_upcoming_appointments", True
            )
        )

        for button, (russian_title, key) in zip(
            self.nav_buttons, NAVIGATION_KEYS
        ):
            button.setText(self.text(key))

        self.exit_button.setText(self.text("exit"))

        role = self.user["role"]

        if self.language == "en":
            role = {
                "Мастер": "Master",
                "Администратор": "Administrator"
            }.get(role, role)

        self.user_label.setText(
            f"{self.user['full_name']}  |  {role}"
        )

        current_page = next(
            (
                title for title, page in self.pages.items()
                if page == self.stack.currentWidget()
            ),
            "Главная"
        )

        self.page_label.setText(
            self.translate_navigation(current_page)
        )

        for page_name, page_widget in self.pages.items():
            if (
                hasattr(page_widget, "apply_settings")
            ):
                try:
                    page_widget.apply_settings(self.settings)
                except Exception as error:
                    print(
                        f"Error applying settings to "
                        f"{page_name}: {error}"
                    )

        self.update()


    def apply_font_size(self):
        font_sizes = {
            "small": 12,
            "normal": 14,
            "large": 16
        }

        font_size = font_sizes.get(
            self.settings.get("font_size", "normal"),
            14
        )

        app = QApplication.instance()

        if app:
            font = app.font()
            font.setPointSize(font_size)
            app.setFont(font)


    def refresh_settings(self):
        self.settings = get_user_settings(
            self.user["id"]
        )

        self.apply_settings(self.settings)


    def confirm_exit(self):
        dialog = ExitDialog(
            language=self.language,
            colors=self.colors,
            font_size=self.settings.get("font_size", "normal"),
            parent=self
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            QApplication.quit()
