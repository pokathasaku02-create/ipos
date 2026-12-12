#!/usr/bin/env bash
set -u
set -o pipefail

DB="ipos_report_case_automated_test_20261208"
MYSQL=(sudo mysql --defaults-file=/etc/mysql/debian.cnf "$DB" --batch --skip-column-names)
PASS=0
FAIL=0

printf 'IPOS foundation foreign-key tests\n'
printf 'Database: %s\n\n' "$DB"

SAFETY="$("${MYSQL[@]}" -e "
SELECT
  (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE()),
  (SELECT COUNT(*) FROM role),
  (SELECT COUNT(*) FROM station),
  (SELECT COUNT(*) FROM person),
  (SELECT COUNT(*) FROM account),
  (SELECT COUNT(*) FROM officer),
  (SELECT COUNT(*) FROM audit_log),
  (SELECT COUNT(*) FROM operational_report),
  (SELECT COUNT(*) FROM report_person),
  (SELECT COUNT(*) FROM report_access),
  (SELECT COUNT(*) FROM report_station_assignment),
  (SELECT COUNT(*) FROM case_conversion_request),
  (SELECT COUNT(*) FROM police_case),
  (SELECT COUNT(*) FROM case_person),
  (SELECT COUNT(*) FROM case_assignment),
  (SELECT COUNT(*) FROM case_station);")" || {
    echo 'STOP: Could not verify the dedicated test database.' >&2
    exit 1
}

EXPECTED=$'15\t4\t2\t4\t4\t3\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0'

if [[ "$SAFETY" != "$EXPECTED" ]]; then
    printf 'STOP: Safety check failed. Observed: %q\n' "$SAFETY" >&2
    exit 1
fi

echo 'Safety checks passed. Existing seed records are intact.'
echo 'All migration tables and audit_log are empty.'
echo

run_fk_test() {
    local name="$1"
    local sql="$2"
    local output

    if output="$(printf 'START TRANSACTION;\n%s\nROLLBACK;\n' "$sql" | "${MYSQL[@]}" 2>&1)"; then
        printf 'FAIL  %s (insert unexpectedly succeeded)\n' "$name"
        FAIL=$((FAIL + 1))
    elif grep -q 'ERROR 1452' <<< "$output"; then
        printf 'PASS  %s (expected FK error 1452)\n' "$name"
        PASS=$((PASS + 1))
    else
        printf 'FAIL  %s (unexpected database error)\n' "$name"
        printf '%s\n' "$output"
        FAIL=$((FAIL + 1))
    fi
}

run_fk_test 'account: missing person rejected' \
"INSERT INTO account (person_id, role_id, email, password_hash) VALUES (2147483647, 2, 'fk-person@ipos.invalid', 'test-hash');"

run_fk_test 'account: missing role rejected' \
"INSERT INTO person (first_name, last_name) VALUES ('FK', 'RoleTest');
INSERT INTO account (person_id, role_id, email, password_hash) VALUES (LAST_INSERT_ID(), 255, 'fk-role@ipos.invalid', 'test-hash');"

run_fk_test 'audit_log: missing actor account rejected' \
"INSERT INTO audit_log (actor_id, action) VALUES (2147483647, 'FK_TEST');"

run_fk_test 'officer: missing account rejected' \
"INSERT INTO officer (account_id, station_id, service_number, officer_rank) VALUES (2147483647, 1, 'FK-TEST-ACCOUNT', 'TEST');"

run_fk_test 'officer: missing station rejected' \
"INSERT INTO officer (account_id, station_id, service_number, officer_rank) VALUES (4, 65535, 'FK-TEST-STATION', 'TEST');"

run_fk_test 'report_person: missing person rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-RP-PERSON', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO report_person (report_id, person_id, involvement_type, created_by_account_id) VALUES (LAST_INSERT_ID(), 2147483647, 'WITNESS', 1);"

run_fk_test 'report_person: missing creator account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-RP-CREATOR', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO report_person (report_id, person_id, involvement_type, created_by_account_id) VALUES (LAST_INSERT_ID(), 1, 'WITNESS', 2147483647);"


run_fk_test 'report_access: missing officer account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-RA-OFFICER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO report_access (report_id, officer_account_id, granted_by_account_id) VALUES (LAST_INSERT_ID(), 2147483647, 2);"

run_fk_test 'report_access: missing grantor account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-RA-GRANTOR', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO report_access (report_id, officer_account_id, granted_by_account_id) VALUES (LAST_INSERT_ID(), 1, 2147483647);"

run_fk_test 'report_access: missing revoker account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-RA-REVOKER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO report_access (report_id, officer_account_id, granted_by_account_id, revoked_by_account_id, revoked_at) VALUES (LAST_INSERT_ID(), 1, 2, 2147483647, '2099-01-01 00:00:00');"


