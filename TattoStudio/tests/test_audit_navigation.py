import unittest
from unittest.mock import patch
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
import init_db
from models.user import Role, User
from models.client import Client
from models.project import Project
from models.payment import Payment
from models.audit_log import AuditLog
from services import audit_navigation, authorization_service
from services.security_context import current_user


class AuditNavigationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        init_db.Base.metadata.create_all(self.engine)
        self.patches = [patch.object(audit_navigation, "engine", self.engine),
                        patch.object(authorization_service, "engine", self.engine)]
        for p in self.patches: p.start()
        with Session(self.engine) as s:
            role = Role(name="Администратор"); s.add(role); s.flush()
            user = User(username="admin", full_name="Admin", password_hash="hash", role_id=role.id)
            client = Client(full_name="Client"); s.add_all([user, client]); s.flush()
            project = Project(client_id=client.id, name="Project", total_price=100)
            s.add(project); s.commit()
            self.user = {"id": user.id, "role": role.name}
            self.project_id, self.role_id = project.id, role.id

    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.engine.dispose()

    def test_created_and_deleted_payment_keeps_project_link(self):
        token = current_user.set(self.user)
        try:
            with Session(self.engine) as s:
                payment = Payment(project_id=self.project_id, amount=10)
                s.add(payment); s.commit()
                entry = s.scalar(select(AuditLog).where(AuditLog.action == "create"))
                self.assertEqual(entry.description, f"payments:{payment.id};project:{self.project_id}")
                self.assertEqual(audit_navigation.project_for_log(entry.id, self.user), self.project_id)
                s.delete(payment); s.commit()
                deletion = s.scalar(select(AuditLog).where(AuditLog.action == "delete"))
                self.assertEqual(audit_navigation.project_for_log(deletion.id, self.user), self.project_id)
        finally: current_user.reset(token)

    def test_permission_and_missing_object(self):
        with Session(self.engine) as s:
            entry = AuditLog(user_id=self.user["id"], action="update", description="projects:9999")
            s.add(entry); s.commit(); log_id = entry.id
        self.assertIsNone(audit_navigation.project_for_log(log_id, self.user))
        authorization_service.set_role_permissions(self.role_id, {"audit.read"})
        with self.assertRaises(PermissionError):
            audit_navigation.project_for_log(log_id, self.user)

    def test_legacy_labels_and_unknown_entries(self):
        self.assertEqual(audit_navigation.parse_target("projects:(12,)"), ("projects", 12))
        self.assertEqual(audit_navigation.object_label("payments:4;project:1", "en"), "Payment №4")
        self.assertEqual(audit_navigation.parse_target("projects:new"), (None, None))
