from datetime import date, timedelta
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame, QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
from widgets.dropdown import DropdownComboBox, CalendarDateEdit
from services.statistics_service import get_statistics
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import WarningDialog, ErrorDialog
from views.project_card import ProjectCardDialog
from .statistics_charts import ChartWidget, MonthlyChartWidget, StatisticsMessage, format_money
from .statistics_appearance import StatisticsAppearanceMixin

class StatisticsPage(StatisticsAppearanceMixin, QWidget):

    PERIOD_KEYS = [
        ("period_today", "Сегодня"),
        ("period_week", "Неделя"),
        ("period_month", "Месяц"),
        ("period_year", "Год"),
        ("period_all_time", "Всё время"),
        ("period_custom", "Произвольный период")
    ]


    def __init__(self, settings=None):
        super().__init__()

        self.settings = settings or {
            "theme": "dark",
            "font_size": "normal",
            "language": "ru"
        }

        self.language = self.settings.get("language", "ru")
        self.colors = get_theme(self.settings.get("theme", "dark"))
        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        self.cards = {}
        self.card_labels = {}
        self.raw_debts = []
        self.debt_page = 0
        self.debt_page_size = 100

        self.build_interface()
        self.apply_settings(self.settings)
        self.update_statistics()


    def build_interface(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        self.main_layout = QVBoxLayout(content)
        self.main_layout.setContentsMargins(25, 22, 25, 25)
        self.main_layout.setSpacing(18)

        scroll.setWidget(content)
        root_layout.addWidget(scroll)

        # Заголовок
        self.heading = QLabel(
            tr(self.language, "statistics_heading")
        )
        self.description = QLabel(
            tr(self.language, "statistics_description")
        )

        self.main_layout.addWidget(self.heading)
        self.main_layout.addWidget(self.description)

        # Фильтр периода
        self.filter_frame = QFrame()
        self.filter_frame.setObjectName("statFilterFrame")

        filter_layout = QHBoxLayout(self.filter_frame)
        filter_layout.setContentsMargins(16, 12, 16, 12)
        filter_layout.setSpacing(12)

        self.period_label = QLabel(
            tr(self.language, "period_label")
        )

        self.period_combo = DropdownComboBox()
        self.populate_period_combo()

        self.period_combo.currentIndexChanged.connect(
            self.period_changed
        )

        self.start_date = CalendarDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDisplayFormat(
            self.get_date_format()
        )
        self.start_date.setDate(
            QDate.currentDate().addDays(-30)
        )

        self.end_date = CalendarDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDisplayFormat(
            self.get_date_format()
        )
        self.end_date.setDate(QDate.currentDate())

        self.start_label = QLabel(
            tr(self.language, "from_date")
        )
        self.end_label = QLabel(
            tr(self.language, "to_date")
        )

        for widget in (
            self.start_date,
            self.end_date,
            self.start_label,
            self.end_label
        ):
            widget.hide()

        self.refresh_button = QPushButton(
            tr(self.language, "refresh")
        )
        self.refresh_button.clicked.connect(
            self.update_statistics
        )

        filter_layout.addWidget(self.period_label)
        filter_layout.addWidget(self.period_combo)
        filter_layout.addWidget(self.start_label)
        filter_layout.addWidget(self.start_date)
        filter_layout.addWidget(self.end_label)
        filter_layout.addWidget(self.end_date)
        filter_layout.addStretch()
        filter_layout.addWidget(self.refresh_button)

        self.main_layout.addWidget(self.filter_frame)

        # Карточки показателей
        self.cards_layout = QGridLayout()
        self.cards_layout.setSpacing(14)

        card_data = [
            ("clients", "stat_clients"),
            ("projects", "stat_projects"),
            ("appointments", "stat_appointments"),
            ("sessions", "stat_sessions"),
            ("payments", "stat_payments"),
            ("debt", "stat_current_debt")
        ]

        for index, (key, tr_key) in enumerate(card_data):
            card, title_lbl, value_label = self.create_stat_card(
                tr_key
            )

            self.cards[key] = value_label
            self.card_labels[key] = (
                card,
                title_lbl,
                tr_key
            )

            self.cards_layout.addWidget(
                card,
                index // 3,
                index % 3
            )

        self.main_layout.addLayout(self.cards_layout)

        # Дополнительная информация
        self.info_label = QLabel("")
        self.main_layout.addWidget(self.info_label)

        # Диаграммы статусов
        status_layout = QHBoxLayout()
        status_layout.setSpacing(14)

        self.projects_chart = ChartWidget(
            tr(self.language, "stat_project_statuses"),
            colors=self.colors,
            scale=self.scale,
            language=self.language
        )

        self.appointments_chart = ChartWidget(
            tr(self.language, "stat_appointment_statuses"),
            colors=self.colors,
            scale=self.scale,
            language=self.language
        )

        status_layout.addWidget(self.projects_chart)
        status_layout.addWidget(self.appointments_chart)

        self.main_layout.addLayout(status_layout)

        # Помесячная аналитика
        monthly_layout = QHBoxLayout()
        monthly_layout.setSpacing(14)

        self.income_chart = MonthlyChartWidget(
            tr(self.language, "stat_total_income"),
            tr(self.language, "stat_income_subtitle"),
            is_money=True,
            colors=self.colors,
            scale=self.scale,
            language=self.language
        )

        self.projects_monthly_chart = MonthlyChartWidget(
            tr(self.language, "stat_dynamics"),
            tr(self.language, "stat_dynamics_subtitle"),
            is_money=False,
            colors=self.colors,
            scale=self.scale,
            language=self.language
        )

        self.clients_monthly_chart = MonthlyChartWidget(
            "Новые клиенты" if self.language == "ru" else "New clients",
            "За выбранный период" if self.language == "ru" else "Selected period",
            is_money=False,
            colors=self.colors,
            scale=self.scale,
            language=self.language
        )

        monthly_layout.addWidget(self.income_chart)
        monthly_layout.addWidget(self.projects_monthly_chart)
        monthly_layout.addWidget(self.clients_monthly_chart)

        self.main_layout.addLayout(monthly_layout)

        # Задолженности
        self.debt_frame = QFrame()
        self.debt_frame.setObjectName("debtFrame")

        debt_layout = QVBoxLayout(self.debt_frame)
        debt_layout.setContentsMargins(18, 16, 18, 16)
        debt_layout.setSpacing(12)

        debt_header = QHBoxLayout()

        self.debt_title = QLabel(
            tr(self.language, "stat_debts")
        )
        self.debt_count_label = QLabel(
            tr(self.language, "stat_projects_count", count=0)
        )

        debt_header.addWidget(self.debt_title)
        debt_header.addStretch()
        debt_header.addWidget(self.debt_count_label)

        debt_layout.addLayout(debt_header)

        self.debt_table = QTableWidget()
        self.debt_table.setColumnCount(5)
        self.update_debt_headers()

        self.debt_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )
        self.debt_table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.debt_table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.debt_table.setAlternatingRowColors(True)
        self.debt_table.verticalHeader().setVisible(False)

        self.debt_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        self.debt_table.setMinimumHeight(230)

        self.debt_table.cellClicked.connect(
            self.open_debt_project
        )

        debt_layout.addWidget(self.debt_table)

        debt_nav = QHBoxLayout()
        self.debt_previous = QPushButton("‹")
        self.debt_next = QPushButton("›")
        self.debt_page_label = QLabel()
        self.debt_previous.clicked.connect(lambda: self.change_debt_page(-1))
        self.debt_next.clicked.connect(lambda: self.change_debt_page(1))
        debt_nav.addStretch()
        debt_nav.addWidget(self.debt_previous)
        debt_nav.addWidget(self.debt_page_label)
        debt_nav.addWidget(self.debt_next)
        debt_layout.addLayout(debt_nav)
        self.main_layout.addWidget(self.debt_frame)
        self.upcoming_title = QLabel()
        self.main_layout.addWidget(self.upcoming_title)
        self.upcoming_table = QTableWidget(0, 3)
        self.upcoming_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.upcoming_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.upcoming_table.setMinimumHeight(230)
        self.main_layout.addWidget(self.upcoming_table)
        self.main_layout.addStretch()


    def get_date_format(self):
        """Формат даты для текущего языка интерфейса."""
        return "MM/dd/yyyy" if self.language == "en" else "dd.MM.yyyy"


    def populate_period_combo(self):
        """Обновляет названия периодов, сохраняя выбранный период."""
        current_key = None

        if hasattr(self, "period_combo"):
            current_key = self.period_combo.currentData()

        self.period_combo.blockSignals(True)
        self.period_combo.clear()

        for tr_key, _ in self.PERIOD_KEYS:
            self.period_combo.addItem(
                tr(self.language, tr_key),
                tr_key
            )

        index = self.period_combo.findData(current_key)

        if index < 0:
            index = self.period_combo.findData("period_month")

        if index < 0:
            index = 0

        self.period_combo.setCurrentIndex(index)
        self.period_combo.blockSignals(False)


    def update_debt_headers(self):
        self.debt_table.setHorizontalHeaderLabels([
            tr(self.language, "stat_col_project"),
            tr(self.language, "stat_col_client"),
            tr(self.language, "stat_col_price"),
            tr(self.language, "stat_col_paid"),
            tr(self.language, "stat_col_debt")
        ])


    def create_stat_card(self, tr_key):
        card = QFrame()
        card.setObjectName("statCard")
        card.setMinimumHeight(115)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(10)

        title_label = QLabel(
            tr(self.language, tr_key)
        )
        value_label = QLabel("0")

        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addStretch()

        return card, title_label, value_label


    def period_changed(self, index):
        tr_key = self.period_combo.currentData()
        custom = tr_key == "period_custom"

        self.start_label.setVisible(custom)
        self.start_date.setVisible(custom)
        self.end_label.setVisible(custom)
        self.end_date.setVisible(custom)

        today = QDate.currentDate()

        if tr_key == "period_today":
            self.start_date.setDate(today)
            self.end_date.setDate(today)

        elif tr_key == "period_week":
            self.start_date.setDate(
                today.addDays(-6)
            )
            self.end_date.setDate(today)

        elif tr_key == "period_month":
            self.start_date.setDate(
                today.addDays(-29)
            )
            self.end_date.setDate(today)

        elif tr_key == "period_year":
            self.start_date.setDate(
                today.addDays(-364)
            )
            self.end_date.setDate(today)

        self.update_statistics()


    def get_period(self):
        today = date.today()
        tr_key = self.period_combo.currentData()

        if tr_key == "period_today":
            return today, today

        if tr_key == "period_week":
            return today - timedelta(days=6), today

        if tr_key == "period_month":
            return today - timedelta(days=29), today

        if tr_key == "period_year":
            return today - timedelta(days=364), today

        if tr_key == "period_all_time":
            return date(2000, 1, 1), today

        start = self.start_date.date().toPython()
        end = self.end_date.date().toPython()

        return start, end


    def fill_debt_table(self, debts):
        self.raw_debts = debts or []

        page_count = max(1, (len(self.raw_debts) + self.debt_page_size - 1) // self.debt_page_size)
        self.debt_page = min(max(self.debt_page, 0), page_count - 1)
        start = self.debt_page * self.debt_page_size
        visible_debts = self.raw_debts[start:start + self.debt_page_size]
        self.debt_previous.setEnabled(self.debt_page > 0)
        self.debt_next.setEnabled(self.debt_page + 1 < page_count)
        self.debt_page_label.setText(f"{self.debt_page + 1} / {page_count}")

        self.debt_table.clearSpans()
        self.debt_table.setRowCount(0)

        self.debt_count_label.setText(
            tr(
                self.language,
                "stat_projects_count",
                count=len(self.raw_debts)
            )
        )

        for debt in visible_debts:
            row = self.debt_table.rowCount()
            self.debt_table.insertRow(row)

            values = [
                debt["project_name"],
                debt["client_name"],
                format_money(
                    debt["total_price"],
                    self.language
                ),
                format_money(
                    debt["paid"],
                    self.language
                ),
                format_money(
                    debt["debt"],
                    self.language
                )
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))

                if column >= 2:
                    item.setTextAlignment(
                        Qt.AlignRight | Qt.AlignVCenter
                    )

                if column == 4:
                    debt_color = (
                        "#B42318"
                        if self.settings.get("theme") == "light"
                        else "#F07878"
                    )
                    item.setForeground(QColor(debt_color))

                if column == 0:
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        debt["project_id"]
                    )

                self.debt_table.setItem(
                    row,
                    column,
                    item
                )

        if not self.raw_debts:
            self.debt_table.setRowCount(1)

            item = QTableWidgetItem(
                tr(self.language, "no_debts")
            )
            item.setTextAlignment(Qt.AlignCenter)
            item.setForeground(
                QColor(self.colors["MUTED"])
            )

            self.debt_table.setItem(0, 0, item)
            self.debt_table.setSpan(0, 0, 1, 5)

    def change_debt_page(self, delta):
        if not self.raw_debts:
            return
        self.debt_page += delta
        self.fill_debt_table(self.raw_debts)


    def open_debt_project(self, row, column):
        item = self.debt_table.item(row, 0)

        if item is None:
            return

        project_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if project_id is None:
            return

        dialog = ProjectCardDialog(
            project_id,
            self,
            settings=self.settings
        )
        dialog.exec()

        self.update_statistics()


    def update_statistics(self):
        start_date, end_date = self.get_period()

        if start_date > end_date:
            WarningDialog.show(
                tr(self.language, "invalid_period_title"),
                tr(self.language, "invalid_period_message"),
                self
            )
            return

        try:
            data = get_statistics(
                start_date,
                end_date
            )

            self.upcoming_title.setText("Upcoming appointments" if self.language == "en" else "Ближайшие записи")
            self.upcoming_table.setHorizontalHeaderLabels(
                ["Date", "Project", "Client"] if self.language == "en"
                else ["Дата", "Проект", "Клиент"])
            self.upcoming_table.setRowCount(len(data["upcoming"]))
            for index, row in enumerate(data["upcoming"]):
                for column, value in enumerate((row["appointment_date"].strftime("%d.%m.%Y %H:%M"), row["name"], row["full_name"])):
                    self.upcoming_table.setItem(index, column, QTableWidgetItem(str(value)))
            self.cards["clients"].setText(
                str(data["clients_total"])
            )

            self.cards["projects"].setText(
                str(data["projects_count"])
            )

            self.cards["appointments"].setText(
                str(data["appointments_count"])
            )

            self.cards["sessions"].setText(
                str(data["sessions_count"])
            )

            self.cards["payments"].setText(
                format_money(
                    data["payments_total"],
                    self.language
                )
            )

            self.cards["debt"].setText(
                format_money(
                    data["debt_total"],
                    self.language
                )
            )

            hours = data["sessions_minutes"] // 60
            minutes = data["sessions_minutes"] % 60

            summary = tr(
                self.language,
                "stat_info_summary",
                cost=format_money(data["projects_cost"], self.language),
                hours=hours,
                minutes=minutes
            )
            unknown = data.get("unknown_clients_count", 0)
            if unknown:
                summary += (
                    ("; дата создания неизвестна у клиентов: " if self.language == "ru"
                     else "; creation date unknown for clients: ") + str(unknown)
                )
            self.info_label.setText(summary)

            self.projects_chart.show_pie(
                data["project_statuses"]
            )

            self.appointments_chart.show_pie(
                data["appointment_statuses"]
            )

            self.income_chart.set_data(
                data["monthly_income"]
            )

            self.projects_monthly_chart.set_data(
                data["monthly_projects"]
            )

            self.clients_monthly_chart.set_data(
                data.get("monthly_clients", [])
            )

            self.fill_debt_table(
                data["debts"]
            )

        except Exception as error:
            ErrorDialog.show(
                tr(self.language, "stat_load_error"),
                str(error),
                self
            )
