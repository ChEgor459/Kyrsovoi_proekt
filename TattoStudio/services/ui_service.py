from datetime import date, datetime
from pathlib import Path
from .ui_styles import DARK_THEME, LIGHT_THEME, FONT_SCALES, FONT_MULTIPLIERS, normalize_theme, normalize_font_size, get_theme, get_font_scale, get_app_stylesheet, get_controls_stylesheet

def _load_catalogs():
    import json
    from pathlib import Path
    folder = Path(__file__).resolve().parents[1] / "resources" / "locales"
    return {language: json.loads((folder / f"{language}.json").read_text(encoding="utf-8")) for language in ("ru", "en")}

TRANSLATIONS = _load_catalogs()

def normalize_language(language="ru"):
    """Нормализует язык интерфейса."""
    if isinstance(language, str):
        language = language.lower().strip()

    return language if language in TRANSLATIONS else "ru"


def tr(language, key, **kwargs):
    """
    Возвращает перевод по ключу с опциональной подстановкой аргументов.
    Если перевод отсутствует, используется русский вариант.
    """
    language = normalize_language(language)

    template = TRANSLATIONS[language].get(
        key,
        TRANSLATIONS["ru"].get(key, key)
    )

    if kwargs and isinstance(template, str):
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError, IndexError):
            return template

    return template


def get_ui_settings(settings=None):
    """Возвращает нормализованные параметры оформления интерфейса."""
    settings = settings or {}

    theme = normalize_theme(settings.get("theme", "dark"))
    language = normalize_language(settings.get("language", "ru"))
    font_size = normalize_font_size(settings.get("font_size", "normal"))

    return {
        "colors": get_theme(theme),
        "scale": get_font_scale(font_size),
        "language": language,
        "theme": theme,
        "font_size": font_size,
        "confirm_delete": settings.get("confirm_delete", True),
        "show_upcoming_appointments": settings.get(
            "show_upcoming_appointments", True
        )
    }


def get_month_names(language="ru"):
    """Возвращает названия месяцев в соответствии с языком интерфейса."""
    language = normalize_language(language)

    if language == "en":
        return [
            "January", "February", "March", "April",
            "May", "June", "July", "August",
            "September", "October", "November", "December"
        ]

    return [
        "Январь", "Февраль", "Март", "Апрель",
        "Май", "Июнь", "Июль", "Август",
        "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    ]


def get_weekday_names(language="ru"):
    """Возвращает сокращённые названия дней недели."""
    language = normalize_language(language)

    keys = [
        "weekday_monday",
        "weekday_tuesday",
        "weekday_wednesday",
        "weekday_thursday",
        "weekday_friday",
        "weekday_saturday",
        "weekday_sunday"
    ]

    return [tr(language, key) for key in keys]


def format_date(value, language="ru"):
    """
    Форматирует дату в соответствии с языком интерфейса.

    Русский: 20.11.2026
    Английский: 11/20/2026
    """
    language = normalize_language(language)

    if value is None:
        return ""

    parsed_date = value

    if isinstance(value, str):
        parsed_date = None

        formats = [
            "%Y-%m-%d",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%d.%m.%Y",
            "%d.%m.%Y %H:%M",
            "%m/%d/%Y"
        ]

        for date_format in formats:
            try:
                parsed_date = datetime.strptime(
                    value.strip(),
                    date_format
                )
                break
            except ValueError:
                continue

        if parsed_date is None:
            return value

    if isinstance(parsed_date, datetime):
        parsed_date = parsed_date.date()

    if not isinstance(parsed_date, date):
        return str(value)

    if language == "en":
        return parsed_date.strftime("%m/%d/%Y")

    return parsed_date.strftime("%d.%m.%Y")


def format_money(value, language="ru"):
    """
    Форматирует денежную сумму.

    Русский: 1 250,50 ₽
    Английский: ₽1,250.50
    """
    language = normalize_language(language)

    try:
        amount = float(value or 0)
    except (TypeError, ValueError):
        amount = 0.0

    if language == "en":
        return f"₽{amount:,.2f}"

    formatted = f"{amount:,.2f}"
    formatted = formatted.replace(",", " ").replace(".", ",")

    return f"{formatted} ₽"


def translate_status(status, language="ru", entity="project"):
    """
    Переводит статус проекта или записи.
    В базе данных статус остаётся на русском языке.
    """
    language = normalize_language(language)

    if not status:
        return ""

    normalized = str(status).strip().lower()

    if entity == "appointment":
        status_mapping = {
            "запланирована": "appointment_status_planned",
            "запланирован": "appointment_status_planned",
            "planned": "appointment_status_planned",

            "подтверждена": "appointment_status_confirmed",
            "подтвержден": "appointment_status_confirmed",
            "confirmed": "appointment_status_confirmed",

            "завершена": "appointment_status_completed",
            "завершён": "appointment_status_completed",
            "завершен": "appointment_status_completed",
            "completed": "appointment_status_completed",

            "отменена": "appointment_status_cancelled",
            "отменён": "appointment_status_cancelled",
            "отменен": "appointment_status_cancelled",
            "cancelled": "appointment_status_cancelled",
            "canceled": "appointment_status_cancelled"
        }
    else:
        status_mapping = {
            "новый": "project_status_new",
            "новая": "project_status_new",
            "new": "project_status_new",

            "в работе": "project_status_in_progress",
            "in progress": "project_status_in_progress",

            "завершён": "project_status_completed",
            "завершен": "project_status_completed",
            "завершённый": "project_status_completed",
            "завершенный": "project_status_completed",
            "completed": "project_status_completed",

            "отменён": "project_status_cancelled",
            "отменен": "project_status_cancelled",
            "отменённый": "project_status_cancelled",
            "отмененный": "project_status_cancelled",
            "cancelled": "project_status_cancelled",
            "canceled": "project_status_cancelled"
        }

    key = status_mapping.get(normalized)

    if key:
        return tr(language, key)

    return str(status)
