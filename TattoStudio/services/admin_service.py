"""Administrative actions and full PostgreSQL backups with project images."""
from datetime import datetime
from datetime import date
import json
import shutil
from pathlib import Path

from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session

from database.connection import engine
from database.base import Base
from models.audit_log import AuditLog
from models.backup import Backup
from models.client import Client
from models.user import User
from services.storage_service import data_directory

BACKUP_DIR = data_directory() / "backups"
SNAPSHOT_TABLES = {"roles", "users", "clients", "projects", "appointments", "tattoo_sessions", "sketches", "photos", "payments", "audit_logs"}


def log_action(user_id, action, description=""):
    with Session(engine) as session:
        session.add(AuditLog(user_id=user_id, action=action, description=description))
        session.commit()


def list_logs(limit=500, user_id=None, action=None, date_from=None, date_to=None):
    from services.security_context import require_current_permission
    require_current_permission("audit.read")
    with Session(engine) as session:
        query = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        if user_id: query = query.where(AuditLog.user_id == user_id)
        if action: query = query.where(AuditLog.action == action)
        if date_from: query = query.where(AuditLog.created_at >= date_from)
        if date_to: query = query.where(AuditLog.created_at <= date_to)
        rows = session.scalars(query).all()
        return [{"id": r.id, "created_at": r.created_at, "user": r.user.full_name if r.user else "—", "action": r.action, "description": r.description or ""} for r in rows]


def _tables():
    import init_db  # Register the entire schema.
    available = set(inspect(engine).get_table_names())
    return [table for table in Base.metadata.sorted_tables
            if table.name != "backups" and table.name in available]


def _require_backup_access():
    from services.security_context import require_current_permission
    require_current_permission("backups.manage")


def _run_postgres_tool(tool, *options):
    import os
    import subprocess
    executable = shutil.which(tool)
    if not executable:
        candidates = list((Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "PostgreSQL").glob(f"*/bin/{tool}.exe"))
        if candidates:
            executable = str(max(candidates, key=lambda p: int(p.parent.parent.name.split(".")[0])))
    if not executable:
        raise FileNotFoundError(f"Не найдена утилита PostgreSQL {tool}")
    url = engine.url
    environment = dict(os.environ, PGPASSWORD=url.password or "", PGCONNECT_TIMEOUT="5")
    result = subprocess.run([executable, "--host", url.host or "localhost", "--port", str(url.port or 5432),
                             "--username", url.username or "postgres", "--dbname", url.database, *options],
                            env=environment, capture_output=True, text=True, encoding="utf-8", errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"Ошибка {tool}")


def create_backup(user_id):
    _require_backup_access()
    from decimal import Decimal
    from uuid import uuid4
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    path = BACKUP_DIR / f"tattoo_backup_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}.dump"
    media_dir = path.with_suffix("")
    media_dir.mkdir()
    tables = {}
    with engine.begin() as conn:
        for table in _tables():
            if table.name in {"sketches", "photos"}:
                tables[table.name] = [dict(row) for row in conn.execute(table.select()).mappings()]
    for table_name in ("sketches", "photos"):
        for row in tables.get(table_name, []):
            source = Path(row["file_path"])
            if not source.is_file():
                raise FileNotFoundError(f"Файл проекта не найден: {source}")
            shutil.copy2(source, media_dir / f"{table_name}_{row['id']}{source.suffix}")
    (media_dir / "media.json").write_text(json.dumps(tables, default=str, ensure_ascii=False), encoding="utf-8")
    try:
        _run_postgres_tool("pg_dump", "--format=custom", "--file", str(path))
    except Exception:
        path.unlink(missing_ok=True)
        shutil.rmtree(media_dir)
        raise
    with Session(engine) as session:
        session.add(Backup(user_id=user_id, file_path=str(path), status="Создана"))
        session.commit()
    log_action(user_id, "backup_create", path.name)
    return path


def list_backups():
    from services.security_context import require_current_permission
    require_current_permission("backups.manage")
    with Session(engine) as session:
        rows = session.scalars(select(Backup).order_by(Backup.created_at.desc())).all()
        return [{"id": r.id, "path": r.file_path, "created_at": r.created_at, "status": r.status,
                 "size": Path(r.file_path).stat().st_size + sum(p.stat().st_size for p in Path(r.file_path).with_suffix("").glob("*") if p.is_file()) if Path(r.file_path).exists() else 0} for r in rows]


def delete_backup(user_id, backup_id):
    _require_backup_access()
    with Session(engine) as session:
        row = session.get(Backup, backup_id)
        if not row: return False
        path = Path(row.file_path).resolve()
        if path.parent != BACKUP_DIR.resolve(): raise ValueError("Недопустимый путь резервной копии")
        path.unlink(missing_ok=True)
        media_dir = path.with_suffix("")
        if media_dir.is_dir(): shutil.rmtree(media_dir)
        session.delete(row)
        session.commit()
    log_action(user_id, "backup_delete", str(backup_id))
    return True


def _client_owners(session):
    return session.execute(select(Client.id, Client.full_name, Client.phone, User.id, User.username)
                           .join(User, Client.master_id == User.id)).all()


def _restore_owners(conn, owners):
    # Older snapshots lack master_id. Never guess based on a reused numeric ID.
    for cid, name, phone, uid, login in owners:
        same_user = select(User.id).where(User.id == uid, User.username == login).exists()
        conn.execute(Client.__table__.update().where(
            Client.id == cid, Client.full_name == name, Client.phone == phone,
            Client.master_id.is_(None), same_user).values(master_id=uid))


