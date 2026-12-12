"""SQLAlchemy mapping for report station assignment history."""

from datetime import datetime

from sqlalchemy import CheckConstraint, Computed, ForeignKey, Index, text, String, text
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, INTEGER, SMALLINT
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class ReportStationAssignment(Base):
    __tablename__ = "report_station_assignment"

    __table_args__ = (
        Index("uq_report_station_active_assignment", "active_report_id", unique=True),
        Index("ix_report_station_history", "report_id", "assigned_at"),
        Index("ix_report_station_station", "station_id"),
        Index("fk_report_station_assigner", "assigned_by_account_id"),
        Index("fk_report_station_ender", "ended_by_account_id"),
        CheckConstraint(
            "((ended_at IS NULL AND ended_by_account_id IS NULL) OR "
            "(ended_at IS NOT NULL AND ended_by_account_id IS NOT NULL))",
            name="chk_report_station_assignment_end",
        ),
        CheckConstraint(
            "CHAR_LENGTH(TRIM(assignment_reason)) > 0",
            name="chk_report_station_assignment_reason",
        ),
        CheckConstraint(
            "ended_at IS NULL OR ended_at >= assigned_at",
            name="chk_report_station_assignment_time",
        ),
    )

    report_station_assignment_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True
    )
    report_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("operational_report.report_id", name="fk_report_station_report"),
        nullable=False,
    )
    station_id: Mapped[int] = mapped_column(
        SMALLINT(unsigned=True),
        ForeignKey("station.station_id", name="fk_report_station_station"),
        nullable=False,
    )
    assigned_by_account_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("account.account_id", name="fk_report_station_assigner"),
        nullable=False,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=3), nullable=False, server_default=text("CURRENT_TIMESTAMP(3)")
    )
    ended_by_account_id: Mapped[int | None] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("account.account_id", name="fk_report_station_ender"),
        nullable=True,
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DATETIME(fsp=3), nullable=True
    )
    assignment_reason: Mapped[str] = mapped_column(String(500), nullable=False)
    active_report_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        Computed(
            "CASE WHEN ended_at IS NULL THEN report_id ELSE NULL END",
            persisted=True,
        ),
        nullable=True,
    )
