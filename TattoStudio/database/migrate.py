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
            conn.execute(text("ALTER TABLE clients ADD COLUMN IF NOT EXISTS created_at TIMESTAMP"))
            conn.execute(text("ALTER TABLE clients ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP"))


if __name__ == "__main__":
    migrate()
    print("Database schema updated")
