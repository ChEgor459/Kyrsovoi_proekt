"""Role and permission management used by both windows and services."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import engine
from models.user import Role, RolePermission, User

PERMISSIONS = {
    "clients.read", "clients.write", "appointments.read", "appointments.write",
    "projects.read", "projects.write", "sessions.write", "media.write", "payments.write",
    "statistics.read", "settings.write", "users.manage", "roles.manage", "audit.read", "backups.manage",
}
_CONFIGURED = "__configured__"
DEFAULTS = {
    "Мастер": {p for p in PERMISSIONS if p not in {"users.manage", "roles.manage", "audit.read", "backups.manage"}},
    "Администратор": set(PERMISSIONS),
}


def permissions_for_role(role_name):
    with Session(engine) as session:
        role = session.scalar(select(Role).where(Role.name == role_name))
        if role and any(item.permission == _CONFIGURED for item in role.permissions):
            allowed = {item.permission for item in role.permissions if item.permission in PERMISSIONS}
            if role_name == "Мастер": allowed &= DEFAULTS["Мастер"]
            return allowed
    return set(DEFAULTS.get(role_name, ()))


def has_permission(user, permission):
    if not user:
        return False
    role_name = user.get("role")
    if user.get("id") is not None:
        # Re-check the principal, so blocking a user or changing their role
        # takes effect on their next operation, without another login.
        with Session(engine) as session:
            principal = session.get(User, user["id"])
            if principal is None or not principal.is_active:
                return False
            role_name = principal.role.name
    return permission in permissions_for_role(role_name)


def require_permission(user, permission):
    if not has_permission(user, permission):
        raise PermissionError(f"Недостаточно прав: {permission}")


def set_role_permissions(role_id, permissions, *, name=None, description=None):
    from services.security_context import require_current_permission
    require_current_permission("roles.manage")
    unknown = set(permissions) - PERMISSIONS
    if unknown:
        raise ValueError(f"Неизвестные права: {', '.join(sorted(unknown))}")
    with Session(engine) as session:
        role = Role() if role_id is None and name else session.get(Role, role_id)
        if not role:
            raise ValueError("Роль не найдена")
        if name is not None:
            if role.name in DEFAULTS and name != role.name:
                raise ValueError("Встроенную роль нельзя переименовать")
            if session.scalar(select(Role.id).where(Role.name == name, Role.id != role_id)):
                raise ValueError("Роль с таким названием уже есть.")
            role.name = name
            role.description = description
        if role.name == "Мастер":
            permissions = set(permissions) & DEFAULTS["Мастер"]
        wanted = set(permissions) | {_CONFIGURED}
        existing = {p.permission for p in role.permissions}
        role.permissions[:] = [p for p in role.permissions if p.permission in wanted]
        role.permissions.extend(RolePermission(permission=p) for p in sorted(wanted - existing))
        session.add(role)
        session.commit()
        return role.id


def role_permissions(role_id):
    with Session(engine) as session:
        role = session.get(Role, role_id)
        if not role: return set()
        if any(p.permission == _CONFIGURED for p in role.permissions):
            return {p.permission for p in role.permissions if p.permission in PERMISSIONS}
        return set(DEFAULTS.get(role.name, ()))
