from PySide6.QtWidgets import QDialog
from services.appointment_service import get_appointment_details, add_appointment, update_appointment, move_appointment, cancel_appointment
from widgets.dialogs import InfoDialog, WarningDialog, ErrorDialog, ConfirmDialog
from .appointment_helpers import get_appointments_style, get_calendar_locale, get_date_display_format, get_datetime_display_format
from .appointment_dialogs import AppointmentDialog, MoveAppointmentDialog

class AppointmentActionsMixin:

    def add_record(self):
        dialog = AppointmentDialog(
            self,
            settings=self.settings
        )

        if dialog.exec() != QDialog.Accepted:
            return

        try:
            add_appointment(**dialog.get_data())
            self.refresh_data()

            InfoDialog.show(
                self.t("success"),
                (
                    "Запись успешно добавлена."
                    if self.language == "ru"
                    else "Appointment added successfully."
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

        if dialog.exec() != QDialog.Accepted:
            return

        try:
            update_appointment(
                appointment_id=selected["id"],
                **dialog.get_data()
            )

            self.refresh_data()

            InfoDialog.show(
                self.t("success"),
                (
                    "Изменения сохранены."
                    if self.language == "ru"
                    else "Changes saved."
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


    def move_record(self):
        selected = self.get_selected_appointment()

        if not selected:
            return

        dialog = MoveAppointmentDialog(
            selected["date"],
            self,
            settings=self.settings
        )

        if dialog.exec() != QDialog.Accepted:
            return

        try:
            success = move_appointment(
                selected["id"],
                dialog.get_date()
            )

            if success:
                self.refresh_data()

                InfoDialog.show(
                    self.t("success"),
                    (
                        "Запись перенесена."
                        if self.language == "ru"
                        else "Appointment rescheduled."
                    ),
                    parent=self,
                    language=self.language,
                    theme=self.theme,
                    font_size=self.font_size
                )

            else:
                WarningDialog.show(
                    self.t("warning"),
                    (
                        "Не удалось найти выбранную запись."
                        if self.language == "ru"
                        else "Could not find appointment."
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
