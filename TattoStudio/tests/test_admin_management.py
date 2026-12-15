import unittest
from unittest.mock import patch
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from database.base import Base
from models.user import Role, User
from services import admin_management_service

class AdminManagementTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:"); Base.metadata.create_all(self.engine)
        self.patch = patch.object(admin_management_service, "engine", self.engine); self.patch.start()
    def tearDown(self): self.patch.stop()
    def test_builtin_role_is_protected(self):
        with Session(self.engine) as s: r=Role(name="Администратор"); s.add(r); s.commit(); rid=r.id
        with self.assertRaises(ValueError): admin_management_service.delete_role(rid)
    def test_assigned_role_is_protected(self):
        with Session(self.engine) as s:
            r=Role(name="Custom"); s.add(r); s.flush(); s.add(User(username="u", full_name="U", password_hash="x", role_id=r.id)); s.commit(); rid=r.id
        with self.assertRaises(ValueError): admin_management_service.delete_role(rid)
    def test_free_custom_role_can_be_deleted(self):
        with Session(self.engine) as s: r=Role(name="Custom"); s.add(r); s.commit(); rid=r.id
        admin_management_service.delete_role(rid)
        with Session(self.engine) as s: self.assertIsNone(s.get(Role, rid))

if __name__ == "__main__": unittest.main()
