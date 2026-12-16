from datetime import datetime
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QCalendarWidget, QTextEdit, QDialog, QFormLayout, QToolButton
from widgets.dropdown import CalendarDateTimeEdit, DropdownComboBox
from PySide6.QtCore import Qt, QDate, QDateTime
from services.appointment_service import get_projects_for_appointment
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import FormDialog, WarningDialog
from .appointment_helpers import get_appointments_style, get_calendar_locale, get_date_display_format, get_datetime_display_format


class CustomDialog(FormDialog):
    """Базовое диалоговое окно для записей без системной рамки."""

    def __init__(self, title, parent=None, width=480, settings=None):
        super().__init__(parent)

        self.settings = dict(settings or {})
        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")

        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setMinimumWidth(width)

        self.setStyleSheet(
            get_appointments_style(self.colors, self.scale)
        )

        self._drag_position = None

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)

        self.container = QFrame()
        self.container.setObjectName("dialogContainer")
        self.container.setStyleSheet(f"""
            QFrame#dialogContainer {{
                background-color: {self.colors["PANEL"]};
                border: 1px solid {self.colors["BORDER"]};
                border-radius: 14px;
            }}
        """)

        self.root.addWidget(self.container)

        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.header = QFrame()
        self.header.setFixedHeight(46)
        self.header.setStyleSheet(f"""
            QFrame {{
                background-color: {self.colors["HEADER_BG"]};
                border: none;
                border-top-left-radius: 13px;
                border-top-right-radius: 13px;
            }}
        """)

        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(18, 0, 10, 0)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            f"font-size: {self.scale['h2']}px;"
            f"font-weight: bold;"
            f"color: {self.colors['WHITE']};"
        )

        close_button = QToolButton()
        close_button.setText("×")
        close_button.setCursor(Qt.PointingHandCursor)
        close_button.setFixedSize(28, 28)
        close_button.setStyleSheet(f"""
            QToolButton {{
                color: {self.colors["MUTED"]};
                background: transparent;
                border: none;
                font-size: 20px;
                border-radius: 6px;
            }}
            QToolButton:hover {{
                color: white;
                background-color: {self.colors["RED"]};
            }}
        """)
        close_button.clicked.connect(self.reject)

        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(close_button)

        self.main_layout.addWidget(self.header)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(22, 20, 22, 22)
        self.body_layout.setSpacing(14)

        self.main_layout.addWidget(self.body)

        self.header.mousePressEvent = self.header_mouse_press
        self.header.mouseMoveEvent = self.header_mouse_move

    def header_mouse_press(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_position = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )

    def header_mouse_move(self, event):
        if (
            self._drag_position is not None
            and event.buttons() & Qt.LeftButton
        ):
            self.move(
                event.globalPosition().toPoint()
                - self._drag_position
            )

    def add_heading(self, text, description=None):
        heading = QLabel(text)
        heading.setStyleSheet(
            f"font-size: {self.scale['h1']}px;"
            f"font-weight: bold;"
            f"color: {self.colors['WHITE']};"
        )
        self.body_layout.addWidget(heading)

        if description:
            subtitle = QLabel(description)
            subtitle.setWordWrap(True)
            subtitle.setStyleSheet(
                f"color: {self.colors['MUTED']};"
                f"font-size: {self.scale['base'] - 1}px;"
            )
            self.body_layout.addWidget(subtitle)

    def add_buttons(self, buttons):
        row = QHBoxLayout()
        row.addStretch()

        for button in buttons:
            button.setCursor(Qt.PointingHandCursor)
            row.addWidget(button)

        self.body_layout.addLayout(row)


