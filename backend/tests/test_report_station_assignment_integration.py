"""Rollback-protected MySQL integration test for station assignment."""

import uuid

from fastapi import Request
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app.db.session import engine
from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.models.report_station_assignment import ReportStationAssignment
from backend.app.models.station import Station
from backend.app.schemas.operational_report import ReportStationAssignmentCreate
from backend.app.services.report_assignment_service import assign_report_to_station


EXPECTED_DB = "ipos_report_case_automated_test_20261208"
OFFICER_ACCOUNT_ID = 1
SUPERVISOR_ACCOUNT_ID = 3
TARGET_STATION_ID = 2


def run_test():
    assert engine.url.database == EXPECTED_DB, (
        f"Refusing to run against unexpected database: {engine.url.database}"
    )

    connection = engine.connect()
    outer_transaction = connection.begin()
    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
    )

    report_reference = f"IPOS-TEST-{uuid.uuid4().hex[:20].upper()}"
    report_id = None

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

    try:
        actual_db = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()
        assert actual_db == EXPECTED_DB, (
            f"Connection is using unexpected database: {actual_db}"
        )

        station = db.get(Station, TARGET_STATION_ID)
        assert station is not None, (
            f"Expected synthetic station {TARGET_STATION_ID} is missing"
        )

        report = OperationalReport(
            report_reference=report_reference,
            source_type="OFFICER",
            submitted_by_account_id=OFFICER_ACCOUNT_ID,
            report_title="Temporary station assignment integration test",
            description="Synthetic report used only for a rollback-protected test.",
            station_id=None,
            status="PENDING_TRIAGE",
        )
        db.add(report)
        db.flush()
        report_id = report.report_id

        assignment_data = ReportStationAssignmentCreate(
            station_id=TARGET_STATION_ID,
            assignment_reason="Integration test of supervisor station assignment",
        )

        assignment = assign_report_to_station(
            db=db,
            report_id=report_id,
            assignment_data=assignment_data,
            assigned_by_account_id=SUPERVISOR_ACCOUNT_ID,
            request=request,
        )

        # The service commits its savepoint; the outer transaction remains open.
        db.expire_all()

        saved_report = db.get(OperationalReport, report_id)
        assert saved_report is not None
        assert saved_report.station_id == TARGET_STATION_ID
        assert saved_report.status == "ASSIGNED"

        saved_assignment = db.execute(
            select(ReportStationAssignment).where(
                ReportStationAssignment.report_id == report_id,
                ReportStationAssignment.ended_at.is_(None),
            )
        ).scalar_one()

        assert saved_assignment.report_station_assignment_id == (
            assignment.report_station_assignment_id
        )
        assert saved_assignment.station_id == TARGET_STATION_ID
        assert saved_assignment.assigned_by_account_id == (
            SUPERVISOR_ACCOUNT_ID
        )
        assert saved_assignment.assignment_reason == (
            assignment_data.assignment_reason
        )

        audit = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_STATION_ASSIGNED",
            )
        ).scalar_one()

        assert audit.actor_id == SUPERVISOR_ACCOUNT_ID
        assert audit.details["new_station_id"] == TARGET_STATION_ID
        assert audit.details["new_status"] == "ASSIGNED"
        assert audit.details["previous_station_id"] is None

        print("PASS: temporary report created")
        print("PASS: report station_id updated to", TARGET_STATION_ID)
        print("PASS: report status changed to ASSIGNED")
        print("PASS: assignment history recorded")
        print("PASS: supervisor account recorded as assigner")
        print("PASS: audit event recorded with expected details")
        print("PASS: all three changes visible inside the test transaction")

    finally:
        db.close()

        if outer_transaction.is_active:
            outer_transaction.rollback()

        connection.close()

    # Confirm the temporary records were not committed to the test database.
    with engine.connect() as verify_connection:
        remaining_report = verify_connection.execute(
            text("""
                SELECT COUNT(*)
                FROM operational_report
                WHERE report_reference = :reference
            """),
            {"reference": report_reference},
        ).scalar_one()

        remaining_assignment = 0
        remaining_audit = 0

        if report_id is not None:
            remaining_assignment = verify_connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM report_station_assignment
                    WHERE report_id = :report_id
                """),
                {"report_id": report_id},
            ).scalar_one()

            remaining_audit = verify_connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM audit_log
                    WHERE entity_type = 'OPERATIONAL_REPORT'
                      AND entity_id = :entity_id
                      AND action = 'OPERATIONAL_REPORT_STATION_ASSIGNED'
                """),
                {"entity_id": str(report_id)},
            ).scalar_one()

    assert remaining_report == 0, "Temporary report was not rolled back"
    assert remaining_assignment == 0, "Assignment history was not rolled back"
    assert remaining_audit == 0, "Audit event was not rolled back"

    print("PASS: temporary report absent after rollback")
    print("PASS: assignment history absent after rollback")
    print("PASS: audit event absent after rollback")
    print("DATABASE:", EXPECTED_DB)
    print("STATION ASSIGNMENT INTEGRATION TEST: PASS")


if __name__ == "__main__":
    run_test()