run_fk_test 'report_station_assignment: missing assigner account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-RSA-ASSIGNER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO report_station_assignment (report_id, station_id, assigned_by_account_id, assignment_reason) VALUES (LAST_INSERT_ID(), 1, 2147483647, 'Foreign-key test');"

run_fk_test 'report_station_assignment: missing ender account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-RSA-ENDER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO report_station_assignment (report_id, station_id, assigned_by_account_id, ended_by_account_id, ended_at, assignment_reason) VALUES (LAST_INSERT_ID(), 1, 1, 2147483647, '2099-01-01 00:00:00', 'Foreign-key test');"


run_fk_test 'case_conversion_request: missing requester account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CCR-REQUESTER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification) VALUES (LAST_INSERT_ID(), 2147483647, 'Foreign-key test');"

run_fk_test 'case_conversion_request: missing decider account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CCR-DECIDER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (LAST_INSERT_ID(), 1, 'Foreign-key test', 'APPROVED', 2147483647, '2099-01-01 00:00:00');"


run_fk_test 'police_case: missing opener account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-PC-OPENER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-PC-OPENER', @fk_request, @fk_report, 1, 'FK test', 2147483647);"

run_fk_test 'police_case: missing station rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-PC-STATION', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-PC-STATION', @fk_request, @fk_report, 65535, 'FK test', 1);"

run_fk_test 'police_case: mismatched conversion request and report rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-PC-COMP-A', 'CITIZEN', 4, 'FK test A', 'Temporary test report');
SET @fk_report_a = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report_a, 1, 'Foreign-key test A', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request_a = LAST_INSERT_ID();
INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-PC-COMP-B', 'CITIZEN', 4, 'FK test B', 'Temporary test report');
SET @fk_report_b = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report_b, 1, 'Foreign-key test B', 'APPROVED', 3, '2026-01-02 09:00:00');
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-PC-COMPOSITE', @fk_request_a, @fk_report_b, 1, 'FK test', 1);"


run_fk_test 'case_person: missing person rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CP-PERSON', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CP-PERSON', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_person (case_id, person_id, involvement_type, created_by_account_id) VALUES (@fk_case, 4294967295, 'WITNESS', 1);"

run_fk_test 'case_person: missing creator account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CP-CREATOR', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CP-CREATOR', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_person (case_id, person_id, involvement_type, created_by_account_id) VALUES (@fk_case, 1, 'WITNESS', 2147483647);"

run_fk_test 'case_assignment: missing officer account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CA-OFFICER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CA-OFFICER', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_assignment (case_id, officer_account_id, recommended_by_account_id, recommendation_reason) VALUES (@fk_case, 2147483647, 1, 'FK test');"

run_fk_test 'case_assignment: missing recommender account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CA-RECOMMENDER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CA-RECOMMENDER', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_assignment (case_id, officer_account_id, recommended_by_account_id, recommendation_reason) VALUES (@fk_case, 1, 2147483647, 'FK test');"

run_fk_test 'case_assignment: missing approver account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CA-APPROVER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CA-APPROVER', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_assignment (case_id, officer_account_id, recommended_by_account_id, approved_by_account_id, assignment_status, recommendation_reason, decision_reason, recommended_at, decided_at) VALUES (@fk_case, 1, 1, 2147483647, 'REJECTED', 'FK test', 'Rejected for FK test', '2026-01-02 08:00:00', '2026-01-02 09:00:00');"

run_fk_test 'case_station: missing station rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CS-STATION', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CS-STATION', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_station (case_id, station_id, authorised_by_account_id, authorisation_reason) VALUES (@fk_case, 65535, 1, 'FK test');"

run_fk_test 'case_station: missing authoriser account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CS-AUTHORISER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CS-AUTHORISER', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_station (case_id, station_id, authorised_by_account_id, authorisation_reason) VALUES (@fk_case, 1, 2147483647, 'FK test');"

run_fk_test 'case_station: missing revoker account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-CS-REVOKER', 'CITIZEN', 4, 'FK test', 'Temporary test report');
SET @fk_report = LAST_INSERT_ID();
INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification, request_status, decided_by_account_id, decision_at) VALUES (@fk_report, 1, 'Foreign-key test', 'APPROVED', 3, '2026-01-02 09:00:00');
SET @fk_request = LAST_INSERT_ID();
INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-CS-REVOKER', @fk_request, @fk_report, 1, 'FK test', 1);
SET @fk_case = LAST_INSERT_ID();
INSERT INTO case_station (case_id, station_id, authorised_by_account_id, revoked_by_account_id, revoked_at, authorisation_reason) VALUES (@fk_case, 1, 1, 2147483647, '2099-01-02 10:00:00', 'FK test');"

printf '\n========================================\n'
printf 'RESULT: %s passed, %s failed\n' "$PASS" "$FAIL"
printf '========================================\n'

if [[ "$FAIL" -ne 0 ]]; then
    exit 1
fi
