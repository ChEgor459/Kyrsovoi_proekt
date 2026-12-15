from sqlalchemy.orm import Session
from sqlalchemy import select

from database.connection import engine
from models.user import Role


def create_roles():
    with Session(engine) as session:
        roles = ["Мастер", "Администратор"]

        for role_name in roles:
            existing = session.scalar(
                select(Role).where(Role.name == role_name)
            )

            if not existing:
                session.add(Role(name=role_name))

        session.commit()

    print("Роли успешно созданы!")


if __name__ == "__main__":
    create_roles()