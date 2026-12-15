"""Enforce write permissions and audit changes in the same transaction."""
from contextvars import ContextVar
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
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
