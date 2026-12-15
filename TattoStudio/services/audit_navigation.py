"""Resolve journal object links without granting access to the master workspace."""
import re
from sqlalchemy.orm import Session
from database.connection import engine
from models.audit_log import AuditLog
from models.project import Project
from models.session import TattooSession
from models.payment import Payment
from models.appointment import Appointment
from models.photo import Photo
from models.sketch import Sketch
from services.authorization_service import require_permission

OBJECT_NAMES = {
    "projects": ("Проект", "Project"), "tattoo_sessions": ("Сеанс", "Session"),
    "payments": ("Оплата", "Payment"), "appointments": ("Запись", "Appointment"),
    "photos": ("Фотография", "Photo"), "sketches": ("Эскиз", "Sketch"),
    "clients": ("Клиент", "Client"), "users": ("Пользователь", "User"),
    "roles": ("Роль", "Role"), "role_permissions": ("Права роли", "Role permissions"),
    "backups": ("Резервная копия", "Backup"),
}
PROJECT_OBJECTS = {"projects", "tattoo_sessions", "payments", "appointments", "photos", "sketches"}


def parse_target(description):
    # Also support the tuple representation used by earlier journal entries.
    match = re.match(r"^(\w+):(?:\(\s*)?(\d+)", description or "")
    return (match.group(1), int(match.group(2))) if match else (None, None)


def object_label(description, language="ru"):
    kind, identifier = parse_target(description)
    if kind not in OBJECT_NAMES:
        return description or "—"
    return f"{OBJECT_NAMES[kind][language == 'en']} №{identifier}"


def project_for_log(log_id, user):
    require_permission(user, "audit.read")
    require_permission(user, "projects.read")
    with Session(engine) as session:
        entry = session.get(AuditLog, log_id)
        if entry is None:
            return None
        kind, identifier = parse_target(entry.description)
        if kind not in PROJECT_OBJECTS:
            return None
        project_hint = re.search(r";project:(\d+)", entry.description or "")
        if kind == "projects":
            project_id = identifier
        elif project_hint:
            project_id = int(project_hint.group(1))
        else:
            model = {"tattoo_sessions": TattooSession, "payments": Payment,
                     "appointments": Appointment, "photos": Photo, "sketches": Sketch}[kind]
            obj = session.get(model, identifier)
            project_id = obj.project_id if obj else None
        return project_id if project_id and session.get(Project, project_id) else None
