import os
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
from services.ui_service import tr
from .base_dialog import BaseDialog

class FileSelectDialog(BaseDialog):
    """
    Собственный стилизованный диалог выбора файлов и папок для TattooStudio.
    Заменяет стандартный QFileDialog, полностью поддерживая тему оформления,
    масштаб шрифта и языки (ru / en).
    """
    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".svg"}

    def __init__(
        self,
        parent=None,
        title=None,
        initial_dir="",
        filter_pattern="images",
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        dlg_title = title or tr(language, "file_dialog_title")
        super().__init__(
            title=dlg_title,
            parent=parent,
            language=language,
            theme=theme,
            font_size=font_size,
            width=700,
            height=520
        )

        self.selected_file_path = None
        self.filter_pattern = filter_pattern

        start_dir = initial_dir if initial_dir and os.path.isdir(initial_dir) else os.path.expanduser("~")
        self.current_dir = Path(start_dir).resolve()

        self._build_file_picker_ui()
        self.load_directory(self.current_dir)
        self.center_on_parent()

    def _build_file_picker_ui(self):
        c = self.colors
        s = self.scale

        # Верхняя панель навигации по папкам
        nav_layout = QHBoxLayout()
        nav_layout.setSpacing(8)

        self.up_button = QPushButton("↑")
        self.up_button.setObjectName("secondaryButton")
        self.up_button.setToolTip(tr(self.language, "file_up_tooltip"))
        self.up_button.setFixedSize(36, 32)
        self.up_button.setCursor(Qt.PointingHandCursor)
        self.up_button.clicked.connect(self.go_up)
        nav_layout.addWidget(self.up_button)

        self.home_button = QPushButton("🏠")
        self.home_button.setObjectName("secondaryButton")
        self.home_button.setToolTip(tr(self.language, "file_home_tooltip"))
        self.home_button.setFixedSize(36, 32)
        self.home_button.setCursor(Qt.PointingHandCursor)
        self.home_button.clicked.connect(self.go_home)
        nav_layout.addWidget(self.home_button)

        self.desktop_button = QPushButton("🖥")
        self.desktop_button.setObjectName("secondaryButton")
        self.desktop_button.setToolTip(tr(self.language, "file_desktop_tooltip"))
        self.desktop_button.setFixedSize(36, 32)
        self.desktop_button.setCursor(Qt.PointingHandCursor)
        self.desktop_button.clicked.connect(self.go_desktop)
        nav_layout.addWidget(self.desktop_button)

        self.path_edit = QLineEdit(str(self.current_dir))
        self.path_edit.returnPressed.connect(self.on_path_entered)
        nav_layout.addWidget(self.path_edit, 1)

        self.card_layout.addLayout(nav_layout)

        # Таблица файлов и папок
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([
            tr(self.language, "col_project") if self.language == "en" else "Имя",
            "Тип" if self.language == "ru" else "Type",
            "Размер" if self.language == "ru" else "Size"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)

        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {c["TABLE_BG"]};
                alternate-background-color: {c["TABLE_ALT"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 8px;
                font-size: {s["table"]}px;
            }}
            QHeaderView::section {{
                background-color: {c["HEADER_BG"]};
                color: {c["MUTED"]};
                border: none;
                border-bottom: 1px solid {c["BORDER"]};
                padding: 6px;
                font-weight: bold;
                font-size: {s["table"]}px;
            }}
            QTableWidget::item {{
                padding: 6px;
            }}
            QTableWidget::item:selected {{
                background-color: {c["SELECTED"]};
                color: {c["WHITE"]};
            }}
        """)

        self.table.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)

        self.card_layout.addWidget(self.table, 1)

        # Нижняя панель: имя файла, тип фильтра и кнопки
        bottom_grid = QVBoxLayout()
        bottom_grid.setSpacing(8)

        file_info_row = QHBoxLayout()
        file_info_row.setSpacing(10)

        file_name_lbl = QLabel(tr(self.language, "file_name_label"))
        file_name_lbl.setStyleSheet(f"font-size: {s['control']}px; color: {c['MUTED']};")
        self.file_name_edit = QLineEdit()
        self.file_name_edit.returnPressed.connect(self.on_accept_clicked)

        file_info_row.addWidget(file_name_lbl)
        file_info_row.addWidget(self.file_name_edit, 1)

        self.filter_combo = QComboBox()
        self.filter_combo.addItem(tr(self.language, "file_images_filter"), "images")
        self.filter_combo.addItem(tr(self.language, "file_all_filter"), "all")
        if self.filter_pattern == "all":
            self.filter_combo.setCurrentIndex(1)
        self.filter_combo.currentIndexChanged.connect(lambda: self.load_directory(self.current_dir))

        file_info_row.addWidget(self.filter_combo)
        bottom_grid.addLayout(file_info_row)

        action_row = QHBoxLayout()
        action_row.addStretch()

        cancel_btn = QPushButton(tr(self.language, "cancel"))
        cancel_btn.setObjectName("secondaryButton")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)

        self.open_btn = QPushButton(tr(self.language, "file_open_button"))
        self.open_btn.setObjectName("primaryButton")
        self.open_btn.setCursor(Qt.PointingHandCursor)
        self.open_btn.clicked.connect(self.on_accept_clicked)

        action_row.addWidget(cancel_btn)
        action_row.addWidget(self.open_btn)

        bottom_grid.addLayout(action_row)
        self.card_layout.addLayout(bottom_grid)

    def load_directory(self, target_dir):
        try:
            target = Path(target_dir).resolve()
            if not target.exists() or not target.is_dir():
                return

            self.current_dir = target
            self.path_edit.setText(str(self.current_dir))
            self.table.setRowCount(0)

            filter_mode = self.filter_combo.currentData()

            items = []
            try:
                for entry in self.current_dir.iterdir():
                    try:
                        is_dir = entry.is_dir()
                        ext = entry.suffix.lower()

                        if not is_dir and filter_mode == "images" and ext not in self.IMAGE_EXTS:
                            continue

                        items.append(entry)
                    except (PermissionError, OSError):
                        continue
            except (PermissionError, OSError) as e:
                WarningDialog.show(
                    tr(self.language, "warning"),
                    f"Доступ ограничен: {e}",
                    parent=self,
                    language=self.language,
                    theme=self.theme,
                    font_size=self.font_size
                )
                return

            # Сортируем: сначала папки, затем файлы
            dirs = sorted([x for x in items if x.is_dir()], key=lambda x: x.name.lower())
            files = sorted([x for x in items if not x.is_dir()], key=lambda x: x.name.lower())
            all_entries = dirs + files

            self.table.setRowCount(len(all_entries))

            for row, entry in enumerate(all_entries):
                is_dir = entry.is_dir()
                icon = "📁 " if is_dir else "📄 "

                name_item = QTableWidgetItem(icon + entry.name)
                name_item.setData(Qt.ItemDataRole.UserRole, str(entry))
                name_item.setData(Qt.ItemDataRole.UserRole + 1, is_dir)

                type_item = QTableWidgetItem("Папка" if is_dir else entry.suffix.upper()[1:] or "Файл")
                
                size_str = "—"
                if not is_dir:
                    try:
                        sz = entry.stat().st_size
                        if sz < 1024:
                            size_str = f"{sz} Б"
                        elif sz < 1024 * 1024:
                            size_str = f"{sz / 1024:.1f} КБ"
                        else:
                            size_str = f"{sz / (1024 * 1024):.1f} МБ"
                    except OSError:
                        size_str = "—"

                size_item = QTableWidgetItem(size_str)

                self.table.setItem(row, 0, name_item)
                self.table.setItem(row, 1, type_item)
                self.table.setItem(row, 2, size_item)

        except Exception as error:
            print(f"Error loading directory: {error}")

    def on_item_double_clicked(self, item):
        row = item.row()
        name_item = self.table.item(row, 0)
        if not name_item:
            return

        entry_path = Path(name_item.data(Qt.ItemDataRole.UserRole))
        is_dir = name_item.data(Qt.ItemDataRole.UserRole + 1)

        if is_dir:
            self.load_directory(entry_path)
        else:
            self.selected_file_path = str(entry_path)
            self.accept()

    def on_selection_changed(self):
        selected = self.table.selectedItems()
        if not selected:
            return

        row = selected[0].row()
        name_item = self.table.item(row, 0)
        if not name_item:
            return

        is_dir = name_item.data(Qt.ItemDataRole.UserRole + 1)
        if not is_dir:
            entry_path = Path(name_item.data(Qt.ItemDataRole.UserRole))
            self.file_name_edit.setText(entry_path.name)

    def on_accept_clicked(self):
        text = self.file_name_edit.text().strip()
        if not text:
            selected = self.table.selectedItems()
            if selected:
                row = selected[0].row()
                name_item = self.table.item(row, 0)
                if name_item and not name_item.data(Qt.ItemDataRole.UserRole + 1):
                    self.selected_file_path = name_item.data(Qt.ItemDataRole.UserRole)
                    self.accept()
                    return
            return

        candidate = Path(text)
        if candidate.is_absolute() and candidate.is_file():
            self.selected_file_path = str(candidate)
            self.accept()
            return

        in_current = self.current_dir / text
        if in_current.is_file():
            self.selected_file_path = str(in_current)
            self.accept()
        elif in_current.is_dir():
            self.load_directory(in_current)

    def on_path_entered(self):
        p = Path(self.path_edit.text().strip())
        if p.is_dir():
            self.load_directory(p)

    def go_up(self):
        if self.current_dir.parent and self.current_dir.parent != self.current_dir:
            self.load_directory(self.current_dir.parent)

    def go_home(self):
        self.load_directory(Path.home())

    def go_desktop(self):
        desktop = Path.home() / "Desktop"
        if not desktop.exists():
            desktop = Path.home() / "OneDrive" / "Рабочий стол"
        if not desktop.exists():
            desktop = Path.home() / "Рабочий стол"
        if desktop.exists():
            self.load_directory(desktop)

    @staticmethod
    def get_open_file_name(
        parent=None,
        title=None,
        initial_dir="",
        filter_pattern="images",
        language="ru",
        theme="dark",
        font_size="normal"
    ):
        dialog = FileSelectDialog(
            parent=parent,
            title=title,
            initial_dir=initial_dir,
            filter_pattern=filter_pattern,
            language=language,
            theme=theme,
            font_size=font_size
        )
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_file_path:
            return dialog.selected_file_path, dialog.filter_combo.currentText()
        return "", ""
