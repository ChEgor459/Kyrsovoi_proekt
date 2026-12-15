from datetime import date

from sqlalchemy import String, Text, ForeignKey, Numeric, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)

    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id"), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    description: Mapped[str | None] = mapped_column(Text)

    tattoo_location: Mapped[str | None] = mapped_column(
        String(150)
    )

    tattoo_size: Mapped[str | None] = mapped_column(
        String(100)
    )

    total_price: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50), default="Новый"
    )

    created_at: Mapped[date] = mapped_column(
        Date, default=date.today
    )

    client = relationship("Client")