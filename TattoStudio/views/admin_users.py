from PySide6.QtWidgets import QDialog
from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import engine
from models.user import User, Role
from services.auth_service import hash_password
from services.authorization_service import require_permission
from models.audit_log import AuditLog
from .admin_dialogs import UserDialog
from widgets.confirmation_dialogs import AdminConfirmDialog

class AdminUsersMixin:

    def add_user(self):
        if not self.roles:
            self.load_roles()

        if not self.roles:
            self.show_error(
                self.text("Ошибка", "Error"),
                self.text(
                    "В базе данных нет доступных ролей.",
                    "There are no roles in the database."
                )
            )
            return

        dialog = UserDialog(
            roles=self.roles,
            language=self.language,
            colors=self.colors,
            font_size=self.settings.get("font_size", "normal"),
            parent=self
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()


        if not data["username"] or not data["full_name"] or not data["password"]:
            self.show_error(
                self.text("Ошибка", "Error"),
                self.text(
                    "Заполните логин, ФИО и пароль.",
                    "Enter username, full name and password."
                )
            )
            return

        if len(data["password"]) < 6:
            self.show_error(
                self.text("Ошибка", "Error"),
                self.text(
                    "Пароль должен содержать не менее 6 символов.",
                    "Password must contain at least 6 characters."
                )
            )
            return

        try:
            with Session(engine) as session:
                existing = session.scalar(
                    select(User).where(
                        User.username == data["username"]
                    )
                )

                if existing:
                    self.show_error(
                        self.text("Ошибка", "Error"),
                        self.text(
                            "Пользователь с таким логином уже существует.",
                            "A user with this username already exists."
                        )
                    )
                    return

                new_user = User(
                    username=data["username"],
                    full_name=data["full_name"],
                    password_hash=hash_password(data["password"]),
                    role_id=data["role_id"],
                    is_active=data["is_active"]
                )

                session.add(new_user)
                session.commit()

            self.load_users()

            self.show_info(
                self.text("Готово", "Done"),
                self.text(
                    "Пользователь успешно создан.",
                    "User created successfully."
                )
            )

        except Exception as error:
            self.show_error(self.text("Ошибка", "Error"), str(error))


    def delete_user(self):
        selected = self.get_selected_user()
        if not selected: return
        try:
            require_permission(self.user, "users.manage")
            if selected["id"] == self.user["id"]:
                raise ValueError(self.text("Нельзя удалить свою учетную запись", "Cannot delete your own account"))
            dialog = AdminConfirmDialog(self.text("Удаление", "Delete"),
                self.text("Удалить выбранного пользователя?", "Delete selected user?"),
                language=self.language, colors=self.colors,
                font_size=self.settings.get("font_size", "normal"), parent=self)
            if dialog.exec() != QDialog.DialogCode.Accepted: return
            from models.audit_log import AuditLog
            from models.backup import Backup
            from sqlalchemy import update
            with Session(engine) as session:
                user = session.get(User, selected["id"])
                if not user: return
                session.execute(update(AuditLog).where(AuditLog.user_id == user.id).values(user_id=None))
                session.execute(update(Backup).where(Backup.user_id == user.id).values(user_id=None))
                session.delete(user); session.commit()
            self.load_users()
        except Exception as error:
            self.show_error(self.text("Ошибка", "Error"), str(error))


    def edit_user(self):
        user_data = self.get_selected_user()

        if not user_data:
            self.show_error(
                self.text("Внимание", "Attention"),
                self.text(
                    "Сначала выберите пользователя.",
                    "Select a user first."
                )
            )
            return

        dialog = UserDialog(
            roles=self.roles,
            language=self.language,
            colors=self.colors,
            font_size=self.settings.get("font_size", "normal"),
            user_data=user_data,
            parent=self
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()

        if user_data["id"] == self.user["id"] and not data["is_active"]:
            self.show_error(self.text("Недоступно", "Unavailable"), self.text("Нельзя деактивировать собственную учетную запись.", "You cannot deactivate your own account.")); return
        if user_data["id"] == self.user["id"] and data["role_id"] != user_data["role_id"]:
            with Session(engine) as check_session:
                target_role = check_session.get(Role, data["role_id"])
            if target_role and target_role.name != "Администратор":
                self.show_error(self.text("Недоступно", "Unavailable"), self.text("Нельзя снять роль администратора у собственной учетной записи.", "You cannot remove administrator role from your own account.")); return

        if not data["username"] or not data["full_name"]:
            self.show_error(
                self.text("Ошибка", "Error"),
                self.text(
                    "Логин и ФИО не могут быть пустыми.",
                    "Username and full name cannot be empty."
                )
            )
            return

        if data["password"] and len(data["password"]) < 6:
            self.show_error(
                self.text("Ошибка", "Error"),
                self.text(
                    "Пароль должен содержать не менее 6 символов.",
                    "Password must contain at least 6 characters."
                )
            )
            return

        try:
            with Session(engine) as session:
                existing = session.scalar(
                    select(User).where(
                        User.username == data["username"],
                        User.id != user_data["id"]
                    )
                )

                if existing:
                    self.show_error(
                        self.text("Ошибка", "Error"),
                        self.text(
                            "Этот логин уже занят.",
                            "This username is already taken."
                        )
                    )
                    return

                user = session.get(User, user_data["id"])

                if not user:
                    self.show_error(
                        self.text("Ошибка", "Error"),
                        self.text("Пользователь не найден.", "User not found.")
                    )
                    return

                user.username = data["username"]
                user.full_name = data["full_name"]
                user.role_id = data["role_id"]
                user.is_active = data["is_active"]

                if data["password"]:
                    user.password_hash = hash_password(data["password"])

                session.commit()

            self.load_users()

            self.show_info(
                self.text("Готово", "Done"),
                self.text(
                    "Данные пользователя обновлены.",
                    "User information updated."
                )
            )

        except Exception as error:
            self.show_error(self.text("Ошибка", "Error"), str(error))


    def toggle_user_status(self):
        user_data = self.get_selected_user()

        if not user_data:
            self.show_error(
                self.text("Внимание", "Attention"),
                self.text(
                    "Сначала выберите пользователя.",
                    "Select a user first."
                )
            )
            return

        if user_data["id"] == self.user["id"]:
            self.show_error(
                self.text("Недоступно", "Unavailable"),
                self.text(
                    "Нельзя заблокировать собственную учётную запись.",
                    "You cannot block your own account."
                )
            )
            return

        new_status = not user_data["is_active"]

        action = (
            self.text("разблокировать", "unblock")
            if new_status
            else self.text("заблокировать", "block")
        )

        dialog = AdminConfirmDialog(
            self.text("Подтверждение", "Confirmation"),
            self.text(
                f"Вы действительно хотите {action} пользователя "
                f"{user_data['username']}?",
                f"Do you really want to {action} user "
                f"{user_data['username']}?"
            ),
            language=self.language,
            colors=self.colors,
            font_size=self.settings.get("font_size", "normal"),
            parent=self
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            with Session(engine) as session:
                user = session.get(User, user_data["id"])

                if not user:
                    return

                user.is_active = new_status
                session.commit()

            self.load_users()

        except Exception as error:
            self.show_error(self.text("Ошибка", "Error"), str(error))
