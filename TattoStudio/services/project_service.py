from decimal import Decimal, InvalidOperation
from pathlib import Path
from shutil import copy2
from uuid import uuid4
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session, joinedload

from database.connection import engine
from models.project import Project
from models.client import Client
from models.appointment import Appointment
from models.session import TattooSession
from models.sketch import Sketch
from models.photo import Photo
from models.payment import Payment
from services.storage_service import data_directory

PROJECT_STATUSES = ("Новый", "В работе", "Завершён", "Отменён")


def _money(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Стоимость проекта должна быть числом.")
    if not amount.is_finite():
        raise ValueError("Стоимость должна быть конечным числом.")
    if amount < 0:
        raise ValueError("Стоимость проекта не может быть отрицательной.")
    return amount.quantize(Decimal("0.01"))


def store_media_file(project_id, source_path, media_type):
    """Copy a sketch/photo into the application's project-owned data folder."""
    source = Path(source_path or "")
    if not source.is_file():
        raise ValueError("Выбранный файл не существует или недоступен.")
    if media_type not in {"sketch", "photo"}:
        raise ValueError("Неизвестный тип медиафайла.")
    target_dir = data_directory() / "project_media" / f"project_{int(project_id)}" / f"{media_type}s"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{uuid4().hex}_{source.name}"
    copy2(source, target)
    return str(target)


def get_projects(search="", status="Все статусы", limit=None, offset=0):
    with Session(engine) as session:
        query = (
            select(Project)
            .options(joinedload(Project.client))
        )

        if search and search.strip():
            value = f"%{search.strip()}%"

            query = query.join(Project.client).where(
                or_(
                    Project.name.ilike(value),
                    Client.full_name.ilike(value),
                    Project.tattoo_location.ilike(value),
                    Project.status.ilike(value)
                )
            )

        if status and status != "Все статусы":
            query = query.where(Project.status == status)

        query = query.order_by(Project.created_at.desc(), Project.id.desc())
        if limit is not None:
            query = query.limit(max(1, int(limit))).offset(max(0, int(offset)))
        projects = session.scalars(query).unique().all()

        return [
            {
                "id": project.id,
                "client_id": project.client_id,
                "client": project.client.full_name,
                "name": project.name,
                "description": project.description or "",
                "tattoo_location": project.tattoo_location or "",
                "tattoo_size": project.tattoo_size or "",
                "total_price": float(project.total_price or 0),
                "status": project.status or "Новый",
                "created_at": (
                    project.created_at.strftime("%d.%m.%Y")
                    if project.created_at else "—"
                )
            }
            for project in projects
        ]


def count_projects(search="", status="Все статусы"):
    query = select(func.count(Project.id))
    if search and search.strip():
        value = f"%{search.strip()}%"
        query = query.join(Client, Project.client_id == Client.id).where(or_(
            Project.name.ilike(value), Client.full_name.ilike(value),
            Project.tattoo_location.ilike(value), Project.status.ilike(value)))
    if status and status != "Все статусы": query = query.where(Project.status == status)
    with Session(engine) as session:
        return session.scalar(query) or 0


def get_project_details(project_id):
    with Session(engine) as session:
        project = session.scalar(
            select(Project)
            .options(joinedload(Project.client))
            .where(Project.id == project_id)
        )

        if project is None:
            raise ValueError("Проект не найден.")

        return {
            "id": project.id,
            "client_id": project.client_id,
            "client": project.client.full_name,
            "name": project.name,
            "description": project.description or "",
            "tattoo_location": project.tattoo_location or "",
            "tattoo_size": project.tattoo_size or "",
            "total_price": float(project.total_price or 0),
            "status": project.status or "Новый",
            "created_at": (
                project.created_at.strftime("%d.%m.%Y")
                if project.created_at else "—"
            )
        }


def get_project_financials(project_id):
    """Return total, paid and outstanding amount for a project."""
    with Session(engine) as session:
        project = session.get(Project, project_id)
        if project is None:
            raise ValueError("Проект не найден.")
        paid = session.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.project_id == project_id
            )
        ) or 0
        total = Decimal(str(project.total_price or 0))
        paid = Decimal(str(paid))
        return {"total": float(total), "paid": float(paid),
                "debt": float(total - paid)}


def get_clients_for_project():
    with Session(engine) as session:
        clients = session.scalars(
            select(Client).order_by(Client.full_name)
        ).all()

        return [
            {
                "id": client.id,
                "full_name": client.full_name
            }
            for client in clients
        ]


def add_project(
    client_id,
    name,
    description,
    tattoo_location,
    tattoo_size,
    total_price,
    status
):
    name = (name or "").strip()
    if not name:
        raise ValueError("Название проекта обязательно.")
    if status not in PROJECT_STATUSES:
        raise ValueError("Недопустимый статус проекта.")
    total_price = _money(total_price)
    with Session(engine) as session:
        client = session.get(Client, client_id)

        if client is None:
            raise ValueError("Выбранный клиент не найден.")

        project = Project(
            client_id=client_id,
            name=name,
            description=description or None,
            tattoo_location=tattoo_location or None,
            tattoo_size=tattoo_size or None,
            total_price=total_price,
            status=status
        )

        session.add(project)
        session.commit()


def update_project(
    project_id,
    client_id,
    name,
    description,
    tattoo_location,
    tattoo_size,
    total_price,
    status
):
    name = (name or "").strip()
    if not name:
        raise ValueError("Название проекта обязательно.")
    if status not in PROJECT_STATUSES:
        raise ValueError("Недопустимый статус проекта.")
    total_price = _money(total_price)
    with Session(engine) as session:
        project = session.get(Project, project_id)

        if project is None:
            raise ValueError("Проект не найден.")

        client = session.get(Client, client_id)

        if client is None:
            raise ValueError("Выбранный клиент не найден.")

        project.client_id = client_id
        project.name = name
        project.description = description or None
        project.tattoo_location = tattoo_location or None
        project.tattoo_size = tattoo_size or None
        project.total_price = total_price
        project.status = status

        session.commit()


def delete_project(project_id):
    with Session(engine) as session:
        project = session.get(Project, project_id)

        if project is None:
            raise ValueError("Проект не найден.")

        dependent_models = (
            (Appointment, "записями"),
            (TattooSession, "сеансами"),
            (Sketch, "эскизами"),
            (Photo, "фотографиями"),
            (Payment, "оплатами"),
        )
        for model, label in dependent_models:
            if session.scalar(select(model.id).where(model.project_id == project_id).limit(1)):
                raise ValueError(
                    f"Нельзя удалить проект: он связан с {label}. "
                    "Сначала удалите связанные данные."
                )
        session.delete(project)
        session.commit()
