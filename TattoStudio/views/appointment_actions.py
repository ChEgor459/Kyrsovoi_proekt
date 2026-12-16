from services.appointment_service import get_appointment_details, add_appointment, update_appointment, move_appointment, cancel_appointment, delete_appointment
from widgets.dialogs import InfoDialog, WarningDialog, ErrorDialog, ConfirmDialog
from .appointment_dialogs import AppointmentDialog, MoveAppointmentDialog

class AppointmentActionsMixin:

    def add_record(self):
        dialog = AppointmentDialog(
            self,
            settings=self.settings
        )

        dialog.on_save = lambda: add_appointment(**dialog.get_data())
        if dialog.exec():
            self.refresh_data()
        dialog.deleteLater()

    def edit_record(self):
        selected = self.get_selected_appointment()

        if not selected:
            return

        details = get_appointment_details(
            selected["id"]
        )

        if not details:
            WarningDialog.show(
                self.t("warning"),
                (
                    "Запись не найдена."
                    if self.language == "ru"
                    else "Appointment not found."
                ),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )

            self.refresh_data()
            return

        dialog = AppointmentDialog(
            self,
            appointment=details,
            settings=self.settings
        )

        dialog.on_save = lambda: update_appointment(selected['id'], **dialog.get_data())
        if dialog.exec():
            self.refresh_data()
        dialog.deleteLater()

    def move_record(self):
        selected = self.get_selected_appointment()

        if not selected:
            return

        dialog = MoveAppointmentDialog(
            selected["date"],
            self,
            settings=self.settings
        )

        dialog.on_save = lambda: move_appointment(selected['id'], dialog.get_date())
        if dialog.exec():
            self.refresh_data()
        dialog.deleteLater()

    def cancel_record(self):
        selected = self.get_selected_appointment()

        if not selected:
            return

        if selected["status"] in ("Отменена", "Cancelled"):
            WarningDialog.show(
                self.t("warning"),
                (
                    "Эта запись уже отменена."
                    if self.language == "ru"
                    else "This appointment is already cancelled."
                ),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
            return

        if self.settings.get("confirm_delete", True):
            confirm = ConfirmDialog.ask(
                title=self.t("appointment_delete_title"),
                message=self.t("appointment_delete_confirm"),
                is_danger=True,
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )

            if not confirm:
                return

        try:
            cancel_appointment(selected["id"])
            self.refresh_data()

            InfoDialog.show(
                self.t("success"),
                (
                    "Запись отменена."
                    if self.language == "ru"
                    else "Appointment cancelled."
                ),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                str(error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )


    def delete_record(self):
        selected = self.get_selected_appointment()
        if not selected:
            return
        ru = self.language == "ru"
        options = dict(parent=self, language=self.language, theme=self.theme, font_size=self.font_size)
        if self.settings.get("confirm_delete", True) and not ConfirmDialog.ask(
            title=self.t("delete"), message=("Удалить запись из расписания без сохранения истории?"
                if ru else "Permanently remove this appointment from the schedule?"), is_danger=True, **options):
            return
        try:
            if not delete_appointment(selected["id"]):
                raise ValueError("Запись не найдена." if ru else "Appointment not found.")
            self.refresh_data()
        except Exception as error:
            ErrorDialog.show(self.t("error"), str(error), **options)

    def open_selected_project(self):
        selected = self.get_selected_appointment()

        if not selected:
            return

        try:
            from views.project_card import ProjectCardDialog

            dialog = ProjectCardDialog(
                selected["project_id"],
                self,
                settings=self.settings
            )

            dialog.exec()
            self.refresh_data()

        except Exception as error:
            ErrorDialog.show(
                self.t("error"),
                str(error),
                parent=self,
                language=self.language,
                theme=self.theme,
                font_size=self.font_size
            )
