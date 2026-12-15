import unittest
from datetime import date, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.base import Base
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.payment import Payment
from models.session import TattooSession
from models.sketch import Sketch
from models.photo import Photo
from services import statistics_service


class StatisticsServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        cls.old_engine = statistics_service.engine
        statistics_service.engine = cls.engine

    @classmethod
    def tearDownClass(cls):
        statistics_service.engine = cls.old_engine
        cls.engine.dispose()

    def setUp(self):
        with Session(self.engine) as session:
            for model in (Payment, Photo, Sketch, TattooSession, Appointment, Project, Client):
                session.query(model).delete()
            session.commit()

    def test_period_counts_and_dynamics_use_selected_boundaries(self):
        with Session(self.engine) as session:
            client = Client(full_name="Period", created_at=datetime(2026, 2, 10, 12))
            old_client = Client(full_name="Old", created_at=None)
            session.add_all([client, old_client])
            session.flush()
            old_client.created_at = None
            session.flush()
            project = Project(client_id=client.id, name="P", total_price=100,
                              status="Новый", created_at=date(2026, 2, 20))
            session.add(project)
            session.flush()
            session.add(Payment(project_id=project.id, amount=25,
                                payment_date=datetime(2026, 2, 20, 10)))
            session.commit()

        stats = statistics_service.get_statistics(date(2026, 2, 1), date(2026, 2, 28))
        self.assertEqual(stats["clients_total"], 1)
        self.assertEqual(stats["unknown_clients_count"], 1)
        self.assertEqual(stats["projects_count"], 1)
        self.assertEqual(stats["payments_total"], 25.0)
        self.assertEqual(stats["debt_total"], 75.0)
        self.assertEqual(len(stats["monthly_clients"]), 1)
        self.assertEqual(stats["monthly_clients"][0]["value"], 1)
        self.assertEqual(len(stats["monthly_projects"]), 1)

    def test_inclusive_date_bounds_and_unknown_legacy_rows(self):
        with Session(self.engine) as session:
            at_start = Client(full_name="Start", created_at=datetime(2026, 3, 1, 0, 0))
            at_end = Client(full_name="End", created_at=datetime(2026, 3, 31, 23, 59, 59))
            session.add_all([at_start, at_end])
            session.commit()
        stats = statistics_service.get_statistics(date(2026, 3, 1), date(2026, 3, 31))
        self.assertEqual(stats["clients_total"], 2)
        self.assertEqual(stats["unknown_clients_count"], 0)

    def test_long_period_is_yearly_aggregated(self):
        with Session(self.engine) as session:
            session.add(Client(full_name="Old", created_at=datetime(2001, 1, 1)))
            session.add(Client(full_name="New", created_at=datetime(2026, 6, 1)))
            session.commit()
        stats = statistics_service.get_statistics(date(2000, 1, 1), date(2026, 12, 31))
        self.assertLessEqual(len(stats["monthly_clients"]), 27)
        self.assertTrue(any(row["month"] == "2001" for row in stats["monthly_clients"]))
        self.assertTrue(any(row["month"] == "2026" for row in stats["monthly_clients"]))


if __name__ == "__main__":
    unittest.main()
