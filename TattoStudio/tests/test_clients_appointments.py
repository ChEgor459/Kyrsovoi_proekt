"""Изолированные проверки основных операций клиентской базы и записей."""

import sys
from datetime import datetime
from pathlib import Path

import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Импортируем модели до create_all, чтобы все таблицы были зарегистрированы.
from database.base import Base  # noqa: E402
from models.client import Client  # noqa: E402,F401
from models.project import Project  # noqa: E402,F401
from models.appointment import Appointment  # noqa: E402,F401
from models.session import TattooSession  # noqa: E402,F401
from services import client_service, appointment_service  # noqa: E402


class ClientAppointmentTests(unittest.TestCase):
    def setUp(self):
        self.db = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.db)
        client_service.engine = self.db
        appointment_service.engine = self.db

    def tearDown(self):
        self.db.dispose()


    def test_client_crud_and_history(self):
        client_id = client_service.add_client("Анна Тестова", "+7 (900) 000-00-01", "a@example.com", "")
        client_service.update_client(client_id, "Анна Иванова", "+7 (900) 000-00-01", "new@example.com", "note")

        details = client_service.get_client_details(client_id)
        self.assertEqual(details["full_name"], "Анна Иванова")
        self.assertEqual(details["email"], "new@example.com")
        self.assertEqual(details["projects"], [])
        self.assertEqual(details["appointments"], [])

        client_service.delete_client(client_id)
        self.assertEqual(client_service.get_clients(), [])


    def test_duplicate_phone_and_required_name_are_rejected(self):
        client_service.add_client("Первый", "+7 (900) 000-00-02", "", "")
        with self.assertRaisesRegex(ValueError, "телефона"):
            client_service.add_client("Второй", "+7 (900) 000-00-02", "", "")
        with self.assertRaisesRegex(ValueError, "Имя"):
            client_service.add_client("", "", "", "")


    def test_client_with_project_cannot_be_deleted(self):
        client_id = client_service.add_client("Клиент", "", "", "")
        with Session(self.db) as session:
            session.add(Project(client_id=client_id, name="Тату", total_price=1000, status="Новый"))
            session.commit()

        with self.assertRaisesRegex(ValueError, "связанные проекты"):
            client_service.delete_client(client_id)


    def test_appointment_crud_and_validation(self):
        client_id = client_service.add_client("Клиент", "", "", "")
        with Session(self.db) as session:
            project = Project(client_id=client_id, name="Тату", total_price=1000, status="Новый")
            session.add(project)
            session.commit()
            project_id = project.id

        when = datetime(2026, 12, 1, 12, 30)
        appointment_id = appointment_service.add_appointment(project_id, when)
        self.assertEqual(appointment_service.get_appointment_details(appointment_id)["project_id"], project_id)
        self.assertTrue(appointment_service.update_appointment(appointment_id, project_id, when, "Подтверждена", "ok"))
        self.assertTrue(appointment_service.cancel_appointment(appointment_id))
        self.assertEqual(appointment_service.get_appointment_details(appointment_id)["status"], "Отменена")

        with self.assertRaisesRegex(ValueError, "проект"):
            appointment_service.add_appointment(99999, when)
        with self.assertRaisesRegex(ValueError, "статус"):
            appointment_service.add_appointment(project_id, when, "Неизвестный")


    def test_appointment_delete_respects_linked_session(self):
        client_id = client_service.add_client("Клиент", "", "", "")
        with Session(self.db) as session:
            project = Project(client_id=client_id, name="Тату", total_price=1000, status="Новый")
            session.add(project)
            session.commit()
            project_id = project.id

        appointment_id = appointment_service.add_appointment(project_id, datetime(2026, 12, 2, 10, 0))
        with Session(self.db) as session:
            session.add(TattooSession(project_id=project_id, appointment_id=appointment_id,
                                      session_date=datetime(2026, 12, 2, 10, 0), price=1000,
                                      status="Запланирован"))
            session.commit()

        with self.assertRaisesRegex(ValueError, "связан сеанс"):
            appointment_service.delete_appointment(appointment_id)

        with Session(self.db) as session:
            session.query(TattooSession).delete()
            session.commit()
        self.assertTrue(appointment_service.delete_appointment(appointment_id))
        self.assertIsNone(appointment_service.get_appointment_details(appointment_id))


if __name__ == "__main__":
    unittest.main()
