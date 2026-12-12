"""SQLAlchemy mapping for explicit officer access to operational reports."""

from datetime import datetime

from sqlalchemy import CheckConstraint, Computed, ForeignKey, Index, text
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, INTEGER
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class ReportAccess(Base):
    __tablename__ = "report_access"

    __table_args__ = (
        Index(
            "uq_report_access_active_officer",
            "report_id",
            "active_officer_account_id",
            unique=True,
        ),
        Index("ix_report_access_officer", "officer_account_id"),
        Index("ix_report_access_grantor", "granted_by_account_id"),
        Index("fk_report_access_revoker", "revoked_by_account_id"),
        CheckConstraint(
            "((revoked_at IS NULL AND revoked_by_account_id IS NULL) OR "
            "(revoked_at IS NOT NULL AND revoked_by_account_id IS NOT NULL))",
            name="chk_report_access_revocation",
        ),
        CheckConstraint(
            "revoked_at IS NULL OR revoked_at >= granted_at",
            name="chk_report_access_revocation_time",
        ),
    )

    report_access_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True
    )
    report_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("operational_report.report_id", name="fk_report_access_report"),
        nullable=False,
    )
    officer_account_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("account.account_id", name="fk_report_access_officer"),
        nullable=False,
    )
    granted_by_account_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("account.account_id", name="fk_report_access_grantor"),
        nullable=False,
    )
    granted_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=3), nullable=False, server_default=text("CURRENT_TIMESTAMP(3)")
    )
    revoked_by_account_id: Mapped[int | None] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("account.account_id", name="fk_report_access_revoker"),
        nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DATETIME(fsp=3), nullable=True
    )
    active_officer_account_id: Mapped[int | None] = mapped_column(
        INTEGER(unsigned=True),
        Computed(
            "CASE WHEN revoked_at IS NULL THEN officer_account_id ELSE NULL END",
            persisted=True,
        ),
        nullable=True,
    )
