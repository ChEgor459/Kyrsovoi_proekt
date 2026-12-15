from datetime import datetime, date, time

from sqlalchemy import select, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from database.connection import engine
from models.appointment import Appointment
from models.project import Project
from models.client import Client
from models.session import TattooSession


STATUSES = [
    "Запланирована",
    "Подтверждена",
    "Завершена",
    "Отменена"
]


def _date_to_datetime(value, end_of_day=False):
    """Преобразует дату в datetime для фильтрации."""
    if value is None:
        return None

    if isinstance(value, datetime):
        return value

    if isinstance(value, date):
        selected_time = time.max if end_of_day else time.min
        return datetime.combine(value, selected_time)

    return None


def get_appointments(
    search="",
    status="Все статусы",
    date_from=None,
    date_to=None,
    limit=None,
    offset=0
):
    """Возвращает записи с данными проекта и клиента."""

    with Session(engine) as session:
        query = (
            select(Appointment)
            .options(
                joinedload(Appointment.project)
                .joinedload(Project.client)
            )
        )

        if search and search.strip():
            value = f"%{search.strip()}%"

            query = (
                query.join(Appointment.project)
                .join(Project.client)
                .where(
                    or_(
                        Client.full_name.ilike(value),
                        Project.name.ilike(value)
                    )
                )
            )

        if status and status != "Все статусы":
            query = query.where(Appointment.status == status)

        start = _date_to_datetime(date_from)
        end = _date_to_datetime(date_to, end_of_day=True)

        if start:
            query = query.where(
                Appointment.appointment_date >= start
            )

        if end:
            query = query.where(
                Appointment.appointment_date <= end
            )

        query = query.order_by(Appointment.appointment_date.asc())
        if limit is not None:
            query = query.offset(max(0, offset)).limit(max(1, limit))

        appointments = session.scalars(query).unique().all()

        result = []

        for appointment in appointments:
            project = appointment.project
            client = project.client if project else None

            result.append({
                "id": appointment.id,
                "project_id": appointment.project_id,
                "date": appointment.appointment_date,
                "date_text": appointment.appointment_date.strftime(
                    "%d.%m.%Y %H:%M"
                ),
                "client": client.full_name if client else "Не указан",
                "project": project.name if project else "Не указан",
                "status": appointment.status,
                "notes": appointment.notes or ""
            })

        return result


def get_appointment_details(appointment_id):
    """Получает подробную информацию о записи."""

    with Session(engine) as session:
        appointment = session.scalar(
            select(Appointment)
            .options(
                joinedload(Appointment.project)
                .joinedload(Project.client)
            )
            .where(Appointment.id == appointment_id)
        )

        if not appointment:
            return None

        project = appointment.project
        client = project.client if project else None

        return {
            "id": appointment.id,
            "project_id": appointment.project_id,
            "appointment_date": appointment.appointment_date,
            "status": appointment.status,
            "notes": appointment.notes,
            "project": project.name if project else "Не указан",
            "client": client.full_name if client else "Не указан"
        }


def get_projects_for_appointment():
    """Список проектов для выбора при создании записи."""

    with Session(engine) as session:
        projects = session.scalars(
            select(Project)
            .options(joinedload(Project.client))
            .order_by(Project.name.asc())
        ).unique().all()

        result = []

        for project in projects:
            client = project.client

            client_name = (
                client.full_name if client else "Клиент не указан"
            )

            result.append({
                "id": project.id,
                "name": project.name,
                "client": client_name,
                "label": f"{project.name} — {client_name}"
            })

        return result


def add_appointment(
    project_id,
    appointment_date,
    status="Запланирована",
    notes=None
):
    _validate_appointment_data(project_id, appointment_date, status)
    with Session(engine) as session:
        appointment = Appointment(
            project_id=project_id,
            appointment_date=appointment_date,
            status=status,
            notes=notes
        )

        session.add(appointment)
        try:
            session.commit()
        except IntegrityError as error:
            session.rollback()
            raise ValueError("Не удалось сохранить запись: проверьте выбранный проект.") from error

        return appointment.id


def update_appointment(
    appointment_id,
    project_id,
    appointment_date,
    status,
    notes=None
):
    _validate_appointment_data(project_id, appointment_date, status)
    with Session(engine) as session:
        appointment = session.get(Appointment, appointment_id)

        if not appointment:
            return False

        appointment.project_id = project_id
        appointment.appointment_date = appointment_date
        appointment.status = status
        appointment.notes = notes

        try:
            session.commit()
        except IntegrityError as error:
            session.rollback()
            raise ValueError("Не удалось сохранить запись: проверьте выбранный проект.") from error

        return True


def move_appointment(appointment_id, new_date):
    """Переносит запись на другую дату и время."""

    with Session(engine) as session:
        appointment = session.get(Appointment, appointment_id)

        if not appointment:
            return False

        if not isinstance(new_date, datetime):
            raise ValueError("Дата записи должна содержать дату и время.")
        appointment.appointment_date = new_date
        session.commit()

        return True


def _validate_appointment_data(project_id, appointment_date, status):
    """Проверяет обязательные связи и допустимые значения записи."""
    if not project_id:
        raise ValueError("Для записи необходимо выбрать проект.")
    if not isinstance(appointment_date, datetime):
        raise ValueError("Дата записи должна содержать дату и время.")
    if status not in STATUSES:
        raise ValueError("Недопустимый статус записи.")
    with Session(engine) as session:
        if session.scalar(select(Project.id).where(Project.id == project_id)) is None:
            raise ValueError("Выбранный проект не найден.")


def cancel_appointment(appointment_id):
    """Отменяет запись без удаления из базы."""

    with Session(engine) as session:
        appointment = session.get(Appointment, appointment_id)

        if not appointment:
            return False

        appointment.status = "Отменена"
        session.commit()

        return True


def delete_appointment(appointment_id):
    """Удаляет запись только если она не используется сеансом проекта."""
    with Session(engine) as session:
        appointment = session.get(Appointment, appointment_id)
        if not appointment:
            return False
        linked_session = session.scalar(
            select(TattooSession.id).where(TattooSession.appointment_id == appointment_id).limit(1)
        )
        if linked_session is not None:
            raise ValueError("Нельзя удалить запись: с ней связан сеанс проекта.")
        session.delete(appointment)
        session.commit()
        return True