class DatePickerDialog(CustomDialog):
    """Собственный календарь для выбора даты."""

    def __init__(self, selected_date=None, parent=None, settings=None):
        lang = (settings or {}).get("language", "ru")
        title_text = "Выбор даты" if lang == "ru" else "Select Date"

        super().__init__(
            title_text,
            parent,
            360,
            settings=settings
        )

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(False)
        self.calendar.setFirstDayOfWeek(Qt.Monday)
        self.calendar.setLocale(get_calendar_locale(self.language))
        self.calendar.setMinimumHeight(280)

        if selected_date:
            self.calendar.setSelectedDate(
                QDate(
                    selected_date.year,
                    selected_date.month,
                    selected_date.day
                )
            )

        self.body_layout.addWidget(self.calendar)

        cancel = QPushButton(tr(self.language, "cancel"))
        cancel.clicked.connect(self.reject)

        choose = QPushButton(
            "Выбрать" if self.language == "ru" else "Select"
        )
        choose.setObjectName("primary")
        choose.clicked.connect(self.accept)

        self.add_buttons([cancel, choose])

    def get_date(self):
        return self.calendar.selectedDate().toPython()


class AppointmentDialog(CustomDialog):

    def __init__(self, parent=None, appointment=None, settings=None):
        lang = (settings or {}).get("language", "ru")

        title_text = (
            tr(lang, "appointment_new_btn")
            if not appointment
            else (
                "Редактирование записи"
                if lang == "ru"
                else "Edit Appointment"
            )
        )

        super().__init__(
            title_text,
            parent,
            540,
            settings=settings
        )

        self.appointment = appointment
        self.projects = get_projects_for_appointment()

        heading_text = (
            "Данные записи"
            if self.language == "ru"
            else "Appointment Details"
        )

        sub_text = (
            "Укажите проект, дату и время встречи."
            if self.language == "ru"
            else "Select project, date and time."
        )

        self.add_heading(heading_text, sub_text)

        form = QFormLayout()
        form.setSpacing(12)

        self.project_combo = DropdownComboBox()
        self.project_combo.setCursor(Qt.PointingHandCursor)

        for project in self.projects:
            self.project_combo.addItem(
                project["label"],
                project["id"]
            )

        self.date_edit = CalendarDateTimeEdit()
        self.date_edit.setCalendarPopup(False)
        self.date_edit.setDisplayFormat(
            get_datetime_display_format(self.language)
        )
        self.date_edit.setDateTime(QDateTime.currentDateTime())

        self.date_button = QPushButton(
            "Выбрать дату"
            if self.language == "ru"
            else "Pick date"
        )
        self.date_button.setCursor(Qt.PointingHandCursor)
        self.date_button.clicked.connect(self.choose_date)

        date_row = QHBoxLayout()
        date_row.addWidget(self.date_edit, 1)
        date_row.addWidget(self.date_button)

        date_widget = QWidget()
        date_widget.setLayout(date_row)

        self.status_combo = DropdownComboBox()
        self.status_combo.setCursor(Qt.PointingHandCursor)

        statuses = [
            ("Запланирована", "status_planned"),
            ("Подтверждена", "status_confirmed"),
            ("Завершена", "appointment_status_completed"),
            ("Отменена", "appointment_status_cancelled")
        ]

        for raw_status, translation_key in statuses:
            self.status_combo.addItem(
                tr(self.language, translation_key),
                raw_status
            )

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText(
            "Комментарий к записи..."
            if self.language == "ru"
            else "Notes..."
        )
        self.notes_edit.setMinimumHeight(85)

        lbl_proj = (
            "Проект и клиент:"
            if self.language == "ru"
            else "Project & client:"
        )

        lbl_date = tr(self.language, "col_date_time") + ":"
        lbl_status = tr(self.language, "col_status") + ":"
        lbl_notes = tr(self.language, "client_notes") + ":"

        form.addRow(lbl_proj, self.project_combo)
        form.addRow(lbl_date, date_widget)
        form.addRow(lbl_status, self.status_combo)
        form.addRow(lbl_notes, self.notes_edit)

        self.body_layout.addLayout(form)

        if appointment:
            self.fill_data()

        cancel = QPushButton(tr(self.language, "cancel"))
        cancel.clicked.connect(self.reject)

        save = QPushButton(tr(self.language, "save"))
        save.setObjectName("primary")
        save.clicked.connect(self.validate_and_accept)

        self.add_buttons([cancel, save])

        if not self.projects:
            self.project_combo.setEnabled(False)
            save.setEnabled(False)

            warning = QLabel(
                "Сначала создайте хотя бы один проект."
                if self.language == "ru"
                else "Create at least one project first."
            )
            warning.setStyleSheet(
                f"color: {self.colors['RED']}; font-weight: bold;"
            )
            self.body_layout.addWidget(warning)

    def choose_date(self):
        current = self.date_edit.dateTime().toPython()

        dialog = DatePickerDialog(
            current.date(),
            self,
            settings=self.settings
        )

        if dialog.exec() == QDialog.Accepted:
            selected = dialog.get_date()
            new_datetime = datetime.combine(
                selected,
                current.time()
            )
            self.date_edit.setDateTime(
                QDateTime(new_datetime)
            )

    def fill_data(self):
        index = self.project_combo.findData(
            self.appointment["project_id"]
        )

        if index >= 0:
            self.project_combo.setCurrentIndex(index)

        self.date_edit.setDateTime(
            QDateTime(self.appointment["appointment_date"])
        )

        status_index = self.status_combo.findData(
            self.appointment["status"]
        )

        if status_index >= 0:
            self.status_combo.setCurrentIndex(status_index)

        self.notes_edit.setPlainText(
            self.appointment.get("notes") or ""
        )

    def validate_and_accept(self):
        if self.project_combo.currentData() is None:
            WarningDialog.show(
                tr(self.language, "warning"),
                (
                    "Для создания записи необходимо выбрать проект."
                    if self.language == "ru"
                    else "Please select a project."
                ),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return

        self.accept()

    def get_data(self):
        return {
            "project_id": self.project_combo.currentData(),
            "appointment_date": self.date_edit.dateTime().toPython(),
            "status": self.status_combo.currentData(),
            "notes": self.notes_edit.toPlainText().strip() or None
        }


class MoveAppointmentDialog(CustomDialog):

    def __init__(self, current_date, parent=None, settings=None):
        lang = (settings or {}).get("language", "ru")

        title_text = (
            "Перенос записи"
            if lang == "ru"
            else "Reschedule Appointment"
        )

        super().__init__(
            title_text,
            parent,
            440,
            settings=settings
        )

        self.current_date = current_date

        sub_text = (
            "Выберите новую дату и время встречи."
            if self.language == "ru"
            else "Select a new date and time."
        )

        self.add_heading(title_text, sub_text)

        self.date_edit = CalendarDateTimeEdit()
        self.date_edit.setCalendarPopup(False)
        self.date_edit.setDisplayFormat(
            get_datetime_display_format(self.language)
        )
        self.date_edit.setDateTime(QDateTime(current_date))

        self.date_button = QPushButton(
            "Выбрать дату"
            if self.language == "ru"
            else "Pick date"
        )
        self.date_button.setCursor(Qt.PointingHandCursor)
        self.date_button.clicked.connect(self.choose_date)

        date_row = QHBoxLayout()
        date_row.addWidget(self.date_edit, 1)
        date_row.addWidget(self.date_button)

        self.body_layout.addLayout(date_row)

        cancel = QPushButton(tr(self.language, "cancel"))
        cancel.clicked.connect(self.reject)

        save = QPushButton(
            tr(self.language, "appointment_move_btn")
        )
        save.setObjectName("primary")
        save.clicked.connect(self.accept)

        self.add_buttons([cancel, save])

    def choose_date(self):
        current = self.date_edit.dateTime().toPython()

        dialog = DatePickerDialog(
            current.date(),
            self,
            settings=self.settings
        )

        if dialog.exec() == QDialog.Accepted:
            selected = dialog.get_date()
            new_datetime = datetime.combine(
                selected,
                current.time()
            )
            self.date_edit.setDateTime(
                QDateTime(new_datetime)
            )

    def get_date(self):
        return self.date_edit.dateTime().toPython()
