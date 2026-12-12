"""
IPOS Audit Log ORM Model.

Maps the existing append-only audit_log MySQL table.
This module does not create or modify database tables.
"""

from datetime import datetime

from sqlalchemy import ForeignKey, Index, JSON, String, text
from sqlalchemy.dialects.mysql import BIGINT, INTEGER, DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class AuditLog(Base):
    """Represent an immutable application audit event."""

    __tablename__ = "audit_log"

    __table_args__ = (
        Index("ix_audit_time", "occurred_at"),
        Index("ix_audit_actor_time", "actor_id", "occurred_at"),
        Index("ix_audit_entity", "entity_type", "entity_id"),
    )

    audit_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=3),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP(3)"),
    )

    actor_id: Mapped[int | None] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey(
            "account.account_id",
            name="fk_audit_actor",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=True,
    )

    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    entity_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    entity_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    ip_address: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True,
    )

    details: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
