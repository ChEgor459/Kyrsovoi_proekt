from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QDialog, QLineEdit, QComboBox, QCheckBox, QDateEdit, QScrollArea, QGridLayout
from PySide6.QtCore import Qt, QDate
from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import engine
from models.user import User, Role
from services.authorization_service import require_permission, PERMISSIONS, role_permissions, set_role_permissions
from services.admin_service import list_logs, list_backups, create_backup, delete_backup, restore_backup
from models.client import Client
from models.project import Project
from models.appointment import Appointment
from models.payment import Payment
from views.project_card import ProjectCardDialog
from models.audit_log import AuditLog
from services.audit_navigation import project_for_log, object_label, parse_target, PROJECT_OBJECTS
from services.admin_management_service import delete_role
from services.authorization_service import has_permission
from widgets.confirmation_dialogs import AdminConfirmDialog

class AdminPagesMixin:

    def action_label(self, action):
        names = {"create": ("Создание", "Created"), "update": ("Изменение", "Updated"),
                 "delete": ("Удаление", "Deleted"), "login": ("Вход", "Signed in"),
                 "backup_create": ("Создание копии", "Backup created"),
                 "backup_restore": ("Восстановление", "Restored"), "backup_delete": ("Удаление копии", "Backup deleted")}
        return self.text(*names[action]) if action in names else action


    def fill_log_table(self, table, rows, home=False):
        table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            stamp = row["created_at"].strftime("%d.%m.%Y %H:%M") if row["created_at"] else "—"
            label = object_label(row["description"], self.language)
            values = (row["user"], self.action_label(row["action"]), stamp, label) if home else (stamp, row["user"], self.action_label(row["action"]), label)
            for j, value in enumerate(values):
                item = QTableWidgetItem(str(value)); table.setItem(i, j, item)
            item = table.item(i, 3)
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            kind, identifier = parse_target(row["description"])
            if kind in PROJECT_OBJECTS and has_permission(self.user, "projects.read"):
                from PySide6.QtGui import QColor
                item.setForeground(QColor(self.colors["BLUE"]))
                item.setToolTip(self.text("Двойной щелчок: открыть карточку проекта", "Double-click to open project"))


    def open_log_object(self, table, row, column):
        if column != 3: return
        item = table.item(row, column)
        if item is None: return
        if not item.toolTip(): return
        try:
            target = project_for_log(item.data(Qt.ItemDataRole.UserRole), self.user)
            if target is None:
                self.show_info(self.text("Объект недоступен", "Object unavailable"),
                    self.text("Для этой записи нет доступной карточки проекта. Объект мог быть удалён.",
                              "No project card is available for this entry. The object may have been deleted."), parent=self,
                    theme=self.settings.get("theme", "dark"), language=self.language)
                return
            dialog = ProjectCardDialog(target, parent=self, settings=self.settings, current_user=self.user)
            dialog.exec()
        except PermissionError:
            self.show_error(self.text("Доступ ограничен", "Access restricted"), self.text("Нет права просмотра проекта.", "Project viewing is not permitted."))
        except Exception as error:
            self.show_error(self.text("Ошибка", "Error"), str(error))


    def create_home_page(self):
        page = QWidget(); layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 25, 30, 25); layout.setSpacing(20)
        title = QLabel(self.text("Панель администратора", "Administrator dashboard"))
        title.setStyleSheet(f"font-size: {self.scale['title']}px; font-weight: bold;")
        layout.addWidget(title)
        cards = QHBoxLayout(); values = {}
        for key, label in (("users", self.text("Пользователей", "Users")),
                           ("active", self.text("Активных", "Active users")),
                           ("actions", self.text("Действий", "Actions"))):
            card = QFrame(); card.setObjectName("contentCard"); inner = QVBoxLayout(card)
            inner.setContentsMargins(20, 20, 20, 20)
            number = QLabel("—"); number.setStyleSheet(f"font-size: {self.scale['title']}px; font-weight: bold;")
            inner.addWidget(number); inner.addWidget(QLabel(label)); cards.addWidget(card); values[key] = number
        layout.addLayout(cards)
        layout.addWidget(QLabel(self.text("Последние действия", "Recent activity")))
        table = QTableWidget(0, 4); table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setHorizontalHeaderLabels(["Пользователь", "Действие", "Дата", "Объект"] if self.language == "ru" else ["User", "Action", "Date", "Object"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().hide(); table.setShowGrid(False)
        table.cellDoubleClicked.connect(lambda row, column: self.open_log_object(table, row, column))
        layout.addWidget(table, 1)
        refresh = QPushButton(self.text("Обновить", "Refresh")); refresh.setMaximumWidth(150); layout.addWidget(refresh)
        def load():
            try:
                with Session(engine) as session:
                    if has_permission(self.user, "statistics.read"):
                        values["users"].setText(str(session.query(User).count()))
                        values["active"].setText(str(session.query(User).filter(User.is_active == True).count()))
                        values["actions"].setText(str(session.query(AuditLog).count()))
                rows = list_logs(limit=10) if has_permission(self.user, "audit.read") else []
                self.fill_log_table(table, rows, home=True)
            except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
        refresh.clicked.connect(load); page.refresh_data = load; load()
        return page


    def create_scrolled_page(self):
        page = QWidget(); root = QVBoxLayout(page); root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget(); content.setObjectName("adminPage"); layout = QVBoxLayout(content)
        layout.setContentsMargins(30, 25, 30, 25); layout.setSpacing(15)
        scroll.setWidget(content); root.addWidget(scroll)
        return page, layout


    def create_placeholder_page(self, key):
        page, layout = self.create_scrolled_page()

        title = QLabel()
        title.setStyleSheet("font-size: 22px; font-weight: bold;")

        description = QLabel()
        description.setWordWrap(True)

        if key == "logs":
            title.setText(self.text("Журнал действий", "Action log"))
            table = QTableWidget(0, 4)
            table.setHorizontalHeaderLabels(["Дата", "Пользователь", "Действие", "Объект"] if self.language == "ru" else ["Date", "User", "Action", "Object"])
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            filters = QHBoxLayout(); user_filter = QComboBox(); user_filter.addItem(self.text("Все пользователи", "All users"), None); action_filter = QLineEdit(); action_filter.setPlaceholderText(self.text("Тип действия", "Action type")); from_date = QDateEdit(QDate.currentDate().addMonths(-1)); to_date = QDateEdit(QDate.currentDate()); from_date.setCalendarPopup(True); to_date.setCalendarPopup(True); filters.addWidget(user_filter); filters.addWidget(action_filter); filters.addWidget(from_date); filters.addWidget(to_date); layout.addWidget(title); layout.addLayout(filters); layout.addWidget(table)
            with Session(engine) as session:
                for usr in session.scalars(select(User).order_by(User.full_name)).all(): user_filter.addItem(usr.full_name, usr.id)
            refresh = QPushButton(self.text("Обновить", "Refresh")); layout.addWidget(refresh)
            def load_logs():
                try:
                    require_permission(self.user, "audit.read")
                    action = action_filter.text().strip() or None
                    start = from_date.date().toPython(); end = to_date.date().toPython()
                    from datetime import datetime, time
                    rows = list_logs(user_id=user_filter.currentData(), action=action, date_from=datetime.combine(start, time.min), date_to=datetime.combine(end, time.max)); table.setRowCount(len(rows))
                    self.fill_log_table(table, rows)
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            table.setShowGrid(False); table.verticalHeader().hide()
            table.cellDoubleClicked.connect(lambda row, column: self.open_log_object(table, row, column))
            from_date.dateChanged.connect(load_logs); to_date.dateChanged.connect(load_logs)
            refresh.clicked.connect(load_logs); user_filter.currentIndexChanged.connect(load_logs); action_filter.textChanged.connect(load_logs); load_logs()
            return page

        elif key == "backups":
            title.setText(
                self.text("Резервное копирование", "Backup and restore")
            )
            table = QTableWidget(0, 4)
            table.setHorizontalHeaderLabels(["Создана", "Файл", "Размер", "Статус"] if self.language == "ru" else ["Created", "File", "Size", "Status"])
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
            table.setWordWrap(False)
            table.verticalHeader().hide()
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            table.setStyleSheet(f"""
                QTableWidget::item:selected,
                QTableWidget::item:selected:!active {{
                    background-color: {self.colors['SELECTED']};
                    color: {self.colors['WHITE']};
                }}
            """)
            layout.addWidget(title); layout.addWidget(table)
            buttons = QHBoxLayout(); create = QPushButton(self.text("Создать копию", "Create backup")); restore = QPushButton(self.text("Восстановить", "Restore")); remove = QPushButton(self.text("Удалить", "Delete")); buttons.addWidget(create); buttons.addWidget(restore); buttons.addWidget(remove); layout.addLayout(buttons)
            def load_backups():
                try:
                    require_permission(self.user, "backups.manage")
                    rows = list_backups(); table.setRowCount(len(rows))
                    for i, row in enumerate(rows):
                        size = row["size"]
                        created = row["created_at"].strftime("%d.%m.%Y %H:%M" if self.language == "ru" else "%m/%d/%Y %H:%M")
                        status = self.text(row["status"], "Created" if row["status"] == "Создана" else row["status"])
                        for j, value in enumerate((created, row["path"], f"{size / 1024:.1f} KB", status)): table.setItem(i, j, QTableWidgetItem(str(value)))
                        table.item(i, 0).setData(Qt.ItemDataRole.UserRole, row["id"])
                        table.item(i, 1).setToolTip(str(row["path"]))
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            def confirmed(message):
                dialog = AdminConfirmDialog(self.text("Подтверждение", "Confirmation"), message,
                    language=self.language, colors=self.colors,
                    font_size=self.settings.get("font_size", "normal"), parent=self)
                return dialog.exec() == QDialog.DialogCode.Accepted
            def make_backup():
                if not confirmed(self.text("Создать резервную копию?", "Create backup?")): return
                try: create_backup(self.user["id"]); load_backups(); self.show_info(self.text("Готово", "Done"), self.text("Резервная копия создана", "Backup created"))
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            def remove_backup():
                if not confirmed(self.text("Удалить выбранную резервную копию?", "Delete selected backup?")): return
                row = table.currentRow()
                if row < 0: return
                try: delete_backup(self.user["id"], table.item(row, 0).data(Qt.ItemDataRole.UserRole)); load_backups()
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            def restore_selected():
                if not confirmed(self.text("Заменить текущие данные выбранной копией?", "Replace current data with the selected backup?")): return
                row = table.currentRow()
                if row < 0: return
                try: restore_backup(self.user["id"], table.item(row, 0).data(Qt.ItemDataRole.UserRole)); load_backups(); self.show_info(self.text("Готово", "Done"), self.text("Данные восстановлены", "Data restored"))
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            create.clicked.connect(make_backup); restore.clicked.connect(restore_selected); remove.clicked.connect(remove_backup); load_backups()
            return page

        else:
            title.setText(
                self.text("Административная статистика", "Administrative statistics")
            )
            stats = QLabel(); stats.setWordWrap(True); from_date = QDateEdit(QDate.currentDate().addMonths(-1)); to_date = QDateEdit(QDate.currentDate()); from_date.setCalendarPopup(True); to_date.setCalendarPopup(True); periods = QHBoxLayout(); periods.addWidget(QLabel(self.text("С:", "From:"))); periods.addWidget(from_date); periods.addWidget(QLabel(self.text("По:", "To:"))); periods.addWidget(to_date); layout.addWidget(title); layout.addLayout(periods); layout.addWidget(stats)
            from views.statistics_page import MonthlyChartWidget
            from services.statistics_service import get_statistics
            chart = MonthlyChartWidget(self.text("Динамика оплат", "Payment trends"), "", is_money=True, language=self.language, colors=self.colors, scale=self.scale)
            layout.addWidget(chart)
            projects_chart = MonthlyChartWidget(self.text("Динамика проектов", "Project trends"), "", is_money=False, language=self.language, colors=self.colors, scale=self.scale)
            layout.addWidget(projects_chart)
            actions_chart = MonthlyChartWidget(self.text("Динамика действий", "Action trends"), "", is_money=False, language=self.language, colors=self.colors, scale=self.scale)
            layout.addWidget(actions_chart)
            def load_stats():
                try:
                    require_permission(self.user, "statistics.read")
                    with Session(engine) as session:
                        from datetime import datetime, time
                        start, end = from_date.date().toPython(), to_date.date().toPython()
                        values = (session.query(User).count(), session.query(Client).count(), session.query(Project).filter(Project.created_at >= start, Project.created_at <= end).count(), session.query(Appointment).filter(Appointment.appointment_date >= datetime.combine(start, time.min), Appointment.appointment_date <= datetime.combine(end, time.max)).count(), session.query(Payment).filter(Payment.payment_date >= datetime.combine(start, time.min), Payment.payment_date <= datetime.combine(end, time.max)).count(), session.query(Payment.amount).filter(Payment.payment_date >= datetime.combine(start, time.min), Payment.payment_date <= datetime.combine(end, time.max)).all())
                        from models.audit_log import AuditLog
                        active_users = session.query(User).filter(User.is_active == True).count()
                        actions = session.query(AuditLog).filter(AuditLog.created_at >= datetime.combine(start, time.min), AuditLog.created_at <= datetime.combine(end, time.max)).count()
                        action_rows = session.query(AuditLog.created_at).filter(AuditLog.created_at >= datetime.combine(start, time.min), AuditLog.created_at <= datetime.combine(end, time.max)).all()
                    trend = get_statistics(start, end); chart.set_data(trend["monthly_income"]); projects_chart.set_data(trend["monthly_projects"])
                    buckets = {item["month"]: 0 for item in trend["monthly_projects"]}
                    for (stamp,) in action_rows:
                        month_key = f"{['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'][stamp.month - 1]} {stamp.year}"
                        key = str(stamp.year) if str(stamp.year) in buckets else month_key
                        if key in buckets: buckets[key] += 1
                    actions_chart.set_data([{"month": key, "value": value} for key, value in buckets.items()])
                    total = sum(float(v[0]) for v in values[5])
                    stats.setText(self.text(f"Пользователей: {values[0]}\nКлиентов: {values[1]}\nПроектов: {values[2]}\nЗаписей: {values[3]}\nПлатежей: {values[4]}\nСумма оплат: {total:.2f}", f"Users: {values[0]}\nClients: {values[1]}\nProjects: {values[2]}\nAppointments: {values[3]}\nPayments: {values[4]}\nPayments total: {total:.2f}"))
                    stats.setText(stats.text() + self.text(f"\nАктивных пользователей: {active_users}\nДействий: {actions}", f"\nActive users: {active_users}\nActions: {actions}"))
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            refresh = QPushButton(self.text("Обновить", "Refresh")); refresh.clicked.connect(load_stats); layout.addWidget(refresh); load_stats()
            return page

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addStretch()

        return page


    def create_roles_page(self):
        page, layout = self.create_scrolled_page()
        layout.setAlignment(Qt.AlignTop)
        title = QLabel(self.text("Роли и права", "Roles and permissions")); title.setStyleSheet(f"font-size: {self.scale['title']}px; font-weight: bold;"); layout.addWidget(title)
        role_combo = QComboBox(); role_name = QLineEdit(); role_name.setPlaceholderText(self.text("Название роли", "Role name")); role_desc = QLineEdit(); role_desc.setPlaceholderText(self.text("Описание", "Description")); layout.addWidget(role_combo); layout.addWidget(role_name); layout.addWidget(role_desc)
        checks = {}
        labels = {"clients.read": ("Просмотр клиентов", "View clients"), "clients.write": ("Изменение клиентов", "Edit clients"), "appointments.read": ("Просмотр записей", "View appointments"), "appointments.write": ("Изменение записей", "Edit appointments"), "projects.read": ("Просмотр проектов", "View projects"), "projects.write": ("Изменение проектов", "Edit projects"), "sessions.write": ("Управление сеансами", "Manage sessions"), "media.write": ("Файлы эскизов и фото", "Sketches and photos"), "payments.write": ("Управление оплатами", "Manage payments"), "statistics.read": ("Статистика", "Statistics"), "settings.write": ("Настройки", "Settings"), "users.manage": ("Пользователи", "Users"), "roles.manage": ("Роли и права", "Roles and permissions"), "audit.read": ("Журнал действий", "Audit log"), "backups.manage": ("Резервное копирование", "Backups")}
        grid = QGridLayout()
        grid.setHorizontalSpacing(25); grid.setVerticalSpacing(12)
        for index, permission in enumerate(sorted(PERMISSIONS)):
            ru, en = labels.get(permission, (permission, permission)); check = QCheckBox(ru if self.language == "ru" else en); check.setToolTip(permission); checks[permission] = check; grid.addWidget(check, index // 2, index % 2)
        layout.addLayout(grid); actions = QHBoxLayout(); save = QPushButton(self.text("Сохранить роль", "Save role")); create = QPushButton(self.text("Создать роль", "Create role")); remove = QPushButton(self.text("Удалить роль", "Delete role")); back = QPushButton(self.text("Назад", "Back")); actions.addWidget(save); actions.addWidget(create); actions.addWidget(remove); actions.addWidget(back); layout.addLayout(actions)
        def load_roles():
            role_combo.clear()
            with Session(engine) as session:
                for role in session.scalars(select(Role).order_by(Role.name)).all(): role_combo.addItem(role.name, role.id)
            if role_combo.currentData() is not None:
                with Session(engine) as session:
                    role = session.get(Role, role_combo.currentData()); role_name.setText(role.name); role_desc.setText(role.description or "")
            load_permissions()
        def load_permissions():
            if role_combo.currentData() is None: return
            with Session(engine) as session:
                selected_role = session.get(Role, role_combo.currentData())
                role_name.setText(selected_role.name)
                role_desc.setText(selected_role.description or "")
            allowed = role_permissions(role_combo.currentData())
            for name, check in checks.items(): check.setChecked(name in allowed)
        def save_permissions():
            try:
                require_permission(self.user, "roles.manage")
                if not role_name.text().strip(): raise ValueError(self.text("Введите название роли", "Enter role name"))
                with Session(engine) as session:
                    role = session.get(Role, role_combo.currentData())
                    if role.name in {"Мастер", "Администратор"} and role.name != role_name.text().strip(): raise ValueError(self.text("Встроенную роль нельзя переименовать", "Built-in roles cannot be renamed"))
                    role.name = role_name.text().strip(); role.description = role_desc.text().strip() or None; session.commit()
                set_role_permissions(role_combo.currentData(), {name for name, check in checks.items() if check.isChecked()})
                load_roles()
                self.show_info(self.text("Готово", "Done"), self.text("Права роли сохранены", "Permissions saved"))
            except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
        def create_role():
            try:
                require_permission(self.user, "roles.manage")
                with Session(engine) as session:
                    if not role_name.text().strip(): raise ValueError(self.text("Введите название роли", "Enter role name"))
                    session.add(Role(name=role_name.text().strip(), description=role_desc.text().strip() or None)); session.commit()
                load_roles()
            except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
        def remove_role():
            try:
                require_permission(self.user, "roles.manage")
                confirm = AdminConfirmDialog(self.text("Удаление роли", "Delete role"), self.text("Удалить выбранную роль?", "Delete selected role?"), language=self.language, colors=self.colors, font_size=self.settings.get("font_size", "normal"), parent=self)
                if confirm.exec() != QDialog.DialogCode.Accepted: return
                delete_role(role_combo.currentData()); load_roles()
            except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
        role_combo.currentIndexChanged.connect(load_permissions); save.clicked.connect(save_permissions); create.clicked.connect(create_role); remove.clicked.connect(remove_role); back.clicked.connect(lambda: self.navigate("Главная")); load_roles()
        return page
