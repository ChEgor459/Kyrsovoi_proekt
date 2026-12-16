from services.ui_styles import get_dropdown_stylesheet
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QCheckBox, QDialog
from widgets.dropdown import DropdownComboBox
from services.settings_service import get_user_settings, save_user_settings
from services.ui_service import get_theme
from widgets.dialogs import ConfirmDialog
from widgets.confirmation_dialogs import ConfirmLeaveDialog

FONT_SIZES = {
    "small": {
        "title": 22, "section": 14, "description": 12,
        "control": 12, "checkbox": 12, "button": 12, "status": 11
    },
    "normal": {
        "title": 25, "section": 16, "description": 13,
        "control": 13, "checkbox": 14, "button": 13, "status": 12
    },
    "large": {
        "title": 29, "section": 19, "description": 16,
        "control": 16, "checkbox": 17, "button": 16, "status": 14
    }
}

class SettingsPage(QWidget):

    def __init__(
        self,
        user_id,
        on_settings_saved=None,
        on_back=None,
        show_upcoming_setting=True
    ):
        super().__init__()

        self.user_id = user_id
        self.on_settings_saved = on_settings_saved
        self.on_back = on_back
        self.show_upcoming_setting = show_upcoming_setting

        self.settings = get_user_settings(user_id) or {}
        self.original_settings = self.settings.copy()

        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")

        self.colors = get_theme(self.theme)

        self.build_interface()
        self.load_settings()
        self.apply_theme()

    def get_current_font_sizes(self):
        return FONT_SIZES.get(self.font_size, FONT_SIZES["normal"])

    def build_interface(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(30, 25, 30, 25)
        self.main_layout.setSpacing(18)

        self.title_label = QLabel()
        self.description_label = QLabel()

        self.main_layout.addWidget(self.title_label)
        self.main_layout.addWidget(self.description_label)

        self.settings_card = QFrame()
        self.settings_card.setObjectName("settingsCard")

        card_layout = QVBoxLayout(self.settings_card)
        card_layout.setContentsMargins(25, 22, 25, 22)
        card_layout.setSpacing(22)

        self.language_title = QLabel()

        self.language_combo = DropdownComboBox()
        self.language_combo.addItem("Русский", "ru")
        self.language_combo.addItem("English", "en")
        self.language_combo.setFixedHeight(40)
        self.language_combo.setMaximumWidth(350)
        self.language_combo.setCursor(Qt.PointingHandCursor)

        card_layout.addWidget(self.language_title)
        card_layout.addWidget(self.language_combo)

        self.appearance_title = QLabel()

        appearance_layout = QVBoxLayout()
        appearance_layout.setSpacing(10)

        self.theme_label = QLabel()
        self.theme_combo = DropdownComboBox()
        self.theme_combo.addItem("Тёмная", "dark")
        self.theme_combo.addItem("Светлая", "light")
        self.theme_combo.setFixedHeight(40)
        self.theme_combo.setMaximumWidth(350)
        self.theme_combo.setCursor(Qt.PointingHandCursor)

        self.font_label = QLabel()
        self.font_combo = DropdownComboBox()
        self.font_combo.addItem("Маленький", "small")
        self.font_combo.addItem("Стандартный", "normal")
        self.font_combo.addItem("Большой", "large")
        self.font_combo.setFixedHeight(40)
        self.font_combo.setMaximumWidth(350)
        self.font_combo.setCursor(Qt.PointingHandCursor)

        appearance_layout.addWidget(self.theme_label)
        appearance_layout.addWidget(self.theme_combo)
        appearance_layout.addWidget(self.font_label)
        appearance_layout.addWidget(self.font_combo)

        card_layout.addWidget(self.appearance_title)
        card_layout.addLayout(appearance_layout)

        self.additional_title = QLabel()

        self.upcoming_checkbox = QCheckBox()
        self.upcoming_checkbox.setCursor(Qt.PointingHandCursor)
        self.upcoming_checkbox.setVisible(self.show_upcoming_setting)

        self.confirm_delete_checkbox = QCheckBox()
        self.confirm_delete_checkbox.setCursor(Qt.PointingHandCursor)

        card_layout.addWidget(self.additional_title)
        card_layout.addWidget(self.upcoming_checkbox)
        card_layout.addWidget(self.confirm_delete_checkbox)

        self.main_layout.addWidget(self.settings_card)
        self.main_layout.addStretch()

        bottom_layout = QHBoxLayout()

        self.status_label = QLabel()
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addStretch()

        self.back_button = QPushButton()
        self.back_button.setObjectName("backButton")
        self.back_button.setFixedSize(130, 42)
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.clicked.connect(self.go_back)

        self.save_button = QPushButton()
        self.save_button.setObjectName("saveButton")
        self.save_button.setFixedSize(150, 42)
        self.save_button.setCursor(Qt.PointingHandCursor)
        self.save_button.clicked.connect(self.save_settings)

        bottom_layout.addWidget(self.back_button)
        bottom_layout.addWidget(self.save_button)

        self.main_layout.addLayout(bottom_layout)

        self.update_texts()

    def update_texts(self):
        ru = self.language == "ru"

        self.title_label.setText("Настройки" if ru else "Settings")
        self.description_label.setText(
            "Настройте внешний вид и поведение приложения."
            if ru else
            "Customize the appearance and behavior of the application."
        )

        self.language_title.setText(
            "Язык интерфейса" if ru else "Interface language"
        )
        self.appearance_title.setText(
            "Внешний вид" if ru else "Appearance"
        )
        self.theme_label.setText(
            "Тема интерфейса" if ru else "Interface theme"
        )
        self.font_label.setText(
            "Размер шрифта" if ru else "Font size"
        )

        self.theme_combo.setItemText(0, "Тёмная" if ru else "Dark")
        self.theme_combo.setItemText(1, "Светлая" if ru else "Light")

        self.font_combo.setItemText(0, "Маленький" if ru else "Small")
        self.font_combo.setItemText(1, "Стандартный" if ru else "Normal")
        self.font_combo.setItemText(2, "Большой" if ru else "Large")

        self.additional_title.setText(
            "Дополнительные параметры" if ru else "Additional options"
        )

        self.upcoming_checkbox.setText(
            "Показывать ближайшие записи на главной странице"
            if ru else
            "Show upcoming appointments on the dashboard"
        )

        self.confirm_delete_checkbox.setText(
            "Запрашивать подтверждение перед удалением"
            if ru else
            "Ask for confirmation before deleting"
        )

        self.back_button.setText("Назад" if ru else "Back")
        self.save_button.setText("Сохранить" if ru else "Save")

    def load_settings(self):
        self.set_combo_data(
            self.language_combo,
            self.settings.get("language", "ru")
        )
        self.set_combo_data(
            self.theme_combo,
            self.settings.get("theme", "dark")
        )
        self.set_combo_data(
            self.font_combo,
            self.settings.get("font_size", "normal")
        )

        self.upcoming_checkbox.setChecked(
            self.settings.get("show_upcoming_appointments", True)
        )
        self.confirm_delete_checkbox.setChecked(
            self.settings.get("confirm_delete", True)
        )

    def set_combo_data(self, combo, value):
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def collect_settings(self):
        result = {
            "language": self.language_combo.currentData(),
            "theme": self.theme_combo.currentData(),
            "font_size": self.font_combo.currentData(),
            "confirm_delete": self.confirm_delete_checkbox.isChecked()
        }

        # Для администратора сохраняем прежнее значение параметра записей,
        # но не показываем его и не даём изменять.
        if self.show_upcoming_setting:
            result["show_upcoming_appointments"] = (
                self.upcoming_checkbox.isChecked()
            )
        elif "show_upcoming_appointments" in self.settings:
            result["show_upcoming_appointments"] = (
                self.settings["show_upcoming_appointments"]
            )

        return result

    def apply_theme(self):
        c = self.colors
        sizes = self.get_current_font_sizes()

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {c["BG"]};
                color: {c["WHITE"]};
                font-family: Arial, Segoe UI, sans-serif;
            }}
            QFrame#settingsCard {{
                background-color: {c["PANEL"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 12px;
            }}
            QLabel {{
                color: {c["WHITE"]};
                background: transparent;
                border: none;
            }}
            QComboBox {{
                background-color: {c["INPUT_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                padding: 7px 12px;
                font-size: {sizes["control"]}px;
            }}
            QComboBox:hover {{ border: 1px solid {c["BLUE"]}; }}
            QComboBox QAbstractItemView {{
                background-color: {c["PANEL"]};
                color: {c["WHITE"]};
                selection-background-color: {c["BLUE"]};
                border: 1px solid {c["BORDER"]};
            }}
            QCheckBox {{
                color: {c["WHITE"]};
                background: transparent;
                border: none;
                spacing: 10px;
                font-size: {sizes["checkbox"]}px;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
            }}
            QCheckBox::indicator:unchecked {{
                background-color: {c["INPUT_BG"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 4px;
            }}
            QCheckBox::indicator:checked {{
                background-color: {c["BLUE"]};
                border: 1px solid {c["BLUE"]};
                border-radius: 4px;
                image: url("{(Path(__file__).resolve().parents[1] / 'resources' / 'icons' / 'check.svg').as_posix()}");
            }}
            QPushButton#backButton {{
                background-color: {c["TABLE_BG"]};
                color: {c["WHITE"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 7px;
                font-size: {sizes["button"]}px;
                font-weight: bold;
            }}
            QPushButton#backButton:hover {{
                border: 1px solid {c["BLUE"]};
            }}
            QPushButton#saveButton {{
                background-color: {c["BLUE"]};
                color: white;
                border: none;
                border-radius: 7px;
                font-size: {sizes["button"]}px;
                font-weight: bold;
            }}
            QPushButton#saveButton:hover {{
                background-color: {c["BLUE_HOVER"]};
            }}
        """ + get_dropdown_stylesheet(c))

        self.title_label.setStyleSheet(
            f"font-size: {sizes['title']}px; font-weight: bold; "
            f"color: {c['WHITE']};"
        )
        self.description_label.setStyleSheet(
            f"font-size: {sizes['description']}px; color: {c['MUTED']};"
        )

        for label in (
            self.language_title,
            self.appearance_title,
            self.additional_title
        ):
            label.setStyleSheet(
                f"font-size: {sizes['section']}px; "
                f"font-weight: bold; color: {c['WHITE']};"
            )

        self.theme_label.setStyleSheet(
            f"font-size: {sizes['control']}px; color: {c['MUTED']};"
        )
        self.font_label.setStyleSheet(
            f"font-size: {sizes['control']}px; color: {c['MUTED']};"
        )
        self.status_label.setStyleSheet(
            f"font-size: {sizes['status']}px; color: {c['GREEN']};"
        )

    def apply_settings(self, settings):
        """Синхронизирует страницу с настройками родительского окна."""
        was_dirty = self.has_unsaved_changes()
        self.settings.update(dict(settings or {}))
        self.language = self.settings.get("language", "ru")
        self.theme = self.settings.get("theme", "dark")
        self.font_size = self.settings.get("font_size", "normal")
        self.colors = get_theme(self.theme)
        if not was_dirty:
            self.load_settings()
        self.original_settings = {key: self.settings.get(key, value) for key, value in self.collect_settings().items()}
        self.apply_theme()
        self.update_texts()

    def has_unsaved_changes(self):
        return self.collect_settings() != self.original_settings

    def reset_changes(self):
        self.load_settings()
        self.original_settings = self.collect_settings()
        self.status_label.setText("")

    def save_settings(self):
        ru = self.language == "ru"
        sizes = self.get_current_font_sizes()

        if not self.has_unsaved_changes():
            self.status_label.setStyleSheet(
                f"font-size: {sizes['status']}px; "
                f"color: {self.colors['MUTED']};"
            )
            self.status_label.setText(
                "Нет несохранённых изменений"
                if ru else "No unsaved changes"
            )
            return

        new_settings = self.collect_settings()

        if not ConfirmDialog.ask(
            "Сохранение настроек" if ru else "Save settings",
            "Сохранить изменённые параметры?" if ru else "Save changed settings?",
            confirm_text="Сохранить" if ru else "Save",
            parent=self,
            language=self.language,
            theme=self.theme,
            font_size=self.font_size
        ):
            return

        try:
            save_user_settings(self.user_id, new_settings)
        except Exception as error:
            self.status_label.setStyleSheet(
                f"font-size: {sizes['status']}px; "
                f"color: {self.colors['RED']};"
            )
            self.status_label.setText(
                "Не удалось сохранить настройки"
                if ru else "Failed to save settings"
            )
            print(f"Settings save error: {error}")
            return

        self.settings = new_settings.copy()
        self.original_settings = new_settings.copy()

        self.language = new_settings["language"]
        self.theme = new_settings["theme"]
        self.font_size = new_settings["font_size"]
        self.colors = get_theme(self.theme)

        self.apply_theme()
        self.update_texts()

        if self.on_settings_saved:
            self.on_settings_saved(new_settings)

        updated_sizes = self.get_current_font_sizes()
        self.status_label.setStyleSheet(
            f"font-size: {updated_sizes['status']}px; "
            f"color: {self.colors['GREEN']};"
        )
        self.status_label.setText(
            "Настройки успешно сохранены"
            if self.language == "ru"
            else "Settings saved successfully"
        )

    def go_back(self):
        if self.has_unsaved_changes():
            dialog = ConfirmLeaveDialog(
                self.settings.get("language", "ru"),
                self.settings.get("theme", "dark"),
                self
            )

            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            self.reset_changes()

        if self.on_back:
            self.on_back()
