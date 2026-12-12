"""Rollback-protected integration tests for officer report viewing."""

import uuid

from fastapi import HTTPException, Request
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
from backend.app.services.report_view_service import (
    get_accessible_report,
    list_accessible_reports,
)


EXPECTED_DB = "ipos_report_case_automated_test_20261208"
OFFICER_ONE = 1
OFFICER_TWO = 2
SUPERVISOR = 3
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


def expect_hidden(report_id, officer_id):
    try:
        get_accessible_report(db, report_id, officer_id)
    except HTTPException as exc:
        assert exc.status_code == 404, (
            f"Expected 404, received {exc.status_code}"
        )
    else:
        raise AssertionError(
            f"Officer {officer_id} unexpectedly accessed report {report_id}"
        )


def run_test():
    assert engine.url.database == EXPECTED_DB, (
        f"Refusing to run against unexpected database: {engine.url.database}"
    )

    connection = engine.connect()
    outer = connection.begin()
    test_db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
    )

    suffix = uuid.uuid4().hex[:16].upper()
    references = [
        f"IPOS-VIEW-{suffix}-A",
        f"IPOS-VIEW-{suffix}-B",
    ]
    report_ids = []
    access_ids = []

    global db
    db = test_db

    try:
        actual_db = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()
        assert actual_db == EXPECTED_DB

        # Create two temporary reports assigned to Station 1.
        for label, reference in zip(("A", "B"), references):
            report = OperationalReport(
                report_reference=reference,
                source_type="OFFICER",
                submitted_by_account_id=OFFICER_ONE,
                report_title=f"Report viewing integration test {label}",
                description="Temporary synthetic report for access testing.",
                station_id=STATION_ID,
                status="ASSIGNED",
            )
            db.add(report)
            db.flush()
            report_ids.append(report.report_id)

        report_a, report_b = report_ids

        # Neither officer has access merely because both belong to Station 1.
        assert list_accessible_reports(db, OFFICER_ONE) == []
        assert list_accessible_reports(db, OFFICER_TWO) == []
        print("PASS: same-station membership alone grants no report access")

        # Grant Officer 1 access to Report A only.
        grant_one = grant_report_access(
            db=db,
            report_id=report_a,
            grant_data=ReportAccessGrantCreate(
                officer_account_id=OFFICER_ONE,
                reason="Officer report viewing integration test",
            ),
            granted_by_account_id=SUPERVISOR,
            request=request,
        )
        access_ids.append(grant_one.report_access_id)

        db.expire_all()

        visible_one = list_accessible_reports(db, OFFICER_ONE)
        visible_two = list_accessible_reports(db, OFFICER_TWO)

        assert [item.report_id for item in visible_one] == [report_a]
        assert visible_two == []
        assert get_accessible_report(
            db, report_a, OFFICER_ONE
        ).report_id == report_a

        print("PASS: Officer 1 sees only Report A after its access grant")
        print("PASS: Officer 2 cannot see Report A without a grant")

        # Neither officer may open Report B without an active grant.
        expect_hidden(report_b, OFFICER_ONE)
        expect_hidden(report_a, OFFICER_TWO)
        print("PASS: detail endpoint service hides reports without active grants")

        # Grant Officer 2 access to Report B; verify isolation.
        grant_two = grant_report_access(
            db=db,
            report_id=report_b,
            grant_data=ReportAccessGrantCreate(
                officer_account_id=OFFICER_TWO,
                reason="Second officer isolation integration test",
            ),
            granted_by_account_id=SUPERVISOR,
            request=request,
        )
        access_ids.append(grant_two.report_access_id)

        db.expire_all()

        assert [
            item.report_id for item in list_accessible_reports(db, OFFICER_ONE)
        ] == [report_a]
        assert [
            item.report_id for item in list_accessible_reports(db, OFFICER_TWO)
        ] == [report_b]

        print("PASS: each officer sees only their individually granted report")

        # Revoke Officer 1's grant and immediately test list and detail access.
        revoked = revoke_report_access(
            db=db,
            report_id=report_a,
            officer_account_id=OFFICER_ONE,
            revoked_by_account_id=SUPERVISOR,
            request=request,
        )

        db.expire_all()

        saved_revocation = db.get(ReportAccess, revoked.report_access_id)
        assert saved_revocation is not None
        assert saved_revocation.revoked_by_account_id == SUPERVISOR
        assert saved_revocation.revoked_at is not None

        assert list_accessible_reports(db, OFFICER_ONE) == []
        expect_hidden(report_a, OFFICER_ONE)

        # Officer 2's independent grant must remain active.
        assert [
            item.report_id for item in list_accessible_reports(db, OFFICER_TWO)
        ] == [report_b]

        print("PASS: revocation immediately removes list visibility")
        print("PASS: revoked officer receives 404 for report detail")
        print("PASS: revoking one officer does not affect another officer's grant")

        # Verify both grant histories and all three audit events.
        histories = db.execute(
            select(ReportAccess).where(
                ReportAccess.report_id.in_(report_ids)
            )
        ).scalars().all()

        assert len(histories) == 2
        assert sum(row.revoked_at is not None for row in histories) == 1
        assert sum(row.revoked_at is None for row in histories) == 1

        audit_events = db.execute(
            select(AuditLog).where(
                AuditLog.entity_type == "OPERATIONAL_REPORT",
                AuditLog.entity_id.in_([str(item) for item in report_ids]),
                AuditLog.action.in_([
                    "OPERATIONAL_REPORT_ACCESS_GRANTED",
                    "OPERATIONAL_REPORT_ACCESS_REVOKED",
                ]),
            )
        ).scalars().all()

        assert len(audit_events) == 3
        print("PASS: grant and revocation history preserved")
        print("PASS: three corresponding audit events recorded")

    finally:
        db.close()

        if outer.is_active:
            outer.rollback()

        connection.close()

    # Verify that rollback removed all temporary records.
    with engine.connect() as verify:
        report_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM operational_report
                WHERE report_reference IN (:ref_a, :ref_b)
            """),
            {"ref_a": references[0], "ref_b": references[1]},
        ).scalar_one()

        access_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM report_access
                WHERE report_id IN (:report_a, :report_b)
            """),
            {"report_a": report_ids[0], "report_b": report_ids[1]},
        ).scalar_one()

        audit_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM audit_log
                WHERE entity_type = 'OPERATIONAL_REPORT'
                  AND entity_id IN (:id_a, :id_b)
                  AND action IN (
                      'OPERATIONAL_REPORT_ACCESS_GRANTED',
                      'OPERATIONAL_REPORT_ACCESS_REVOKED'
                  )
            """),
            {"id_a": str(report_ids[0]), "id_b": str(report_ids[1])},
        ).scalar_one()

    assert report_count == 0, "Temporary reports remained after rollback"
    assert access_count == 0, "Temporary access records remained after rollback"
    assert audit_count == 0, "Temporary audit events remained after rollback"

    print("PASS: temporary reports absent after rollback")
    print("PASS: temporary access history absent after rollback")
    print("PASS: temporary audit events absent after rollback")
    print("DATABASE:", EXPECTED_DB)
    print("REPORT VIEW INTEGRATION TEST: PASS")


if __name__ == "__main__":
    run_test()
