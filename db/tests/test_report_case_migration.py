#!/usr/bin/env python3
"""Automated database constraint tests for IPOS migration 003.

Uses only the dedicated database:
ipos_report_case_automated_test_20261208

Test statements run in transactions and are rolled back. Synthetic baseline
fixtures are committed and retained. This script never drops a database,
deletes records, or connects to the main IPOS database.
"""

import subprocess
import sys

DB = "ipos_report_case_automated_test_20261208"
MYSQL = [
    "sudo", "mysql",
    "--defaults-file=/etc/mysql/debian.cnf",
    "--batch", "--raw", "--skip-column-names",
    DB,
]

EXPECTED_TABLES = {
    "account", "audit_log", "case_assignment", "case_conversion_request",
    "case_person", "case_station", "officer", "operational_report",
    "person", "police_case", "report_access", "report_person",
    "report_station_assignment", "role", "station",
}


def mysql(sql):
    return subprocess.run(
        MYSQL,
        input=sql,
        text=True,
        capture_output=True,
    )


def stop(message):
    print(f"\nSTOP: {message}", file=sys.stderr)
    sys.exit(1)


def check_prerequisites():
    result = mysql("SELECT DATABASE();")
    if result.returncode != 0 or result.stdout.strip() != DB:
        stop("MySQL did not select the dedicated test database.")

    result = mysql(
        "SELECT TABLE_NAME FROM information_schema.TABLES "
        f"WHERE TABLE_SCHEMA='{DB}' ORDER BY TABLE_NAME;"
    )
    if result.returncode != 0:
        stop("Could not inspect the test database tables.")

    actual_tables = set(result.stdout.splitlines())
    if actual_tables != EXPECTED_TABLES:
        stop(
            "The database does not contain exactly the expected 15 tables. "
            f"Found: {sorted(actual_tables)}"
        )

    result = mysql(
        "SELECT COUNT(*) FROM role;"
        "SELECT COUNT(*) FROM station;"
        "SELECT COUNT(*) FROM person;"
        "SELECT COUNT(*) FROM account;"
        "SELECT COUNT(*) FROM officer;"
        "SELECT COUNT(*) FROM operational_report;"
        "SELECT COUNT(*) FROM report_person;"
        "SELECT COUNT(*) FROM report_access;"
        "SELECT COUNT(*) FROM report_station_assignment;"
        "SELECT COUNT(*) FROM case_conversion_request;"
        "SELECT COUNT(*) FROM police_case;"
        "SELECT COUNT(*) FROM case_person;"
        "SELECT COUNT(*) FROM case_assignment;"
        "SELECT COUNT(*) FROM case_station;"
    )
    if result.returncode != 0:
        stop("Could not verify the initial database contents.")

    counts = [int(x) for x in result.stdout.splitlines()]
    if counts != [4] + [0] * 13:
        stop(
            "Unexpected existing records. Expected four roles and zero "
            f"records in all other tables; found counts {counts}. "
            "No test data was inserted."
        )


