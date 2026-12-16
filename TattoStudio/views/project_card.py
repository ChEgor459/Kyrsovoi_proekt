import os
from PySide6.QtWidgets import QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame, QTabWidget, QTableWidget, QHeaderView, QAbstractItemView, QScrollArea
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QPixmap, QImageReader
from sqlalchemy.orm import Session
from database.connection import engine
from models.appointment import Appointment
from models.session import TattooSession
from models.sketch import Sketch
from models.photo import Photo
from models.payment import Payment
from services.project_service import save_payment, store_media_file
from services.ui_service import get_theme, get_font_scale, tr
from widgets.dialogs import WarningDialog, ErrorDialog, ConfirmDialog
from .project_helpers import (PROJECT_STATUSES, APPOINTMENT_STATUSES, PAYMENT_METHODS, SESSION_STATUSES, translate_value, format_money, get_date_format, format_date, get_card_dialog_style)
from .project_data import ProjectDataMixin
from .project_editor import ProjectEditDialog
from .project_record_dialogs import RecordDialog, ImagePreviewDialog

class ProjectCardDialog(ProjectDataMixin, QDialog):

    def __init__(self, project_id, parent=None, settings=None, current_user=None):
        super().__init__(parent)

        self.project_id = project_id
        self.project = None
        self.settings = dict(settings or {})
        from services.security_context import current_user as active_user
        self.current_user = current_user or self.settings.get("current_user") or self.settings.get("user") or active_user.get()
        self.drag_position = QPoint()

        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        self.scale = get_font_scale(self.font_size)

        self.record_ids = {
            "appointments": [],
            "sketches": [],
            "sessions": [],
            "payments": [],
            "photos": []
        }

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(1150, 680)
        self.setMinimumSize(900, 650)
        self.setStyleSheet(get_card_dialog_style(self.colors, self.scale))

        self.build_ui()
        self.load_project()


    def t(self, key, **kwargs):
        return tr(self.language, key, **kwargs)


    def can(self, permission):
        """Standalone cards remain fully editable; role-scoped cards honor permissions."""
        user = self.current_user
        if user is None:
            return True
        return permission in set(user.get("permissions", []))


    def build_ui(self):
        c = self.colors
        s = self.scale

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.container = QFrame()
        self.container.setObjectName("container")
        outer.addWidget(self.container)

        main = QVBoxLayout(self.container)
        main.setContentsMargins(22, 14, 22, 18)
        main.setSpacing(14)

        # Шапка
        self.title_bar = QWidget()
        self.title_bar.setFixedHeight(42)

        header = QHBoxLayout(self.title_bar)
        header.setContentsMargins(0, 0, 0, 0)

        self.title_label = QLabel(self.t("project_card_title"))
        self.title_label.setObjectName("title")
        header.addWidget(self.title_label)
        header.addStretch()

        close_btn = QPushButton("×")
        close_btn.setFixedSize(28, 28)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            f"border: none; background: transparent; "
            f"padding: 0; font-size: 19px; color: {c['MUTED']};"
        )
        close_btn.clicked.connect(self.close)
        header.addWidget(close_btn)

        main.addWidget(self.title_bar)

        self.title_bar.mousePressEvent = self.mouse_press
        self.title_bar.mouseMoveEvent = self.mouse_move

        # Основная информация
        self.info_panel = QFrame()
        self.info_panel.setObjectName("section")

        info_layout = QVBoxLayout(self.info_panel)
        info_layout.setContentsMargins(18, 14, 18, 14)
        info_layout.setSpacing(10)

        self.project_name = QLabel("...")
        self.project_name.setStyleSheet(
            f"font-size: {s['h1']}px; font-weight: bold; color: {c['WHITE']};"
        )
        info_layout.addWidget(self.project_name)

        grid = QGridLayout()
        grid.setHorizontalSpacing(30)
        grid.setVerticalSpacing(10)

        self.values = {}

        fields = [
            ("client", self.t("col_client")),
            ("location", self.t("projects_col_location")),
            ("size", self.t("projects_col_size")),
            ("price", self.t("projects_col_price")),
            ("status", self.t("col_status")),
            ("created", self.t("col_date_time"))
        ]

        for index, (key, caption) in enumerate(fields):
            block = QVBoxLayout()
            block.setSpacing(4)

            label = QLabel(caption)
            label.setObjectName("fieldLabel")

            value = QLabel("—")
            value.setObjectName("fieldValue")
            value.setWordWrap(True)

            block.addWidget(label)
            block.addWidget(value)

            self.values[key] = value
            grid.addLayout(block, index // 3, index % 3)

        info_layout.addLayout(grid)

        self.description = QLabel()
        self.description.setWordWrap(True)
        self.description.setStyleSheet(
            f"color: {c['MUTED']}; font-size: {s['base'] - 1}px;"
        )
        info_layout.addWidget(self.description)

        self.edit_project_button = QPushButton(self.t("edit"))
        self.edit_project_button.setObjectName("primary")
        self.edit_project_button.setCursor(Qt.PointingHandCursor)
        self.edit_project_button.clicked.connect(self.edit_project)
        self.edit_project_button.setVisible(self.can("projects.write"))

        header.insertWidget(header.count() - 1, self.edit_project_button)

        main.addWidget(self.info_panel)

        # Вкладки проекта
        self.tabs = QTabWidget()

        self.tab_config = {
            "appointments": (
                self.t("tab_appointments"),
                [
                    self.t("col_date_time"),
                    self.t("col_status"),
                    self.t("client_notes")
                ],
                Appointment
            ),
            "sketches": (
                self.t("tab_sketches"),
                [
                    self.t("sketch_title_label"),
                    self.t("project_desc_label"),
                    self.t("col_date_time")
                ],
                Sketch
            ),
            "sessions": (
                self.t("tab_sessions"),
                [
                    "№",
                    self.t("col_status"),
                    self.t("col_date_time"),
                    self.t("session_duration_label"),
                    self.t("col_cost"),
                    "Выполненная работа" if self.language == "ru" else "Work performed"
                ],
                TattooSession
            ),
            "payments": (
                self.t("tab_payments"),
                [
                    self.t("col_date_time"),
                    self.t("projects_col_price"),
                    self.t("payment_method_label"),
                    self.t("client_notes")
                ],
                Payment
            ),
            "photos": (
                self.t("tab_photos"),
                [
                    self.t("file_label"),
                    self.t("project_desc_label"),
                    self.t("col_date_time")
                ],
                Photo
            )
        }

        self.tables = {}
        self.galleries = {}
        self.gallery_scrolls = {}
        self.gallery_nav = {}
        self.gallery_records = {}
        self.gallery_pages = {}
        self.finance = []

        for key, config in self.tab_config.items():
            tab = QWidget()

            tab_layout = QVBoxLayout(tab)
            tab_layout.setContentsMargins(10, 12, 10, 10)
            tab_layout.setSpacing(10)

            table = QTableWidget()
            table.setColumnCount(len(config[1]))
            table.setHorizontalHeaderLabels([caption.rstrip(":") for caption in config[1]])
            table.horizontalHeader().setSectionResizeMode(
                QHeaderView.ResizeMode.Stretch
            )
            table.setSelectionBehavior(
                QAbstractItemView.SelectionBehavior.SelectRows
            )
            table.setSelectionMode(
                QAbstractItemView.SelectionMode.SingleSelection
            )
            table.setEditTriggers(
                QAbstractItemView.EditTrigger.NoEditTriggers
            )
            table.verticalHeader().setVisible(False)
            table.verticalHeader().setDefaultSectionSize(40)
            table.setAlternatingRowColors(True)

            table.cellDoubleClicked.connect(
                lambda row, column, k=key: self.open_file(k, row)
            )

            if key == "payments":
                money = QHBoxLayout()
                labels = (("Стоимость проекта", "Project total"), ("Оплачено", "Paid"), ("Задолженность", "Balance"))
                for pair in labels:
                    frame = QFrame()
                    frame.setObjectName("section")
                    box = QVBoxLayout(frame)
                    box.setContentsMargins(12, 6, 12, 6)
                    value = QLabel()
                    value.setStyleSheet(f"font-size: {s['h2']}px; font-weight: bold;")
                    self.finance.append(value)
                    box.addWidget(QLabel(pair[self.language == "en"]))
                    box.addWidget(value)
                    money.addWidget(frame, 1)
                tab_layout.addLayout(money)
            tab_layout.addWidget(table, 1)

            if key in ("sketches", "photos"):
                gallery = QHBoxLayout()
                gallery.setContentsMargins(0, 0, 0, 0)
                gallery.setSpacing(8)
                gallery_widget = QWidget()
                gallery_widget.setObjectName("galleryContent")
                gallery_widget.setLayout(gallery)
                gallery_scroll = QScrollArea()
                gallery_scroll.setWidgetResizable(True)
                gallery_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
                gallery_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                gallery_scroll.setStyleSheet(
                    "QScrollArea, QWidget#galleryContent, QWidget#qt_scrollarea_viewport { background: transparent; border: none; }"
                )
                gallery_scroll.setFixedHeight(96)
                gallery_scroll.hide()
                gallery_scroll.setWidget(gallery_widget)
                tab_layout.addWidget(gallery_scroll)
                self.galleries[key] = gallery
                self.gallery_scrolls[key] = gallery_scroll
                self.gallery_records[key] = []
                self.gallery_pages[key] = 0
                prev_gallery = QPushButton("‹")
                next_gallery = QPushButton("›")
                prev_gallery.clicked.connect(lambda _=False, k=key: self.change_gallery_page(k, -1))
                next_gallery.clicked.connect(lambda _=False, k=key: self.change_gallery_page(k, 1))
                self.gallery_nav[key] = (prev_gallery, next_gallery)

            buttons = QHBoxLayout()

            add_button = QPushButton(self.t("add"))
            if key == "payments":
                self.add_payment_button = add_button
            add_button.setObjectName("primary")
            add_button.setCursor(Qt.PointingHandCursor)
            add_button.clicked.connect(
                lambda checked=False, k=key: self.add_record(k)
            )

            edit_button = QPushButton(self.t("edit"))
            edit_button.setCursor(Qt.PointingHandCursor)
            edit_button.clicked.connect(
                lambda checked=False, k=key: self.edit_record(k)
            )

            delete_button = QPushButton(self.t("delete"))
            delete_button.setObjectName("danger")
            delete_button.setCursor(Qt.PointingHandCursor)
            delete_button.clicked.connect(
                lambda checked=False, k=key: self.delete_record(k)
            )

            open_button = None
            if key in ("sketches", "photos"):
                open_button = QPushButton(self.t("open"))
                open_button.setObjectName("secondary")
                open_button.setCursor(Qt.PointingHandCursor)
                open_button.clicked.connect(
                    lambda checked=False, k=key: self.open_selected_file(k)
                )

            permission = {
                "appointments": "appointments.write",
                "sessions": "sessions.write",
                "payments": "payments.write",
                "sketches": "media.write",
                "photos": "media.write",
            }[key]
            allowed = self.can(permission)
            add_button.setVisible(allowed)
            edit_button.setVisible(allowed)
            delete_button.setVisible(allowed)
            if open_button is not None:
                open_button.setVisible(allowed)

            buttons.addWidget(add_button)
            buttons.addStretch()
            if key in self.gallery_nav:
                for navigation_button in self.gallery_nav[key]:
                    buttons.addWidget(navigation_button)
            if open_button is not None:
                buttons.addWidget(open_button)
            buttons.addWidget(edit_button)
            buttons.addWidget(delete_button)

            tab_layout.addLayout(buttons)

            self.tables[key] = table
            self.tabs.addTab(tab, config[0])

        self.tabs.setCurrentWidget(self.tables["sessions"].parentWidget())
        main.addWidget(self.tabs, 1)

        # Нижняя панель
        footer = QHBoxLayout()

        self.payment_summary = QLabel()
        self.payment_summary.setStyleSheet(
            f"color: {c['MUTED']}; font-size: {s['base']}px; "
            "font-weight: bold;"
        )

        footer.addWidget(self.payment_summary)
        self.overpayment = QLabel()
        self.overpayment.setStyleSheet(f"color: {c['RED']}; font-weight: bold;")
        self.overpayment.hide()
        footer.addWidget(self.overpayment)
        footer.addStretch()

        back_button = QPushButton(self.t("back"))
        back_button.setMinimumWidth(110)
        back_button.setCursor(Qt.PointingHandCursor)
        back_button.clicked.connect(self.close)

        footer.addWidget(back_button)
        main.addLayout(footer)
        self.tabs.currentChanged.connect(lambda index: self.payment_summary.setVisible(
            self.tabs.widget(index) is not self.tables["payments"].parentWidget()))


    def mouse_press(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )
            event.accept()


    def mouse_move(self, event):
        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and not self.drag_position.isNull()
        ):
            self.move(
                event.globalPosition().toPoint() - self.drag_position
            )
            event.accept()


    def edit_project(self):
        if not self.project:
            return

        dialog = ProjectEditDialog(
            self.project,
            self,
            settings=self.settings
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_project()


    def add_record(self, key):
        self._record_form(key)

    def edit_record(self, key):
        record_id = self.get_selected_record_id(key)

        if record_id is None:
            return

        record = self.get_record_snapshot(key, record_id)

        if record is None:
            WarningDialog.show(
                self.t("warning"),
                self.t("load_error", error="Record not found"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            self.load_related_data()
            return

        self._record_form(key, record)

    def _record_form(self, key, record=None):
        kind = {"appointments": "appointment", "sketches": "sketch", "sessions": "session",
                "payments": "payment", "photos": "photo"}[key]
        dialog = RecordDialog(kind, record, self, settings=self.settings)
        if key == "sessions" and not record:
            table = self.tables[key]
            numbers = [table.item(row, 0).text() for row in range(table.rowCount())]
            dialog.fields["number"].setValue(1 + max((int(n) for n in numbers if n.isdigit()), default=0))
        dialog.on_save = lambda: self._save_record(key, kind, dict(dialog.data), record)
        if dialog.exec():
            self.load_project()
        dialog.deleteLater()

    def _save_record(self, key, kind, data, original):
        if key == "payments":
            return save_payment(self.project_id, **data, payment_id=original.id if original else None,
                                language=self.language)
        from models.project import Project
        from services.security_context import require_current_permission
        model = self.tab_config[key][2]
        with Session(engine) as session:
            if session.get(Project, self.project_id) is None:
                return False
            record = session.get(model, original.id) if original else model(project_id=self.project_id)
            if not record or record.project_id != self.project_id:
                return False
            if key in ("sketches", "photos") and data["file_path"] != record.file_path:
                require_current_permission("media.write")
                data["file_path"] = store_media_file(self.project_id, data["file_path"], kind)
            for field, value in data.items():
                setattr(record, field, value)
            session.add(record)
            session.commit()

    def delete_record(self, key):
        record_id = self.get_selected_record_id(key)

        if record_id is None:
            return

        if self.settings.get("confirm_delete", True):
            confirm = ConfirmDialog.ask(
                title=self.t("record_delete_title"),
                message=self.t("record_delete_confirm"),
                is_danger=True,
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )

            if not confirm:
                return

        try:
            model = self.tab_config[key][2]

            with Session(engine) as session:
                saved_record = session.get(model, record_id)

                if saved_record is None or saved_record.project_id != self.project_id:
                    raise ValueError("Record not found")

                session.delete(saved_record)
                session.commit()

            self.load_project()

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                str(error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )


    def open_file(self, key, row):
        if key not in ("sketches", "photos"):
            return

        ids = self.record_ids.get(key, [])

        if row < 0 or row >= len(ids):
            return

        record_id = ids[row]
        record = self.get_record_snapshot(key, record_id)

        if record is None:
            WarningDialog.show(
                self.t("file_not_found_title"),
                self.t("file_not_found_msg"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return

        path = record.file_path

        if not path or not os.path.isfile(path):
            WarningDialog.show(
                self.t("file_not_found_title"),
                self.t("file_not_found_msg"),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return

        preview = ImagePreviewDialog(
            path,
            self.t("tab_sketches") if key == "sketches" else self.t("tab_photos"),
            self,
            self.language
        )
        preview.exec()


    def update_gallery(self, key, records):
        """Обновляет встроенную ленту миниатюр эскизов/фотографий."""
        gallery = self.galleries.get(key)
        if gallery is None:
            return
        self.gallery_records[key] = list(records)
        self.gallery_pages[key] = min(
            self.gallery_pages.get(key, 0),
            max(0, (len(self.gallery_records[key]) - 1) // 12)
        )
        while gallery.count():
            item = gallery.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        # Показываем ограниченное число превью, чтобы открытие проекта не
        # декодировало гигабайты фотографий сразу; полный файл доступен через
        # кнопку «Открыть».
        start = self.gallery_pages.get(key, 0) * 12
        rows_by_id = {record_id: row for row, record_id in enumerate(self.record_ids[key])}
        for record in self.gallery_records[key][start:start + 12]:
            path = str(getattr(record, "file_path", "") or "")
            if not path or not os.path.isfile(path):
                continue
            thumb = QLabel()
            thumb.setFixedSize(96, 72)
            thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            thumb.setToolTip(os.path.basename(path))
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            reader.setScaledSize(reader.size().scaled(thumb.size(), Qt.KeepAspectRatio))
            row = rows_by_id.get(record.id)
            if row is not None:
                thumb.setCursor(Qt.PointingHandCursor)
                thumb.mousePressEvent = lambda event, row=row: self.tables[key].selectRow(row)
                thumb.mouseDoubleClickEvent = lambda event, row=row: self.open_file(key, row)
            pixmap = QPixmap.fromImage(reader.read())
            if not pixmap.isNull():
                thumb.setPixmap(pixmap.scaled(
                    thumb.size(), Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                ))
                thumb.setStyleSheet(
                    f"background: {self.colors['TABLE_BG']}; "
                    f"border: 1px solid {self.colors['BORDER']};"
                )
                gallery.addWidget(thumb)
        self.gallery_scrolls[key].setVisible(gallery.count() > 0)
        gallery.addStretch()
        if key in getattr(self, "gallery_nav", {}):
            prev, nxt = self.gallery_nav[key]
            prev.setVisible(len(records) > 12)
            nxt.setVisible(len(records) > 12)
            prev.setEnabled(start > 0)
            nxt.setEnabled(start + 12 < len(self.gallery_records[key]))


    def change_gallery_page(self, key, delta):
        total = len(self.gallery_records.get(key, []))
        page = self.gallery_pages.get(key, 0) + delta
        if 0 <= page <= max(0, (total - 1) // 12):
            self.gallery_pages[key] = page
            self.update_gallery(key, self.gallery_records[key])


    def open_selected_file(self, key):
        """Открывает выбранный эскиз или фотографию явной кнопкой «Открыть»."""
        row = self.tables[key].currentRow()
        if row >= 0:
            self.open_file(key, row)
