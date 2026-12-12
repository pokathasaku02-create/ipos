"""SQLAlchemy mapping for the existing IPOS officer table."""

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.mysql import ENUM, INTEGER, SMALLINT
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class Officer(Base):
    __tablename__ = "officer"

    __table_args__ = (
        UniqueConstraint("account_id", name="uq_officer_account"),
        UniqueConstraint("service_number", name="uq_officer_service_number"),
        Index("ix_officer_station", "station_id"),
    )

    officer_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        primary_key=True,
        autoincrement=True,
    )
    account_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("account.account_id", name="fk_officer_account"),
        nullable=False,
    )
    station_id: Mapped[int] = mapped_column(
        SMALLINT(unsigned=True),
        ForeignKey("station.station_id", name="fk_officer_station"),
        nullable=False,
    )
    service_number: Mapped[str] = mapped_column(String(30), nullable=False)
    officer_rank: Mapped[str] = mapped_column(String(50), nullable=False)
    specialisation: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="GENERAL"
    )
    duty_status: Mapped[str] = mapped_column(
        ENUM("ON_DUTY", "OFF_DUTY", "ON_LEAVE"),
        nullable=False,
        server_default="ON_DUTY",
    )