def seed_fixtures():
    print("--- Creating synthetic baseline fixtures ---")
    sql = """
START TRANSACTION;

INSERT INTO station (station_id, name, district)
VALUES
    (1, 'Automated Test Station A', 'Test District A'),
    (2, 'Automated Test Station B', 'Test District B');

INSERT INTO person (person_id, first_name, last_name)
VALUES
    (1, 'Test', 'Citizen'),
    (2, 'Test', 'Officer One'),
    (3, 'Test', 'Supervisor One'),
    (4, 'Test', 'Officer Two'),
    (5, 'Test', 'Supervisor Two'),
    (6, 'Test', 'Administrator');

INSERT INTO account
    (account_id, person_id, role_id, email, password_hash)
VALUES
    (1, 1, 1, 'test-citizen@example.invalid', 'synthetic-test-hash'),
    (2, 2, 2, 'test-officer-one@example.invalid', 'synthetic-test-hash'),
    (3, 3, 3, 'test-supervisor-one@example.invalid', 'synthetic-test-hash'),
    (4, 4, 2, 'test-officer-two@example.invalid', 'synthetic-test-hash'),
    (5, 5, 3, 'test-supervisor-two@example.invalid', 'synthetic-test-hash'),
    (6, 6, 4, 'test-admin@example.invalid', 'synthetic-test-hash');

INSERT INTO officer
    (officer_id, account_id, station_id, service_number, officer_rank)
VALUES
    (1, 2, 1, 'AUTO-OFF-001', 'CONSTABLE'),
    (2, 4, 2, 'AUTO-OFF-002', 'SERGEANT');

INSERT INTO operational_report
    (report_id, report_reference, source_type, submitted_by_account_id,
     report_title, description, station_id, status)
VALUES
    (1, 'AUTO-REPORT-001', 'OFFICER', 2,
     'Automated report one', 'Synthetic test report one', 1, 'ASSIGNED'),
    (2, 'AUTO-REPORT-002', 'OFFICER', 2,
     'Automated report two', 'Synthetic test report two', 1, 'ASSIGNED'),
    (3, 'AUTO-REPORT-003', 'CITIZEN', 1,
     'Automated report three', 'Synthetic test report three', NULL, 'PENDING_TRIAGE'),
    (4, 'AUTO-REPORT-004', 'OFFICER', 4,
     'Automated report four', 'Synthetic test report four', 2, 'ASSIGNED');

INSERT INTO case_conversion_request
    (conversion_request_id, report_id, requested_by_account_id,
     request_justification, request_status, requested_at,
     decided_by_account_id, decision_at)
VALUES
    (1, 1, 2, 'Synthetic approved conversion request', 'APPROVED',
     '2026-01-01 09:00:00.000', 3, '2026-01-01 10:00:00.000'),
    (2, 2, 2, 'Synthetic pending conversion request', 'PENDING',
     '2026-01-02 09:00:00.000', NULL, NULL);

INSERT INTO police_case
    (case_id, case_reference, conversion_request_id, report_id, station_id,
     case_title, case_summary, case_status, opened_by_account_id, opened_at)
VALUES
    (1, 'AUTO-CASE-001', 1, 1, 1,
     'Automated test case one', 'Synthetic case fixture',
     'OPEN', 3, '2026-01-01 11:00:00.000');

COMMIT;
"""
    result = mysql(sql)
    if result.returncode != 0:
        stop(
            "Could not create baseline fixtures. MySQL output:\n"
            + result.stderr
            + result.stdout
        )


