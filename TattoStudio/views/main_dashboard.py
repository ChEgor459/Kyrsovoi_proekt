from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
from PySide6.QtCore import Qt, QItemSelectionModel
from services.dashboard_service import get_dashboard_data
from widgets.dialogs import ErrorDialog


class ToggleSelectionTableWidget(QTableWidget):

    def selectionCommand(self, index, event=None):
        if not index.isValid():
            return super().selectionCommand(index, event)

        selected_rows = {
            selected_index.row()
            for selected_index in self.selectionModel().selectedRows()
        }

        if index.row() in selected_rows:
            return (
                QItemSelectionModel.SelectionFlag.Toggle
                | QItemSelectionModel.SelectionFlag.Rows
            )

        return (
            QItemSelectionModel.SelectionFlag.ClearAndSelect
            | QItemSelectionModel.SelectionFlag.Rows
        )

class DashboardMixin:

    def translate_status(self, status):
        if not status:
            return "—"

        translations = {
            "Новый": "New",
            "В работе": "In progress",
            "Завершён": "Completed",
            "Отменён": "Cancelled",
            "Запланирована": "Scheduled",
            "Подтверждена": "Confirmed",
            "Завершена": "Completed",
            "Отменена": "Cancelled"
        }

        if self.language == "en":
            return translations.get(status, status)

        return status


    def format_money(self, value):
        value = float(value or 0)
        formatted = f"{value:,.2f}".replace(",", " ")

        if self.language == "en":
            return f"{formatted} RUB"

        return f"{formatted} ₽"


    def create_dashboard_page(self):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(20)

        self.dashboard_heading = QLabel()
        self.dashboard_description = QLabel()

        layout.addWidget(self.dashboard_heading)
        layout.addWidget(self.dashboard_description)

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)

        self.stat_values = {}
        self.stat_titles = {}

        cards = [
            ("clients_count", "Всего клиентов", "clients"),
            ("projects_count", "Всего проектов", "projects"),
            ("active_projects_count", "Активные проекты", "active_projects"),
            ("total_payments", "Получено оплат", "payments")
        ]

        for data_key, title, translation_key in cards:
            card = QFrame()
            card.setObjectName("statCard")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 18, 18, 18)
            card_layout.setSpacing(12)

            title_label = QLabel()
            title_label.setObjectName("statTitle")

            value_label = QLabel("0")
            value_label.setObjectName("statValue")

            self.stat_values[data_key] = value_label
            self.stat_titles[translation_key] = title_label

            card_layout.addWidget(title_label)
            card_layout.addWidget(value_label)

            cards_layout.addWidget(card)

        layout.addLayout(cards_layout)

        self.appointments_card = QFrame()
        self.appointments_card.setObjectName("contentCard")

        appointments_layout = QVBoxLayout(
            self.appointments_card
        )
        appointments_layout.setContentsMargins(18, 15, 18, 15)

        self.appointments_title = QLabel()

        self.appointments_table = self.create_table([
            "Дата и время", "Клиент", "Проект", "Статус"
        ])

        appointments_layout.addWidget(self.appointments_title)
        appointments_layout.addWidget(self.appointments_table)

        layout.addWidget(self.appointments_card, 1)

        projects_card = QFrame()
        projects_card.setObjectName("contentCard")

        projects_layout = QVBoxLayout(projects_card)
        projects_layout.setContentsMargins(18, 15, 18, 15)

        self.projects_title = QLabel()

        self.projects_table = self.create_table([
            "Проект", "Клиент", "Статус", "Стоимость"
        ])

        projects_layout.addWidget(self.projects_title)
        projects_layout.addWidget(self.projects_table)

        layout.addWidget(projects_card, 1)

        self.load_dashboard_data()

        return page


    def create_table(self, headers):
        table = ToggleSelectionTableWidget()

        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        table.verticalHeader().setVisible(False)

        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        table.setAlternatingRowColors(True)
        table.setShowGrid(True)

        return table


    def load_dashboard_data(self):
        try:
            data = get_dashboard_data()

            self.stat_values["clients_count"].setText(
                str(data["clients_count"])
            )

            self.stat_values["projects_count"].setText(
                str(data["projects_count"])
            )

            self.stat_values["active_projects_count"].setText(
                str(data["active_projects_count"])
            )

            self.stat_values["total_payments"].setText(
                self.format_money(data["total_payments"])
            )

            self.appointments_table.setRowCount(
                len(data["appointments"])
            )

            for row, appointment in enumerate(data["appointments"]):
                values = [
                    appointment["date"],
                    appointment["client"],
                    appointment["project"],
                    self.translate_status(appointment["status"])
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignVCenter |
                        Qt.AlignmentFlag.AlignLeft
                    )
                    self.appointments_table.setItem(
                        row,
                        column,
                        item
                    )

            self.projects_table.setRowCount(
                len(data["recent_projects"])
            )

            for row, project in enumerate(data["recent_projects"]):
                values = [
                    project["name"],
                    project["client"],
                    self.translate_status(project["status"]),
                    self.format_money(project["price"])
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignVCenter |
                        Qt.AlignmentFlag.AlignLeft
                    )
                    self.projects_table.setItem(
                        row,
                        column,
                        item
                    )

        except Exception as error:
            ErrorDialog.show(
                self.text("error"),
                f"{self.text('load_error')}:\n{error}",
                parent=self,
                language=self.language,
                theme=self.settings.get("theme", "dark"),
                font_size=self.settings.get("font_size", "normal")
            )


    def translate_dashboard(self):
        self.dashboard_heading.setText(
            "Главная панель"
            if self.language == "ru"
            else "Dashboard"
        )

        self.dashboard_description.setText(
            "Обзор текущей деятельности TattooStudio"
            if self.language == "ru"
            else "TattooStudio activity overview"
        )

        dashboard_titles = {
            "clients": (
                "Всего клиентов"
                if self.language == "ru"
                else "Total clients"
            ),
            "projects": (
                "Всего проектов"
                if self.language == "ru"
                else "Total projects"
            ),
            "active_projects": (
                "Активные проекты"
                if self.language == "ru"
                else "Active projects"
            ),
            "payments": (
                "Получено оплат"
                if self.language == "ru"
                else "Payments received"
            )
        }

        for key, label in self.stat_titles.items():
            label.setText(dashboard_titles[key])

        self.appointments_title.setText(
            "Ближайшие записи"
            if self.language == "ru"
            else "Upcoming appointments"
        )

        self.projects_title.setText(
            "Текущие проекты"
            if self.language == "ru"
            else "Current projects"
        )

        self.appointments_table.setHorizontalHeaderLabels(
            ["Дата и время", "Клиент", "Проект", "Статус"]
            if self.language == "ru"
            else ["Date and time", "Client", "Project", "Status"]
        )

        self.projects_table.setHorizontalHeaderLabels(
            ["Проект", "Клиент", "Статус", "Стоимость"]
            if self.language == "ru"
            else ["Project", "Client", "Status", "Cost"]
        )
