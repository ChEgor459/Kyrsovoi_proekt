from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Backup(Base):
    __tablename__ = "backups"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id")
    )

    file_path: Mapped[str] = mapped_column(
        String(500), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )

    status: Mapped[str] = mapped_column(
        String(50), default="Создана"
    )

    user = relationship("User")