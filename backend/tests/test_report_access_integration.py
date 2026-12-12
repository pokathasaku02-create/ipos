"""Rollback-protected integration test for report access grant and revocation."""

import uuid

from fastapi import Request
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app.db.session import engine
from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.models.report_access import ReportAccess
from backend.app.schemas.report_access import ReportAccessGrantCreate
from backend.app.services.report_access_service import (
    grant_report_access,
    revoke_report_access,
)


EXPECTED_DB = "ipos_report_case_automated_test_20261208"
OFFICER_ACCOUNT_ID = 1
SUPERVISOR_ACCOUNT_ID = 3
STATION_ID = 1

request = Request({
    "type": "http",
    "http_version": "1.1",
    "method": "POST",
    "scheme": "http",
    "path": "/reports/test/access",
    "raw_path": b"/reports/test/access",
    "query_string": b"",
    "headers": [],
    "client": ("127.0.0.1", 12345),
    "server": ("testserver", 80),
})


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

    reference = f"IPOS-AC-{uuid.uuid4().hex[:20].upper()}"
    report_id = None
    access_ids = []

    try:
        actual_db = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()
        assert actual_db == EXPECTED_DB

        report = OperationalReport(
            report_reference=reference,
            source_type="OFFICER",
            submitted_by_account_id=OFFICER_ACCOUNT_ID,
            report_title="Temporary report access integration test",
            description="Synthetic report for rollback-protected access testing.",
            station_id=STATION_ID,
            status="ASSIGNED",
        )
        db.add(report)
        db.flush()
        report_id = report.report_id

        # Grant access to an active officer at the report's station.
        granted = grant_report_access(
            db=db,
            report_id=report_id,
            grant_data=ReportAccessGrantCreate(
                officer_account_id=OFFICER_ACCOUNT_ID,
                reason="Same-station integration test access",
            ),
            granted_by_account_id=SUPERVISOR_ACCOUNT_ID,
            request=request,
        )
        access_ids.append(granted.report_access_id)

        db.expire_all()
        saved_grant = db.get(ReportAccess, granted.report_access_id)

        assert saved_grant is not None
        assert saved_grant.report_id == report_id
        assert saved_grant.officer_account_id == OFFICER_ACCOUNT_ID
        assert saved_grant.granted_by_account_id == SUPERVISOR_ACCOUNT_ID
        assert saved_grant.revoked_at is None
        assert saved_grant.revoked_by_account_id is None

        grant_audit = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_ACCESS_GRANTED",
            )
        ).scalar_one()

        assert grant_audit.actor_id == SUPERVISOR_ACCOUNT_ID
        assert grant_audit.details["officer_account_id"] == OFFICER_ACCOUNT_ID
        assert grant_audit.details["report_station_id"] == STATION_ID
        assert grant_audit.details["reason"] == "Same-station integration test access"

        print("PASS: temporary report created at Station 1")
        print("PASS: same-station officer access granted")
        print("PASS: grant history records officer and supervisor")
        print("PASS: grant audit event contains expected details")

        # Revoke the active grant. The history row must remain.
        revoked = revoke_report_access(
            db=db,
            report_id=report_id,
            officer_account_id=OFFICER_ACCOUNT_ID,
            revoked_by_account_id=SUPERVISOR_ACCOUNT_ID,
            request=request,
        )

        db.expire_all()
        saved_revocation = db.get(ReportAccess, revoked.report_access_id)

        assert saved_revocation is not None
        assert saved_revocation.revoked_by_account_id == SUPERVISOR_ACCOUNT_ID
        assert saved_revocation.revoked_at is not None
        assert saved_revocation.revoked_at >= saved_revocation.granted_at

        revoke_audit = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action == "OPERATIONAL_REPORT_ACCESS_REVOKED",
            )
        ).scalar_one()

        assert revoke_audit.actor_id == SUPERVISOR_ACCOUNT_ID
        assert revoke_audit.details["officer_account_id"] == OFFICER_ACCOUNT_ID

        print("PASS: officer access revoked")
        print("PASS: revocation history preserved with supervisor and timestamp")
        print("PASS: revocation audit event recorded")

        # A new grant after revocation should be allowed.
        second_grant = grant_report_access(
            db=db,
            report_id=report_id,
            grant_data=ReportAccessGrantCreate(
                officer_account_id=OFFICER_ACCOUNT_ID,
                reason="Second grant after revocation",
            ),
            granted_by_account_id=SUPERVISOR_ACCOUNT_ID,
            request=request,
        )
        access_ids.append(second_grant.report_access_id)

        db.expire_all()

        active_grants = db.execute(
            select(ReportAccess).where(
                ReportAccess.report_id == report_id,
                ReportAccess.officer_account_id == OFFICER_ACCOUNT_ID,
                ReportAccess.revoked_at.is_(None),
            )
        ).scalars().all()

        assert len(active_grants) == 1
        assert active_grants[0].report_access_id == second_grant.report_access_id

        all_history = db.execute(
            select(ReportAccess).where(
                ReportAccess.report_id == report_id,
                ReportAccess.officer_account_id == OFFICER_ACCOUNT_ID,
            )
        ).scalars().all()

        assert len(all_history) == 2

        print("PASS: a new grant is allowed after revocation")
        print("PASS: one active grant and two history records verified")

        audit_count = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id == str(report_id),
                AuditLog.action.in_([
                    "OPERATIONAL_REPORT_ACCESS_GRANTED",
                    "OPERATIONAL_REPORT_ACCESS_REVOKED",
                ]),
            )
        ).scalars().all()

        assert len(audit_count) == 3

        print("PASS: all three access audit events visible in test transaction")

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

        access_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM report_access
                WHERE report_id = :report_id
            """),
            {"report_id": report_id},
        ).scalar_one()

        audit_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM audit_log
                WHERE entity_type = 'OPERATIONAL_REPORT'
                  AND entity_id = :entity_id
                  AND action IN (
                      'OPERATIONAL_REPORT_ACCESS_GRANTED',
                      'OPERATIONAL_REPORT_ACCESS_REVOKED'
                  )
            """),
            {"entity_id": str(report_id)},
        ).scalar_one()

    assert report_count == 0, "Temporary report remained after rollback"
    assert access_count == 0, "Temporary access history remained after rollback"
    assert audit_count == 0, "Temporary access audit events remained after rollback"

    print("PASS: temporary report absent after rollback")
    print("PASS: all temporary access history absent after rollback")
    print("PASS: all temporary audit events absent after rollback")
    print("DATABASE:", EXPECTED_DB)
    print("REPORT ACCESS INTEGRATION TEST: PASS")


if __name__ == "__main__":
    run_test()
