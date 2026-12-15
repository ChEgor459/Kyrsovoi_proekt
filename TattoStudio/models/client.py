from datetime import datetime
from sqlalchemy import String, Text, DateTime, text
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)

    full_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    phone: Mapped[str | None] = mapped_column(
        String(30), unique=True
    )

    email: Mapped[str | None] = mapped_column(
        String(150)
    )

    notes: Mapped[str | None] = mapped_column(
        Text
    )

    # Needed for period-based statistics. Legacy rows may remain NULL because
    # their original creation date was never stored.
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, default=datetime.now,
        server_default=text("CURRENT_TIMESTAMP")
    )
