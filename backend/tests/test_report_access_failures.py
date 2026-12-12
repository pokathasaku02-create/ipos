"""Rollback-protected negative integration tests for report access."""

import uuid

from fastapi import HTTPException, Request
from sqlalchemy import bindparam, event, select, text
from sqlalchemy.exc import SQLAlchemyError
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
OFFICER_ID = 1
SECOND_OFFICER_ID = 2
SUPERVISOR_ID = 3
CITIZEN_ID = 4
STATION_1 = 1
STATION_2 = 2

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


def expect_http(status_code, function):
    try:
        function()
    except HTTPException as exc:
        assert exc.status_code == status_code, (
            f"Expected HTTP {status_code}, received {exc.status_code}: {exc.detail}"
        )
        return
    raise AssertionError(f"Expected HTTP {status_code}, but no exception was raised.")


def make_report(db, reference, station_id):
    report = OperationalReport(
        report_reference=reference,
        source_type="OFFICER",
        submitted_by_account_id=OFFICER_ID,
        report_title="Temporary report access failure test",
        description="Synthetic report used only in rollback-protected tests.",
        station_id=station_id,
        status="ASSIGNED" if station_id is not None else "PENDING_TRIAGE",
    )
    db.add(report)
    db.flush()
    report_id = report.report_id
    db.commit()
    return report_id


