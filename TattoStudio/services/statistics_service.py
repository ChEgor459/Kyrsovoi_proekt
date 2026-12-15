
from datetime import date, datetime, time, timedelta

from sqlalchemy import select, func

from database.connection import engine
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.payment import Payment
from models.session import TattooSession


MONTHS_RU = [
    "янв", "фев", "мар", "апр", "май", "июн",
    "июл", "авг", "сен", "окт", "ноя", "дек"
]


def get_month_start(value):
    return date(value.year, value.month, 1)


def shift_month(value, offset):
    month_index = value.year * 12 + value.month - 1 + offset
    year = month_index // 12
    month = month_index % 12 + 1
    return date(year, month, 1)


def iter_months(start_date, end_date):
    """Return month starts intersecting the selected inclusive period."""
    cursor = get_month_start(start_date)
    last = get_month_start(end_date)
    result = []
    while cursor <= last:
        result.append(cursor)
        cursor = shift_month(cursor, 1)
    return result


def get_statistics(start_date: date, end_date: date):
    """
    Получение общей статистики за выбранный период,
    динамики за последние 12 месяцев и задолженностей.
    """

    if start_date > end_date:
        raise ValueError("Invalid period")
    start_datetime = datetime.combine(start_date, time.min)
    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min
    )

    # Dynamics follow the selected period, including custom ranges.
    month_dates = iter_months(start_date, end_date)
    first_month = month_dates[0]
    next_month = shift_month(month_dates[-1], 1)

    # Long all-time periods are grouped by year to keep the UI responsive.
    yearly = len(month_dates) > 24
    bucket_dates = []
    for month_date in month_dates:
        bucket = date(month_date.year, 1, 1) if yearly else month_date
        if bucket not in bucket_dates:
            bucket_dates.append(bucket)

    def bucket_key(value):
        value = value.date() if isinstance(value, datetime) else value
        bucket = date(value.year, 1, 1) if yearly else date(value.year, value.month, 1)
        return str(bucket.year) if yearly else f"{MONTHS_RU[bucket.month - 1]} {bucket.year}"

    monthly_income = {}
    monthly_projects = {}
    monthly_clients = {}

    for month_date in bucket_dates:
        key = str(month_date.year) if yearly else f"{MONTHS_RU[month_date.month - 1]} {month_date.year}"

        monthly_income[key] = 0.0
        monthly_projects[key] = 0
        monthly_clients[key] = 0

    with engine.connect() as connection:

        # Clients created during the selected inclusive period.
        clients_total = connection.execute(
            select(func.count(Client.id)).where(
                Client.created_at >= start_datetime,
                Client.created_at < end_datetime
            )
        ).scalar() or 0
        unknown_clients_count = connection.execute(
            select(func.count(Client.id)).where(Client.created_at.is_(None))
        ).scalar() or 0

        # Количество проектов за выбранный период
        projects_count = connection.execute(
            select(func.count(Project.id)).where(
                Project.created_at >= start_date,
                Project.created_at <= end_date
            )
        ).scalar() or 0

        # Стоимость проектов за выбранный период
        projects_cost = connection.execute(
            select(
                func.coalesce(func.sum(Project.total_price), 0)
            ).where(
                Project.created_at >= start_date,
                Project.created_at <= end_date
            )
        ).scalar() or 0

        # Количество записей
        appointments_count = connection.execute(
            select(func.count(Appointment.id)).where(
                Appointment.appointment_date >= start_datetime,
                Appointment.appointment_date < end_datetime
            )
        ).scalar() or 0

        # Количество сеансов
        sessions_count = connection.execute(
            select(func.count(TattooSession.id)).where(
                TattooSession.session_date >= start_datetime,
                TattooSession.session_date < end_datetime
            )
        ).scalar() or 0

        # Продолжительность сеансов
        sessions_minutes = connection.execute(
            select(
                func.coalesce(
                    func.sum(TattooSession.duration_minutes), 0
                )
            ).where(
                TattooSession.session_date >= start_datetime,
                TattooSession.session_date < end_datetime
            )
        ).scalar() or 0

        # Оплаты за выбранный период
        payments_total = connection.execute(
            select(
                func.coalesce(func.sum(Payment.amount), 0)
            ).where(
                Payment.payment_date >= start_datetime,
                Payment.payment_date < end_datetime
            )
        ).scalar() or 0

        # Статусы проектов за выбранный период
        project_status_rows = connection.execute(
            select(
                Project.status,
                func.count(Project.id)
            ).where(
                Project.created_at >= start_date,
                Project.created_at <= end_date
            ).group_by(Project.status)
        ).all()

        project_statuses = {
            status or "Без статуса": count
            for status, count in project_status_rows
        }

        # Статусы записей за выбранный период
        appointment_status_rows = connection.execute(
            select(
                Appointment.status,
                func.count(Appointment.id)
            ).where(
                Appointment.appointment_date >= start_datetime,
                Appointment.appointment_date < end_datetime
            ).group_by(Appointment.status)
        ).all()

        appointment_statuses = {
            status or "Без статуса": count
            for status, count in appointment_status_rows
        }

        # Поступления по месяцам внутри выбранного периода.
        payment_rows = connection.execute(
            select(
                Payment.payment_date,
                Payment.amount
            ).where(
                Payment.payment_date >= start_datetime,
                Payment.payment_date < end_datetime
            )
        ).all()

        for payment_date, amount in payment_rows:
            key = bucket_key(payment_date)

            if key in monthly_income:
                monthly_income[key] += float(amount or 0)

        # Количество новых проектов по месяцам
        project_rows = connection.execute(
            select(Project.created_at).where(
                Project.created_at >= start_date,
                Project.created_at <= end_date
            )
        ).all()

        for (created_at,) in project_rows:
            key = bucket_key(created_at)

            if key in monthly_projects:
                monthly_projects[key] += 1

        client_rows = connection.execute(
            select(Client.created_at).where(
                Client.created_at >= start_datetime,
                Client.created_at < end_datetime
            )
        ).all()
        for (created_at,) in client_rows:
            key = bucket_key(created_at)
            if key in monthly_clients:
                monthly_clients[key] += 1

        # Задолженности по каждому проекту
        debt_rows = connection.execute(
            select(
                Project.id,
                Project.name,
                Client.full_name,
                Project.total_price,
                func.coalesce(func.sum(Payment.amount), 0)
            )
            .join(Client, Project.client_id == Client.id)
            .outerjoin(Payment, Payment.project_id == Project.id)
            .group_by(
                Project.id,
                Project.name,
                Client.full_name,
                Project.total_price
            )
            .order_by(Project.name)
        ).all()

        debts = []
        debt_total = 0.0

        for project_id, project_name, client_name, total_price, paid in debt_rows:
            total = float(total_price or 0)
            paid_amount = float(paid or 0)
            remaining = round(max(total - paid_amount, 0), 2)

            debt_total += remaining

            if remaining > 0:
                debts.append({
                    "project_id": project_id,
                    "project_name": project_name,
                    "client_name": client_name,
                    "total_price": total,
                    "paid": paid_amount,
                    "debt": remaining
                })

        debts.sort(
            key=lambda item: item["debt"],
            reverse=True
        )

    with engine.connect() as connection:
        upcoming = connection.execute(
            select(Appointment.id, Appointment.appointment_date, Project.name,
                   Client.full_name)
            .join(Project, Appointment.project_id == Project.id)
            .join(Client, Project.client_id == Client.id)
            .where(Appointment.appointment_date >= datetime.now(),
                   Appointment.status.in_(["Запланирована", "Подтверждена"]))
            .order_by(Appointment.appointment_date).limit(10)
        ).mappings().all()
    return {
        "upcoming": [dict(row) for row in upcoming],
        "clients_total": clients_total,
        "unknown_clients_count": unknown_clients_count,
        "projects_count": projects_count,
        "projects_cost": float(projects_cost),
        "appointments_count": appointments_count,
        "sessions_count": sessions_count,
        "sessions_minutes": int(sessions_minutes or 0),
        "payments_total": float(payments_total),
        "debt_total": round(debt_total, 2),
        "project_statuses": project_statuses,
        "appointment_statuses": appointment_statuses,
        "monthly_income": [
            {
                "month": month,
                "value": round(value, 2)
            }
            for month, value in monthly_income.items()
        ],
        "monthly_projects": [
            {
                "month": month,
                "value": value
            }
            for month, value in monthly_projects.items()
        ],
        "monthly_clients": [
            {"month": month, "value": value}
            for month, value in monthly_clients.items()
        ],
        "debts": debts
    }
