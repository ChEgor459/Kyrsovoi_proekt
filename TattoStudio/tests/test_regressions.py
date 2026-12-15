import unittest
from unittest.mock import patch
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import QWidget

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import init_db
from models.user import Role, RolePermission, User
from models.client import Client
from services import authorization_service
from services import admin_service, admin_management_service, settings_service
from services.security_context import current_user, interactive_app
from services.settings_service import validate_settings
from views.login_window import LoginWindow
from views.main_window import MainWindow


class RegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        init_db.Base.metadata.create_all(self.engine)
        self.patch = patch.object(authorization_service, "engine", self.engine)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.engine.dispose()

    def test_inactive_user_cannot_keep_permissions(self):
        with Session(self.engine) as session:
            role = Role(name="Мастер")
            session.add(role)
            session.flush()
            user = User(
                username="blocked",
                full_name="Blocked",
                password_hash="hash",
                role_id=role.id,
                is_active=False,
            )
            session.add(user)
            session.commit()
            user_id = user.id

        self.assertFalse(
            authorization_service.has_permission(
                {"id": user_id, "role": "Мастер"}, "clients.read"
            )
        )

    def test_configured_role_with_no_permissions_stays_empty(self):
        with Session(self.engine) as session:
            role = Role(name="Оператор")
            session.add(role)
            session.flush()
            session.add(RolePermission(role_id=role.id, permission="__configured__"))
            session.commit()
            role_id = role.id

        self.assertEqual(authorization_service.role_permissions(role_id), set())
        self.assertFalse(
            authorization_service.has_permission(
                {"role": "Оператор"}, "clients.read"
            )
        )

    def test_invalid_settings_are_replaced_with_safe_defaults(self):
        result = validate_settings(
            {
                "language": "xx",
                "theme": "solarized",
                "font_size": "huge",
                "confirm_delete": "yes",
                "show_upcoming_appointments": 1,
            }
        )
        self.assertEqual(result["language"], "ru")
        self.assertEqual(result["theme"], "dark")
        self.assertEqual(result["font_size"], "normal")
        self.assertTrue(result["confirm_delete"])
        self.assertTrue(result["show_upcoming_appointments"])

    def test_login_language_selector_updates_labels_and_global_settings(self):
        with patch(
            "views.login_window.save_user_settings"
        ) as save_settings:
            window = LoginWindow(
                settings={"language": "ru", "theme": "dark", "font_size": "normal"}
            )
            self.assertEqual(window.language_combo.count(), 2)
            window.language_combo.setCurrentIndex(1)
            self.assertEqual(window.language, "en")
            self.assertEqual(window.login_button.text(), "Log In")
            save_settings.assert_called_once()
            self.assertIsNone(save_settings.call_args.args[0])
            window.close()

    def test_main_window_defers_secondary_pages_until_navigation(self):
        class DummyPage(QWidget):
            def __init__(self, *args, **kwargs):
                super().__init__()
                self.received_settings = None

            def apply_settings(self, settings):
                self.received_settings = dict(settings)

        user = {
            "id": 1,
            "full_name": "Master",
            "role": "Мастер",
            "permissions": [
                "clients.read", "appointments.read", "projects.read",
                "statistics.read", "settings.write",
            ],
        }
        dashboard = {
            "clients_count": 0,
            "projects_count": 0,
            "active_projects_count": 0,
            "total_payments": 0,
            "appointments": [],
            "recent_projects": [],
        }
        with patch("views.main_window.get_user_settings", return_value={}), \
             patch("views.main_dashboard.get_dashboard_data", return_value=dashboard), \
             patch.multiple(
                 "views.main_window",
                 ClientsPage=DummyPage,
                 AppointmentsPage=DummyPage,
                 ProjectsPage=DummyPage,
                 StatisticsPage=DummyPage,
                 SettingsPage=DummyPage,
             ):
            window = MainWindow(user)
            self.assertIn("Клиенты", window.page_factories)
            self.assertNotIsInstance(window.pages["Клиенты"], DummyPage)
            window.navigate("Клиенты")
            self.assertIsInstance(window.pages["Клиенты"], DummyPage)
            self.assertNotIn("Клиенты", window.page_factories)
            window.apply_settings({"language": "en", "theme": "light", "font_size": "large"})
            self.assertEqual(window.pages["Клиенты"].received_settings["language"], "en")
            window.close()

    def test_interactive_anonymous_orm_write_is_denied(self):
        app_token = interactive_app.set(True)
        user_token = current_user.set(None)
        try:
            with Session(self.engine) as session:
                session.add(Client(full_name="Unauthenticated"))
                with self.assertRaises(PermissionError):
                    session.commit()
        finally:
            current_user.reset(user_token)
            interactive_app.reset(app_token)

    def test_interactive_anonymous_admin_reads_and_role_delete_are_denied(self):
        app_token = interactive_app.set(True)
        user_token = current_user.set(None)
        try:
            with self.assertRaises(PermissionError):
                admin_service.list_logs()
            with self.assertRaises(PermissionError):
                admin_service.list_backups()
            with self.assertRaises(PermissionError):
                admin_management_service.delete_role(1)
        finally:
            current_user.reset(user_token)
            interactive_app.reset(app_token)

    def test_interactive_user_cannot_change_another_users_settings(self):
        app_token = interactive_app.set(True)
        user_token = current_user.set({"id": 10, "role": "Мастер"})
        try:
            with self.assertRaises(PermissionError):
                settings_service.save_user_settings(11, {"language": "en"})
        finally:
            current_user.reset(user_token)
            interactive_app.reset(app_token)


if __name__ == "__main__":
    unittest.main()
