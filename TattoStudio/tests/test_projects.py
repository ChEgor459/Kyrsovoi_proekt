"""Isolated CRUD checks for project business rules (no PostgreSQL required)."""
from pathlib import Path

import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.base import Base
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.session import TattooSession
from models.sketch import Sketch
from models.photo import Photo
from models.payment import Payment
from services import project_service


class ProjectServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        cls.previous_engine = project_service.engine
        project_service.engine = cls.engine
        with Session(cls.engine) as session:
            client = Client(full_name="Тестовый клиент", phone="+70000000000")
            session.add(client)
            session.commit()
            cls.client_id = client.id

    @classmethod
    def tearDownClass(cls):
        project_service.engine = cls.previous_engine

    def setUp(self):
        with Session(self.engine) as session:
            for model in (Payment, Photo, Sketch, TattooSession, Appointment, Project):
                session.query(model).delete()
            session.commit()

    def test_project_crud_and_financials(self):
        client_id = self.client_id
        project_service.add_project(client_id, "Эскиз", "", "Рука", "10 см", 10000, "Новый")
        row = project_service.get_projects()[0]
        self.assertEqual(row["name"], "Эскиз")
        project_service.update_project(row["id"], client_id, "Готовый проект", "", "Рука", "10 см", 12000, "В работе")

        with Session(project_service.engine) as session:
            session.add(Payment(project_id=row["id"], amount=2500))
            session.commit()
        self.assertEqual(project_service.get_project_financials(row["id"]), {
            "total": 12000.0, "paid": 2500.0, "debt": 9500.0
        })


    def test_project_validation_and_dependency_delete(self):
        client_id = self.client_id
        with self.assertRaises(ValueError):
            project_service.add_project(client_id, "", "", "", "", -1, "Новый")
        project_service.add_project(client_id, "Проект", "", "", "", 100, "Новый")
        project_id = project_service.get_projects()[0]["id"]
        with Session(project_service.engine) as session:
            from datetime import datetime
            session.add(Appointment(project_id=project_id, appointment_date=datetime.now(), status="Запланирована"))
            session.commit()
        with self.assertRaisesRegex(ValueError, "связан"):
            project_service.delete_project(project_id)


    def test_media_copy_rejects_missing_and_uses_project_folder(self):
        import tempfile
        client_id = self.client_id
        project_service.add_project(client_id, "Медиа", "", "", "", 0, "Новый")
        project_id = project_service.get_projects()[0]["id"]
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing.png"
            with self.assertRaises(ValueError):
                project_service.store_media_file(project_id, missing, "photo")
            source = Path(temp) / "photo.png"
            source.write_bytes(b"image")
            target = Path(project_service.store_media_file(project_id, source, "photo"))
            self.assertTrue(target.is_file())
            self.assertEqual(target.parent.name, "photos")
            self.assertEqual(target.read_bytes(), b"image")
