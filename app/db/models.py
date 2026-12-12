import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func
)

from sqlalchemy.dialects.postgresql import (
    UUID,
    JSONB
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column
)


class Base(DeclarativeBase):
    pass


class RepairTask(Base):

    __tablename__ = "repair_tasks"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'queued', "
            "'running', 'awaiting_human_review', "
            "'failed')",
            name="valid_repair_status"
        ),
        CheckConstraint(
            "attempts >= 0",
            name="nonnegative_attempts"
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    issue: Mapped[str] = mapped_column(Text)

    payload: Mapped[dict] = mapped_column(
        JSONB,
        default=dict
    )

    status: Mapped[str] = mapped_column(
        String(32),
        default="pending",
        index=True
    )

    attempts: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    result: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


class TaskEvent(Base):

    __tablename__ = "task_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "repair_tasks.id",
            ondelete="CASCADE"
        ),
        index=True
    )

    from_status: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True
    )

    to_status: Mapped[str] = mapped_column(
        String(32)
    )

    message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
