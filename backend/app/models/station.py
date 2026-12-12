"""SQLAlchemy mapping for the existing IPOS station table."""

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.dialects.mysql import SMALLINT
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class Station(Base):
    __tablename__ = "station"

    __table_args__ = (
        UniqueConstraint("name", name="uq_station_name"),
    )

    station_id: Mapped[int] = mapped_column(
        SMALLINT(unsigned=True),
        primary_key=True,
        autoincrement=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    district: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )
