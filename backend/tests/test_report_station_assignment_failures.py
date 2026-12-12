"""Rollback-protected failure tests for report station assignment."""

import uuid

from fastapi import HTTPException, Request
from sqlalchemy import event, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.db.session import engine
from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.models.report_station_assignment import ReportStationAssignment
from backend.app.schemas.operational_report import ReportStationAssignmentCreate
from backend.app.services.report_assignment_service import assign_report_to_station


EXPECTED_DB = "ipos_report_case_automated_test_20261208"
OFFICER_ACCOUNT_ID = 1
SUPERVISOR_ACCOUNT_ID = 3

request = Request({
    "type": "http",
    "http_version": "1.1",
    "method": "POST",
    "scheme": "http",
    "path": "/reports/test/station-assignment",
    "raw_path": b"/reports/test/station-assignment",
    "query_string": b"",
    "headers": [],
    "client": ("127.0.0.1", 12345),
    "server": ("testserver", 80),
})


def create_temporary_report(connection):
    reference = f"IPOS-FAIL-{uuid.uuid4().hex[:20].upper()}"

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
                'Temporary assignment failure test',
                'Synthetic report for rollback-protected failure testing.',
                NULL,
                'PENDING_TRIAGE'
            )
        """),
        {
            "reference": reference,
            "submitter": OFFICER_ACCOUNT_ID,
        },
    )

    return reference, result.lastrowid


def verify_rollback(reference, report_id):
    with engine.connect() as connection:
        report_count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM operational_report
                WHERE report_reference = :reference
            """),
            {"reference": reference},
        ).scalar_one()

        assignment_count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM report_station_assignment
                WHERE report_id = :report_id
            """),
            {"report_id": report_id},
        ).scalar_one()

        audit_count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM audit_log
                WHERE entity_type = 'OPERATIONAL_REPORT'
                  AND entity_id = :entity_id
                  AND action = 'OPERATIONAL_REPORT_STATION_ASSIGNED'
            """),
            {"entity_id": str(report_id)},
        ).scalar_one()

    assert report_count == 0, "Temporary report remained after outer rollback"
    assert assignment_count == 0, "Assignment history remained after outer rollback"
    assert audit_count == 0, "Audit event remained after outer rollback"


def test_invalid_station_is_rejected():
    connection = engine.connect()
    outer = connection.begin()
    db = None
    reference = None
    report_id = None

    try:
        assert connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one() == EXPECTED_DB

        reference, report_id = create_temporary_report(connection)

        db = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
        )

        try:
            assign_report_to_station(
                db=db,
                report_id=report_id,
                assignment_data=ReportStationAssignmentCreate(
                    station_id=9999,
                    assignment_reason="Testing rejection of an invalid station",
                ),
                assigned_by_account_id=SUPERVISOR_ACCOUNT_ID,
                request=request,
            )
            raise AssertionError("Invalid station was unexpectedly accepted")

        except HTTPException as exc:
            assert exc.status_code == 404, (
                f"Expected HTTP 404, received {exc.status_code}"
            )

        # The service rollback must preserve the report inserted before
        # its savepoint, without changing its original state.
        db.expire_all()
        report = db.get(OperationalReport, report_id)

        assert report is not None
        assert report.station_id is None
        assert report.status == "PENDING_TRIAGE"

        assignment_count = db.execute(
            select(ReportStationAssignment).where(
                ReportStationAssignment.report_id == report_id
            )
        ).scalars().all()

        audit_count = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_STATION_ASSIGNED",
            )
        ).scalars().all()

        assert assignment_count == []
        assert audit_count == []

        print("PASS: invalid station rejected with HTTP 404")
        print("PASS: report remains PENDING_TRIAGE and unassigned")
        print("PASS: no assignment history was created")
        print("PASS: no audit event was created")

    finally:
        if db is not None:
            db.close()
        if outer.is_active:
            outer.rollback()
        connection.close()

    verify_rollback(reference, report_id)
    print("PASS: invalid-station test records removed by outer rollback")


def test_audit_failure_rolls_back_assignment():
    connection = engine.connect()
    outer = connection.begin()
    db = None
    reference = None
    report_id = None

    def reject_audit_insert(session, flush_context, instances):
        if any(isinstance(item, AuditLog) for item in session.new):
            raise SQLAlchemyError("Simulated audit-log insertion failure")

    event.listen(Session, "before_flush", reject_audit_insert)

    try:
        assert connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one() == EXPECTED_DB

        reference, report_id = create_temporary_report(connection)

        db = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
        )

        try:
            assign_report_to_station(
                db=db,
                report_id=report_id,
                assignment_data=ReportStationAssignmentCreate(
                    station_id=2,
                    assignment_reason="Testing atomic rollback after audit failure",
                ),
                assigned_by_account_id=SUPERVISOR_ACCOUNT_ID,
                request=request,
            )
            raise AssertionError("Assignment unexpectedly succeeded")

        except HTTPException as exc:
            assert exc.status_code == 500, (
                f"Expected HTTP 500, received {exc.status_code}"
            )

        db.expire_all()
        report = db.get(OperationalReport, report_id)

        assert report is not None
        assert report.station_id is None
        assert report.status == "PENDING_TRIAGE"

        assignment_count = db.execute(
            select(ReportStationAssignment).where(
                ReportStationAssignment.report_id == report_id
            )
        ).scalars().all()

        audit_count = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_STATION_ASSIGNED",
            )
        ).scalars().all()

        assert assignment_count == []
        assert audit_count == []

        print("PASS: simulated audit failure returned HTTP 500")
        print("PASS: report station_id remained NULL")
        print("PASS: report status remained PENDING_TRIAGE")
        print("PASS: assignment history was rolled back")
        print("PASS: no audit event was committed")

    finally:
        event.remove(Session, "before_flush", reject_audit_insert)

        if db is not None:
            db.close()
        if outer.is_active:
            outer.rollback()
        connection.close()

    verify_rollback(reference, report_id)
    print("PASS: audit-failure test records removed by outer rollback")


if __name__ == "__main__":
    assert engine.url.database == EXPECTED_DB, (
        f"Refusing to run against unexpected database: {engine.url.database}"
    )

    print("DATABASE:", engine.url.database)
    test_invalid_station_is_rejected()
    test_audit_failure_rolls_back_assignment()
    print("REPORT STATION ASSIGNMENT FAILURE TESTS: PASS")
