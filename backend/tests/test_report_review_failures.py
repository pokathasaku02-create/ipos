# backend/tests/test_report_review_failures.py
"""Rollback-protected failure tests for supervisor report review."""

import uuid

from fastapi import HTTPException, Request
from sqlalchemy import event, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.db.session import engine
from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.services.report_review_service import review_operational_report


EXPECTED_DB = "ipos_report_case_automated_test_20261208"
OFFICER_ACCOUNT_ID = 1
SUPERVISOR_ACCOUNT_ID = 3

request = Request({
    "type": "http",
    "http_version": "1.1",
    "method": "POST",
    "scheme": "http",
    "path": "/reports/test/review",
    "raw_path": b"/reports/test/review",
    "query_string": b"",
    "headers": [],
    "client": ("127.0.0.1", 12345),
    "server": ("testserver", 80),
})


def verify_outer_rollback(reference, report_id):
    """Verify that temporary test records were removed by outer rollback."""
    assert engine.url.database == EXPECTED_DB, (
        f"Refusing verification against unexpected database: "
        f"{engine.url.database}"
    )

    with engine.connect() as connection:
        actual_db = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()

        assert actual_db == EXPECTED_DB, (
            f"Connected to unexpected database: {actual_db}"
        )

        report_count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM operational_report
                WHERE report_reference = :reference
            """),
            {"reference": reference},
        ).scalar_one()

        audit_count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM audit_log
                WHERE entity_type = 'OPERATIONAL_REPORT'
                  AND entity_id = :entity_id
                  AND action = 'OPERATIONAL_REPORT_REVIEW_STARTED'
            """),
            {"entity_id": str(report_id)},
        ).scalar_one()

    assert report_count == 0, "Temporary report remained after rollback"
    assert audit_count == 0, "Review audit event remained after rollback"


def insert_report(connection, initial_status):
    """Insert a synthetic report inside the test's outer transaction."""
    reference = f"IPOS-RVF-{uuid.uuid4().hex[:18].upper()}"

    result = connection.execute(
        text("""
            INSERT INTO operational_report (
                report_reference,
                source_type,
                submitted_by_account_id,
                report_title,
                description,
                station_id,
                status
            )
            VALUES (
                :reference,
                'OFFICER',
                :submitter,
                'Temporary review failure test',
                'Synthetic report for rollback-protected failure testing.',
                NULL,
                :status
            )
        """),
        {
            "reference": reference,
            "submitter": OFFICER_ACCOUNT_ID,
            "status": initial_status,
        },
    )

    return reference, result.lastrowid


def open_test_transaction():
    """Open a connection and outer transaction only for the expected test DB."""
    if engine.url.database != EXPECTED_DB:
        raise RuntimeError(
            f"Refusing to run against unexpected database: "
            f"{engine.url.database}"
        )

    connection = engine.connect()
    outer = connection.begin()

    try:
        actual_db = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()

        if actual_db != EXPECTED_DB:
            raise RuntimeError(
                f"Refusing to run against unexpected database: {actual_db}"
            )

        return connection, outer

    except Exception:
        if outer.is_active:
            outer.rollback()
        connection.close()
        raise


def test_invalid_status_is_rejected():
    connection, outer = open_test_transaction()
    db = None
    reference = None
    report_id = None

    try:
        # Setup is inside the cleanup-protected block.
        reference, report_id = insert_report(connection, "ASSIGNED")

        db = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
        )

        try:
            review_operational_report(
                db=db,
                report_id=report_id,
                reviewed_by_account_id=SUPERVISOR_ACCOUNT_ID,
                request=request,
            )
            raise AssertionError(
                "An ASSIGNED report was unexpectedly reviewed"
            )

        except HTTPException as exc:
            assert exc.status_code == 409, (
                f"Expected HTTP 409, received {exc.status_code}"
            )

        db.expire_all()
        report = db.get(OperationalReport, report_id)

        assert report is not None
        assert report.status == "ASSIGNED"

        audit_events = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_REVIEW_STARTED",
            )
        ).scalars().all()

        assert audit_events == []

        print("PASS: ASSIGNED report rejected with HTTP 409")
        print("PASS: report status remained ASSIGNED")
        print("PASS: no review audit event was created")

    finally:
        if db is not None:
            db.close()

        if outer.is_active:
            outer.rollback()

        connection.close()

    if reference is not None and report_id is not None:
        verify_outer_rollback(reference, report_id)
        print("PASS: invalid-state test records absent after rollback")


def test_audit_failure_rolls_back_review():
    connection, outer = open_test_transaction()
    db = None
    reference = None
    report_id = None
    listener_installed = False

    def reject_audit_insert(session, flush_context, instances):
        if any(isinstance(item, AuditLog) for item in session.new):
            raise SQLAlchemyError(
                "Simulated review audit insertion failure"
            )

    try:
        # Setup is inside the cleanup-protected block.
        reference, report_id = insert_report(
            connection,
            "PENDING_TRIAGE",
        )

        db = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
        )

        event.listen(Session, "before_flush", reject_audit_insert)
        listener_installed = True

        try:
            review_operational_report(
                db=db,
                report_id=report_id,
                reviewed_by_account_id=SUPERVISOR_ACCOUNT_ID,
                request=request,
            )
            raise AssertionError("Review unexpectedly succeeded")

        except HTTPException as exc:
            assert exc.status_code == 500, (
                f"Expected HTTP 500, received {exc.status_code}"
            )

        db.expire_all()
        report = db.get(OperationalReport, report_id)

        assert report is not None
        assert report.status == "PENDING_TRIAGE"
        assert report.station_id is None

        audit_events = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_REVIEW_STARTED",
            )
        ).scalars().all()

        assert audit_events == []

        print("PASS: simulated audit failure returned HTTP 500")
        print("PASS: report status remained PENDING_TRIAGE")
        print("PASS: report remained unassigned")
        print("PASS: no review audit event was committed")

    finally:
        if listener_installed:
            event.remove(Session, "before_flush", reject_audit_insert)

        if db is not None:
            db.close()

        if outer.is_active:
            outer.rollback()

        connection.close()

    if reference is not None and report_id is not None:
        verify_outer_rollback(reference, report_id)
        print("PASS: audit-failure test records absent after rollback")


if __name__ == "__main__":
    print("DATABASE:", engine.url.database)

    test_invalid_status_is_rejected()
    test_audit_failure_rolls_back_review()

    print("REPORT REVIEW FAILURE TESTS: PASS")
