
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.connection import engine
from models.user import Role


def create_roles():
    with Session(engine) as session:
        roles = {
            "Администратор": "Управление системой",
            "Мастер": "Работа с клиентами и тату-проектами"
        }

        for name, description in roles.items():
            existing_role = session.scalar(
                select(Role).where(Role.name == name)
            )

            if existing_role is None:
                session.add(
                    Role(
                        name=name,
                        description=description
                    )
                )
                print(f"Создана роль: {name}")
            else:
                print(f"Роль уже существует: {name}")

        session.commit()

    print("\nНастройка ролей завершена!")


if __name__ == "__main__":
    create_roles()
