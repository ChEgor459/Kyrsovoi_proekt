from PySide6.QtCore import QDate, QDateTime, QPointF, QSize, Qt, QTime
from PySide6.QtGui import QPainter, QPalette, QPen, QPolygonF
from PySide6.QtWidgets import QComboBox, QDateEdit, QDateTimeEdit

from services.ui_styles import DROPDOWN_BUTTON_WIDTH


class _DropdownIndicator:
    def paintEvent(self, event):
        super().paintEvent(event)
        if isinstance(self, QDateTimeEdit) and not self.calendarPopup():
            return

        # The stylesheet defines the button area. Draw the indicator in logical
        # pixels so no image lookup or device-specific icon is needed.
        inset = 1 + DROPDOWN_BUTTON_WIDTH / 2
        if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            center_x = inset
        else:
            center_x = self.width() - inset
        center_y = self.height() / 2
        points = QPolygonF([
            QPointF(center_x - 5, center_y - 2),
            QPointF(center_x, center_y + 3),
            QPointF(center_x + 5, center_y - 2),
        ])

        color_group = QPalette.ColorGroup.Active if self.isEnabled() else QPalette.ColorGroup.Disabled
        color = self.palette().color(color_group, QPalette.ColorRole.Text)
        pen = QPen(color, 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(pen)
        painter.drawPolyline(points)
        painter.end()


class DropdownComboBox(_DropdownIndicator, QComboBox):
    """Combo box with a visible indicator in every application theme."""


class _DateField:
    def stepBy(self, steps):
        # Dates can be typed or explicitly chosen in the calendar.
        return

    def wheelEvent(self, event):
        event.ignore()

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        sample = self.textFromDateTime(QDateTime(QDate(2088, 12, 28), QTime(23, 58)))
        metrics = self.lineEdit().fontMetrics()
        text_width = max(metrics.horizontalAdvance(sample), metrics.horizontalAdvance(self.text()))
        # Allow for the editor padding and for the calendar button and its inset.
        space = 28 + (2 * DROPDOWN_BUTTON_WIDTH if self.calendarPopup() else 0)
        return QSize(max(hint.width(), text_width + space), hint.height())


class CalendarDateEdit(_DateField, _DropdownIndicator, QDateEdit):
    """Date editor whose calendar indicator follows the field text color."""


class CalendarDateTimeEdit(_DateField, _DropdownIndicator, QDateTimeEdit):
    """Date and time editor with the same calendar indicator."""