# Each test is independent. Expected MySQL errors are checked by code.
# An unsuccessful statement closes its connection, rolling back its
# uncommitted transaction. Successful tests explicitly roll back.
TESTS = [
    # operational_report
    ("operational_report: duplicate report reference", """
START TRANSACTION;
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-REPORT-001', 'OFFICER', 2, 'Duplicate', 'Duplicate reference');
ROLLBACK;
""", "1062"),
    ("operational_report: rejected report without reason", """
START TRANSACTION;
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title,
 description, status)
VALUES ('AUTO-REJ-001', 'OFFICER', 2, 'Rejected', 'Test', 'REJECTED');
ROLLBACK;
""", "3819"),
    ("operational_report: rejected report with blank reason", """
START TRANSACTION;
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title,
 description, status, rejection_reason)
VALUES ('AUTO-REJ-002', 'OFFICER', 2, 'Rejected', 'Test',
        'REJECTED', '   ');
ROLLBACK;
""", "3819"),
    ("operational_report: invalid submitter foreign key", """
START TRANSACTION;
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-FK-001', 'OFFICER', 999999, 'FK test', 'Test');
ROLLBACK;
""", "1452"),
    ("operational_report: invalid station foreign key", """
START TRANSACTION;
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title,
 description, station_id)
VALUES ('AUTO-FK-002', 'OFFICER', 2, 'FK test', 'Test', 9999);
ROLLBACK;
""", "1452"),

    # report_person
    ("report_person: duplicate involvement", """
START TRANSACTION;
INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, 'WITNESS', 2);
INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, 'WITNESS', 2);
ROLLBACK;
""", "1062"),
    ("report_person: blank involvement type", """
START TRANSACTION;
INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, '   ', 2);
ROLLBACK;
""", "3819"),
    ("report_person: invalid report foreign key", """
START TRANSACTION;
INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES (999999, 1, 'WITNESS', 2);
ROLLBACK;
""", "1452"),
    ("report_person: invalid person foreign key", """
START TRANSACTION;
INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 999999, 'WITNESS', 2);
ROLLBACK;
""", "1452"),
    ("report_person: invalid creator foreign key", """
START TRANSACTION;
INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, 'WITNESS', 999999);
ROLLBACK;
""", "1452"),

    # report_access
    ("report_access: duplicate active grant", """
START TRANSACTION;
INSERT INTO report_access
(report_id, officer_account_id, granted_by_account_id)
VALUES (1, 2, 3);
INSERT INTO report_access
(report_id, officer_account_id, granted_by_account_id)
VALUES (1, 2, 3);
ROLLBACK;
""", "1062"),
    ("report_access: revocation fields must be paired", """
START TRANSACTION;
INSERT INTO report_access
(report_id, officer_account_id, granted_by_account_id, revoked_at)
VALUES (1, 2, 3, '2026-01-03 10:00:00');
ROLLBACK;
""", "3819"),
    ("report_access: revocation cannot predate grant", """
START TRANSACTION;
INSERT INTO report_access
(report_id, officer_account_id, granted_by_account_id,
 granted_at, revoked_by_account_id, revoked_at)
VALUES (1, 2, 3, '2026-01-03 10:00:00', 3, '2026-01-02 10:00:00');
ROLLBACK;
""", "3819"),
    ("report_access: invalid report foreign key", """
START TRANSACTION;
INSERT INTO report_access
(report_id, officer_account_id, granted_by_account_id)
VALUES (999999, 2, 3);
ROLLBACK;
""", "1452"),

    # report_station_assignment
    ("report_station_assignment: duplicate active report assignment", """
START TRANSACTION;
INSERT INTO report_station_assignment
(report_id, station_id, assigned_by_account_id, assignment_reason)
VALUES (1, 1, 3, 'First test assignment');
INSERT INTO report_station_assignment
(report_id, station_id, assigned_by_account_id, assignment_reason)
VALUES (1, 2, 3, 'Second active assignment');
ROLLBACK;
""", "1062"),
    ("report_station_assignment: blank reason", """
START TRANSACTION;
INSERT INTO report_station_assignment
(report_id, station_id, assigned_by_account_id, assignment_reason)
VALUES (1, 1, 3, '   ');
ROLLBACK;
""", "3819"),
    ("report_station_assignment: end fields must be paired", """
START TRANSACTION;
INSERT INTO report_station_assignment
(report_id, station_id, assigned_by_account_id, ended_at, assignment_reason)
VALUES (1, 1, 3, '2026-01-03 10:00:00', 'Test assignment');
ROLLBACK;
""", "3819"),
    ("report_station_assignment: end cannot predate assignment", """
START TRANSACTION;
INSERT INTO report_station_assignment
(report_id, station_id, assigned_by_account_id, assigned_at,
 ended_by_account_id, ended_at, assignment_reason)
VALUES (1, 1, 3, '2026-01-03 10:00:00', 3,
        '2026-01-02 10:00:00', 'Test assignment');
ROLLBACK;
""", "3819"),

    # case_conversion_request
    ("case_conversion_request: only one pending request per report", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification)
VALUES (2, 4, 'Second pending request');
ROLLBACK;
""", "1062"),
    ("case_conversion_request: pending request cannot have a decider", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification,
 request_status, decided_by_account_id)
VALUES (3, 2, 'Pending request', 'PENDING', 3);
ROLLBACK;
""", "3819"),
    ("case_conversion_request: approved request requires decision details", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification,
 request_status)
