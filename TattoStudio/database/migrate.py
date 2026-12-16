"""Additive migrations; existing business data is retained."""
from sqlalchemy import inspect, text
from database.connection import engine


def migrate():
    import init_db
    init_db.Base.metadata.create_all(engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE tattoo_sessions ADD COLUMN IF NOT EXISTS session_number INTEGER"))
            conn.execute(text("ALTER TABLE tattoo_sessions ADD COLUMN IF NOT EXISTS status VARCHAR(50) NOT NULL DEFAULT 'Запланирован'"))
            conn.execute(text("""WITH numbered AS (
                SELECT id, row_number() OVER (PARTITION BY project_id ORDER BY session_date, id) AS num
                FROM tattoo_sessions
            ) UPDATE tattoo_sessions SET session_number = numbered.num FROM numbered
              WHERE tattoo_sessions.id = numbered.id AND session_number IS NULL"""))
            # Existing clients have no historical creation date. Keep these
            # values NULL; only newly created clients receive datetime.now.
            conn.execute(text("ALTER TABLE clients ADD COLUMN IF NOT EXISTS master_id INTEGER REFERENCES users(id) ON DELETE RESTRICT"))
            if not any(fk["constrained_columns"] == ["master_id"] for fk in inspect(conn).get_foreign_keys("clients")):
                conn.execute(text("ALTER TABLE clients ADD FOREIGN KEY (master_id) REFERENCES users(id) ON DELETE RESTRICT"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_clients_master_id ON clients(master_id)"))
            conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_clients_master_phone ON clients(master_id, phone)"))
            conn.execute(text("ALTER TABLE clients DROP CONSTRAINT IF EXISTS clients_phone_key"))
            conn.execute(text("ALTER TABLE clients ADD COLUMN IF NOT EXISTS created_at TIMESTAMP"))
            conn.execute(text("ALTER TABLE clients ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP"))


if __name__ == "__main__":
    migrate()
    print("Database schema updated")
