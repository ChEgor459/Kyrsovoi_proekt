from services.ui_styles import get_dropdown_stylesheet
from services.ui_service import get_theme, get_font_scale, tr
from .statistics_charts import ChartWidget, MonthlyChartWidget, StatisticsMessage, format_money

class StatisticsAppearanceMixin:

    def apply_settings(self, settings):
        self.settings = settings.copy()

        self.language = self.settings.get("language", "ru")
        self.colors = get_theme(
            self.settings.get("theme", "dark")
        )
        self.scale = get_font_scale(
            self.settings.get("font_size", "normal")
        )

        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {c['BG']};
                color: {c['WHITE']};
                font-family: Arial, Segoe UI, sans-serif;
                font-size: {s['base']}px;
            }}

            QLabel {{
                background: transparent;
                border: none;
            }}

            QFrame#statFilterFrame, QFrame#debtFrame {{
                background-color: {c['PANEL']};
                border: 1px solid {c['BORDER']};
                border-radius: 12px;
            }}

            QFrame#statCard {{
                background-color: {c['PANEL']};
                border: 1px solid {c['BORDER']};
                border-radius: 11px;
            }}

            QComboBox, QDateEdit {{
                background-color: {c['INPUT_BG']};
                color: {c['WHITE']};
                border: 1px solid {c['BORDER']};
                border-radius: 7px;
                padding: {s['padding']}px 12px;
                min-width: 120px;
                font-size: {s['control']}px;
            }}


            QComboBox QAbstractItemView {{
                background-color: {c['PANEL']};
                color: {c['WHITE']};
                selection-background-color: {c['BLUE']};
                selection-color: white;
                border: 1px solid {c['BORDER']};
            }}

            QPushButton {{
                background-color: {c['BLUE']};
                color: white;
                border: none;
                border-radius: 7px;
                padding: {s['padding']}px 18px;
                font-weight: bold;
                font-size: {s['button']}px;
            }}

            QPushButton:hover {{
                background-color: {c['BLUE_HOVER']};
            }}

            QTableWidget {{
                background-color: {c['TABLE_BG']};
                alternate-background-color: {c['TABLE_ALT']};
                color: {c['WHITE']};
                border: 1px solid {c['BORDER']};
                gridline-color: {c['BORDER']};
                selection-background-color: {c['SELECTED']};
                selection-color: white;
                font-size: {s['table']}px;
            }}

            QHeaderView::section {{
                background-color: {c['HEADER_BG']};
                color: {c['MUTED']};
                border: 1px solid {c['BORDER']};
                padding: {s['padding']}px 8px;
                font-weight: bold;
                font-size: {s['base'] - 1}px;
            }}

            QTableWidget::item {{
                padding: {s['padding']}px;
                border-bottom: 1px solid {c['BORDER']};
            }}

            QScrollArea {{
                border: none;
                background: transparent;
            }}
        """ + get_dropdown_stylesheet(c))

        # Формат дат
        date_format = self.get_date_format()
        self.start_date.setDisplayFormat(date_format)
        self.end_date.setDisplayFormat(date_format)

        # Заголовок и описание
        self.heading.setText(
            tr(self.language, "statistics_heading")
        )
        self.heading.setStyleSheet(
            f"font-size: {s['title']}px; "
            f"font-weight: bold; "
            f"color: {c['WHITE']};"
        )

        self.description.setText(
            tr(self.language, "statistics_description")
        )
        self.description.setStyleSheet(
            f"font-size: {s['base'] - 1}px; "
            f"color: {c['MUTED']};"
        )

        # Фильтр
        self.period_label.setText(
            tr(self.language, "period_label")
        )
        self.period_label.setStyleSheet(
            f"color: {c['MUTED']}; font-weight: bold;"
        )

        self.start_label.setText(
            tr(self.language, "from_date")
        )
        self.start_label.setStyleSheet(
            f"color: {c['MUTED']};"
        )

        self.end_label.setText(
            tr(self.language, "to_date")
        )
        self.end_label.setStyleSheet(
            f"color: {c['MUTED']};"
        )

        self.refresh_button.setText(
            tr(self.language, "refresh")
        )

        self.populate_period_combo()

        # Карточки показателей
        for key, (card, title_lbl, tr_key) in self.card_labels.items():
            title_lbl.setText(
                tr(self.language, tr_key)
            )
            title_lbl.setStyleSheet(
                f"color: {c['MUTED']}; "
                f"font-size: {s['base'] - 1}px; "
                f"border: none; "
                f"background: transparent;"
            )

            val_lbl = self.cards.get(key)

            if val_lbl:
                val_lbl.setStyleSheet(
                    f"color: {c['WHITE']}; "
                    f"font-size: {s['title']}px; "
                    f"font-weight: bold; "
                    f"border: none; "
                    f"background: transparent;"
                )

        self.info_label.setStyleSheet(
            f"color: {c['MUTED']}; "
            f"font-size: {s['base'] - 1}px;"
        )

        # Диаграммы статусов
        self.projects_chart.heading.setText(
            tr(self.language, "stat_project_statuses")
        )
        self.projects_chart.apply_theme(
            c, s, self.language
        )

        self.appointments_chart.heading.setText(
            tr(self.language, "stat_appointment_statuses")
        )
        self.appointments_chart.apply_theme(
            c, s, self.language
        )

        # Помесячные диаграммы
        self.income_chart.heading.setText(
            tr(self.language, "stat_total_income")
        )
        self.income_chart.description.setText(
            tr(self.language, "stat_income_subtitle")
        )
        self.income_chart.apply_theme(
            c, s, self.language
        )

        self.projects_monthly_chart.heading.setText(
            tr(self.language, "stat_dynamics")
        )
        self.projects_monthly_chart.description.setText(
            tr(self.language, "stat_dynamics_subtitle")
        )
        self.projects_monthly_chart.apply_theme(
            c, s, self.language
        )

        self.clients_monthly_chart.heading.setText(
            "Новые клиенты" if self.language == "ru" else "New clients"
        )
        self.clients_monthly_chart.description.setText(
            "За выбранный период" if self.language == "ru" else "Selected period"
        )
        self.clients_monthly_chart.apply_theme(c, s, self.language)

        # Таблица задолженностей
        self.debt_title.setText(
            tr(self.language, "stat_debts")
        )
        self.debt_title.setStyleSheet(
            f"font-size: {s['h2']}px; "
            f"font-weight: bold; "
            f"color: {c['WHITE']};"
        )

        self.debt_count_label.setStyleSheet(
            f"color: {c['MUTED']}; "
            f"font-size: {s['base'] - 1}px;"
        )

        self.update_debt_headers()

        if self.raw_debts is not None:
            self.fill_debt_table(self.raw_debts)
