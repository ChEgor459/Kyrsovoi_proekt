from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QDialog, QLineEdit, QCheckBox, QScrollArea, QGridLayout
from widgets.dropdown import DropdownComboBox, CalendarDateEdit
from PySide6.QtCore import Qt, QDate, QLocale, QSignalBlocker
from PySide6.QtWidgets import QSizePolicy
from views.statistics_charts import TrendPlot, format_money
from services.statistics_service import get_admin_statistics
from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import engine
from models.user import User, Role
from services.authorization_service import require_permission, DEFAULTS, role_permissions, set_role_permissions
from services.admin_service import list_logs, list_backups, create_backup, delete_backup, restore_backup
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
        can_open = has_permission(self.user, "projects.read")
        for i, row in enumerate(rows):
            stamp = row["created_at"].strftime("%d.%m.%Y %H:%M") if row["created_at"] else "—"
            label = object_label(row["description"], self.language)
            values = (row["user"], self.action_label(row["action"]), stamp, label) if home else (stamp, row["user"], self.action_label(row["action"]), label)
            for j, value in enumerate(values):
                item = QTableWidgetItem(str(value)); table.setItem(i, j, item)
            item = table.item(i, 3)
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            kind, identifier = parse_target(row["description"])
            if kind in PROJECT_OBJECTS and can_open:
                from PySide6.QtGui import QColor
                item.setForeground(QColor(self.colors["LINK"]))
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


    def back_to_home_button(self):
        back = QPushButton(self.text("Назад", "Back"))
        back.setObjectName("secondaryButton")
        back.clicked.connect(lambda: self.navigate("Главная"))
        return back

    def create_admin_page(self, key):
        if key == "statistics":
            return self.create_statistics_page()
        page, layout = self.create_scrolled_page()

        title = QLabel()
        title.setStyleSheet(f"font-size: {self.scale['title']}px; font-weight: bold;")


        if key == "logs":
            title.setText(self.text("Журнал действий", "Action log"))
            table = QTableWidget(0, 4)
            table.setHorizontalHeaderLabels(["Дата", "Пользователь", "Действие", "Объект"] if self.language == "ru" else ["Date", "User", "Action", "Object"])
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            filters = QHBoxLayout()
            user_filter, action_filter = DropdownComboBox(), DropdownComboBox()
            action_filter.addItem(self.text("Все действия", "All actions"), None)
            for code in ("login", "create", "update", "delete", "backup_create", "backup_restore", "backup_delete"):
                action_filter.addItem(self.action_label(code), code)
            filters.addWidget(user_filter, 1)
            filters.addWidget(action_filter, 1)
            from_date, to_date = CalendarDateEdit(QDate.currentDate().addMonths(-1)), CalendarDateEdit(QDate.currentDate())
            for label, field in ((self.text("С", "From"), from_date), (self.text("По", "To"), to_date)):
                field.setCalendarPopup(True)
                field.setKeyboardTracking(False)
                field.setLocale(QLocale(self.text("ru_RU", "en_US")))
                field.setDisplayFormat(self.text("dd.MM.yyyy", "MM/dd/yyyy"))
                filters.addWidget(QLabel(label))
                filters.addWidget(field)
            layout.addWidget(title)
            layout.addLayout(filters)
            layout.addWidget(table, 1)
            def refresh_logs():
                previous = user_filter.currentData()
                with QSignalBlocker(user_filter), Session(engine) as session:
                    user_filter.clear()
                    user_filter.addItem(self.text("Все пользователи", "All users"), None)
                    for usr in session.scalars(select(User).order_by(User.full_name)):
                        user_filter.addItem(usr.full_name, usr.id)
                    user_filter.setCurrentIndex(max(0, user_filter.findData(previous)))
                load_logs()
            refresh = QPushButton(self.text("Обновить", "Refresh"))
            refresh.setObjectName("actionButton")
            filters.addWidget(refresh)
            def load_logs():
                try:
                    require_permission(self.user, "audit.read")
                    action = action_filter.currentData()
                    start = from_date.date().toPython(); end = to_date.date().toPython()
                    from datetime import datetime, time
                    rows = list_logs(user_id=user_filter.currentData(), action=action, date_from=datetime.combine(start, time.min), date_to=datetime.combine(end, time.max)); table.setRowCount(len(rows))
                    self.fill_log_table(table, rows)
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectRows)
            table.setSelectionMode(QAbstractItemView.SingleSelection)
            table.setShowGrid(False); table.verticalHeader().hide()
            table.cellDoubleClicked.connect(lambda row, column: self.open_log_object(table, row, column))
            from_date.dateChanged.connect(load_logs); to_date.dateChanged.connect(load_logs)
            refresh.clicked.connect(refresh_logs); user_filter.currentIndexChanged.connect(load_logs); action_filter.currentIndexChanged.connect(load_logs)
            layout.addWidget(self.back_to_home_button(), 0, Qt.AlignRight)
            page.refresh_data = refresh_logs
            refresh_logs()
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
            create = QPushButton(self.text("Создать копию", "Create backup"))
            create.setObjectName("actionButton")
            restore = QPushButton(self.text("Восстановить", "Restore"))
            remove = QPushButton(self.text("Удалить", "Delete"))
            header = QHBoxLayout()
            header.addWidget(title, 1)
            header.addWidget(create)
            layout.addLayout(header)
            layout.addWidget(table, 1)
            path = QLineEdit()
            path.setReadOnly(True)
            buttons = QHBoxLayout()
            buttons.addWidget(path, 1)
            buttons.addWidget(restore)
            buttons.addWidget(remove)
            buttons.addWidget(self.back_to_home_button())
            layout.addLayout(buttons)

            def selection_changed():
                rows = table.selectionModel().selectedRows()
                restore.setEnabled(bool(rows))
                remove.setEnabled(bool(rows))
                value = table.item(rows[0].row(), 1).text() if rows else ""
                path.setText(value)
                path.setToolTip(value)
                path.setCursorPosition(len(value))

            table.itemSelectionChanged.connect(selection_changed)
            def load_backups():
                try:
                    require_permission(self.user, "backups.manage")
                    rows = list_backups()
                    table.clearSelection()
                    table.setRowCount(len(rows))
                    path.setPlaceholderText(self.text("Выберите копию, чтобы увидеть путь", "Select a backup to view its path")
                                            if rows else self.text("Копий пока нет", "No backups yet"))
                    selection_changed()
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
                rows = table.selectionModel().selectedRows()
                if not rows: return
                if not confirmed(self.text("Удалить выбранную резервную копию?", "Delete selected backup?")): return
                row = rows[0].row()
                try: delete_backup(self.user["id"], table.item(row, 0).data(Qt.ItemDataRole.UserRole)); load_backups()
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            def restore_selected():
                rows = table.selectionModel().selectedRows()
                if not rows: return
                if not confirmed(self.text("Заменить текущие данные выбранной копией?", "Replace current data with the selected backup?")): return
                row = rows[0].row()
                try: restore_backup(self.user["id"], table.item(row, 0).data(Qt.ItemDataRole.UserRole)); load_backups(); self.show_info(self.text("Готово", "Done"), self.text("Данные восстановлены", "Data restored"))
                except Exception as error: self.show_error(self.text("Ошибка", "Error"), str(error))
            page.refresh_data = load_backups
            create.clicked.connect(make_backup); restore.clicked.connect(restore_selected); remove.clicked.connect(remove_backup); load_backups()
            return page

    def create_statistics_page(self):
        page, layout = self.create_scrolled_page()
        text, c, scale = self.text, self.colors, self.scale
        layout.setSpacing(14)
        title = QLabel(text("Статистика администратора", "Administrator statistics"))
        title.setStyleSheet(f"font-size: {scale['title']}px; font-weight: bold;")
        layout.addWidget(title)

        filters = QHBoxLayout()
        filters.setSpacing(10)
        period = DropdownComboBox()
        period.addItems([text("Сегодня", "Today"), text("Последние 7 дней", "Last 7 days"),
                         text("Последние 30 дней", "Last 30 days"), text("Этот месяц", "This month"),
                         text("Этот год", "This year"), text("Свой период", "Custom range")])
        period.setCurrentIndex(2)
        first, last = CalendarDateEdit(), CalendarDateEdit()
        filters.addWidget(QLabel(text("Период", "Period")))
        filters.addWidget(period)
        for label, field in ((text("С", "From"), first), (text("По", "To"), last)):
            field.setCalendarPopup(True)
            field.setKeyboardTracking(False)
            field.setDisplayFormat(text("dd.MM.yyyy", "MM/dd/yyyy"))
            field.setLocale(QLocale(text("ru_RU", "en_US")))
            filters.addWidget(QLabel(label))
            filters.addWidget(field)
        filters.addStretch()
        refresh = QPushButton(text("Обновить", "Refresh"))
        refresh.setObjectName("actionButton")
        filters.addWidget(refresh)
        layout.addLayout(filters)
        message = QLabel()
        message.setWordWrap(True)
        message.setStyleSheet(f"color: {c['MUTED']}; font-size: {scale['control']}px;")
        layout.addWidget(message)

        cards = QGridLayout()
        cards.setSpacing(12)
        labels = {
            "users": text("Всего пользователей", "Total users"),
            "active": text("Активных пользователей", "Active users"),
            "clients": text("Всего клиентов", "Total clients"),
            "projects": text("Новых проектов", "New projects"),
            "appointments": text("Записей", "Appointments"),
            "income": text("Сумма оплат", "Payments received"),
            "actions": text("Действий", "Actions"),
        }
        numbers = {}
        for i, (key, label) in enumerate(labels.items()):
            card = QFrame()
            card.setObjectName("contentCard")
            inner = QVBoxLayout(card)
            inner.setContentsMargins(15, 11, 15, 11)
            caption = QLabel(label)
            caption.setWordWrap(True)
            caption.setStyleSheet(f"color: {c['MUTED']}; font-size: {scale['control']}px;")
            number = numbers[key] = QLabel("—")
            number.setObjectName("metric_" + key)
            number.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            number.setStyleSheet(f"font-size: {scale['h1']}px; font-weight: bold;")
            inner.addWidget(caption)
            inner.addWidget(number)
            cards.addWidget(card, i // 4, i % 4)
            cards.setColumnStretch(i % 4, 1)
        layout.addLayout(cards)

        charts = QHBoxLayout()
        charts.setSpacing(12)
        plots = []
        mode = DropdownComboBox()
        mode.addItems([text("Проекты", "Projects"), text("Оплаты", "Payments")])
        for i, label in enumerate((text("Действия пользователей", "User activity"),
                                   text("Динамика проектов", "Project trends"))):
            panel = QFrame()
            panel.setObjectName("contentCard")
            box = QVBoxLayout(panel)
            box.setContentsMargins(16, 13, 16, 13)
            header = QHBoxLayout()
            heading = QLabel(label)
            heading.setStyleSheet(f"font-size: {scale['h2']}px; font-weight: bold;")
            heading.setMinimumHeight(36)
            header.addWidget(heading, 1)
            if i:
                header.addWidget(mode)
            box.addLayout(header)
            plot = TrendPlot(c, scale, self.language)
            plots.append(plot)
            box.addWidget(plot, 1)
            charts.addWidget(panel, 1)
        layout.addLayout(charts, 1)
        series = {}
        ticks = []

        def switch_plot():
            money = mode.currentIndex() == 1
            heading.setText(text("Динамика оплат", "Payment trends") if money else text("Динамика проектов", "Project trends"))
            if series:
                plots[1].set_series(ticks, series["income" if money else "projects"], c["GREEN"], money)

        def reload():
            start, end = first.date().toPython(), last.date().toPython()
            if start > end:
                message.setText(text("Начало периода должно быть не позже окончания.", "Start date must not be after end date."))
                for widget in (cards, charts):
                    for i in range(widget.count()):
                        widget.itemAt(i).widget().hide()
                return
            try:
                require_permission(self.user, "statistics.read")
                totals, dates, unit, data = get_admin_statistics(start, end)
            except Exception as error:
                self.show_error(text("Ошибка", "Error"), str(error))
                return
            for widget in (cards, charts):
                for i in range(widget.count()):
                    widget.itemAt(i).widget().show()
            for key, number in numbers.items():
                value = totals[key]
                rendered = format_money(value, self.language) if key == "income" else f"{value:,}".replace(",", " ")
                number.setText(rendered)
                number.setToolTip(rendered)
            series.update(data)
            pattern = {"day": text("%d.%m", "%m/%d"), "month": "%m.%Y", "year": "%Y"}[unit]
            ticks[:] = [day.strftime(pattern) for day in dates]
            plots[0].set_series(ticks, data["actions"], c["BORDER_FOCUS"])
            switch_plot()
            grouping = {"day": text("по дням", "daily"), "month": text("по месяцам", "monthly"),
                        "year": text("по годам", "yearly")}[unit]
            message.setText(text(f"Пользователи и клиенты — на сегодня. Остальные показатели — за период, {grouping}.",
                                 f"Users and clients are current totals. Other metrics cover the selected period, grouped {grouping}."))

        def preset(index):
            if index == 5:
                first.setFocus()
                return
            today = QDate.currentDate()
            starts = [today, today.addDays(-6), today.addDays(-29), QDate(today.year(), today.month(), 1),
                      QDate(today.year(), 1, 1)]
            with QSignalBlocker(first), QSignalBlocker(last):
                first.setDate(starts[index])
                last.setDate(today)
            reload()

        def dates_changed():
            with QSignalBlocker(period):
                period.setCurrentIndex(5)
            reload()

        first.dateChanged.connect(dates_changed)
        last.dateChanged.connect(dates_changed)
        period.currentIndexChanged.connect(preset)
        mode.currentIndexChanged.connect(switch_plot)
        refresh.clicked.connect(reload)
        page.refresh_data = lambda: preset(period.currentIndex()) if period.currentIndex() != 5 else reload()
        preset(period.currentIndex())
        return page


    def create_roles_page(self):
        page, layout = self.create_scrolled_page()
        text = self.text
        header = QHBoxLayout()
        title = QLabel(text("Роли и права", "Roles and permissions"))
        title.setStyleSheet(f"font-size: {self.scale['title']}px; font-weight: bold;")
        add = QPushButton(text("Добавить", "Add"))
        add.setObjectName("actionButton")
        header.addWidget(title, 1)
        header.addWidget(add)
        layout.addLayout(header)
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels([text("Роль", "Role"), text("Доступные функции", "Available functions")])
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.verticalHeader().hide()
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        layout.addWidget(table, 1)
        actions = QHBoxLayout()
        edit = QPushButton(text("Изменить", "Edit"))
        remove = QPushButton(text("Удалить", "Delete"))
        actions.addWidget(edit)
        actions.addWidget(remove)
        actions.addStretch()
        actions.addWidget(self.back_to_home_button())
        layout.addLayout(actions)
        labels = {"clients.read": ("Просмотр клиентов", "View clients"), "clients.write": ("Изменение клиентов", "Edit clients"), "appointments.read": ("Просмотр записей", "View appointments"), "appointments.write": ("Изменение записей", "Edit appointments"), "projects.read": ("Просмотр проектов", "View projects"), "projects.write": ("Изменение проектов", "Edit projects"), "sessions.write": ("Управление сеансами", "Manage sessions"), "media.write": ("Файлы эскизов и фото", "Sketches and photos"), "payments.write": ("Управление оплатами", "Manage payments"), "statistics.read": ("Статистика", "Statistics"), "settings.write": ("Настройки", "Settings"), "users.manage": ("Пользователи", "Users"), "roles.manage": ("Роли и права", "Roles and permissions"), "audit.read": ("Журнал действий", "Audit log"), "backups.manage": ("Резервное копирование", "Backups")}

        def selected():
            rows = table.selectionModel().selectedRows()
            return table.item(rows[0].row(), 0).data(Qt.UserRole) if rows else None

        def update_actions():
            item = selected()
            edit.setEnabled(bool(item))
            remove.setEnabled(bool(item and item[1] not in DEFAULTS))

        def load_roles(focus=None):
            table.clearSelection()
            with Session(engine) as session:
                data = session.execute(select(Role.id, Role.name, Role.description).order_by(Role.name)).all()
            table.setRowCount(len(data))
            for row, (uid, name, desc) in enumerate(data):
                allowed = role_permissions(uid)
                if name == "Мастер":
                    allowed &= DEFAULTS[name]
                role = QTableWidgetItem(name if self.language == "ru" else
                                        {"Мастер":"Master", "Администратор":"Administrator"}.get(name, name))
                role.setData(Qt.UserRole, (uid, name, desc))
                role.setToolTip(desc or name)
                table.setItem(row, 0, role)
                rights = ", ".join(text(*v) for k, v in labels.items() if k in allowed)
                table.setItem(row, 1, QTableWidgetItem(rights or text("Нет прав", "No permissions")))
                if uid == focus:
                    table.selectRow(row)
            table.resizeRowsToContents()
            update_actions()

        def role_dialog(item=None):
            uid, name, description = item or (None, "", "")
            dialog = QDialog(self)
            dialog.setWindowTitle(text("Изменить роль", "Edit role") if uid else text("Добавить роль", "Add role"))
            dialog.setMinimumWidth(620)
            dialog.setStyleSheet(f"QDialog {{background: {self.colors['BG']};}}")
            form = QVBoxLayout(dialog)
            form.setContentsMargins(22, 20, 22, 20)
            form.setSpacing(12)
            role_name, desc = QLineEdit(name), QLineEdit(description or "")
            role_name.setReadOnly(name in DEFAULTS)
            role_name.setMaxLength(50)
            desc.setMaxLength(255)
            form.addWidget(QLabel(text("Название роли", "Role name")))
            form.addWidget(role_name)
            form.addWidget(QLabel(text("Описание", "Description")))
            form.addWidget(desc)
            panel = QFrame()
            panel.setObjectName("contentCard")
            grid = QGridLayout(panel)
            grid.setSpacing(14)
            allowed = role_permissions(uid) if uid else set()
            checks = {}
            for i, (code, pair) in enumerate(labels.items()):
                check = checks[code] = QCheckBox(text(*pair))
                check.setEnabled(name != "Мастер" or code in DEFAULTS["Мастер"])
                check.setChecked(check.isEnabled() and code in allowed)
                grid.addWidget(check, i // 2, i % 2)
            form.addWidget(panel)
            buttons = QHBoxLayout()
            cancel = QPushButton(text("Отмена", "Cancel"))
            cancel.clicked.connect(dialog.reject)
            save = QPushButton(text("Сохранить", "Save"))
            save.setObjectName("actionButton")
            save.setDefault(True)
            buttons.addStretch()
            buttons.addWidget(cancel)
            buttons.addWidget(save)
            form.addLayout(buttons)

            def commit():
                try:
                    require_permission(self.user, "roles.manage")
                    if not role_name.text().strip():
                        role_name.setFocus()
                        raise ValueError(text("Введите название роли", "Enter role name"))
                    permissions = {key for key, check in checks.items() if check.isChecked()}
                    saved = set_role_permissions(uid, permissions, name=role_name.text().strip(),
                                                 description=desc.text().strip() or None)
                except Exception as error:
                    self.show_error(text("Ошибка", "Error"), str(error))
                    return
                dialog.accept()
                load_roles(saved)

            save.clicked.connect(commit)
            dialog.exec()
            dialog.deleteLater()

        def remove_role():
            item = selected()
            if not item:
                return
            try:
                require_permission(self.user, "roles.manage")
                confirm = AdminConfirmDialog(text("Удаление роли", "Delete role"),
                    text("Удалить выбранную роль?", "Delete selected role?"), language=self.language,
                    colors=self.colors, font_size=self.settings.get("font_size", "normal"), parent=self)
                if confirm.exec():
                    delete_role(item[0])
                    load_roles()
            except Exception as error:
                self.show_error(text("Ошибка", "Error"), str(error))

        add.clicked.connect(lambda: role_dialog())
        edit.clicked.connect(lambda: role_dialog(selected()))
        table.cellDoubleClicked.connect(lambda *_: role_dialog(selected()))
        table.itemSelectionChanged.connect(update_actions)
        remove.clicked.connect(remove_role)
        page.refresh_data = load_roles
        load_roles()
        return page
