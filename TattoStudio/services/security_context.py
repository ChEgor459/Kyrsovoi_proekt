"""Scope studio records to their owner and audit permitted changes."""
from contextvars import ContextVar
from sqlalchemy import event, inspect, select
from sqlalchemy.orm import Session, with_loader_criteria
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.session import TattooSession
from models.payment import Payment
from models.photo import Photo
from models.sketch import Sketch
from models.user import User, Role
from models.audit_log import AuditLog

current_user = ContextVar("tattoo_user", default=None)
interactive_app = ContextVar("tattoo_interactive_app", default=False)


def require_current_permission(permission):
    user = current_user.get()
    if user is None:
        if interactive_app.get():
            raise PermissionError("Необходимо войти в систему")
        return  # Explicitly outside the desktop application: setup/maintenance.
    from services.authorization_service import require_permission
    require_permission(user, permission)


def is_administrator(connection, user):
    if user.get("role") != "Администратор":
        return False
    return bool(connection.scalar(select(User.id).join(Role).where(
        User.id == user["id"], User.is_active.is_(True), Role.name == "Администратор"
    )))


def _scope(uid):
    # Core subqueries prevent the ORM from applying its own filters recursively.
    clients, projects = Client.__table__.c, Project.__table__.c
    client_ids = select(clients.id).where(clients.master_id == uid).correlate(None)
    project_ids = select(projects.id).where(projects.client_id.in_(client_ids)).correlate(None)
    return {
        Client: Client.master_id == uid, Project: Project.client_id.in_(client_ids),
        **{model: model.project_id.in_(project_ids)
           for model in (Appointment, TattooSession, Payment, Photo, Sketch)},
    }


@event.listens_for(Session, "do_orm_execute")
def scope_queries(state):
    user = current_user.get()
    if not user and not interactive_app.get():
        return
    if not state.is_orm_statement:
        return
    models = {mapper.class_ for mapper in state.all_mappers}
    if not models.intersection(_owned_models):
        return
    if user and user.get("role") == "Администратор" and is_administrator(state.session.connection(), user):
        return
    if not state.is_select:
        raise PermissionError("Изменяйте записи через форму редактирования.")
    scope = _scope(user["id"] if user else -1)
    state.statement = state.statement.options(*(
        with_loader_criteria(model, condition, include_aliases=True, propagate_to_loaders=False)
        for model, condition in scope.items()
    ))


_owned_models = frozenset(_scope(-1))


def check_owner(session, record, user, action):
    model = type(record)
    if model not in _owned_models:
        return
    conn = session.connection()
    uid = user["id"]
    if model is Client and action == "create":
        record.master_id = uid
        return
    if is_administrator(conn, user):
        return

    def ensure(valid):
        if not valid:
            raise PermissionError("Запись недоступна для этого мастера.")

    scope = _scope(uid)
    state = inspect(record)
    if state.identity:
        ensure(record.id == state.identity[0] and conn.scalar(
            select(model.id).where(model.id == record.id, scope[model])))
    if action == "delete":
        return
    if model is Client:
        ensure(record.master_id == uid)
        return
    parent, key = (Client, "client") if model is Project else (Project, "project")
    parent_id = getattr(record, key + "_id")
    if state.attrs[key].history.has_changes():
        parent_id = getattr(getattr(record, key), "id", None)
    ensure(conn.scalar(select(parent.id).where(parent.id == parent_id, scope[parent])))
    if model is TattooSession:
        appointment_id = record.appointment_id
        if state.attrs.appointment.history.has_changes():
            appointment_id = getattr(record.appointment, "id", None)
        if appointment_id is not None:
            ensure(conn.scalar(select(Appointment.id).where(
                Appointment.id == appointment_id, Appointment.project_id == parent_id)))


_permissions = {
    "clients": "clients.write", "projects": "projects.write",
    "appointments": "appointments.write", "tattoo_sessions": "sessions.write",
    "payments": "payments.write", "sketches": "media.write", "photos": "media.write",
    "users": "users.manage", "roles": "roles.manage", "role_permissions": "roles.manage",
    "backups": "backups.manage",
}


@event.listens_for(Session, "before_flush")
def audit_changes(session, flush_context, instances):
    user = current_user.get()
    if not user:
        if interactive_app.get():
            raise PermissionError("Необходимо войти в систему")
        return  # Setup/maintenance scripts run outside the interactive app.
    from services.authorization_service import require_permission
    for action, records in (("create", list(session.new)),
                            ("update", list(session.dirty)),
                            ("delete", list(session.deleted))):
        for record in records:
            table = record.__table__.name
            if table == "audit_logs" or (action == "update" and not session.is_modified(record)):
                continue
            permission = _permissions.get(table)
            if permission:
                require_permission(user, permission)
            check_owner(session, record, user, action)
            audit = AuditLog(user_id=user["id"], action=action, description=table)
            session.add(audit)
            session.info.setdefault("audit_targets", []).append((audit, record))


@event.listens_for(Session, "after_flush_postexec")
def attach_audit_targets(session, flush_context):
    # New rows have their generated IDs now. Keep the link in the same transaction.
    for audit, record in session.info.pop("audit_targets", []):
        table = record.__table__.name
        audit.description = f"{table}:{record.id}"
        project_id = getattr(record, "project_id", None)
        if project_id is not None:
            audit.description += f";project:{project_id}"


@event.listens_for(Session, "after_soft_rollback")
def clear_pending_audit(session, previous_transaction):
    session.info.pop("audit_targets", None)
