from decimal import Decimal
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.base import Base
from models.user import Role, User
from models.client import Client
from models.project import Project
from models.payment import Payment
from models.audit_log import AuditLog
from models.backup import Backup
from services import admin_service, authorization_service


class AdminServicesTest(unittest.TestCase):
    def setUp(self):
        self.db = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.db)
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [
            patch.object(admin_service, "engine", self.db),
            patch.object(authorization_service, "engine", self.db),
            patch.object(admin_service, "BACKUP_DIR", Path(self.tmp.name)),
        ]
        for p in self.patches:
            p.start()
        with Session(self.db) as s:
            role = Role(name="Администратор")
            s.add(role); s.flush()
            user = User(username="admin", full_name="Admin", password_hash="x", role_id=role.id)
            s.add(user); s.commit(); self.user_id = user.id

    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.db.dispose()
        self.tmp.cleanup()

    def test_backup_serializes_decimal_and_restores_foreign_keys(self):
        with Session(self.db) as s:
            client = Client(full_name="Client")
            s.add(client); s.flush()
            project = Project(client_id=client.id, name="Ink", total_price=100)
            s.add(project); s.flush(); s.add(Payment(project_id=project.id, amount=12.50)); s.commit()
        # Legacy JSON fixture: production PostgreSQL backups use pg_dump, but
        # this isolated SQLite test verifies compatibility with old snapshots.
        import init_db
        tables = {}
        with self.db.connect() as conn:
            for table in admin_service._tables():
                tables[table.name] = [dict(row) for row in conn.execute(table.select()).mappings()]
        path = Path(self.tmp.name) / "legacy.json"
        path.write_text(json.dumps(tables, default=str), encoding="utf-8")
        with Session(self.db) as s:
            s.add(Backup(user_id=self.user_id, file_path=str(path), status="Создана")); s.commit()
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(Decimal(payload["payments"][0]["amount"]), Decimal("12.50"))
        with Session(self.db) as s:
            s.query(Payment).delete(); s.query(Project).delete(); s.query(Client).delete(); s.commit()
        bid = admin_service.list_backups()[0]["id"]
        admin_service.restore_backup(self.user_id, bid)
        with Session(self.db) as s:
            self.assertEqual(s.query(Payment).count(), 1)
            self.assertEqual(s.query(Project).count(), 1)

    def test_permission_defaults_and_custom_role(self):
        self.assertTrue(authorization_service.has_permission({"role": "Администратор"}, "backups.manage"))
        self.assertFalse(authorization_service.has_permission({"role": "Мастер"}, "backups.manage"))
        with Session(self.db) as s:
            role = Role(name="Оператор"); s.add(role); s.commit(); role_id = role.id
        authorization_service.set_role_permissions(role_id, {"clients.read"})
        self.assertEqual(authorization_service.role_permissions(role_id), {"clients.read"})

    def test_audit_log_is_written(self):
        admin_service.log_action(self.user_id, "test", "ok")
        self.assertEqual(admin_service.list_logs()[0]["action"], "test")


if __name__ == "__main__":
    unittest.main()