def grant(db, report_id, officer_id, reason="Negative integration test"):
    return grant_report_access(
        db=db,
        report_id=report_id,
        grant_data=ReportAccessGrantCreate(
            officer_account_id=officer_id,
            reason=reason,
        ),
        granted_by_account_id=SUPERVISOR_ID,
        request=request,
    )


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

    suffix = uuid.uuid4().hex[:16].upper()
    references = []
    report_ids = []

    try:
        assert connection.execute(text("SELECT DATABASE()")).scalar_one() == EXPECTED_DB

        assigned_ref = f"IPOS-NEG-A-{suffix}"
        references.append(assigned_ref)
        assigned_id = make_report(db, assigned_ref, STATION_1)
        report_ids.append(assigned_id)

        unassigned_ref = f"IPOS-NEG-U-{suffix}"
        references.append(unassigned_ref)
        unassigned_id = make_report(db, unassigned_ref, None)
        report_ids.append(unassigned_id)

        cross_station_ref = f"IPOS-NEG-X-{suffix}"
        references.append(cross_station_ref)
        cross_station_id = make_report(db, cross_station_ref, STATION_2)
        report_ids.append(cross_station_id)

        # 1. Non-existent report.
        expect_http(
            404,
            lambda: grant(db, 999999999, OFFICER_ID),
        )
        print("PASS: granting access to a non-existent report returns 404")

        # 2. Report has not yet been assigned to a station.
        expect_http(
            409,
            lambda: grant(db, unassigned_id, OFFICER_ID),
        )
        print("PASS: granting access before station assignment returns 409")

        # 3. Citizen account is not an eligible officer account.
        expect_http(
            404,
            lambda: grant(db, assigned_id, CITIZEN_ID),
        )
        print("PASS: granting access to a citizen account returns 404")

        # 4. Unknown account is not an eligible officer account.
        expect_http(
            404,
            lambda: grant(db, assigned_id, 999999999),
        )
        print("PASS: granting access to an unknown account returns 404")

        # 5. Officer belongs to Station 1; report belongs to Station 2.
        expect_http(
            403,
            lambda: grant(db, cross_station_id, OFFICER_ID),
        )
        print("PASS: granting access across stations returns 403")

        # 6. Revoke when there is no active grant.
        expect_http(
            404,
            lambda: revoke_report_access(
                db=db,
                report_id=assigned_id,
                officer_account_id=OFFICER_ID,
                revoked_by_account_id=SUPERVISOR_ID,
                request=request,
            ),
        )
        print("PASS: revoking a non-existent active grant returns 404")

        # 7. Duplicate active grant must be rejected.
        first_grant = grant(db, assigned_id, OFFICER_ID)
        expect_http(
            409,
            lambda: grant(db, assigned_id, OFFICER_ID),
        )
        db.expire_all()
        active = db.execute(
            select(ReportAccess).where(
                ReportAccess.report_id == assigned_id,
                ReportAccess.officer_account_id == OFFICER_ID,
                ReportAccess.revoked_at.is_(None),
            )
        ).scalars().all()
        assert len(active) == 1
        assert active[0].report_access_id == first_grant.report_access_id
        print("PASS: duplicate active grant returns 409 and preserves one active grant")

        # 8. Simulate an audit insert failure during a new grant.
        def reject_audit_insert(session, flush_context, instances):
            if any(isinstance(obj, AuditLog) for obj in session.new):
                raise SQLAlchemyError("Simulated audit insert failure")

        event.listen(Session, "before_flush", reject_audit_insert)
        try:
            expect_http(
                500,
                lambda: grant(db, assigned_id, SECOND_OFFICER_ID, "Audit failure test"),
            )
        finally:
            event.remove(Session, "before_flush", reject_audit_insert)

        db.expire_all()
        failed_grant = db.execute(
            select(ReportAccess).where(
                ReportAccess.report_id == assigned_id,
                ReportAccess.officer_account_id == SECOND_OFFICER_ID,
            )
        ).scalars().all()
        assert failed_grant == []
        print("PASS: grant audit failure returns 500 and rolls back the access grant")

        # 9. Simulate an audit insert failure during revocation.
        event.listen(Session, "before_flush", reject_audit_insert)
        try:
            expect_http(
                500,
                lambda: revoke_report_access(
                    db=db,
                    report_id=assigned_id,
                    officer_account_id=OFFICER_ID,
                    revoked_by_account_id=SUPERVISOR_ID,
                    request=request,
                ),
            )
        finally:
            event.remove(Session, "before_flush", reject_audit_insert)

        db.expire_all()
        preserved_grant = db.get(ReportAccess, first_grant.report_access_id)
        assert preserved_grant is not None
        assert preserved_grant.revoked_at is None
        assert preserved_grant.revoked_by_account_id is None
        print("PASS: revocation audit failure returns 500 and preserves active access")

        # Confirm the expected successful grant remains the only access row.
        final_rows = db.execute(
            select(ReportAccess).where(
                ReportAccess.report_id.in_(report_ids)
            )
        ).scalars().all()
        assert len(final_rows) == 1
        assert final_rows[0].report_access_id == first_grant.report_access_id
        print("PASS: failed operations left no extra access history records")

    finally:
        db.close()
        if outer.is_active:
            outer.rollback()
        connection.close()

    # Verify that all temporary reports, access rows and audit events disappeared.
    with engine.connect() as verify:
        report_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM operational_report
                WHERE report_reference IN :references
            """).bindparams(bindparam("references", expanding=True)),
            {"references": tuple(references)},
        ).scalar_one()

        access_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM report_access
                WHERE report_id IN :report_ids
            """).bindparams(bindparam("report_ids", expanding=True)),
            {"report_ids": tuple(report_ids)},
        ).scalar_one()

        audit_count = verify.execute(
            text("""
                SELECT COUNT(*)
                FROM audit_log
                WHERE entity_type = 'OPERATIONAL_REPORT'
                  AND entity_id IN :entity_ids
                  AND action IN (
                      'OPERATIONAL_REPORT_ACCESS_GRANTED',
                      'OPERATIONAL_REPORT_ACCESS_REVOKED'
                  )
            """).bindparams(bindparam("entity_ids", expanding=True)),
            {"entity_ids": tuple(str(value) for value in report_ids)},
        ).scalar_one()

    assert report_count == 0, f"{report_count} temporary reports remained"
    assert access_count == 0, f"{access_count} temporary access rows remained"
    assert audit_count == 0, f"{audit_count} temporary audit rows remained"

    print("PASS: all temporary reports absent after rollback")
    print("PASS: all temporary access rows absent after rollback")
    print("PASS: all temporary audit events absent after rollback")
    print("DATABASE:", EXPECTED_DB)
    print("REPORT ACCESS FAILURE TESTS: PASS")


if __name__ == "__main__":
    run_test()
