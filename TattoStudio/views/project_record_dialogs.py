import os
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton, QFrame, QLineEdit, QTextEdit, QDoubleSpinBox, QSpinBox, QScrollArea
from widgets.dropdown import DropdownComboBox, CalendarDateTimeEdit
from PySide6.QtCore import Qt, QDateTime
from PySide6.QtGui import QPixmap, QImageReader
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import FormDialog, WarningDialog
from widgets.file_dialog import choose_image
from .project_helpers import (PROJECT_STATUSES, APPOINTMENT_STATUSES, PAYMENT_METHODS, SESSION_STATUSES, translate_value, format_money, get_date_format, format_date, get_card_dialog_style)


class RecordDialog(FormDialog):

    def __init__(
        self,
        record_type,
        record=None,
        parent=None,
        settings=None
    ):
        super().__init__(parent)

        self.record_type = record_type
        self.record = record
        self.file_path = ""
        self.data = None
        self.settings = dict(settings or {})

        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedSize(560, 560)
        self.setStyleSheet(get_card_dialog_style(self.colors, self.scale))

        self.fields = {}
        self.build_ui()

    def t(self, key, **kwargs):
        return tr(self.language, key, **kwargs)

    def build_ui(self):
        c = self.colors
        s = self.scale

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        container = QFrame()
        container.setObjectName("container")
        outer.addWidget(container)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        titles = {
            "appointment": self.t("tab_appointments"),
            "sketch": self.t("tab_sketches"),
            "session": self.t("tab_sessions"),
            "payment": self.t("tab_payments"),
            "photo": self.t("tab_photos")
        }

        prefix = self.t("edit") if self.record else self.t("add")
        title_text = f"{prefix}: {titles.get(self.record_type, '')}"

        header = QHBoxLayout()
        title = QLabel(title_text)
        title.setStyleSheet(
            f"font-size: {s['h1']}px; font-weight: bold; color: {c['WHITE']};"
        )
        header.addWidget(title)
        header.addStretch()

        close_btn = QPushButton("×")
        close_btn.setFixedSize(26, 26)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            "border: none; background: transparent; font-size: 18px;"
        )
        close_btn.clicked.connect(self.reject)
        header.addWidget(close_btn)

        layout.addLayout(header)

        form = QFormLayout()
        form.setSpacing(12)
        self.create_fields(form)

        layout.addLayout(form)
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel_button = QPushButton(self.t("cancel"))
        cancel_button.setCursor(Qt.PointingHandCursor)
        cancel_button.clicked.connect(self.reject)

        save_button = QPushButton(self.t("save"))
        save_button.setObjectName("primary")
        save_button.setCursor(Qt.PointingHandCursor)
        save_button.clicked.connect(self.save_record)

        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

    @staticmethod
    def make_datetime(value=None):
        if value is None:
            return QDateTime.currentDateTime()
        return QDateTime(value)

    def add_translated_combo_items(self, combo, values, translations):
        for value in values:
            combo.addItem(
                translate_value(value, translations, self.language),
                value
            )

    def create_fields(self, form):
        record = self.record

        if self.record_type == "appointment":
            self.fields["date"] = CalendarDateTimeEdit()
            self.fields["date"].setCalendarPopup(True)
            self.fields["date"].setDisplayFormat(
                get_date_format(self.language, True)
            )
            self.fields["date"].setDateTime(
                self.make_datetime(
                    record.appointment_date if record else None
                )
            )

            self.fields["status"] = DropdownComboBox()
            self.fields["status"].setCursor(Qt.PointingHandCursor)

            self.add_translated_combo_items(
                self.fields["status"],
                list(APPOINTMENT_STATUSES.keys()),
                APPOINTMENT_STATUSES
            )

            self.fields["notes"] = QTextEdit()
            self.fields["notes"].setFixedHeight(90)

            form.addRow(
                self.t("col_date_time") + ":",
                self.fields["date"]
            )
            form.addRow(
                self.t("col_status") + ":",
                self.fields["status"]
            )
            form.addRow(
                self.t("client_notes") + ":",
                self.fields["notes"]
            )

            if record:
                index = self.fields["status"].findData(
                    record.status or "Запланирована"
                )
                if index >= 0:
                    self.fields["status"].setCurrentIndex(index)

                self.fields["notes"].setPlainText(record.notes or "")

        elif self.record_type in ("sketch", "photo"):
            if self.record_type == "sketch":
                self.fields["title"] = QLineEdit()
                self.fields["title"].setPlaceholderText(
                    self.t("sketch_title_label")
                )
                form.addRow(
                    self.t("sketch_title_label") + ":",
                    self.fields["title"]
                )

            self.fields["file"] = QLineEdit()
            self.fields["file"].setReadOnly(True)

            choose_button = QPushButton(self.t("choose_file_btn"))
            choose_button.setCursor(Qt.PointingHandCursor)
            choose_button.clicked.connect(self.choose_file)

            file_layout = QHBoxLayout()
            file_layout.addWidget(self.fields["file"])
            file_layout.addWidget(choose_button)

            label_name = (
                self.t("file_label")
                if self.record_type == "sketch"
                else self.t("photo_file_label")
            )
            form.addRow(label_name, file_layout)

            self.fields["description"] = QTextEdit()
            self.fields["description"].setFixedHeight(95)
            form.addRow(
                self.t("project_desc_label"),
                self.fields["description"]
            )

            if record:
                self.set_file_path(record.file_path or "")
                self.fields["description"].setPlainText(
                    record.description or ""
                )

                if self.record_type == "sketch":
                    self.fields["title"].setText(record.title or "")

        elif self.record_type == "session":
            self.fields["number"] = QSpinBox()
            self.fields["number"].setRange(1, 9999)
            self.fields["number"].setValue(
                int(record.session_number or 1) if record else 1
            )
            self.fields["status"] = DropdownComboBox()
            self.add_translated_combo_items(
                self.fields["status"], list(SESSION_STATUSES), SESSION_STATUSES
            )
            self.fields["date"] = CalendarDateTimeEdit()
            self.fields["date"].setCalendarPopup(True)
            self.fields["date"].setDisplayFormat(
                get_date_format(self.language, True)
            )
            self.fields["date"].setDateTime(
                self.make_datetime(
                    record.session_date if record else None
                )
            )

            self.fields["duration"] = QSpinBox()
            self.fields["duration"].setRange(0, 1440)
            self.fields["duration"].setSuffix(self.t("min_suffix"))

            self.fields["price"] = QDoubleSpinBox()
            self.fields["price"].setRange(0, 99999999)
            self.fields["price"].setDecimals(2)
            self.fields["price"].setSuffix(
                " RUB" if self.language == "en" else " ₽"
            )

            self.fields["notes"] = QTextEdit()
            self.fields["notes"].setFixedHeight(90)

            form.addRow(
                "№:",
                self.fields["number"]
            )
            form.addRow(
                self.t("col_status") + ":",
                self.fields["status"]
            )
            form.addRow(
                self.t("col_date_time") + ":",
                self.fields["date"]
            )
            form.addRow(
                self.t("session_duration_label"),
                self.fields["duration"]
            )
            form.addRow(
                self.t("session_price_label"),
                self.fields["price"]
            )
            form.addRow(
                "Выполненная работа" if self.language == "ru" else "Work performed",
                self.fields["notes"]
            )

            if record:
                self.fields["duration"].setValue(
                    record.duration_minutes or 0
                )
                self.fields["price"].setValue(
                    float(record.price or 0)
                )
                self.fields["notes"].setPlainText(record.notes or "")
                index = self.fields["status"].findData(
                    record.status or "Запланирован"
                )
                if index >= 0:
                    self.fields["status"].setCurrentIndex(index)

        elif self.record_type == "payment":
            self.fields["amount"] = QDoubleSpinBox()
            self.fields["amount"].setRange(0.01, 99999999)
            self.fields["amount"].setDecimals(2)
            self.fields["amount"].setSuffix(
                " RUB" if self.language == "en" else " ₽"
            )

            self.fields["date"] = CalendarDateTimeEdit()
            self.fields["date"].setCalendarPopup(True)
            self.fields["date"].setDisplayFormat(
                get_date_format(self.language, True)
            )
            self.fields["date"].setDateTime(
                self.make_datetime(
                    record.payment_date if record else None
                )
            )

            self.fields["method"] = DropdownComboBox()
            self.fields["method"].setCursor(Qt.PointingHandCursor)

            self.add_translated_combo_items(
                self.fields["method"],
                list(PAYMENT_METHODS.keys()),
                PAYMENT_METHODS
            )

            self.fields["notes"] = QTextEdit()
            self.fields["notes"].setFixedHeight(80)

            form.addRow(
                self.t("payment_amount_label"),
                self.fields["amount"]
            )
            form.addRow(
                self.t("col_date_time") + ":",
                self.fields["date"]
            )
            form.addRow(
                self.t("payment_method_label"),
                self.fields["method"]
            )
            form.addRow(
                self.t("client_notes") + ":",
                self.fields["notes"]
            )

            if record:
                self.fields["amount"].setValue(
                    float(record.amount or 0)
                )

                index = self.fields["method"].findData(
                    record.payment_method or "Наличные"
                )
                if index >= 0:
                    self.fields["method"].setCurrentIndex(index)

                self.fields["notes"].setPlainText(record.notes or "")

    def choose_file(self):
        path = choose_image(self, self.language, self.file_path)
        if path:
            self.set_file_path(path)

    def set_file_path(self, path):
        self.file_path = path
        field = self.fields["file"]
        field.setText(os.path.normpath(path) if path else "")
        field.setToolTip(field.text())

    def get_data(self):
        data = {}

        if self.record_type == "appointment":
            data = {
                "appointment_date": (
                    self.fields["date"].dateTime().toPython()
                ),
                "status": self.fields["status"].currentData(),
                "notes": (
                    self.fields["notes"].toPlainText().strip() or None
                )
            }

        elif self.record_type == "sketch":
            data = {
                "title": self.fields["title"].text().strip(),
                "file_path": self.file_path,
                "description": (
                    self.fields["description"].toPlainText().strip() or None
                )
            }

        elif self.record_type == "photo":
            data = {
                "file_path": self.file_path,
                "description": (
                    self.fields["description"].toPlainText().strip() or None
                )
            }

        elif self.record_type == "session":
            data = {
                "session_number": self.fields["number"].value(),
                "status": self.fields["status"].currentData(),
                "session_date": (
                    self.fields["date"].dateTime().toPython()
                ),
                "duration_minutes": (
                    self.fields["duration"].value() or None
                ),
                "price": self.fields["price"].value(),
                "notes": (
                    self.fields["notes"].toPlainText().strip() or None
                )
            }

        elif self.record_type == "payment":
            data = {
                "amount": self.fields["amount"].value(),
                "payment_date": (
                    self.fields["date"].dateTime().toPython()
                ),
                "payment_method": self.fields["method"].currentData(),
                "notes": (
                    self.fields["notes"].toPlainText().strip() or None
                )
            }

        if self.record_type in ("sketch", "photo"):
            if not self.file_path or not os.path.isfile(self.file_path):
                WarningDialog.show(
                    self.t("file_not_found_title"),
                    self.t("file_not_found_msg"),
                    parent=self,
                    language=self.language,
                    theme=self.theme,
                    font_size=self.font_size
                )
                return None

        if self.record_type == "sketch" and not data.get("title"):
            WarningDialog.show(
                self.t("warning"),
                self.t("sketch_title_label"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            self.fields["title"].setFocus()
            return None

        return data

    def save_record(self):
        data = self.get_data()
        if data is None:
            return

        self.data = data
        self.accept()


class ImagePreviewDialog(QDialog):
    """Встроенный просмотр эскиза или фотографии."""

    def __init__(self, path, title, parent=None, language="ru"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.path = path
        self.language = language
        self.zoom = 1.0
        self.original = QImageReader(path).read()
        self.resize(760, 560)
        layout = QVBoxLayout(self)
        self.image = QLabel()
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_scroll = QScrollArea()
        image_scroll.setWidgetResizable(True)
        image_scroll.setWidget(self.image)
        layout.addWidget(image_scroll, 1)
        controls = QHBoxLayout()
        zoom_out = QPushButton("−")
        zoom_in = QPushButton("+")
        fit = QPushButton("По размеру" if language == "ru" else "Fit")
        zoom_out.clicked.connect(lambda: self.set_zoom(self.zoom - 0.1))
        zoom_in.clicked.connect(lambda: self.set_zoom(self.zoom + 0.1))
        fit.clicked.connect(self.fit_zoom)
        controls.addStretch(); controls.addWidget(zoom_out); controls.addWidget(zoom_in); controls.addWidget(fit)
        layout.addLayout(controls)
        close = QPushButton("Закрыть" if language == "ru" else "Close")
        close.clicked.connect(self.accept)
        layout.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        self.set_zoom(1.0)

    def fit_zoom(self):
        if self.original.isNull():
            return
        self.set_zoom(min(1.0, min(720 / self.original.width(), 480 / self.original.height())))

    def set_zoom(self, value):
        self.zoom = max(0.1, min(4.0, value))
        if self.original.isNull():
            return
        pixmap = QPixmap.fromImage(self.original)
        self.image.setPixmap(pixmap.scaled(
            pixmap.size() * self.zoom,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))
