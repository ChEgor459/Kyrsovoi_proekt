from datetime import datetime

from sqlalchemy import ForeignKey, Numeric, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"), nullable=False
    )

    amount: Mapped[float] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    payment_date: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )

    payment_method: Mapped[str] = mapped_column(
        String(50), default="Наличные"
    )

    notes: Mapped[str | None] = mapped_column(Text)

    project = relationship("Project")