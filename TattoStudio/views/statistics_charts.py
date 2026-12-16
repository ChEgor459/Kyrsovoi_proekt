import math
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QPainterPath, QColor, QPen, QLinearGradient
from PySide6.QtWidgets import QWidget, QToolTip
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QFrame, QProgressBar
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import WarningDialog


CHART_COLORS = [
    "#398BFF",
    "#2F9E72",
    "#E0A43B",
    "#A83D4B",
    "#8B6FE8",
    "#22A6B3"
]

def format_money(value, language="ru"):
    """Форматирование денежных значений с учётом языка интерфейса."""
    try:
        value = float(value or 0)
    except (TypeError, ValueError):
        value = 0.0

    if language == "en":
        return f"{value:,.2f} RUB"

    return f"{value:,.2f} ₽".replace(",", " ").replace(".", ",")

class StatisticsMessage:
    """Совместимый класс сообщений на основе кастомного диалога."""

    @staticmethod
    def show(title, message, parent=None):
        WarningDialog.show(title, message, parent)


class ChartWidget(QFrame):
    """Диаграмма распределения по статусам с поддержкой тем и шрифтов."""

    def __init__(
        self,
        title,
        parent=None,
        colors=None,
        scale=None,
        language="ru"
    ):
        super().__init__(parent)

        self.raw_title = title
        self.colors = colors or get_theme("dark")
        self.scale = scale or get_font_scale("normal")
        self.language = language
        self.last_values = {}

        self.setObjectName("chartCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        self.heading = QLabel(title)
        layout.addWidget(self.heading)

        self.chart_layout = QVBoxLayout()
        self.chart_layout.setSpacing(10)

        layout.addLayout(self.chart_layout)
        layout.addStretch()

        self.apply_theme(self.colors, self.scale)

    def apply_theme(self, colors, scale=None, language=None):
        self.colors = colors

        if scale:
            self.scale = scale

        if language:
            self.language = language

        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QFrame#chartCard {{
                background-color: {c['PANEL']};
                border: 1px solid {c['BORDER']};
                border-radius: 12px;
            }}

            QLabel {{
                color: {c['WHITE']};
                border: none;
                background: transparent;
            }}
        """)

        self.heading.setStyleSheet(
            f"font-size: {s['h2']}px; "
            f"font-weight: bold; "
            f"color: {c['WHITE']};"
        )

        if self.last_values:
            self.show_pie(self.last_values)

    def clear_chart(self):
        while self.chart_layout.count():
            item = self.chart_layout.takeAt(0)

            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()

            elif item.layout():
                while item.layout().count():
                    sub = item.layout().takeAt(0)

                    if sub.widget():
                        sub.widget().hide()
                        sub.widget().deleteLater()

    def show_pie(self, values):
        self.last_values = values or {}
        self.clear_chart()

        c = self.colors
        s = self.scale

        if not values or sum(values.values()) == 0:
            empty = QLabel(tr(self.language, "no_period_data"))
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                f"color: {c['MUTED']}; font-size: {s['base']}px;"
            )
            self.chart_layout.addWidget(empty)
            return

        total = sum(values.values())

        status_map = {
            "Новый": tr(self.language, "status_new"),
            "В работе": tr(self.language, "status_in_progress"),
            "Завершён": tr(self.language, "status_completed"),
            "Завершена": tr(self.language, "status_completed"),
            "Отменён": tr(self.language, "status_cancelled"),
            "Отменена": tr(self.language, "status_cancelled"),
            "Запланирована": tr(self.language, "status_planned"),
            "Подтверждена": tr(self.language, "status_confirmed"),
        }

        for index, (name, count) in enumerate(values.items()):
            color = CHART_COLORS[index % len(CHART_COLORS)]
            display_name = status_map.get(name, name)

            row = QHBoxLayout()

            color_label = QLabel()
            color_label.setFixedSize(11, 11)
            color_label.setStyleSheet(
                f"background: {color}; "
                f"border-radius: 5px; "
                f"border: none;"
            )

            name_label = QLabel(display_name)
            name_label.setStyleSheet(
                f"color: {c['WHITE']}; font-size: {s['base']}px;"
            )

            value_label = QLabel(
                f"{count} ({count / total * 100:.1f}%)"
            )
            value_label.setAlignment(Qt.AlignRight)
            value_label.setStyleSheet(
                f"color: {c['MUTED']}; font-size: {s['base']}px;"
            )

            row.addWidget(color_label)
            row.addWidget(name_label)
            row.addStretch()
            row.addWidget(value_label)

            self.chart_layout.addLayout(row)

            progress = QProgressBar()
            progress.setRange(0, 1000)
            progress.setValue(int(count / total * 1000))
            progress.setTextVisible(False)
            progress.setFixedHeight(8)

            progress.setStyleSheet(f"""
                QProgressBar {{
                    background: {c['TABLE_BG']};
                    border: none;
                    border-radius: 4px;
                }}

                QProgressBar::chunk {{
                    background: {color};
                    border-radius: 4px;
                }}
            """)

            self.chart_layout.addWidget(progress)


class MonthlyChartWidget(QFrame):
    """Горизонтальная диаграмма помесячных показателей."""

    def __init__(
        self,
        title,
        subtitle,
        is_money=False,
        parent=None,
        colors=None,
        scale=None,
        language="ru"
    ):
        super().__init__(parent)

        self.is_money = is_money
        self.raw_title = title
        self.raw_subtitle = subtitle
        self.colors = colors or get_theme("dark")
        self.scale = scale or get_font_scale("normal")
        self.language = language
        self.last_data = []

        self.setObjectName("monthlyCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)

        self.heading = QLabel(title)
        self.description = QLabel(subtitle)
        self.heading.setWordWrap(True)
        self.description.setWordWrap(True)

        layout.addWidget(self.heading)
        layout.addWidget(self.description)

        self.rows_layout = QVBoxLayout()
        self.rows_layout.setSpacing(7)

        layout.addLayout(self.rows_layout)
        layout.addStretch()

        self.apply_theme(self.colors, self.scale)

    def apply_theme(self, colors, scale=None, language=None):
        self.colors = colors

        if scale:
            self.scale = scale

        if language:
            self.language = language

        c = self.colors
        s = self.scale

        self.setStyleSheet(f"""
            QFrame#monthlyCard {{
                background-color: {c['PANEL']};
                border: 1px solid {c['BORDER']};
                border-radius: 12px;
            }}

            QLabel {{
                color: {c['WHITE']};
                border: none;
                background: transparent;
            }}
        """)

        self.heading.setStyleSheet(
            f"font-size: {s['h2']}px; "
            f"font-weight: bold; "
            f"color: {c['WHITE']};"
        )

        self.description.setStyleSheet(
            f"font-size: {s['base'] - 2}px; "
            f"color: {c['MUTED']};"
        )

        if self.last_data:
            self.set_data(self.last_data)

    def set_data(self, data):
        self.last_data = data or []
        # Резервируем место под все строки, чтобы последняя строка не
        # обрезалась в административной панели и при увеличенном шрифте.
        self.setMinimumHeight(max(180, 120 + len(self.last_data) * 30))

        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)

            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()

            elif item.layout():
                while item.layout().count():
                    sub = item.layout().takeAt(0)

                    if sub.widget():
                        sub.widget().hide()
                        sub.widget().deleteLater()

        c = self.colors
        s = self.scale

        if not data:
            empty = QLabel(tr(self.language, "no_data"))
            empty.setStyleSheet(
                f"color: {c['MUTED']}; font-size: {s['base']}px;"
            )
            self.rows_layout.addWidget(empty)
            return

        max_value = max(
            (item["value"] for item in data),
            default=0
        )

        if max_value <= 0:
            empty = QLabel(tr(self.language, "stat_no_12m_data"))
            empty.setStyleSheet(
                f"color: {c['MUTED']}; font-size: {s['base']}px;"
            )
            self.rows_layout.addWidget(empty)
            return

        for item in data:
            value = item["value"]

            row = QHBoxLayout()
            row.setSpacing(8)

            month_label = QLabel(item["month"])
            month_label.setFixedWidth(
                int(65 * (s["base"] / 14))
            )
            month_label.setStyleSheet(
                f"font-size: {s['base'] - 2}px; "
                f"color: {c['MUTED']};"
            )

            progress = QProgressBar()
            progress.setRange(0, 1000)
            progress.setValue(int(value / max_value * 1000))
            progress.setTextVisible(False)
            progress.setFixedHeight(9)

            progress.setStyleSheet(f"""
                QProgressBar {{
                    background: {c['TABLE_BG']};
                    border: none;
                    border-radius: 4px;
                }}

                QProgressBar::chunk {{
                    background: {c['BLUE']};
                    border-radius: 4px;
                }}
            """)

            if self.is_money:
                value_text = format_money(value, self.language)
            else:
                value_text = str(value)

            val_width = int(
                (145 if self.is_money else 45) * (s["base"] / 14)
            )

            value_label = QLabel(value_text)
            value_label.setFixedWidth(val_width)
            value_label.setAlignment(Qt.AlignRight)
            value_label.setStyleSheet(
                f"font-size: {s['base'] - 2}px; "
                f"font-weight: bold; "
                f"color: {c['WHITE']};"
            )

            row.addWidget(month_label)
            row.addWidget(progress, 1)
            row.addWidget(value_label)

            self.rows_layout.addLayout(row)


class TrendPlot(QWidget):
    """Time-series plot shared by the administrator's activity and work charts."""

    def __init__(self, colors, scale, language):
        super().__init__()
        self.colors, self.language = colors, language
        font = self.font()
        font.setPixelSize(scale["status"])
        self.setFont(font)
        self.setMinimumHeight(145)
        self.setMouseTracking(True)
        self.values = []
        self.hover = None

    def set_series(self, labels, values, color, money=False):
        self.labels, self.values, self.color = labels, values, QColor(color)
        self.money = money
        self.points = []
        self.hover = None
        self.update()

    def display_value(self, value):
        return format_money(value, self.language) if self.money else str(value)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(QColor(self.colors["MUTED"]))
            if not any(self.values):
                painter.drawText(self.rect(), Qt.AlignCenter, tr(self.language, "stat_no_12m_data"))
                return
            fm = painter.fontMetrics()
            peak = max(self.values)
            top = max(1, math.ceil(float(peak)))
            if top > 4:
                step = 10 ** max(0, len(str(top)) - 2)
                top = math.ceil(top / (4 * step)) * 4 * step
            steps = min(top, 4)
            axis = [f"{i * top // steps:,}".replace(",", " ") for i in range(steps + 1)]
            left = max(fm.horizontalAdvance(label) for label in axis) + 12
            right = self.width() - 9
            base = self.height() - fm.height() - 12
            height = base - fm.height() / 2 - 3
            for i, label in enumerate(axis):
                y = base - i * height / steps
                painter.setPen(QColor(self.colors["BORDER"]))
                painter.drawLine(QPointF(left, y), QPointF(right, y))
                painter.setPen(QColor(self.colors["MUTED"]))
                painter.drawText(QRectF(0, y - 11, left - 10, 22), Qt.AlignRight | Qt.AlignVCenter, label)
            n = len(self.values)
            self.points = [QPointF(left + (right-left) * (i/(n-1) if n > 1 else .5),
                                   base - float(value) * height / top) for i, value in enumerate(self.values)]
            count = min(n, max(2, (right-left) // (max(map(fm.horizontalAdvance, self.labels)) + 18)))
            for j in range(count):
                i = round(j * (n-1) / max(1, count-1))
                width = fm.horizontalAdvance(self.labels[i]) + 4
                x = min(max(self.points[i].x() - width/2, left-6), self.width() - width)
                painter.drawText(QRectF(x, base + 7, width, fm.height()+2), Qt.AlignCenter, self.labels[i])
            line = QPainterPath(self.points[0])
            for point in self.points[1:]:
                line.lineTo(point)
            fill = QPainterPath(line)
            fill.lineTo(right, base)
            fill.lineTo(left, base)
            gradient = QLinearGradient(0, 0, 0, base)
            tint = QColor(self.color)
            tint.setAlpha(55)
            gradient.setColorAt(0, tint)
            tint.setAlpha(3)
            gradient.setColorAt(1, tint)
            painter.fillPath(fill, gradient)
            painter.setPen(QPen(self.color, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPath(line)
            painter.setBrush(QColor(self.colors["PANEL"]))
            for i, point in enumerate(self.points):
                if n <= 14 or i == self.hover or i == n - 1:
                    radius = 4 if i == self.hover else 3
                    painter.drawEllipse(point, radius, radius)

    def mouseMoveEvent(self, event):
        if not any(self.values) or not self.points:
            return
        i = min(range(len(self.points)), key=lambda j: abs(self.points[j].x() - event.position().x()))
        self.hover = i
        self.update()
        QToolTip.showText(event.globalPosition().toPoint(), f"{self.labels[i]}  ·  {self.display_value(self.values[i])}", self)

    def leaveEvent(self, event):
        self.hover = None
        self.update()
        QToolTip.hideText()
