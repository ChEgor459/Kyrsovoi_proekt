import os
from types import SimpleNamespace
from PySide6.QtWidgets import QTableWidgetItem
from PySide6.QtCore import Qt
from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import engine
from models.appointment import Appointment
from models.session import TattooSession
from models.sketch import Sketch
from models.photo import Photo
from models.payment import Payment
from services.project_service import get_project_details, project_balance
from widgets.dialogs import WarningDialog, ErrorDialog
from .project_helpers import (PROJECT_STATUSES, APPOINTMENT_STATUSES, PAYMENT_METHODS, SESSION_STATUSES, translate_value, format_money, get_date_format, format_date, get_card_dialog_style)

class ProjectDataMixin:

    def load_project(self):
        try:
            self.project = get_project_details(self.project_id)

            self.project_name.setText(self.project["name"])
            self.values["client"].setText(self.project["client"])
            self.values["location"].setText(
                self.project["tattoo_location"] or "—"
            )
            self.values["size"].setText(
                self.project["tattoo_size"] or "—"
            )
            self.values["price"].setText(
                format_money(
                    self.project["total_price"],
                    self.language
                )
            )
            self.values["status"].setText(
                translate_value(
                    self.project["status"],
                    PROJECT_STATUSES,
                    self.language
                )
            )
            self.values["created"].setText(
                format_date(
                    self.project["created_at"],
                    self.language,
                    include_time=False
                )
            )

            description = self.project.get("description")
            prefix = self.t("project_desc_label")

            self.description.setText(
                f"{prefix} {description}" if description else f"{prefix} —"
            )

            self.load_related_data()

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                str(error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )


    def fill_table(self, key, rows, ids):
        table = self.tables[key]
        table.setRowCount(0)
        table.setRowCount(len(rows))
        self.record_ids[key] = ids

        for row_index, row_data in enumerate(rows):
            for col_index, cell_value in enumerate(row_data):
                item = QTableWidgetItem(str(cell_value))
                item.setToolTip(str(cell_value))
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignVCenter
                    | Qt.AlignmentFlag.AlignLeft
                )
                table.setItem(row_index, col_index, item)


    def load_related_data(self):
        with Session(engine) as session:

            # Записи
            appointments = session.scalars(
                select(Appointment)
                .where(Appointment.project_id == self.project_id)
                .order_by(
                    Appointment.appointment_date.desc(),
                    Appointment.id.desc()
                )
            ).all()

            app_rows = [
                [
                    format_date(
                        item.appointment_date,
                        self.language,
                        include_time=True
                    ),
                    translate_value(
                        item.status,
                        APPOINTMENT_STATUSES,
                        self.language
                    ),
                    item.notes or "—"
                ]
                for item in appointments
            ]

            self.fill_table(
                "appointments",
                app_rows,
                [x.id for x in appointments]
            )

            # Эскизы
            sketches = session.scalars(
                select(Sketch)
                .where(Sketch.project_id == self.project_id)
                .order_by(
                    Sketch.created_at.desc(),
                    Sketch.id.desc()
                )
            ).all()

            sketch_rows = [
                [
                    item.title or "—",
                    item.description or "—",
                    format_date(
                        item.created_at,
                        self.language,
                        include_time=False
                    )
                ]
                for item in sketches
            ]

            self.fill_table(
                "sketches",
                sketch_rows,
                [x.id for x in sketches]
            )
            self.update_gallery("sketches", sketches)

            # Сеансы
            sessions_data = session.scalars(
                select(TattooSession)
                .where(TattooSession.project_id == self.project_id)
                .order_by(
                    TattooSession.session_date.desc(),
                    TattooSession.id.desc()
                )
            ).all()

            session_rows = [
                [
                    item.session_number or "—",
                    translate_value(
                        item.status or "Запланирован",
                        SESSION_STATUSES,
                        self.language
                    ),
                    format_date(
                        item.session_date,
                        self.language,
                        include_time=True
                    ),
                    (
                        f"{item.duration_minutes} {self.t('min_suffix')}"
                        if item.duration_minutes
                        else "—"
                    ),
                    format_money(item.price, self.language),
                    item.notes or "—"
                ]
                for item in sessions_data
            ]

            self.fill_table(
                "sessions",
                session_rows,
                [x.id for x in sessions_data]
            )

            # Оплаты
            payments = session.scalars(
                select(Payment)
                .where(Payment.project_id == self.project_id)
                .order_by(
                    Payment.payment_date.desc(),
                    Payment.id.desc()
                )
            ).all()

            received = sum(item.amount for item in payments)

            payment_rows = [
                [
                    format_date(
                        item.payment_date,
                        self.language,
                        include_time=True
                    ),
                    format_money(item.amount, self.language),
                    translate_value(
                        item.payment_method,
                        PAYMENT_METHODS,
                        self.language
                    ),
                    item.notes or "—"
                ]
                for item in payments
            ]

            self.fill_table(
                "payments",
                payment_rows,
                [x.id for x in payments]
            )

            # Фотографии
            photos = session.scalars(
                select(Photo)
                .where(Photo.project_id == self.project_id)
                .order_by(
                    Photo.created_at.desc(),
                    Photo.id.desc()
                )
            ).all()

            photo_rows = [
                [
                    os.path.basename(item.file_path or "") or "—",
                    item.description or "—",
                    format_date(
                        item.created_at,
                        self.language,
                        include_time=False
                    )
                ]
                for item in photos
            ]

            self.fill_table(
                "photos",
                photo_rows,
                [x.id for x in photos]
            )
            self.update_gallery("photos", photos)

        total = self.project["total_price"]
        paid, debt, excess = project_balance(total, received)
        self.add_payment_button.setEnabled(debt > 0)
        full = "Проект полностью оплачен" if self.language == "ru" else "Paid in full"
        self.add_payment_button.setToolTip(full if debt == 0 else "")
        self.overpayment.setVisible(excess > 0)
        if excess > 0:
            caption = "Переплата" if self.language == "ru" else "Overpayment"
            self.overpayment.setText(f"{caption}: {format_money(excess, self.language)}")

        paid_str = format_money(paid, self.language)
        debt_str = format_money(debt, self.language)

        for label, amount in zip(self.finance, (total, paid, debt)):
            label.setText(format_money(amount, self.language))
        self.payment_summary.setText(
            self.t(
                "project_card_paid_summary",
                paid=paid_str,
                debt=debt_str
            )
        )


    def get_selected_record_id(self, key):
        table = self.tables[key]
        row = table.currentRow()

        if row < 0:
            WarningDialog.show(
                self.t("warning"),
                self.t("record_select_warning"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return None

        ids = self.record_ids.get(key, [])

        if row >= len(ids):
            return None

        return ids[row]


    def get_record_snapshot(self, key, record_id):
        model = self.tab_config[key][2]

        with Session(engine) as session:
            record = session.get(model, record_id)

            if record is None or record.project_id != self.project_id:
                return None

            if key == "appointments":
                return SimpleNamespace(
                    id=record.id,
                    appointment_date=record.appointment_date,
                    status=record.status,
                    notes=record.notes
                )

            if key == "sketches":
                return SimpleNamespace(
                    id=record.id,
                    title=record.title,
                    file_path=record.file_path,
                    description=record.description
                )

            if key == "sessions":
                return SimpleNamespace(
                    id=record.id,
                    session_number=record.session_number,
                    status=record.status,
                    session_date=record.session_date,
                    duration_minutes=record.duration_minutes,
                    price=record.price,
                    notes=record.notes
                )

            if key == "payments":
                return SimpleNamespace(
                    id=record.id,
                    amount=record.amount,
                    payment_date=record.payment_date,
                    payment_method=record.payment_method,
                    notes=record.notes
                )

            if key == "photos":
                return SimpleNamespace(
                    id=record.id,
                    file_path=record.file_path,
                    description=record.description
                )

        return None
