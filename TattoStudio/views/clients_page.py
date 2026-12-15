from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
from PySide6.QtCore import Qt, Signal
from services.client_service import get_clients, add_client, update_client, delete_client
from services.ui_service import get_theme
from views.client_card import ClientCardDialog
from widgets.dialogs import InfoDialog, WarningDialog, ErrorDialog, ConfirmDialog
from .client_dialogs import ClientDialog, NoFocusDelegate, TRANSLATIONS

class ClientsPage(QWidget):

    back_requested = Signal()

    def __init__(self, parent=None, settings=None):
        super().__init__(parent)

        self.settings = dict(settings or {
            "language": "ru",
            "theme": "dark",
            "font_size": "normal",
            "confirm_delete": True
        })

        self.clients = []
        self.client_page = 0
        self.client_page_size = 100
        self.colors = get_theme(self.settings.get("theme", "dark"))

        self.build_interface()
        self.apply_settings(self.settings)
        self.load_clients()

    def get_app_settings(self):
        window = self.window()

        if window and hasattr(window, "settings"):
            return dict(window.settings)

        return dict(self.settings)

    def showEvent(self, event):
        super().showEvent(event)
        self.apply_settings(self.get_app_settings())

    def t(self, key):
        language = self.settings.get("language", "ru")

        return TRANSLATIONS.get(
            language,
            TRANSLATIONS["ru"]
        ).get(key, key)

    def get_font_size(self):
        return {
            "small": 12,
            "normal": 14,
            "large": 16
        }.get(self.settings.get("font_size", "normal"), 14)

    # -----------------------------------------------------
    # Построение интерфейса
    # -----------------------------------------------------

    def build_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        self.heading = QLabel()
        self.description = QLabel()

        layout.addWidget(self.heading)
        layout.addWidget(self.description)

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.textChanged.connect(self._reset_client_page)

        self.add_button = QPushButton()
        self.add_button.clicked.connect(self.add_new_client)

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(self.add_button)

        layout.addLayout(toolbar)

        self.table = QTableWidget()
        self.table.setItemDelegate(NoFocusDelegate(self.table))
        self.table.setColumnCount(4)

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.doubleClicked.connect(
            self.open_selected_client
        )

        layout.addWidget(self.table)

        bottom = QHBoxLayout()

        self.count_label = QLabel()

        self.open_button = QPushButton()
        self.edit_button = QPushButton()
        self.delete_button = QPushButton()
        self.back_button = QPushButton()
        self.prev_button = QPushButton("‹")
        self.next_button = QPushButton("›")
        self.prev_button.clicked.connect(lambda: self._change_client_page(-1))
        self.next_button.clicked.connect(lambda: self._change_client_page(1))

        self.open_button.clicked.connect(
            self.open_selected_client
        )
        self.edit_button.clicked.connect(
            self.edit_selected_client
        )
        self.delete_button.clicked.connect(
            self.remove_selected_client
        )
        self.back_button.clicked.connect(self.back_requested.emit)

        bottom.addWidget(self.count_label)
        bottom.addStretch()
        bottom.addWidget(self.open_button)
        bottom.addWidget(self.edit_button)
        bottom.addWidget(self.delete_button)
        bottom.addWidget(self.prev_button)
        bottom.addWidget(self.next_button)
        bottom.addWidget(self.back_button)

        layout.addLayout(bottom)

        self.update_texts()

    # -----------------------------------------------------
    # Обновление текста
    # -----------------------------------------------------

    def update_texts(self):
        self.heading.setText(self.t("clients"))
        self.description.setText(self.t("description"))

        self.search_input.setPlaceholderText(
            self.t("search")
        )

        self.add_button.setText(
            self.t("add_client")
        )

        self.table.setHorizontalHeaderLabels([
            self.t("name"),
            self.t("phone"),
            self.t("email"),
            self.t("notes")
        ])

        self.open_button.setText(self.t("open"))
        self.edit_button.setText(self.t("edit"))
        self.delete_button.setText(self.t("delete"))
        self.back_button.setText("Назад" if self.settings.get("language", "ru") == "ru" else "Back")

        self.count_label.setText(
            self.t("total").format(count=len(self.clients))
        )

        self.heading.setStyleSheet(
            f"font-size: {self.get_font_size() + 13}px; "
            "font-weight: bold;"
        )

        self.description.setStyleSheet(
            f"color: {self.colors['MUTED']}; "
            f"font-size: {self.get_font_size()}px;"
        )

        self.count_label.setStyleSheet(
            f"color: {self.colors['MUTED']}; "
            f"font-size: {self.get_font_size()}px;"
        )

    # -----------------------------------------------------
    # Применение настроек
    # -----------------------------------------------------

    def apply_settings(self, settings):
        self.settings = dict(settings)

        self.settings.setdefault("language", "ru")
        self.settings.setdefault("theme", "dark")
        self.settings.setdefault("font_size", "normal")
        self.settings.setdefault("confirm_delete", True)

        self.colors = get_theme(
            self.settings.get("theme", "dark")
        )

        c = self.colors
        font = self.get_font_size()

        # Цвет выделения как в остальных разделах приложения.
        if self.settings.get("theme") == "light":
            selected_bg = "#DB9EE5"
            selected_text = "#000000"
        else:
            selected_bg = c["SELECTED"]
            selected_text = c["WHITE"]

        inactive_selected_bg = selected_bg

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {c["BG"]};
                color: {c["WHITE"]};
                font-family: Arial;
            }}

            QLabel {{
                background: transparent;
                border: none;
            }}

            QLineEdit {{
                background-color: {c["INPUT_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: 11px;
                font-size: {font}px;
            }}

            QLineEdit:focus {{
                border: 1px solid {c["BLUE"]};
            }}

            QTableWidget {{
                background-color: {c["TABLE_BG"]};
                alternate-background-color: {c["TABLE_ALT"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                gridline-color: {c["BORDER"]};
                selection-background-color: {selected_bg};
                selection-color: {selected_text};
                font-size: {font}px;
            }}

            QTableWidget::item {{
                padding: 9px;
            }}

            QTableWidget::item:selected {{
                background-color: {selected_bg};
                color: {selected_text};
            }}

            QTableWidget::item:selected:!active {{
                background-color: {inactive_selected_bg};
                color: {selected_text};
            }}

            QHeaderView::section {{
                background-color: {c["PANEL"]};
                color: {c["MUTED"]};
                border: none;
                padding: 12px;
                font-size: {font}px;
                font-weight: bold;
            }}

            QPushButton {{
                background-color: {c["BLUE"]};
                color: white;
                border: none;
                border-radius: 7px;
                padding: 10px 15px;
                font-size: {font}px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: {c["BLUE_HOVER"]};
            }}
        """)

        self.delete_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {c["RED"]};
                color: white;
                border: none;
                border-radius: 7px;
                padding: 10px 15px;
                font-size: {font}px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: {c["RED"]};
            }}
        """)

        self.update_texts()
        self.load_clients()

    # -----------------------------------------------------
    # Сообщения
    # -----------------------------------------------------

    def show_message(self, title, message, msg_type="warning"):
        theme = self.settings.get("theme", "dark")
        font_size = self.settings.get("font_size", "normal")
        lang = self.settings.get("language", "ru")

        if msg_type == "error":
            ErrorDialog.show(title, message, parent=self, language=lang, theme=theme, font_size=font_size)
        elif msg_type == "info":
            InfoDialog.show(title, message, parent=self, language=lang, theme=theme, font_size=font_size)
        else:
            WarningDialog.show(title, message, parent=self, language=lang, theme=theme, font_size=font_size)

    def confirm_delete(self, client):
        return ConfirmDialog.ask(
            title=self.t("delete_title"),
            message=self.t("delete_question").format(name=client["full_name"]),
            is_danger=True,
            parent=self,
            language=self.settings.get("language", "ru"),
            theme=self.settings.get("theme", "dark"),
            font_size=self.settings.get("font_size", "normal")
        )

    # -----------------------------------------------------
    # Загрузка клиентов
    # -----------------------------------------------------

    def load_clients(self):
        try:
            search = self.search_input.text()
            all_clients = get_clients(search)
            start = self.client_page * self.client_page_size
            self.clients = all_clients[start:start + self.client_page_size]

            self.table.setRowCount(len(self.clients))

            for row, client in enumerate(self.clients):
                values = [
                    client.get("full_name") or "",
                    client.get("phone") or "",
                    client.get("email") or "",
                    client.get("notes") or ""
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value))

                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        client["id"]
                    )

                    self.table.setItem(row, column, item)

            self.count_label.setText(
                self.t("total").format(
                    count=f"{len(all_clients)} (стр. {self.client_page + 1})" if self.settings.get("language", "ru") == "ru" else f"{len(all_clients)} (page {self.client_page + 1})"
                )
            )
            self.prev_button.setEnabled(self.client_page > 0)
            self.next_button.setEnabled(start + self.client_page_size < len(all_clients))

        except Exception as error:
            self.show_message(
                self.t("error"),
                self.t("load_error").format(error=error),
                "error"
            )

    def _reset_client_page(self):
        self.client_page = 0
        self.load_clients()

    def _change_client_page(self, delta):
        self.client_page = max(0, self.client_page + delta)
        self.load_clients()

    # -----------------------------------------------------
    # Выбор клиента
    # -----------------------------------------------------

    def get_selected_client(self):
        row = self.table.currentRow()

        if row < 0:
            self.show_message(
                self.t("warning"),
                self.t("select_client"),
                "warning"
            )
            return None

        item = self.table.item(row, 0)

        if not item:
            return None

        client_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        for client in self.clients:
            if client["id"] == client_id:
                return client

        return None

    # -----------------------------------------------------
    # Добавление клиента
    # -----------------------------------------------------

    def add_new_client(self):
        dialog = ClientDialog(
            parent=self,
            settings=self.settings
        )

        if dialog.exec():
            try:
                data = dialog.data

                add_client(
                    data["full_name"],
                    data["phone"],
                    data["email"],
                    data["notes"]
                )

                self.load_clients()

            except Exception as error:
                self.show_message(
                    self.t("error"),
                    self.t("add_error").format(error=error),
                    "error"
                )

    # -----------------------------------------------------
    # Редактирование клиента
    # -----------------------------------------------------

    def edit_selected_client(self):
        client = self.get_selected_client()

        if not client:
            return

        self.edit_client(client)

    def edit_client(self, client):
        dialog = ClientDialog(
            client,
            self,
            self.settings
        )

        if dialog.exec():
            try:
                data = dialog.data

                update_client(
                    client["id"],
                    data["full_name"],
                    data["phone"],
                    data["email"],
                    data["notes"]
                )

                self.load_clients()

            except Exception as error:
                self.show_message(
                    self.t("error"),
                    self.t("edit_error").format(error=error),
                    "error"
                )

    # -----------------------------------------------------
    # Карточка клиента
    # -----------------------------------------------------

    def open_selected_client(self):
        client = self.get_selected_client()

        if not client:
            return

        dialog = ClientCardDialog(
            client["id"],
            self,
            settings=self.settings
        )

        dialog.edit_requested.connect(
            lambda: self.edit_client_by_id(client["id"])
        )

        dialog.exec()

        self.load_clients()

    def edit_client_by_id(self, client_id):
        client = next(
            (
                item for item in self.clients
                if item["id"] == client_id
            ),
            None
        )

        if not client:
            return

        self.edit_client(client)

    # -----------------------------------------------------
    # Удаление клиента
    # -----------------------------------------------------

    def remove_selected_client(self):
        client = self.get_selected_client()

        if not client:
            return

        if self.settings.get("confirm_delete", True):
            if not self.confirm_delete(client):
                return

        try:
            delete_client(client["id"])
            self.load_clients()

            self.show_message(
                self.t("success"),
                self.t("deleted"),
                "info"
            )

        except Exception as error:
            self.show_message(
                self.t("delete_error"),
                self.t("delete_error_text").format(
                    error=error
                ),
                "error"
            )
