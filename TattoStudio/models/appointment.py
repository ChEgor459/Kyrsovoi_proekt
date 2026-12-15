from datetime import datetime

from sqlalchemy import String, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"), nullable=False
    )

    appointment_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50), default="Запланирована"
    )

    notes: Mapped[str | None] = mapped_column(Text)

    project = relationship("Project")