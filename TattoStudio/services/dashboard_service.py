
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from database.connection import engine
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.payment import Payment


def get_dashboard_data():
    from services.security_context import current_user
    user = current_user.get()
    if user and not {"clients.read", "projects.read", "appointments.read"}.issubset(user.get("permissions", ())):
        return {"clients_count": 0, "projects_count": 0, "active_projects_count": 0,
                "total_payments": 0, "appointments": [], "recent_projects": []}
    with Session(engine) as session:

        clients_count = session.scalar(
            select(func.count(Client.id))
        ) or 0

        projects_count = session.scalar(
            select(func.count(Project.id))
        ) or 0

        active_projects_count = session.scalar(
            select(func.count(Project.id)).where(
                Project.status.notin_(["Завершён", "Отменён", "Завершен", "Отменен"])
            )
        ) or 0

        total_payments = session.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0))
        ) or 0

        appointments = session.scalars(
            select(Appointment)
            .options(
                joinedload(Appointment.project)
                .joinedload(Project.client)
            )
            .where(
                Appointment.appointment_date >= datetime.now(),
                Appointment.status.in_(["Запланирована", "Подтверждена"])
            )
            .order_by(Appointment.appointment_date)
            .limit(5)
        ).unique().all()

        recent_projects = session.scalars(
            select(Project)
            .where(Project.status.notin_(["Завершён", "Отменён", "Завершен", "Отменен"]))
            .options(joinedload(Project.client))
            .order_by(Project.created_at.desc())
            .limit(5)
        ).unique().all()

        appointments_data = []

        for appointment in appointments:
            appointments_data.append({
                "date": appointment.appointment_date.strftime(
                    "%d.%m.%Y %H:%M"
                ),
                "client": appointment.project.client.full_name,
                "project": appointment.project.name,
                "status": appointment.status
            })

        projects_data = []

        for project in recent_projects:
            projects_data.append({
                "name": project.name,
                "client": project.client.full_name,
                "status": project.status,
                "price": float(project.total_price)
            })

        return {
            "clients_count": clients_count,
            "projects_count": projects_count,
            "active_projects_count": active_projects_count,
            "total_payments": float(total_payments),
            "appointments": appointments_data,
            "recent_projects": projects_data
        }
