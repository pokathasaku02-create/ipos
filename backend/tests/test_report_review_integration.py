"""Rollback-protected MySQL integration test for supervisor report review."""

import uuid

from fastapi import Request
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app.db.session import engine
from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.services.report_review_service import review_operational_report


EXPECTED_DB = "ipos_report_case_automated_test_20261208"
OFFICER_ACCOUNT_ID = 1
SUPERVISOR_ACCOUNT_ID = 3


def run_test():
    assert engine.url.database == EXPECTED_DB, (
        f"Refusing to run against unexpected database: {engine.url.database}"
    )

    connection = engine.connect()
    outer = connection.begin()
    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
    )

    reference = f"IPOS-RV-{uuid.uuid4().hex[:20].upper()}"
    report_id = None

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

    try:
        actual_db = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()
        assert actual_db == EXPECTED_DB

        report = OperationalReport(
            report_reference=reference,
            source_type="OFFICER",
            submitted_by_account_id=OFFICER_ACCOUNT_ID,
            report_title="Temporary supervisor review integration test",
            description="Synthetic report used only for rollback-protected testing.",
            station_id=None,
            status="PENDING_TRIAGE",
        )
        db.add(report)
        db.flush()
        report_id = report.report_id

        reviewed_report = review_operational_report(
            db=db,
            report_id=report_id,
            reviewed_by_account_id=SUPERVISOR_ACCOUNT_ID,
            request=request,
        )

        db.expire_all()

        saved_report = db.get(OperationalReport, report_id)
        assert saved_report is not None
        assert saved_report.status == "UNDER_REVIEW"
        assert saved_report.station_id is None

        audit = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_REVIEW_STARTED",
            )
        ).scalar_one()

        assert audit.actor_id == SUPERVISOR_ACCOUNT_ID
        assert audit.details["previous_status"] == "PENDING_TRIAGE"
        assert audit.details["new_status"] == "UNDER_REVIEW"
        assert audit.details["report_reference"] == reference

        print("PASS: temporary report created in PENDING_TRIAGE")
        print("PASS: review service changed status to UNDER_REVIEW")
        print("PASS: report remained unassigned to a station")
        print("PASS: supervisor account recorded in audit event")
        print("PASS: audit event contains previous and new statuses")
        print("PASS: report and audit event visible inside transaction")

    finally:
        db.close()
        if outer.is_active:
            outer.rollback()
        connection.close()

    with engine.connect() as verify:
        report_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM operational_report
                WHERE report_reference = :reference
            """),
            {"reference": reference},
        ).scalar_one()

        audit_count = verify.execute(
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
    assert audit_count == 0, "Audit event remained after rollback"

    print("PASS: temporary report absent after rollback")
    print("PASS: review audit event absent after rollback")
    print("DATABASE:", EXPECTED_DB)
    print("SUPERVISOR REVIEW INTEGRATION TEST: PASS")


if __name__ == "__main__":
    run_test()
