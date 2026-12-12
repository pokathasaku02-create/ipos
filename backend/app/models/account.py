# backend/app/models/account.py

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    text,
)

from sqlalchemy.dialects.mysql import INTEGER, TINYINT, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class Account(Base):

    __tablename__ = "account"

    __table_args__ = (
        UniqueConstraint("person_id", name="uq_account_person"),
        UniqueConstraint("email", name="uq_account_email"),
        Index("ix_account_role", "role_id"),
    )

    account_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        primary_key=True,
        autoincrement=True,
    )

    person_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey(
            "person.person_id",
            name="fk_account_person",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    )

    role_id: Mapped[int] = mapped_column(
        TINYINT(unsigned=True),
        ForeignKey(
            "role.role_id",
            name="fk_account_role",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("1"),
    )

    must_change_password: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("0"),
    )

    failed_attempts: Mapped[int] = mapped_column(
        TINYINT(unsigned=True),
        nullable=False,
        server_default=text("0"),
    )

    locked_until: Mapped[DateTime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    created_at: Mapped[DateTime] = mapped_column(
        TIMESTAMP,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
