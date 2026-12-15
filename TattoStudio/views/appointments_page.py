from datetime import datetime, date
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame, QLineEdit, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QCalendarWidget, QDateEdit, QDialog
from PySide6.QtCore import Qt, QDate, Signal
from PySide6.QtGui import QColor
from services.appointment_service import get_appointments
from services.ui_service import get_theme, get_font_scale, tr, format_date, translate_status
from widgets.dialogs import WarningDialog, ErrorDialog
from .appointment_helpers import get_appointments_style, get_calendar_locale, get_date_display_format, get_datetime_display_format
from .appointment_actions import AppointmentActionsMixin
from .appointment_dialogs import CustomDialog, DatePickerDialog, AppointmentDialog, MoveAppointmentDialog

class AppointmentsPage(AppointmentActionsMixin, QWidget):

    back_requested = Signal()


    def __init__(self, parent=None, settings=None):
        super().__init__(parent)

        self.selected_date = None
        self.appointments = []
        self.page = 0
        self.page_size = 100
        self._filter_signature = None
        self.settings = dict(settings or {})

        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")

        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.build_interface()
        self.apply_theme()
        self.refresh_data()


    def t(self, key, **kwargs):
        return tr(self.language, key, **kwargs)


    def apply_settings(self, settings):
        self.settings = dict(settings or {})

        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")

        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.apply_theme()
        self.update_texts()
        self.refresh_data()


    def build_interface(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(16)

        header = QHBoxLayout()
        title_layout = QVBoxLayout()

        self.title_label = QLabel()
        self.title_label.setObjectName("heading")

        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("muted")

        title_layout.addWidget(self.title_label)
        title_layout.addWidget(self.subtitle_label)

        header.addLayout(title_layout)
        header.addStretch()

        self.add_button = QPushButton()
        self.add_button.setObjectName("primary")
        self.add_button.setCursor(Qt.PointingHandCursor)
        self.add_button.clicked.connect(self.add_record)

        header.addWidget(self.add_button)
        main_layout.addLayout(header)

        content = QHBoxLayout()
        content.setSpacing(16)

        # Левая колонка — календарь
        calendar_frame = QFrame()
        calendar_frame.setObjectName("section")
        calendar_frame.setFixedWidth(320)

        calendar_layout = QVBoxLayout(calendar_frame)
        calendar_layout.setContentsMargins(15, 15, 15, 15)
        calendar_layout.setSpacing(12)

        self.calendar_title = QLabel()
        calendar_layout.addWidget(self.calendar_title)

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(False)
        self.calendar.setFirstDayOfWeek(Qt.Monday)
        self.calendar.setLocale(get_calendar_locale(self.language))
        self.calendar.setMinimumHeight(270)
        self.calendar.selectionChanged.connect(
            self.on_calendar_date_changed
        )

        calendar_layout.addWidget(self.calendar)

        self.selected_date_label = QLabel()
        self.selected_date_label.setWordWrap(True)
        self.selected_date_label.setObjectName("muted")
        calendar_layout.addWidget(self.selected_date_label)

        self.all_dates_button = QPushButton()
        self.all_dates_button.setCursor(Qt.PointingHandCursor)
        self.all_dates_button.clicked.connect(
            self.clear_selected_date
        )
        calendar_layout.addWidget(self.all_dates_button)

        calendar_layout.addStretch()
        content.addWidget(calendar_frame)

        # Правая колонка — фильтры и список записей
        right_frame = QFrame()
        right_frame.setObjectName("section")

        right_layout = QVBoxLayout(right_frame)
        right_layout.setContentsMargins(18, 16, 18, 16)
        right_layout.setSpacing(12)

        filters = QGridLayout()
        filters.setHorizontalSpacing(10)
        filters.setVerticalSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.textChanged.connect(self.refresh_data)

        self.status_filter = QComboBox()
        self.status_filter.setCursor(Qt.PointingHandCursor)
        self.status_filter.currentIndexChanged.connect(
            self.refresh_data
        )

        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(False)
        self.date_from.setDisplayFormat(
            get_date_display_format(self.language)
        )
        self.date_from.setDate(
            QDate.currentDate().addMonths(-1)
        )

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(False)
        self.date_to.setDisplayFormat(
            get_date_display_format(self.language)
        )
        self.date_to.setDate(
            QDate.currentDate().addMonths(3)
        )

        self.from_button = QPushButton("...")
        self.from_button.setFixedWidth(36)
        self.from_button.setCursor(Qt.PointingHandCursor)
        self.from_button.clicked.connect(
            lambda: self.choose_filter_date(self.date_from)
        )

        self.to_button = QPushButton("...")
        self.to_button.setFixedWidth(36)
        self.to_button.setCursor(Qt.PointingHandCursor)
        self.to_button.clicked.connect(
            lambda: self.choose_filter_date(self.date_to)
        )

        from_row = QHBoxLayout()
        from_row.addWidget(self.date_from)
        from_row.addWidget(self.from_button)

        to_row = QHBoxLayout()
        to_row.addWidget(self.date_to)
        to_row.addWidget(self.to_button)

        from_widget = QWidget()
        from_widget.setLayout(from_row)

        to_widget = QWidget()
        to_widget.setLayout(to_row)

        self.lbl_search = QLabel()
        self.lbl_status = QLabel()
        self.lbl_from = QLabel()
        self.lbl_to = QLabel()

        filters.addWidget(self.lbl_search, 0, 0)
        filters.addWidget(self.lbl_status, 0, 1)
        filters.addWidget(self.search_input, 1, 0)
        filters.addWidget(self.status_filter, 1, 1)
        filters.addWidget(self.lbl_from, 2, 0)
        filters.addWidget(self.lbl_to, 2, 1)
        filters.addWidget(from_widget, 3, 0)
        filters.addWidget(to_widget, 3, 1)

        right_layout.addLayout(filters)

        filter_buttons = QHBoxLayout()

        self.apply_button = QPushButton()
        self.apply_button.setObjectName("primary")
        self.apply_button.setCursor(Qt.PointingHandCursor)
        self.apply_button.clicked.connect(self.refresh_data)

        self.reset_button = QPushButton()
        self.reset_button.setCursor(Qt.PointingHandCursor)
        self.reset_button.clicked.connect(self.reset_filters)

        filter_buttons.addWidget(self.apply_button)
        filter_buttons.addWidget(self.reset_button)
        filter_buttons.addStretch()

        right_layout.addLayout(filter_buttons)

        self.count_label = QLabel()
        self.prev_button = QPushButton()
        self.next_button = QPushButton()
        self.prev_button.clicked.connect(self.previous_page)
        self.next_button.clicked.connect(self.next_page)
        pagination = QHBoxLayout()
        pagination.addWidget(self.count_label)
        pagination.addStretch()
        pagination.addWidget(self.prev_button)
        pagination.addWidget(self.next_button)
        right_layout.addLayout(pagination)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setColumnHidden(5, True)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.table.verticalHeader().setVisible(False)

        table_header = self.table.horizontalHeader()
        table_header.setSectionResizeMode(
            0, QHeaderView.ResizeToContents
        )
        table_header.setSectionResizeMode(
            1, QHeaderView.ResizeToContents
        )
        table_header.setSectionResizeMode(
            2, QHeaderView.Stretch
        )
        table_header.setSectionResizeMode(
            3, QHeaderView.ResizeToContents
        )
        table_header.setSectionResizeMode(
            4, QHeaderView.Stretch
        )

        self.table.doubleClicked.connect(
            self.open_selected_project
        )

        right_layout.addWidget(self.table, 1)

        actions = QGridLayout()
        actions.setSpacing(8)

        self.edit_button = QPushButton()
        self.edit_button.setCursor(Qt.PointingHandCursor)
        self.edit_button.clicked.connect(self.edit_record)

        self.move_button = QPushButton()
        self.move_button.setCursor(Qt.PointingHandCursor)
        self.move_button.clicked.connect(self.move_record)

        self.cancel_button = QPushButton()
        self.cancel_button.setObjectName("danger")
        self.cancel_button.setCursor(Qt.PointingHandCursor)
        self.cancel_button.clicked.connect(self.cancel_record)

        self.open_project_button = QPushButton()
        self.open_project_button.setObjectName("primary")
        self.open_project_button.setCursor(Qt.PointingHandCursor)
        self.open_project_button.clicked.connect(
            self.open_selected_project
        )

        actions.addWidget(self.edit_button, 0, 0)
        actions.addWidget(self.move_button, 0, 1)
        actions.addWidget(self.cancel_button, 0, 2)
        actions.addWidget(self.open_project_button, 1, 0, 1, 2)

        self.back_button = QPushButton()
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.clicked.connect(self._request_back)
        actions.addWidget(self.back_button, 1, 2)

        right_layout.addLayout(actions)

        content.addWidget(right_frame, 1)
        main_layout.addLayout(content, 1)

        self.update_texts()


    def _request_back(self):
        self.back_requested.emit()


    def update_texts(self):
        self.title_label.setText(
            self.t("appointments_heading")
        )
        self.subtitle_label.setText(
            self.t("appointments_description")
        )
        self.add_button.setText(
            self.t("appointment_new_btn")
        )

        self.calendar_title.setText(
            self.t("appointments_calendar_title")
        )

        self.all_dates_button.setText(
            "Показать все даты"
            if self.language == "ru"
            else "Show all dates"
        )

        if self.selected_date:
            self.selected_date_label.setText(
                self.t(
                    "appointments_on_date",
                    date=format_date(
                        self.selected_date,
                        self.language
                    )
                )
            )
        else:
            self.selected_date_label.setText(
                "Выберите дату, чтобы отфильтровать записи."
                if self.language == "ru"
                else "Select a date to filter appointments."
            )

        self.lbl_search.setText(self.t("search"))
        self.lbl_status.setText(self.t("col_status"))
        self.lbl_from.setText(self.t("from_date"))
        self.lbl_to.setText(self.t("to_date"))

        self.search_input.setPlaceholderText(
            "Поиск по клиенту или проекту..."
            if self.language == "ru"
            else "Search by client or project..."
        )

        # Сохраняем выбранный статус по значению, а не по подписи.
        current_status = self.status_filter.currentData()

        self.status_filter.blockSignals(True)
        self.status_filter.clear()

        self.status_filter.addItem(
            self.t("all_statuses"),
            ""
        )

        statuses = [
            ("Запланирована", "status_planned"),
            ("Подтверждена", "status_confirmed"),
            ("Завершена", "appointment_status_completed"),
            ("Отменена", "appointment_status_cancelled")
        ]

        for raw_status, translation_key in statuses:
            self.status_filter.addItem(
                self.t(translation_key),
                raw_status
            )

        index = self.status_filter.findData(current_status)

        if index >= 0:
            self.status_filter.setCurrentIndex(index)
        else:
            self.status_filter.setCurrentIndex(0)

        self.status_filter.blockSignals(False)

        self.date_from.setDisplayFormat(
            get_date_display_format(self.language)
        )
        self.date_to.setDisplayFormat(
            get_date_display_format(self.language)
        )

        self.calendar.setLocale(
            get_calendar_locale(self.language)
        )

        self.apply_button.setText(
            "Применить"
            if self.language == "ru"
            else "Apply"
        )

        self.reset_button.setText(
            "Сбросить"
            if self.language == "ru"
            else "Reset"
        )

        self.table.setHorizontalHeaderLabels([
            self.t("col_date_time"),
            self.t("col_client"),
            self.t("col_project"),
            self.t("col_status"),
            self.t("client_notes"),
            "ID"
        ])

        self.edit_button.setText(self.t("edit"))
        self.move_button.setText(
            self.t("appointment_move_btn")
        )
        self.cancel_button.setText(
            self.t("appointment_cancel_btn")
        )

        self.open_project_button.setText(
            self.t("open")
            + (" проект" if self.language == "ru" else " project")
        )
        self.back_button.setText("Назад" if self.language == "ru" else "Back")
        self.prev_button.setText("Назад" if self.language == "ru" else "Previous")
        self.next_button.setText("Далее" if self.language == "ru" else "Next")

        self.apply_theme()


    def apply_theme(self):
        c = self.colors
        s = self.scale

        self.setStyleSheet(
            get_appointments_style(c, s)
        )

        self.calendar_title.setStyleSheet(
            f"font-size: {s['h2']}px;"
            f"font-weight: bold;"
            f"color: {c['WHITE']};"
        )

        self.count_label.setStyleSheet(
            f"font-weight: bold;"
            f"font-size: {s['base']}px;"
            f"color: {c['WHITE']};"
        )


    def choose_filter_date(self, date_widget):
        current = date_widget.date().toPython()

        dialog = DatePickerDialog(
            current,
            self,
            settings=self.settings
        )

        if dialog.exec() == QDialog.Accepted:
            selected = dialog.get_date()

            date_widget.setDate(
                QDate(
                    selected.year,
                    selected.month,
                    selected.day
                )
            )


    def on_calendar_date_changed(self):
        selected = self.calendar.selectedDate()
        self.selected_date = selected.toPython()

        self.selected_date_label.setText(
            self.t(
                "appointments_on_date",
                date=format_date(
                    self.selected_date,
                    self.language
                )
            )
        )

        self.refresh_data()


    def clear_selected_date(self):
        self.selected_date = None

        self.selected_date_label.setText(
            "Отображаются записи за период."
            if self.language == "ru"
            else "Showing appointments for selected period."
        )

        self.refresh_data()


    def reset_filters(self):
        self.page = 0
        self.search_input.clear()
        self.status_filter.setCurrentIndex(0)

        self.date_from.setDate(
            QDate.currentDate().addMonths(-1)
        )
        self.date_to.setDate(
            QDate.currentDate().addMonths(3)
        )

        self.clear_selected_date()


    def refresh_data(self):
        start_date = self.date_from.date().toPython()
        end_date = self.date_to.date().toPython()

        if self.selected_date:
            start_date = self.selected_date
            end_date = self.selected_date

        if start_date > end_date:
            self.count_label.setText(
                self.t("invalid_period_title")
            )
            self.table.setRowCount(0)
            return

        try:
            signature = (self.search_input.text(), self.status_filter.currentData(), start_date, end_date, self.selected_date)
            if self._filter_signature is not None and signature != self._filter_signature:
                self.page = 0
            self._filter_signature = signature
            # В фильтре хранится исходное значение статуса.
            query_status = self.status_filter.currentData() or ""

            self.appointments = get_appointments(
                search=self.search_input.text(),
                status=query_status,
                date_from=start_date,
                date_to=end_date,
                limit=self.page_size,
                offset=self.page * self.page_size
            )

            self.prev_button.setEnabled(self.page > 0)
            self.next_button.setEnabled(len(self.appointments) == self.page_size)

            self.fill_table()

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                self.t("load_error", error=error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )


    def previous_page(self):
        if self.page > 0:
            self.page -= 1
            self.refresh_data()


    def next_page(self):
        if len(self.appointments) == self.page_size:
            self.page += 1
            self.refresh_data()


    def format_appointment_datetime(self, appointment):
        """Форматирует дату и время записи для таблицы."""
        appointment_date = appointment.get("date")

        if isinstance(appointment_date, datetime):
            return (
                f"{format_date(appointment_date, self.language)} "
                f"{appointment_date.strftime('%H:%M')}"
            )

        if isinstance(appointment_date, date):
            return format_date(
                appointment_date,
                self.language
            )

        return appointment.get("date_text", "")


    def fill_table(self):
        self.table.setRowCount(0)

        for appointment in self.appointments:
            row = self.table.rowCount()
            self.table.insertRow(row)

            raw_status = appointment.get("status") or ""

            display_status = translate_status(
                raw_status,
                self.language,
                entity="appointment"
            )

            date_text = self.format_appointment_datetime(
                appointment
            )

            values = [
                date_text,
                appointment["client"],
                appointment["project"],
                display_status,
                appointment["notes"] or "—",
                str(appointment["id"])
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setData(
                    Qt.UserRole,
                    appointment["id"]
                )

                if column == 3:
                    if raw_status in ("Завершена", "Завершён"):
                        item.setForeground(
                            QColor(self.colors["GREEN"])
                        )
                    elif raw_status in ("Отменена", "Отменён"):
                        item.setForeground(
                            QColor(self.colors["RED"])
                        )
                    elif raw_status == "Подтверждена":
                        item.setForeground(
                            QColor(self.colors["BLUE_HOVER"])
                        )

                self.table.setItem(row, column, item)

            self.table.setRowHeight(row, 44)

        count_text = (
            f"Записей: {len(self.appointments)}"
            if self.language == "ru"
            else f"Appointments: {len(self.appointments)}"
        )

        self.count_label.setText(count_text)


    def get_selected_appointment(self):
        row = self.table.currentRow()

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

        item = self.table.item(row, 5)

        if not item:
            return None

        appointment_id = int(item.text())

        for appointment in self.appointments:
            if appointment["id"] == appointment_id:
                return appointment

        return None
