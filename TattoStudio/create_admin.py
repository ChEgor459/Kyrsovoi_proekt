from sqlalchemy import select
from sqlalchemy.orm import Session

from database.connection import engine
from models.user import User, Role
from services.auth_service import hash_password


def create_admin():
    with Session(engine) as session:
        role = session.scalar(
            select(Role).where(Role.name == "Администратор")
        )

        if not role:
            print("Сначала необходимо создать роли!")
            return

        username = input("Логин администратора: ").strip()
        full_name = input("ФИО администратора: ").strip()
        password = input("Пароль администратора: ")

        if not username or not full_name or not password:
            print("Все поля обязательны!")
            return

        existing = session.scalar(
            select(User).where(User.username == username)
        )

        if existing:
            print("Такой логин уже существует!")
            return

        admin = User(
            username=username,
            full_name=full_name,
            password_hash=hash_password(password),
            role_id=role.id,
            is_active=True
        )

        session.add(admin)
        session.commit()

        print("Администратор успешно создан!")


if __name__ == "__main__":
    create_admin()
