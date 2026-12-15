
import json
from pathlib import Path
from services.storage_service import data_directory


# Путь к файлу настроек
DATA_DIR = data_directory()
SETTINGS_FILE = DATA_DIR / "settings.json"

# Общие настройки интерфейса для окна авторизации
GLOBAL_SETTINGS_KEY = "__global__"

# Настройки по умолчанию
DEFAULT_SETTINGS = {
    "language": "ru",
    "theme": "dark",
    "font_size": "normal",
    "show_upcoming_appointments": True,
    "confirm_delete": True
}


def get_user_settings(user_id):
    """
    Загружает настройки конкретного пользователя.

    Если user_id равен None, загружает общие настройки
    интерфейса, используемые до авторизации.
    """

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not SETTINGS_FILE.exists():
        return DEFAULT_SETTINGS.copy()

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            all_settings = json.load(file)

        if not isinstance(all_settings, dict):
            return DEFAULT_SETTINGS.copy()

        if user_id is None:
            # Сначала ищем общие настройки.
            user_settings = all_settings.get(
                GLOBAL_SETTINGS_KEY
            )

            # Поддержка старого формата настроек.
            if user_settings is None:
                user_settings = all_settings.get("None", {})

        else:
            user_settings = all_settings.get(str(user_id), {})

        if not isinstance(user_settings, dict):
            user_settings = {}

        settings = DEFAULT_SETTINGS.copy()
        settings.update(user_settings)

        return validate_settings(settings)

    except (json.JSONDecodeError, OSError, TypeError):
        return DEFAULT_SETTINGS.copy()


def save_user_settings(user_id, settings):
    """
    Сохраняет настройки конкретного пользователя.

    Дополнительно обновляет общие настройки интерфейса,
    чтобы тема, язык и размер шрифта применялись
    в окне авторизации при следующем запуске.

    Настройки остальных пользователей не затрагиваются.
    """

    from services.security_context import current_user, interactive_app, require_current_permission
    if interactive_app.get() and user_id is not None:
        require_current_permission("settings.write")
        user = current_user.get()
        if user_id != user["id"]:
            raise PermissionError("Нельзя изменять настройки другого пользователя")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    all_settings = {}

    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                all_settings = json.load(file)

            if not isinstance(all_settings, dict):
                all_settings = {}

        except (json.JSONDecodeError, OSError):
            all_settings = {}

    current_settings = DEFAULT_SETTINGS.copy()

    if isinstance(settings, dict):
        current_settings.update(settings)

    current_settings = validate_settings(current_settings)

    # Сохраняем персональные настройки пользователя.
    if user_id is not None:
        all_settings[str(user_id)] = current_settings

    # Сохраняем общие параметры внешнего вида.
    # Они будут использоваться окном авторизации.
    global_settings = DEFAULT_SETTINGS.copy()

    global_settings["language"] = current_settings["language"]
    global_settings["theme"] = current_settings["theme"]
    global_settings["font_size"] = current_settings["font_size"]

    all_settings[GLOBAL_SETTINGS_KEY] = global_settings

    temporary = SETTINGS_FILE.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(
            all_settings,
            file,
            ensure_ascii=False,
            indent=4
        )

    temporary.replace(SETTINGS_FILE)
    return current_settings


def validate_settings(settings):
    """
    Проверяет допустимые значения настроек.
    """

    result = DEFAULT_SETTINGS.copy()

    if not isinstance(settings, dict):
        return result

    if settings.get("language") in ("ru", "en"):
        result["language"] = settings["language"]

    if settings.get("theme") in ("dark", "light"):
        result["theme"] = settings["theme"]

    if settings.get("font_size") in ("small", "normal", "large"):
        result["font_size"] = settings["font_size"]

    if isinstance(settings.get("show_upcoming_appointments"), bool):
        result["show_upcoming_appointments"] = (
            settings["show_upcoming_appointments"]
        )

    if isinstance(settings.get("confirm_delete"), bool):
        result["confirm_delete"] = settings["confirm_delete"]

    return result

