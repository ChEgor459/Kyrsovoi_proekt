import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import unittest
from unittest.mock import patch
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from PySide6.QtWidgets import QApplication, QTableWidget
import init_db
from models.user import Role, User
from models.client import Client
from models.project import Project
from models.audit_log import AuditLog
from services import admin_service, audit_navigation, authorization_service, statistics_service
from views import admin_window, admin_pages, admin_users


class AdminUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        init_db.Base.metadata.create_all(self.engine)
        self.patches = [patch.object(module, "engine", self.engine) for module in
                        (admin_window, admin_pages, admin_users, admin_service, audit_navigation, authorization_service, statistics_service)]
        for p in self.patches: p.start()
        with Session(self.engine) as s:
            role = Role(name="Администратор"); s.add(role); s.flush()
            user = User(username="admin", full_name="Admin", password_hash="x", role_id=role.id)
            client = Client(full_name="Client"); s.add_all([user, client]); s.flush()
            project = Project(client_id=client.id, name="Ink", total_price=100); s.add(project); s.flush()
            s.add(AuditLog(user_id=user.id, action="update", description=f"projects:{project.id}"))
            s.commit(); self.uid, self.rid, self.pid = user.id, role.id, project.id
        self.user = {"id": self.uid, "role": "Администратор", "full_name": "Admin",
                     "permissions": sorted(authorization_service.PERMISSIONS)}
        self.errors = []
        self.error_patch = patch.object(admin_window.AdminWindow, "show_error", side_effect=lambda *a: self.errors.append(a))
        self.error_patch.start()

    def tearDown(self):
        self.error_patch.stop()
        for p in reversed(self.patches): p.stop()
        self.engine.dispose()

    def test_home_and_context_link_use_existing_card(self):
        window = admin_window.AdminWindow(self.user, settings={"theme": "light", "language": "ru"})
        try:
            self.assertIs(window.stack.currentWidget(), window.pages["Главная"])
            self.assertFalse(hasattr(window, "data_button"))
            table = window.pages["Главная"].findChild(QTableWidget)
            with patch.object(admin_pages, "ProjectCardDialog") as dialog:
                window.open_log_object(table, 0, 3)
                self.assertEqual(dialog.call_args.args[0], self.pid)
                self.assertEqual(dialog.call_args.kwargs["settings"]["theme"], "light")
                dialog.return_value.exec.assert_called_once()
            window.apply_settings(dict(window.settings, theme="dark"))
            window.apply_settings(dict(window.settings, theme="light"))
            self.assertFalse(self.errors)
        finally: window.hide(); window.deleteLater()

    def test_restricted_admin_starts_without_access_errors(self):
        authorization_service.set_role_permissions(self.rid, {"audit.read"})
        user = dict(self.user, permissions=["audit.read"])
        window = admin_window.AdminWindow(user, settings={"theme": "light", "language": "ru"})
        try:
            table = window.pages["Главная"].findChild(QTableWidget)
            self.assertFalse(table.item(0, 3).toolTip())
            self.assertEqual(window.users_data, [])
            window.apply_settings(dict(window.settings, theme="dark"))
            self.assertFalse(self.errors)
        finally: window.hide(); window.deleteLater()

    def test_short_password_and_retry_without_losing_fields(self):
        from services.auth_service import verify_password
        from services.security_context import current_user
        from views.admin_dialogs import UserDialog
        with Session(self.engine) as session:
            session.add(Role(name="Мастер"))
            session.commit()
        token = current_user.set(self.user)
        self.addCleanup(current_user.reset, token)
        window = admin_window.AdminWindow(self.user, settings={"theme": "light", "language": "ru"})
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.hide)
        dialog = UserDialog(window.roles, parent=window, on_save=window._save_user)
        dialog.show()
        dialog.username_input.setText("admin")
        dialog.full_name_input.setText("Test artist")
        dialog.accept()
        self.assertIn("пароль", dialog.error_label.text())
        dialog.password_input.setText("1")
        dialog.accept()
        self.assertTrue(dialog.isVisible())
        self.assertIn("занят", dialog.error_label.text())
        self.assertEqual(dialog.full_name_input.text(), "Test artist")
        self.assertEqual(dialog.password_input.text(), "1")
        dialog.username_input.setText("artist")
        dialog.accept()
        self.assertTrue(dialog.result())
        window.load_users()
        data = next(u for u in window.users_data if u["username"] == "artist")
        self.assertEqual(data["role"], "Мастер")
        dialog = UserDialog(window.roles, user_data=data, parent=window, on_save=window._save_user)
        dialog.full_name_input.setText("Artist")
        dialog.accept()
        self.assertTrue(dialog.result())
        with Session(self.engine) as session:
            artist = session.get(User, data["id"])
            self.assertTrue(verify_password("1", artist.password_hash))
            self.assertEqual(artist.full_name, "Artist")
