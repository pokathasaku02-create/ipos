#!/usr/bin/env bash
set -u
set -o pipefail

DB="ipos_report_case_automated_test_20261208"
MYSQL=(sudo mysql --defaults-file=/etc/mysql/debian.cnf "$DB" --batch --skip-column-names)
PASS=0
FAIL=0

printf 'IPOS report/case foreign-key tests\n'
printf 'Database: %s\n\n' "$DB"

# Confirm the dedicated database has the expected structure and seed records.
if ! SAFETY="$("${MYSQL[@]}" -e "
SELECT
  (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE()),
  (SELECT COUNT(*) FROM role),
  (SELECT COUNT(*) FROM station),
  (SELECT COUNT(*) FROM person),
  (SELECT COUNT(*) FROM account),
  (SELECT COUNT(*) FROM officer);")"; then
    echo 'STOP: Could not verify the dedicated test database.' >&2
    exit 1
fi

EXPECTED=$'15\t4\t2\t4\t4\t3'
if [[ "$SAFETY" != "$EXPECTED" ]]; then
    printf 'STOP: Database safety check failed. Observed: %q\n' "$SAFETY" >&2
    exit 1
fi

MIGRATION_ROWS="$("${MYSQL[@]}" -e "
SELECT
 (SELECT COUNT(*) FROM operational_report) +
 (SELECT COUNT(*) FROM report_person) +
 (SELECT COUNT(*) FROM report_access) +
 (SELECT COUNT(*) FROM report_station_assignment) +
 (SELECT COUNT(*) FROM case_conversion_request) +
 (SELECT COUNT(*) FROM police_case) +
 (SELECT COUNT(*) FROM case_person) +
 (SELECT COUNT(*) FROM case_assignment) +
 (SELECT COUNT(*) FROM case_station);")" || exit 1

if [[ "$MIGRATION_ROWS" != "0" ]]; then
    printf 'STOP: Migration tables are not empty (%s rows). No tests run.\n' "$MIGRATION_ROWS" >&2
    exit 1
fi

echo 'Safety checks passed: expected seed counts and nine migration tables empty.'
echo 'Expected FK failures close their connections and roll back.'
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

run_fk_test 'operational_report: missing submitter account rejected' \
"INSERT INTO operational_report (report_reference, source_type, submitted_by_account_id, report_title, description) VALUES ('FK-TEST-OR-001', 'OFFICER', 2147483647, 'FK test', 'Synthetic FK validation');"

run_fk_test 'report_person: missing report rejected' \
"INSERT INTO report_person (report_id, person_id, involvement_type, created_by_account_id) VALUES (9000000000, 1, 'WITNESS', 1);"

run_fk_test 'report_access: missing report rejected' \
"INSERT INTO report_access (report_id, officer_account_id, granted_by_account_id) VALUES (9000000000, 1, 3);"

run_fk_test 'report_station_assignment: missing report rejected' \
"INSERT INTO report_station_assignment (report_id, station_id, assigned_by_account_id, assignment_reason) VALUES (9000000000, 1, 3, 'FK validation');"

run_fk_test 'case_conversion_request: missing report rejected' \
"INSERT INTO case_conversion_request (report_id, requested_by_account_id, request_justification) VALUES (9000000000, 1, 'FK validation');"

run_fk_test 'police_case: missing conversion/report relationship rejected' \
"INSERT INTO police_case (case_reference, conversion_request_id, report_id, station_id, case_title, opened_by_account_id) VALUES ('FK-TEST-PC-001', 9000000000, 9000000001, 1, 'FK test', 3);"

run_fk_test 'case_person: missing case rejected' \
"INSERT INTO case_person (case_id, person_id, involvement_type, created_by_account_id) VALUES (9000000000, 1, 'WITNESS', 1);"

run_fk_test 'case_assignment: missing case rejected' \
"INSERT INTO case_assignment (case_id, officer_account_id, recommended_by_account_id, recommendation_reason) VALUES (9000000000, 1, 3, 'FK validation');"

run_fk_test 'case_station: missing case rejected' \
"INSERT INTO case_station (case_id, station_id, authorised_by_account_id, authorisation_reason) VALUES (9000000000, 2, 3, 'FK validation');"

printf '\n========================================\n'
printf 'RESULT: %s passed, %s failed\n' "$PASS" "$FAIL"
printf '========================================\n'

if [[ "$FAIL" -ne 0 ]]; then
    exit 1
fi
