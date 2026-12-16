import bcrypt

from sqlalchemy import insert, select
from database.connection import engine
from sqlalchemy.orm import Session

from models.user import User, Role
from models.audit_log import AuditLog
from services.authorization_service import permissions_for_role


def hash_password(password):
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password, password_hash):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError, AttributeError):
        return False


def authenticate(username, password):
    with Session(engine) as session:
        user = session.scalar(
            select(User).where(
                User.username == username,
                User.is_active == True
            )
        )

        if user and verify_password(password, user.password_hash):
            # The login event precedes creation of the authenticated UI context.
            session.execute(insert(AuditLog).values(user_id=user.id, action="login", description="Успешная авторизация"))
            session.commit()
            return {
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role.name,
                "permissions": sorted(permissions_for_role(user.role.name))
            }

        return None


def has_role(user, *roles):
    """Return True when an authenticated user has one of the named roles."""
    return bool(user and user.get("role") in roles)


def require_role(user, *roles):
    """Raise PermissionError for callers attempting an admin-only operation."""
    if not has_role(user, *roles):
        raise PermissionError("Недостаточно прав для выполнения операции")