VALUES (3, 2, 'Approved request', 'APPROVED');
ROLLBACK;
""", "3819"),
    ("case_conversion_request: rejected request requires a reason", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification,
 request_status, decided_by_account_id, decision_at, rejection_reason)
VALUES (3, 2, 'Rejected request', 'REJECTED', 3,
        '2026-01-03 10:00:00', '   ');
ROLLBACK;
""", "3819"),
    ("case_conversion_request: blank justification", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification)
VALUES (3, 2, '   ');
ROLLBACK;
""", "3819"),
    ("case_conversion_request: invalid requester foreign key", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification)
VALUES (3, 999999, 'Foreign key test');
ROLLBACK;
""", "1452"),
    ("case_conversion_request: invalid decider foreign key", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification,
 request_status, decided_by_account_id, decision_at)
VALUES (3, 2, 'Foreign key test', 'APPROVED', 999999,
        '2026-01-03 10:00:00');
ROLLBACK;
""", "1452"),

    # police_case
    ("police_case: conversion request must match report", """
START TRANSACTION;
INSERT INTO police_case
(case_reference, conversion_request_id, report_id, station_id,
 case_title, opened_by_account_id)
VALUES ('AUTO-MISMATCH', 1, 2, 1, 'Mismatch test', 3);
ROLLBACK;
""", "1452"),
    ("police_case: conversion request cannot create two cases", """
START TRANSACTION;
INSERT INTO police_case
(case_reference, conversion_request_id, report_id, station_id,
 case_title, opened_by_account_id)
VALUES ('AUTO-DUP-REQ', 1, 1, 1, 'Duplicate request test', 3);
ROLLBACK;
""", "1062"),
    ("police_case: report cannot have two formal cases", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification,
 request_status, requested_at, decided_by_account_id, decision_at)
VALUES (1, 2, 'Second approved request', 'APPROVED',
        '2026-01-04 09:00:00', 3, '2026-01-04 10:00:00');
INSERT INTO police_case
(case_reference, conversion_request_id, report_id, station_id,
 case_title, opened_by_account_id)
VALUES ('AUTO-DUP-REPORT', LAST_INSERT_ID(), 1, 1, 'Duplicate report test', 3);
ROLLBACK;
""", "1062"),
    ("police_case: duplicate case reference", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification,
 request_status, requested_at, decided_by_account_id, decision_at)
VALUES (4, 2, 'Approved request for duplicate reference test', 'APPROVED',
        '2026-01-05 09:00:00', 3, '2026-01-05 10:00:00');
INSERT INTO police_case
(case_reference, conversion_request_id, report_id, station_id,
 case_title, opened_by_account_id)
VALUES ('AUTO-CASE-001', LAST_INSERT_ID(), 4, 2, 'Duplicate reference test', 3);
ROLLBACK;
""", "1062"),
    ("police_case: CLOSED case requires closed_at", """
START TRANSACTION;
INSERT INTO police_case
(case_reference, conversion_request_id, report_id, station_id,
 case_title, case_status, opened_by_account_id)
VALUES ('AUTO-CLOSE-001', 1, 1, 1, 'Closure test', 'CLOSED', 3);
ROLLBACK;
""", "3819"),
    ("police_case: non-CLOSED case cannot have closed_at", """
START TRANSACTION;
INSERT INTO police_case
(case_reference, conversion_request_id, report_id, station_id,
 case_title, case_status, opened_by_account_id, closed_at)
VALUES ('AUTO-CLOSE-002', 1, 1, 1, 'Closure test', 'OPEN',
        3, '2026-01-02 10:00:00');
ROLLBACK;
""", "3819"),
    ("police_case: invalid opener foreign key", """
START TRANSACTION;
INSERT INTO case_conversion_request
(report_id, requested_by_account_id, request_justification,
 request_status, requested_at, decided_by_account_id, decision_at)
