from PySide6.QtWidgets import QDialog
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from database.connection import engine
from models.user import User, Role
from services.auth_service import hash_password
from services.authorization_service import require_permission
from .admin_dialogs import UserDialog
from widgets.confirmation_dialogs import AdminConfirmDialog

class AdminUsersMixin:

    def add_user(self):
        self._user_form()

    def edit_user(self):
        selected = self.get_selected_user()
        if selected:
            self._user_form(selected)

    def _user_form(self, selected=None):
        self.load_roles()
        if not self.roles:
            self.show_error(self.text("Ошибка", "Error"), self.text("Нет доступных ролей.", "No roles available."))
            return
        dialog = UserDialog(self.roles, self.language, self.colors, self.settings.get("font_size", "normal"),
                            selected, self, on_save=self._save_user)
        if dialog.exec() == QDialog.Accepted:
            self.search_input.clear()
            self.load_users()
            for row in range(self.users_table.rowCount()):
                if self.users_table.item(row, 0).text() == dialog.username_input.text().strip():
                    self.users_table.selectRow(row)
                    self.users_table.scrollToItem(self.users_table.item(row, 0))
                    break
        dialog.deleteLater()

    def _save_user(self, dialog, data):
        uid = dialog.user_data["id"] if dialog.is_edit else None
        try:
            require_permission(self.user, "users.manage")
            with Session(engine) as session:
                duplicate = session.scalar(select(User.id).where(User.username == data["username"]))
                if duplicate is not None and duplicate != uid:
                    return dialog.set_error(self.text("Этот логин уже занят.", "Username already in use."),
                                            dialog.username_input)
                user = session.get(User, uid) if uid else User()
                if not user:
                    return dialog.set_error(self.text("Пользователь не найден.", "User not found."))
                role = session.get(Role, data["role_id"])
                if not role:
                    return dialog.set_error(self.text("Выберите доступную роль.", "Choose an available role."),
                                            dialog.role_combo)
                if uid == self.user["id"]:
                    if not data["is_active"]:
                        return dialog.set_error(self.text("Нельзя заблокировать себя.", "You cannot block yourself."),
                                                dialog.active_checkbox)
                    if role.id != user.role_id and role.name != "Администратор":
                        return dialog.set_error(self.text("Нельзя снять с себя права администратора.",
                                                          "You cannot remove your own administrator role."), dialog.role_combo)
                user.username = data["username"]
                user.full_name = data["full_name"]
                user.role_id = role.id
                user.is_active = data["is_active"]
                if data["password"]:
                    user.password_hash = hash_password(data["password"])
                session.add(user)
                session.commit()
            return True
        except PermissionError:
            return dialog.set_error(self.text("Нет прав на изменение пользователей.", "User management is not allowed."))
        except SQLAlchemyError:
            return dialog.set_error(self.text("Не удалось сохранить данные. Проверьте подключение и повторите попытку.",
                                              "Could not save. Check the connection and try again."))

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
                from models.client import Client
                if session.scalar(select(Client.id).where(Client.master_id == user.id).limit(1)):
                    raise ValueError(self.text("У мастера есть клиенты. Чтобы сохранить историю, заблокируйте учётную запись.",
                                               "This artist has clients. Block the account to keep their history."))
                session.execute(update(AuditLog).where(AuditLog.user_id == user.id).values(user_id=None))
                session.execute(update(Backup).where(Backup.user_id == user.id).values(user_id=None))
                session.delete(user); session.commit()
            self.load_users()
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
