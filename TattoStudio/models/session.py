from datetime import datetime

from sqlalchemy import ForeignKey, DateTime, Numeric, Text, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class TattooSession(Base):
    __tablename__ = "tattoo_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"), nullable=False
    )

    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id")
    )

    # Номер и статус позволяют вести несколько этапов одного проекта.
    # Поля допускают NULL для совместимости с уже созданными БД.
    session_number: Mapped[int | None] = mapped_column(default=None)

    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="Запланирован"
    )

    session_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False
    )

    duration_minutes: Mapped[int | None]

    price: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    notes: Mapped[str | None] = mapped_column(Text)

    project = relationship("Project")
    appointment = relationship("Appointment")
