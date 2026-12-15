import os
import json
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

config_path = Path(__file__).resolve().parent.parent / "data" / "database.json"
config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
DATABASE_URL = os.environ.get("TATTOO_DATABASE_URL") or URL.create(
    drivername="postgresql+psycopg2",
    username=os.environ.get("PGUSER", config.get("username", "postgres")),
    password=os.environ.get("PGPASSWORD", config.get("password", "")),
    host=os.environ.get("PGHOST", config.get("host", "localhost")),
    port=int(os.environ.get("PGPORT", config.get("port", 5432))),
    database=os.environ.get("PGDATABASE", config.get("database", "tattoo_studio"))
)

engine = create_engine(
    DATABASE_URL, echo=False, pool_pre_ping=True,
    connect_args={"connect_timeout": 3} if str(DATABASE_URL).startswith("postgresql") else {},
)


def test_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT version()"))
            print("Подключение к PostgreSQL успешно!")
            print(result.scalar())

    except Exception as error:
        print("Ошибка подключения к PostgreSQL:")
        print(error)


if __name__ == "__main__":
    test_connection()