def _restore_json_backup(user_id, backup_id):
    _require_backup_access()
    from decimal import Decimal
    from sqlalchemy import Date, DateTime, Numeric, update
    from uuid import uuid4
    with Session(engine) as session:
        backup = session.get(Backup, backup_id)
        if not backup: raise FileNotFoundError("Резервная копия не найдена")
        path = Path(backup.file_path).resolve()
    if path.parent != BACKUP_DIR.resolve(): raise ValueError("Недопустимый путь резервной копии")
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = _tables()
    if set(payload) != {t.name for t in tables}:
        raise ValueError("Резервная копия содержит неполную или несовместимую схему")
    if not any(r["id"] == user_id for r in payload["users"]):
        raise ValueError("Текущая учетная запись отсутствует в копии")
    legacy = any("master_id" not in row for row in payload["clients"])
    for row in payload["clients"]:
        row.setdefault("master_id", None)
    for table in tables:
        rows = payload[table.name]
        if not isinstance(rows, list): raise ValueError("Некорректный формат копии")
        for row in rows:
            if set(row) != set(table.columns.keys()): raise ValueError("Несовместимые поля копии")
            for column in table.columns:
                value = row[column.name]
                if value is None: continue
                if isinstance(column.type, DateTime): row[column.name] = datetime.fromisoformat(value)
                elif isinstance(column.type, Date): row[column.name] = date.fromisoformat(value)
                elif isinstance(column.type, Numeric): row[column.name] = Decimal(str(value))
    restored_dir = BACKUP_DIR.parent / "restored" / uuid4().hex
    for table_name in ("sketches", "photos"):
        for row in payload.get(table_name, []):
            suffix = Path(row["file_path"]).suffix
            source = path.with_suffix("") / f"{table_name}_{row['id']}{suffix}"
            if not source.is_file(): raise FileNotFoundError("В копии отсутствуют файлы проекта")
            restored_dir.mkdir(parents=True, exist_ok=True)
            target = restored_dir / source.name
            shutil.copy2(source, target)
            row["file_path"] = str(target)
    with engine.begin() as conn:
        owners = _client_owners(conn) if legacy else []
        conn.execute(Backup.__table__.update().values(user_id=None))
        for table in reversed(tables): conn.execute(table.delete())
        for table in tables:
            if payload[table.name]: conn.execute(table.insert(), payload[table.name])
            if engine.dialect.name == "postgresql" and "id" in table.c:
                conn.execute(text("SELECT setval(pg_get_serial_sequence(:name, 'id'), COALESCE((SELECT MAX(id) FROM " + table.name + "), 1), EXISTS(SELECT 1 FROM " + table.name + "))"), {"name": table.name})
        _restore_owners(conn, owners)
    log_action(user_id, "backup_restore", str(backup_id))


def restore_backup(user_id, backup_id):
    _require_backup_access()
    from uuid import uuid4
    with Session(engine) as session:
        backup = session.get(Backup, backup_id)
        if not backup: raise FileNotFoundError("Резервная копия не найдена")
        path = Path(backup.file_path).resolve()
        owners = _client_owners(session)
        registry = [dict(row) for row in session.execute(Backup.__table__.select()).mappings()]
    if path.parent != BACKUP_DIR.resolve(): raise ValueError("Недопустимый путь резервной копии")
    if path.suffix == ".json":
        return _restore_json_backup(user_id, backup_id)
    if path.suffix != ".dump" or not path.is_file():
        raise FileNotFoundError("Резервная копия не найдена")
    manifest = json.loads((path.with_suffix("") / "media.json").read_text(encoding="utf-8"))
    restored = BACKUP_DIR.parent / "restored" / uuid4().hex
    image_updates = []
    for table_name in ("sketches", "photos"):
        for item in manifest.get(table_name, []):
            filename = f"{table_name}_{item['id']}{Path(item['file_path']).suffix}"
            source = path.with_suffix("") / filename
            if not source.is_file(): raise FileNotFoundError("В копии отсутствует изображение проекта")
            restored.mkdir(parents=True, exist_ok=True)
            destination = restored / filename
            shutil.copy2(source, destination)
            image_updates.append((table_name, item["id"], str(destination)))
    from database.migrate import migrate
    engine.dispose()
    # Old dumps drop users before clients and do not know about the new FK.
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE clients DROP CONSTRAINT IF EXISTS clients_master_id_fkey"))
    try:
        _run_postgres_tool("pg_restore", "--clean", "--if-exists", "--single-transaction", str(path))
    finally:
        migrate()
    with engine.begin() as connection:
        if connection.scalar(select(Client.id).where(Client.master_id.is_(None)).limit(1)):
            _restore_owners(connection, owners)
        for table_name, identifier, filename in image_updates:
            table = Base.metadata.tables[table_name]
            connection.execute(table.update().where(table.c.id == identifier).values(file_path=filename))
        existing = set(connection.execute(select(Backup.file_path)).scalars())
        for row in registry:
            if row["file_path"] not in existing and Path(row["file_path"]).is_file():
                row.pop("id", None); row["user_id"] = None
                connection.execute(Backup.__table__.insert().values(**row))
                existing.add(row["file_path"])
        actor = connection.scalar(select(User.id).where(User.id == user_id))
    log_action(actor, "backup_restore", str(backup_id))
