from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    title: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    remind_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    completed: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    notified: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    recurrence: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        default=None
    )
    recurrence_day: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None
    )
class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    content: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    memory_type: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="fact"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now
    )