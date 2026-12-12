"""
IPOS Operational Report ORM Model.

Maps the existing operational_report MySQL table.
This module does not create or modify database tables.
"""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.mysql import BIGINT, INTEGER, SMALLINT, ENUM, DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class OperationalReport(Base):
    """Represent a citizen-submitted or officer-registered report."""

    __tablename__ = "operational_report"

    __table_args__ = (
        UniqueConstraint(
            "report_reference",
            name="uq_operational_report_reference",
        ),
        Index(
            "ix_operational_report_submitter",
            "submitted_by_account_id",
        ),
        Index(
            "ix_operational_report_station_status",
            "station_id",
            "status",
        ),
        Index(
            "ix_operational_report_created_at",
            "created_at",
        ),
        CheckConstraint(
            "status <> 'REJECTED' OR "
            "(rejection_reason IS NOT NULL "
            "AND CHAR_LENGTH(TRIM(rejection_reason)) > 0)",
            name="chk_operational_report_rejection",
        ),
    )

    report_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True,
    )

    report_reference: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    source_type: Mapped[str] = mapped_column(
        ENUM("CITIZEN", "OFFICER"),
        nullable=False,
    )

    submitted_by_account_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey(
            "account.account_id",
            name="fk_operational_report_submitter",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    )

    report_title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    incident_datetime: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    incident_location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    station_id: Mapped[int | None] = mapped_column(
        SMALLINT(unsigned=True),
        ForeignKey(
            "station.station_id",
            name="fk_operational_report_station",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        ENUM(
            "PENDING_TRIAGE",
            "UNDER_REVIEW",
            "ASSIGNED",
            "CASE_CONVERSION_PENDING",
            "DUPLICATE",
            "REJECTED",
            "CLOSED",
        ),
        nullable=False,
        server_default=text("'PENDING_TRIAGE'"),
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=3),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP(3)"),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=3),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP(3)"),
        server_onupdate=text("CURRENT_TIMESTAMP(3)"),
    )
