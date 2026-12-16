from datetime import datetime
from sqlalchemy import String, Text, DateTime, text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Client(Base):
    __tablename__ = "clients"

    __table_args__ = (UniqueConstraint("master_id", "phone", name="uq_clients_master_phone"),)

    master_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    id: Mapped[int] = mapped_column(primary_key=True)

    full_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    phone: Mapped[str | None] = mapped_column(
        String(30)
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
