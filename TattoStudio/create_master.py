
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.connection import engine
from models.user import User, Role
from services.auth_service import hash_password


def create_master():
    print("=== Создание учётной записи мастера ===\n")

    full_name = input("ФИО мастера: ").strip()
    username = input("Логин: ").strip()

    if not full_name or not username:
        print("\nОшибка: ФИО и логин обязательны.")
        return

    password = input("Пароль: ")
    password_confirm = input("Повторите пароль: ")

    if not password:
        print("\nОшибка: пароль не может быть пустым.")
        return

    if password != password_confirm:
        print("\nОшибка: пароли не совпадают.")
        return

    with Session(engine) as session:

        existing_user = session.scalar(
            select(User).where(User.username == username)
        )

        if existing_user:
            print("\nОшибка: такой логин уже существует.")
            return

        master_role = session.scalar(
            select(Role).where(Role.name == "Мастер")
        )

        if master_role is None:
            print("\nОшибка: роль «Мастер» не найдена.")
            return

        master = User(
            username=username,
            password_hash=hash_password(password),
            full_name=full_name,
            is_active=True,
            role_id=master_role.id
        )

        session.add(master)
        session.commit()

        print("\n================================")
        print("Учётная запись успешно создана!")
        print("================================")
        print(f"ФИО: {master.full_name}")
        print(f"Логин: {master.username}")
        print("Роль: Мастер")


if __name__ == "__main__":
    create_master()
