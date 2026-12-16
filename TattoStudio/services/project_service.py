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


def _paid_total(session, project_id, exclude_id=None):
    query = select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.project_id == project_id)
    if exclude_id is not None:
        query = query.where(Payment.id != exclude_id)
    return session.scalar(query)


def project_balance(total, received):
    """Отделяем старые переплаты от суммы, зачтённой в счёт проекта."""
    total = Decimal(str(total))
    received = Decimal(str(received))
    paid = min(received, total)
    return paid, total - paid, received - paid


def get_project_financials(project_id):
    with Session(engine) as session:
        project = session.get(Project, project_id)
        if project is None:
            raise ValueError("Проект не найден.")
        total = project.total_price
        paid, debt, _ = project_balance(total, _paid_total(session, project_id))
        return {"total": float(total), "paid": float(paid), "debt": float(debt)}


def save_payment(project_id, amount, payment_date, payment_method, notes=None, *,
                 payment_id=None, language="ru"):
    en = language == "en"
    try:
        amount = Decimal(str(amount)).quantize(Decimal("0.01"))
        if not amount.is_finite() or amount <= 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a positive payment amount." if en else "Сумма оплаты должна быть больше нуля.") from None

    with Session(engine) as session:
        # Изменение стоимости и все платежи блокируют одну строку проекта.
        project = session.get(Project, project_id, with_for_update=True)
        if project is None:
            raise ValueError("Project not found." if en else "Проект не найден.")
        if payment_id is None:
            payment = Payment(project_id=project_id)
        else:
            payment = session.get(Payment, payment_id, with_for_update=True)
            if payment is None or payment.project_id != project_id:
                raise ValueError("Payment not found." if en else "Платёж не найден.")

        limit = project.total_price - _paid_total(session, project_id, payment_id)
        if limit <= 0:
            raise ValueError("This project is already paid in full." if en else "Проект уже полностью оплачен.")
        if amount > limit:
            maximum = f"{limit:,.2f}".replace(",", " ")
            raise ValueError(f"Maximum payment is {maximum} RUB." if en else
                             f"Можно внести не больше {maximum.replace('.', ',')} ₽.")
        payment.amount = amount
        payment.payment_date = payment_date
        payment.payment_method = payment_method
        payment.notes = notes
        session.add(payment)
        session.commit()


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
    status,
    *, language="ru"
):
    name = (name or "").strip()
    if not name:
        raise ValueError("Название проекта обязательно.")
    if status not in PROJECT_STATUSES:
        raise ValueError("Недопустимый статус проекта.")
    total_price = _money(total_price)
    with Session(engine) as session:
        project = session.get(Project, project_id, with_for_update=True)

        if project is None:
            raise ValueError("Проект не найден.")

        client = session.get(Client, client_id)

        if client is None:
            raise ValueError("Выбранный клиент не найден.")

        if project.client.master_id != client.master_id:
            raise ValueError("Нельзя перенести проект к клиенту другого мастера.")
        if total_price != project.total_price:
            received = _paid_total(session, project_id)
            if total_price < received:
                minimum = f"{received:,.2f}".replace(",", " ")
                raise ValueError(f"Project price cannot be less than {minimum} RUB already received."
                                 if language == "en" else
                                 f"Уже внесено {minimum.replace('.', ',')} ₽. Стоимость проекта не может быть ниже.")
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
