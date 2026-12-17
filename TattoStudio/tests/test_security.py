import unittest
from unittest.mock import patch
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
import init_db
from models.user import Role, User
from models.client import Client
from models.audit_log import AuditLog
from services import authorization_service
from services.security_context import current_user


class SecurityTests(unittest.TestCase):
    def test_write_permissions_and_transactional_audit(self):
        engine = create_engine("sqlite:///:memory:")
        init_db.Base.metadata.create_all(engine)
        with Session(engine) as s:
            role = Role(name="Мастер")
            s.add(role); s.flush()
            user = User(username="master", full_name="Master", password_hash="hash", role_id=role.id)
            s.add(user); s.commit(); user_id = user.id; role_id = role.id
        with patch.object(authorization_service, "engine", engine):
            token = current_user.set({"id": user_id, "role": "Мастер"})
            try:
                with Session(engine) as s:
                    s.add(Client(full_name="Allowed")); s.commit()
                    self.assertEqual(s.scalar(select(func.count(AuditLog.id))), 1)
                current_user.reset(token)
                authorization_service.set_role_permissions(role_id, set())
                token = current_user.set({"id": user_id, "role": "Мастер"})
                with Session(engine) as s:
                    s.add(Client(full_name="Denied"))
                    with self.assertRaises(PermissionError): s.commit()
                    s.rollback()
                    self.assertEqual(s.scalar(select(func.count(Client.id))), 1)
            finally:
                current_user.reset(token)
        engine.dispose()

    def test_separate_master_workspaces(self):
        from datetime import date, datetime, timedelta
        from contextlib import ExitStack
        from services import client_service, project_service, appointment_service, dashboard_service, statistics_service
        from models.project import Project
        from models.appointment import Appointment
        from models.payment import Payment
        from models.photo import Photo
        from models.sketch import Sketch
        from models.session import TattooSession
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        init_db.Base.metadata.create_all(engine)
        with Session(engine) as session:
            session.add_all([Role(id=1, name="Мастер"), Role(id=2, name="Администратор")])
            session.add_all([User(id=i, username=str(i), full_name=str(i), password_hash="hash",
                                  role_id=2 if i == 4 else 1) for i in range(1, 5)])
            session.commit()
        with ExitStack() as stack:
            for service in (authorization_service, client_service, project_service, appointment_service,
                            dashboard_service, statistics_service):
                stack.enter_context(patch.object(service, "engine", engine))
            def login(uid, role="Мастер"):
                token = current_user.set(dict(id=uid, role=role, permissions=authorization_service.DEFAULTS[role]))
                stack.callback(current_user.reset, token)
            today = date.today()
            tomorrow = today + timedelta(days=1)
            login(1)
            cid = client_service.add_client("First", "123", "", "")
            project_service.add_project(cid, "One", "", "", "", 100, "Новый")
            pid = project_service.get_projects()[0]["id"]
            when = datetime.now() + timedelta(hours=2)
            aid = appointment_service.add_appointment(pid, when)
            with Session(engine) as session:
                session.add_all([Payment(project_id=pid, amount=40), Photo(project_id=pid, file_path="a"),
                                 Sketch(project_id=pid, title="t", file_path="b"),
                                 TattooSession(project_id=pid, appointment_id=aid, session_date=when, price=20)])
                session.commit()
            for uid in (2, 3):
                login(uid)
                self.assertEqual(client_service.get_clients("First"), [])
                self.assertEqual(project_service.get_clients_for_project(), [])
                self.assertEqual(project_service.get_projects(), [])
                self.assertEqual(project_service.count_projects(), 0)
                self.assertEqual(appointment_service.get_projects_for_appointment(), [])
                self.assertEqual(appointment_service.get_appointments(), [])
                self.assertFalse(appointment_service.cancel_appointment(aid))
                with self.assertRaises(ValueError):
                    project_service.get_project_details(pid)
                with self.assertRaises(ValueError):
                    client_service.update_client(cid, "Other", "", "", "")
                with self.assertRaises(ValueError):
                    appointment_service.add_appointment(pid, when)
                with Session(engine) as session:
                    for model in (Client, Project, Appointment, TattooSession, Photo, Sketch, Payment):
                        self.assertIsNone(session.get(model, 1))
                        self.assertEqual(session.scalar(select(func.count(model.id))), 0)
                    session.add(Payment(project_id=pid, amount=70))
                    with self.assertRaises(PermissionError):
                        session.commit()
                with self.assertRaises(PermissionError):
                    statistics_service.get_admin_statistics(today, tomorrow)
                self.assertEqual(dashboard_service.get_dashboard_data()["total_payments"], 0)
                stats = statistics_service.get_statistics(today, tomorrow)
                for key in ("clients_total", "projects_count", "payments_total", "sessions_count", "appointments_count"):
                    self.assertEqual(stats[key], 0, key)
                self.assertFalse(stats["debts"] or stats["upcoming"])
                client_service.add_client(str(uid), "123", "", "")
                with self.assertRaises(ValueError):
                    client_service.add_client("Duplicate", "123", "", "")
            login(1)
            self.assertEqual(len(client_service.get_clients()), 1)
            self.assertEqual(len(appointment_service.get_appointments("First")), 1)
            self.assertEqual(dashboard_service.get_dashboard_data()["total_payments"], 40)
            self.assertEqual(statistics_service.get_statistics(today, tomorrow)["debt_total"], 60)
            login(4, "Администратор")
            totals = statistics_service.get_admin_statistics(today, tomorrow)[0]
            self.assertEqual((totals["clients"], totals["projects"], totals["income"]), (3, 1, 40))
