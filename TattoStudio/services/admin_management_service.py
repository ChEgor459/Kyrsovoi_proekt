from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import engine
from models.user import Role, User

BUILTIN_ROLES = {"Мастер", "Администратор"}

def delete_role(role_id):
    from services.security_context import require_current_permission
    require_current_permission("roles.manage")
    with Session(engine) as session:
        role = session.get(Role, role_id)
        if not role: raise ValueError("Роль не найдена")
        if role.name in BUILTIN_ROLES: raise ValueError("Встроенную роль удалить нельзя")
        if session.scalar(select(User.id).where(User.role_id == role_id).limit(1)):
            raise ValueError("Нельзя удалить роль, назначенную пользователям")
        session.delete(role); session.commit()