VALUES (4, 2, 'Approved request for opener test', 'APPROVED',
        '2026-01-05 09:00:00', 3, '2026-01-05 10:00:00');
INSERT INTO police_case
(case_reference, conversion_request_id, report_id, station_id,
 case_title, opened_by_account_id)
VALUES ('AUTO-BAD-OPENER', LAST_INSERT_ID(), 4, 2, 'Opener test', 999999);
ROLLBACK;
""", "1452"),

    # case_person
    ("case_person: duplicate involvement", """
START TRANSACTION;
INSERT INTO case_person
(case_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, 'WITNESS', 3);
INSERT INTO case_person
(case_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, 'WITNESS', 3);
ROLLBACK;
""", "1062"),
    ("case_person: blank involvement type", """
START TRANSACTION;
INSERT INTO case_person
(case_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, '   ', 3);
ROLLBACK;
""", "3819"),
    ("case_person: invalid case foreign key", """
START TRANSACTION;
INSERT INTO case_person
(case_id, person_id, involvement_type, created_by_account_id)
VALUES (999999, 1, 'WITNESS', 3);
ROLLBACK;
""", "1452"),
    ("case_person: invalid person foreign key", """
START TRANSACTION;
INSERT INTO case_person
(case_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 999999, 'WITNESS', 3);
ROLLBACK;
""", "1452"),
    ("case_person: invalid creator foreign key", """
START TRANSACTION;
INSERT INTO case_person
(case_id, person_id, involvement_type, created_by_account_id)
VALUES (1, 1, 'WITNESS', 999999);
ROLLBACK;
""", "1452"),

    # case_assignment
    ("case_assignment: only one active lead per case", """
START TRANSACTION;
INSERT INTO case_assignment
(case_id, officer_account_id, recommended_by_account_id,
 approved_by_account_id, assignment_status, recommendation_reason,
 recommended_at, decided_at, started_at)
VALUES (1, 2, 3, 5, 'APPROVED', 'First lead recommendation',
        '2026-01-06 09:00:00', '2026-01-06 10:00:00',
        '2026-01-06 10:00:00');
INSERT INTO case_assignment
(case_id, officer_account_id, recommended_by_account_id,
 approved_by_account_id, assignment_status, recommendation_reason,
 recommended_at, decided_at, started_at)
VALUES (1, 4, 3, 5, 'APPROVED', 'Second lead recommendation',
        '2026-01-06 09:00:00', '2026-01-06 10:00:00',
        '2026-01-06 10:00:00');
ROLLBACK;
""", "1062"),
    ("case_assignment: pending assignment cannot contain approval", """
START TRANSACTION;
INSERT INTO case_assignment
(case_id, officer_account_id, recommended_by_account_id,
 approved_by_account_id, assignment_status, recommendation_reason)
VALUES (1, 2, 3, 5, 'PENDING', 'Pending recommendation');
ROLLBACK;
""", "3819"),
    ("case_assignment: rejected assignment requires decision reason", """
START TRANSACTION;
INSERT INTO case_assignment
(case_id, officer_account_id, recommended_by_account_id,
 approved_by_account_id, assignment_status, recommendation_reason,
 decided_at)
VALUES (1, 2, 3, 5, 'REJECTED', 'Recommendation reason',
        '2026-01-06 10:00:00');
ROLLBACK;
""", "3819"),
    ("case_assignment: blank recommendation reason", """
START TRANSACTION;
INSERT INTO case_assignment
(case_id, officer_account_id, recommended_by_account_id,
 assignment_status, recommendation_reason)
VALUES (1, 2, 3, 'PENDING', '   ');
ROLLBACK;
""", "3819"),
    ("case_assignment: decision cannot predate recommendation", """
START TRANSACTION;
INSERT INTO case_assignment
(case_id, officer_account_id, recommended_by_account_id,
 approved_by_account_id, assignment_status, recommendation_reason,
 recommended_at, decided_at, started_at)
