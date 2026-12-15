
import sys

from PySide6.QtWidgets import QApplication

from views.login_window import LoginWindow
from views.main_window import MainWindow
from views.admin_window import AdminWindow

from widgets.dialogs import ErrorDialog
from services.settings_service import get_user_settings
from services.ui_service import tr
from services.security_context import current_user, interactive_app


if __name__ == "__main__":
    app = QApplication(sys.argv)
    interactive_app.set(True)

    def report_exception(exc_type, value, traceback):
        import logging
        logging.exception("Application error", exc_info=(exc_type, value, traceback))
        ErrorDialog.show("Ошибка / Error", "Не удалось выполнить операцию. Проверьте подключение к базе данных. / Operation failed. Check the database connection.")

    sys.excepthook = report_exception
    try:
        from database.migrate import migrate
        migrate()
    except Exception:
        ErrorDialog.show("Ошибка / Error", "База данных недоступна. Проверьте PostgreSQL и data/database.json. / Database unavailable. Check PostgreSQL and data/database.json.")
        sys.exit(1)

    # Загружаем общие настройки до авторизации.
    default_settings = get_user_settings(None) or {}

    login = LoginWindow(settings=default_settings)

    if login.exec():
        user = login.user

        if not user:
            sys.exit(0)

        # Загружаем персональные настройки пользователя.
        user_settings = get_user_settings(user.get("id")) or {}

        user_settings["language"] = login.language
        lang = user_settings.get("language", "ru")
        current_user.set(user)
        role = user.get("role")
        permissions = set(user.get("permissions", ()))

        if not permissions.intersection({"users.manage", "roles.manage", "audit.read", "backups.manage"}):
            window = MainWindow(user)

            if hasattr(window, "apply_settings"):
                window.apply_settings(user_settings)

        elif permissions:
            window = AdminWindow(
                user=user,
                settings=user_settings
            )

        else:
            ErrorDialog.show(
                tr(lang, "auth_error_title"),
                tr(lang, "auth_unknown_role")
            )
            sys.exit(0)

        window.show()
        sys.exit(app.exec())

    else:
        sys.exit(0)
