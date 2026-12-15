"""Focused regression coverage for project media, finances and statistics."""
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QTableWidget, QLabel, QPushButton, QWidget
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.base import Base
from models.client import Client
from models.project import Project
from models.payment import Payment
from models.sketch import Sketch
from models.photo import Photo
from models.user import User  # noqa: F401
from models.audit_log import AuditLog  # noqa: F401
from services import project_service, statistics_service
from views import project_card, project_data
from views.project_record_dialogs import ImagePreviewDialog
from views.statistics_page import StatisticsPage


class ProjectStatsRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.db)
        self.old_project_engine = project_service.engine
        self.old_stats_engine = statistics_service.engine
        self.old_project_data_engine = project_data.engine
        self.old_project_card_engine = project_card.engine
        project_service.engine = self.db
        statistics_service.engine = self.db
        project_data.engine = self.db
        project_card.engine = self.db
        with Session(self.db) as session:
            client = Client(full_name="Regression client")
            session.add(client)
            session.flush()
            project = Project(client_id=client.id, name="Regression", total_price=1000, status="Новый")
            session.add(project)
            session.commit()
            self.project_id = project.id

    def tearDown(self):
        project_service.engine = self.old_project_engine
        statistics_service.engine = self.old_stats_engine
        project_data.engine = self.old_project_data_engine
        project_card.engine = self.old_project_card_engine
        self.db.dispose()

    def _image(self, directory, name):
        path = os.path.join(directory, name)
        image = QImage(40, 30, QImage.Format.Format_RGB32)
        image.fill(0xFF3366CC)
        self.assertTrue(image.save(path))
        return path

    def test_statistics_includes_payments_from_every_selected_month(self):
        with Session(self.db) as session:
            session.add_all([
                Payment(project_id=self.project_id, amount=100, payment_date=datetime(2026, 2, 10)),
                Payment(project_id=self.project_id, amount=250, payment_date=datetime(2026, 3, 10)),
            ])
            session.commit()
        result = statistics_service.get_statistics(datetime(2026, 2, 1).date(), datetime(2026, 3, 31).date())
        self.assertEqual(result["payments_total"], 350.0)
        self.assertEqual([x["value"] for x in result["monthly_income"]], [100.0, 250.0])

    def test_project_card_refreshes_debt_after_payment_edit_and_delete(self):
        with Session(self.db) as session:
            payment = Payment(project_id=self.project_id, amount=100)
            session.add(payment)
            session.commit()
            payment_id = payment.id
        dialog = project_card.ProjectCardDialog(self.project_id, settings={"language": "en", "theme": "dark"})
        self.assertIn("900.00 RUB", dialog.payment_summary.text())
        with Session(self.db) as session:
            session.get(Payment, payment_id).amount = 250
            session.commit()
        dialog.load_project()
        self.assertIn("750.00 RUB", dialog.payment_summary.text())
        with Session(self.db) as session:
            session.delete(session.get(Payment, payment_id))
            session.commit()
        dialog.load_project()
        self.assertIn("1 000.00 RUB", dialog.payment_summary.text())
        dialog.close()
        dialog.deleteLater()
        self.app.processEvents()

    def test_decimal_non_finite_project_prices_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError):
                project_service.add_project(1, "Invalid", "", "", "", value, "Новый")

    def test_gallery_paginates_after_twelve_media_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._image(tmp, "sample.png")
            with Session(self.db) as session:
                session.add_all([
                    Sketch(project_id=self.project_id, title=f"S{i}", file_path=path) for i in range(13)
                ] + [
                    Photo(project_id=self.project_id, file_path=path) for _ in range(13)
                ])
                session.commit()
            original_loader = project_card.ProjectCardDialog.load_project
            project_card.ProjectCardDialog.load_project = lambda self: None
            dialog = project_card.ProjectCardDialog(self.project_id, settings={"language": "en", "theme": "dark"})
            dialog.update_gallery("sketches", [])
            with Session(self.db) as session:
                records = session.query(Sketch).all()
            dialog.update_gallery("sketches", records)
            self.assertEqual(len(dialog.gallery_records["sketches"]), 13)
            self.assertEqual(dialog.gallery_pages["sketches"], 0)
            dialog.change_gallery_page("sketches", 1)
            self.assertEqual(dialog.gallery_pages["sketches"], 1)
            self.assertLessEqual(dialog.galleries["sketches"].count(), 13)
            dialog.close()
            dialog.deleteLater()
            self.app.processEvents()
            project_card.ProjectCardDialog.load_project = original_loader

    def test_preview_dialog_loads_english_dark_and_light_flows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._image(tmp, "preview.png")
            for language in ("en", "ru"):
                preview = ImagePreviewDialog(path, "Preview", language=language)
                self.assertFalse(preview.original.isNull())
                preview.fit_zoom()
                preview.close()

    def test_statistics_debt_table_paginates_in_hundred_row_pages(self):
        page = StatisticsPage.__new__(StatisticsPage)
        QWidget.__init__(page)
        page.language = "ru"
        page.settings = {"theme": "dark"}
        page.colors = {"MUTED": "#888888"}
        page.raw_debts = []
        page.debt_page = 0
        page.debt_page_size = 100
        page.debt_table = QTableWidget()
        page.debt_table.setColumnCount(5)
        page.debt_count_label = QLabel()
        page.debt_previous = QPushButton()
        page.debt_next = QPushButton()
        page.debt_page_label = QLabel()
        debts = [{"project_id": i, "project_name": f"P{i}", "client_name": "C",
                  "total_price": 100, "paid": 0, "debt": 100} for i in range(250)]
        page.fill_debt_table(debts)
        self.assertEqual(page.debt_table.rowCount(), 100)
        self.assertEqual(page.debt_page_label.text(), "1 / 3")
        page.change_debt_page(1)
        self.assertEqual(page.debt_table.rowCount(), 100)
        self.assertEqual(page.debt_table.item(0, 0).data(0), "P100")
        page.change_debt_page(1)
        self.assertEqual(page.debt_table.rowCount(), 50)


if __name__ == "__main__":
    unittest.main()
