
from sqlalchemy import select, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.connection import engine
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.session import TattooSession


def get_clients(search=""):
    search = search or ""
    with Session(engine) as session:
        query = select(Client)

        if search.strip():
            value = f"%{search.strip()}%"
            query = query.where(
                or_(
                    Client.full_name.ilike(value),
                    Client.phone.ilike(value),
                    Client.email.ilike(value)
                )
            )

        clients = session.scalars(
            query.order_by(Client.full_name)
        ).all()

        return [
            {
                "id": client.id,
                "full_name": client.full_name,
                "phone": client.phone or "",
                "email": client.email or "",
                "notes": client.notes or ""
            }
            for client in clients
        ]


def get_client_details(client_id):
    with Session(engine) as session:

        client = session.get(Client, client_id)

        if client is None:
            raise ValueError("Клиент не найден.")

        projects = session.scalars(
            select(Project)
            .where(Project.client_id == client_id)
            .order_by(Project.created_at.desc())
        ).all()

        appointments = session.scalars(
            select(Appointment)
            .join(Project, Appointment.project_id == Project.id)
            .where(Project.client_id == client_id)
            .order_by(Appointment.appointment_date.desc())
        ).all()

        visits = session.execute(
            select(TattooSession.session_date, Project.id, Project.name, TattooSession.session_number,
                   TattooSession.notes)
            .join(Project, Project.id == TattooSession.project_id)
            .where(Project.client_id == client_id, TattooSession.status.in_(["Завершён", "Завершен"]))
            .order_by(TattooSession.session_date.desc())
        ).all()

        projects_data = [
            {
                "id": project.id,
                "name": project.name,
                "status": project.status or "Не указан",
                "price": float(project.total_price or 0),
                "created_at": (
                    project.created_at.strftime("%d.%m.%Y")
                    if project.created_at else "—"
                )
            }
            for project in projects
        ]

        appointments_data = [
            {
                "id": appointment.id,
                "project_id": appointment.project_id,
                "date": (
                    appointment.appointment_date.strftime("%d.%m.%Y %H:%M")
                    if appointment.appointment_date else "—"
                ),
                "project": appointment.project.name,
                "status": appointment.status or "Не указан",
                "notes": appointment.notes or ""
            }
            for appointment in appointments
        ]

        return {
            "id": client.id,
            "full_name": client.full_name,
            "phone": client.phone or "",
            "email": client.email or "",
            "notes": client.notes or "",
            "projects": projects_data,
            "appointments": appointments_data,
            "history": visits
        }


def add_client(full_name, phone, email, notes):
    full_name = (full_name or "").strip()
    if not full_name:
        raise ValueError("Имя клиента обязательно.")
    phone = (phone or "").strip() or None
    email = (email or "").strip() or None
    with Session(engine) as session:
        if phone and session.scalar(select(Client.id).where(Client.phone == phone)):
            raise ValueError("Клиент с таким номером телефона уже существует.")
        client = Client(
            full_name=full_name,
            phone=phone or None,
            email=email or None,
            notes=notes or None
        )

        session.add(client)
        try:
            session.commit()
        except IntegrityError as error:
            session.rollback()
            raise ValueError("Не удалось сохранить клиента: проверьте уникальность телефона.") from error
        return client.id


def update_client(client_id, full_name, phone, email, notes):
    full_name = (full_name or "").strip()
    if not full_name:
        raise ValueError("Имя клиента обязательно.")
    phone = (phone or "").strip() or None
    email = (email or "").strip() or None
    with Session(engine) as session:
        client = session.get(Client, client_id)

        if client is None:
            raise ValueError("Клиент не найден.")

        duplicate = session.scalar(
            select(Client.id).where(Client.phone == phone, Client.id != client_id)
        ) if phone else None
        if duplicate:
            raise ValueError("Клиент с таким номером телефона уже существует.")

        client.full_name = full_name
        client.phone = phone or None
        client.email = email or None
        client.notes = notes or None

        session.commit()


def delete_client(client_id):
    with Session(engine) as session:
        client = session.get(Client, client_id)

        if client is None:
            raise ValueError("Клиент не найден.")

        project_count = session.scalar(
            select(Project.id).where(Project.client_id == client_id).limit(1)
        )
        if project_count is not None:
            raise ValueError("Нельзя удалить клиента: у него есть связанные проекты или записи.")

        session.delete(client)
        try:
            session.commit()
        except IntegrityError as error:
            session.rollback()
            raise ValueError("Нельзя удалить клиента: существуют связанные данные.") from error