VALUES (1, 2, 3, 5, 'APPROVED', 'Time test',
        '2026-01-07 10:00:00', '2026-01-07 09:00:00',
        '2026-01-07 10:00:00');
ROLLBACK;
""", "3819"),
    ("case_assignment: invalid officer account foreign key", """
START TRANSACTION;
INSERT INTO case_assignment
(case_id, officer_account_id, recommended_by_account_id,
 assignment_status, recommendation_reason)
VALUES (1, 999999, 3, 'PENDING', 'Foreign key test');
ROLLBACK;
""", "1452"),

    # case_station
    ("case_station: only one active authorisation per case/station", """
START TRANSACTION;
INSERT INTO case_station
(case_id, station_id, authorised_by_account_id, authorisation_reason)
VALUES (1, 2, 3, 'First authorisation');
INSERT INTO case_station
(case_id, station_id, authorised_by_account_id, authorisation_reason)
VALUES (1, 2, 5, 'Second active authorisation');
ROLLBACK;
""", "1062"),
    ("case_station: revocation fields must be paired", """
START TRANSACTION;
INSERT INTO case_station
(case_id, station_id, authorised_by_account_id, revoked_at,
 authorisation_reason)
VALUES (1, 2, 3, '2026-01-08 10:00:00', 'Revocation pair test');
ROLLBACK;
""", "3819"),
    ("case_station: blank authorisation reason", """
START TRANSACTION;
INSERT INTO case_station
(case_id, station_id, authorised_by_account_id, authorisation_reason)
VALUES (1, 2, 3, '   ');
ROLLBACK;
""", "3819"),
    ("case_station: revocation cannot predate authorisation", """
START TRANSACTION;
INSERT INTO case_station
(case_id, station_id, authorised_by_account_id, authorised_at,
 revoked_by_account_id, revoked_at, authorisation_reason)
VALUES (1, 2, 3, '2026-01-09 10:00:00', 5,
        '2026-01-08 10:00:00', 'Revocation chronology test');
ROLLBACK;
""", "3819"),
    ("case_station: invalid station foreign key", """
START TRANSACTION;
INSERT INTO case_station
(case_id, station_id, authorised_by_account_id, authorisation_reason)
VALUES (1, 9999, 3, 'Foreign key test');
ROLLBACK;
""", "1452"),
    ("case_station: invalid authoriser foreign key", """
START TRANSACTION;
INSERT INTO case_station
(case_id, station_id, authorised_by_account_id, authorisation_reason)
VALUES (1, 2, 999999, 'Foreign key test');
ROLLBACK;
""", "1452"),
]


def run_tests():
    passed = 0
    failed = 0
    print(f"\n--- Running {len(TESTS)} report/case migration tests ---")

    for number, (name, sql, expected_error) in enumerate(TESTS, 1):
        result = mysql(sql)
        if expected_error is None:
            ok = result.returncode == 0
        else:
            ok = (
                result.returncode != 0
                and f"ERROR {expected_error}" in result.stderr
            )

        if ok:
            passed += 1
            print(f"PASS {number:02d}: {name}")
        else:
            failed += 1
            print(f"FAIL {number:02d}: {name}")
            print(f"  Expected MySQL error: {expected_error or 'none'}")
            print(f"  Exit code: {result.returncode}")
            detail = (result.stderr or result.stdout).strip()
            if detail:
                print("  MySQL response:")
                for line in detail.splitlines():
                    print(f"    {line}")

    print("\n--- Test summary ---")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total:  {len(TESTS)}")
    print(f"Database retained: {DB}")
    print("Synthetic baseline fixtures retained; test transactions rolled back.")

    return 0 if failed == 0 else 1


def main():
    print(f"IPOS report/case migration automated tests")
    print(f"Target database: {DB}")
    print("Main database and manual-validation database are not targets.")

    check_prerequisites()
    seed_fixtures()
    sys.exit(run_tests())


if __name__ == "__main__":
    main()
