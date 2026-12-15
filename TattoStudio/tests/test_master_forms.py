"""Qt smoke checks for the master-facing forms and project media controls."""
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from database.base import Base  # noqa: E402
from models.client import Client  # noqa: E402,F401
from models.project import Project  # noqa: E402,F401
from models.sketch import Sketch  # noqa: E402,F401
from models.photo import Photo  # noqa: E402,F401
from models.user import User  # noqa: E402,F401
from models.audit_log import AuditLog  # noqa: E402,F401
from services import client_service, project_service, appointment_service  # noqa: E402
from views import project_data
from views import client_card, project_card, clients_page, projects_page, appointments_page, settings_page  # noqa: E402


class MasterFormsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.db)
        client_service.engine = self.db
        project_service.engine = self.db
        appointment_service.engine = self.db
        project_card.engine = self.db
        project_data.engine = self.db
        self.client_id = client_service.add_client("Тест", "", "", "")
        with Session(self.db) as session:
            project = Project(client_id=self.client_id, name="Проект", total_price=1000, status="Новый")
            session.add(project)
            session.commit()
            self.project_id = project.id

    def tearDown(self):
        self.db.dispose()

    def test_back_signals_are_exposed(self):
        clients = clients_page.ClientsPage(settings={"language": "ru", "theme": "light"})
        projects = projects_page.ProjectsPage(settings={"language": "ru", "theme": "light"})
        appointments = appointments_page.AppointmentsPage(settings={"language": "ru", "theme": "light"})
        received = []
        clients.back_requested.connect(lambda: received.append("clients"))
        projects.back_requested.connect(lambda: received.append("projects"))
        appointments.back_requested.connect(lambda: received.append("appointments"))
        clients.back_button.click(); projects.back_button.click(); appointments.back_button.click()
        self.assertEqual(received, ["clients", "projects", "appointments"])
        clients.close(); projects.close(); appointments.close()

    def test_project_gallery_and_open_button_use_real_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sample.png")
            image = QImage(40, 30, QImage.Format.Format_RGB32)
            image.fill(0xFF3366CC)
            self.assertTrue(image.save(path))
            with Session(self.db) as session:
                session.add(Sketch(project_id=self.project_id, title="Эскиз", file_path=path, description=""))
                session.add(Photo(project_id=self.project_id, file_path=path, description=""))
                session.commit()
            project_data.get_project_details = lambda _id: {
                "id": self.project_id, "name": "Проект", "client": "Тест",
                "tattoo_location": "Рука", "tattoo_size": "10", "total_price": 1000,
                "status": "Новый", "created_at": datetime.now(), "description": ""
            }
            project_card.ErrorDialog.show = staticmethod(lambda *args, **kwargs: print('dialog error', args[1] if len(args) > 1 else args))
            dialog = project_card.ProjectCardDialog(self.project_id, settings={"language": "ru", "theme": "light"})
            self.assertGreaterEqual(dialog.galleries["sketches"].count(), 1)
            self.assertGreaterEqual(dialog.galleries["photos"].count(), 1)
            self.assertTrue(hasattr(dialog, "open_selected_file"))
            dialog.close()

    def test_settings_confirmation_cancel_does_not_save(self):
        settings_page.get_user_settings = lambda _id: {"language": "ru", "theme": "dark", "font_size": "normal", "confirm_delete": True}
        settings_page.save_user_settings = lambda *_args: (_ for _ in ()).throw(AssertionError("save must not run"))
        settings_page.ConfirmDialog.ask = staticmethod(lambda *_args, **_kwargs: False)
        page = settings_page.SettingsPage(1)
        page.theme_combo.setCurrentIndex(1)
        page.save_settings()
        self.assertEqual(page.original_settings["theme"], "dark")
        page.close()


if __name__ == "__main__":
    unittest.main()
