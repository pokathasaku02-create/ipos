"""End-to-end HTTP tests for officer report viewing against MySQL."""

import uuid

from fastapi import HTTPException, Request
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.dependencies import AuthenticatedUser, get_current_user
from backend.app.db.dependencies import get_db
from backend.app.db.session import engine
from backend.app.main import app
from backend.app.models.operational_report import OperationalReport
from backend.app.schemas.report_access import ReportAccessGrantCreate
from backend.app.services.report_access_service import (
    grant_report_access,
    revoke_report_access,
)


EXPECTED_DB = "ipos_report_case_automated_test_20261208"
OFFICER_1 = 1
OFFICER_2 = 2
SUPERVISOR_ID = 3
STATION_ID = 1

current_account_id = OFFICER_1

audit_request = Request({
    "type": "http",
    "http_version": "1.1",
    "method": "POST",
    "scheme": "http",
    "path": "/reports",
    "raw_path": b"/reports",
    "query_string": b"",
    "headers": [],
    "client": ("127.0.0.1", 12345),
    "server": ("testserver", 80),
})


def authenticated_user():
    return AuthenticatedUser(
        account_id=current_account_id,
        person_id=current_account_id,
        email=f"test.officer{current_account_id}@ipos.invalid",
        role_name="OFFICER",
    )


def run_test():
    global current_account_id

    assert engine.url.database == EXPECTED_DB, (
        f"Refusing to run against unexpected database: {engine.url.database}"
    )

    connection = engine.connect()
    outer = connection.begin()

    assert connection.execute(text("SELECT DATABASE()")).scalar_one() == EXPECTED_DB

    def override_get_db():
        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
        )
        try:
            yield session
        finally:
            session.close()

    previous_db_override = app.dependency_overrides.get(get_db)
    previous_user_override = app.dependency_overrides.get(get_current_user)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = authenticated_user

    suffix = uuid.uuid4().hex[:16].upper()
    reference = f"IPOS-API-VIEW-{suffix}"
    report_id = None

    try:
        with Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
        ) as setup_db:
            report = OperationalReport(
                report_reference=reference,
                source_type="OFFICER",
                submitted_by_account_id=OFFICER_1,
                report_title="End-to-end API viewing test",
                description="Temporary report for HTTP and database integration.",
                station_id=STATION_ID,
                status="ASSIGNED",
            )
            setup_db.add(report)
            setup_db.flush()
            report_id = report.report_id
            setup_db.commit()

            grant_report_access(
                db=setup_db,
                report_id=report_id,
                grant_data=ReportAccessGrantCreate(
                    officer_account_id=OFFICER_1,
                    reason="End-to-end API viewing test",
                ),
                granted_by_account_id=SUPERVISOR_ID,
                request=audit_request,
            )

        with TestClient(app) as client:
            # Officer 1 should see the explicitly granted report.
            current_account_id = OFFICER_1
            response = client.get("/reports")

            assert response.status_code == 200, (
                f"Expected 200 for officer list, got "
                f"{response.status_code}: {response.text}"
            )

            visible_ids = {
                item["report_id"] for item in response.json()
            }
            assert report_id in visible_ids

            print("PASS: actual GET /reports returns the granted report")

            # Officer 1 should be able to open its details.
            response = client.get(f"/reports/{report_id}")

            assert response.status_code == 200, (
                f"Expected 200 for accessible detail, got "
                f"{response.status_code}: {response.text}"
            )
            assert response.json()["report_id"] == report_id

            print("PASS: actual GET /reports/{report_id} returns report details")

            # Officer 2 is at the same station but has no grant.
            current_account_id = OFFICER_2
            response = client.get("/reports")

            assert response.status_code == 200, (
                f"Expected 200 for officer 2 list, got "
                f"{response.status_code}: {response.text}"
            )

            other_officer_ids = {
                item["report_id"] for item in response.json()
            }
            assert report_id not in other_officer_ids

            print("PASS: actual report list excludes an ungranted same-station officer")

            response = client.get(f"/reports/{report_id}")
            assert response.status_code == 404, (
                f"Expected 404 for officer without grant, got "
                f"{response.status_code}: {response.text}"
            )

            print("PASS: actual report detail returns 404 without an active grant")

            # Revoke Officer 1's grant using the real service.
            with Session(
                bind=connection,
                join_transaction_mode="create_savepoint",
                autoflush=False,
            ) as revoke_db:
                revoke_report_access(
                    db=revoke_db,
                    report_id=report_id,
                    officer_account_id=OFFICER_1,
                    revoked_by_account_id=SUPERVISOR_ID,
                    request=audit_request,
                )

            # The actual HTTP endpoints must now deny Officer 1.
            current_account_id = OFFICER_1
            response = client.get("/reports")

            assert response.status_code == 200, (
                f"Expected 200 for post-revocation list, got "
                f"{response.status_code}: {response.text}"
            )
            assert report_id not in {
                item["report_id"] for item in response.json()
            }

            print("PASS: actual report list excludes the report after revocation")

            response = client.get(f"/reports/{report_id}")
            assert response.status_code == 404, (
                f"Expected 404 after revocation, got "
                f"{response.status_code}: {response.text}"
            )

            print("PASS: actual report detail denies access after revocation")

    finally:
        current_account_id = OFFICER_1

        if previous_db_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_db_override

        if previous_user_override is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous_user_override

        if outer.is_active:
            outer.rollback()

        connection.close()

    # Confirm rollback removed all temporary database records.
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

    assert report_count == 0, f"{report_count} temporary reports remained"
    assert access_count == 0, f"{access_count} temporary access records remained"
    assert audit_count == 0, f"{audit_count} temporary audit events remained"

    print("PASS: temporary report removed by rollback")
    print("PASS: temporary access record removed by rollback")
    print("PASS: temporary audit events removed by rollback")
    print("DATABASE:", EXPECTED_DB)
    print("REPORT VIEW API INTEGRATION TEST: PASS")


if __name__ == "__main__":
    run_test()
