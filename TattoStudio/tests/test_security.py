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
