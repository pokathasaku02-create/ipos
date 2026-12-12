#!/usr/bin/env bash
set -u
set -o pipefail

DB="ipos_report_case_automated_test_20261208"
MYSQL=(sudo mysql --defaults-file=/etc/mysql/debian.cnf "$DB" --batch --skip-column-names)
PASS=0
FAIL=0

echo "IPOS foreign-key RESTRICT tests"
echo "Database: $DB"
echo

SAFETY="$("${MYSQL[@]}" -e "
SELECT
 (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE()),
 (SELECT COUNT(*) FROM role),
 (SELECT COUNT(*) FROM station),
 (SELECT COUNT(*) FROM person),
 (SELECT COUNT(*) FROM account),
 (SELECT COUNT(*) FROM officer),
 (SELECT
   (SELECT COUNT(*) FROM operational_report) +
   (SELECT COUNT(*) FROM report_person) +
   (SELECT COUNT(*) FROM report_access) +
   (SELECT COUNT(*) FROM report_station_assignment) +
   (SELECT COUNT(*) FROM case_conversion_request) +
   (SELECT COUNT(*) FROM police_case) +
   (SELECT COUNT(*) FROM case_person) +
   (SELECT COUNT(*) FROM case_assignment) +
   (SELECT COUNT(*) FROM case_station));")" || exit 1

EXPECTED=$'15\t4\t2\t4\t4\t3\t0'
if [[ "$SAFETY" != "$EXPECTED" ]]; then
    echo "STOP: Database safety check failed. No tests run."
    printf 'Observed: %q\n' "$SAFETY"
    exit 1
fi

echo "Safety checks passed."
echo

run_restrict_test() {
    local name="$1"
    local sql="$2"
    local output

    if output="$(printf 'START TRANSACTION;\n%s\nROLLBACK;\n' "$sql" | "${MYSQL[@]}" 2>&1)"; then
        echo "FAIL  $name (operation unexpectedly succeeded)"
        FAIL=$((FAIL + 1))
    elif grep -q 'ERROR 1451' <<< "$output"; then
        echo "PASS  $name (expected RESTRICT error 1451)"
        PASS=$((PASS + 1))
    else
        echo "FAIL  $name (unexpected database error)"
        printf '%s\n' "$output"
        FAIL=$((FAIL + 1))
    fi
}

run_restrict_test 'deleting a report referenced by report_person is rejected' "
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES
('FK-RESTRICT-DELETE-001', 'OFFICER', 1, 'RESTRICT test', 'Synthetic test record');

SET @test_report_id = LAST_INSERT_ID();

INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES
(@test_report_id, 1, 'WITNESS', 1);

DELETE FROM operational_report
WHERE report_id = @test_report_id;
"

run_restrict_test 'updating a report primary key referenced by report_person is rejected' "
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES
('FK-RESTRICT-UPDATE-001', 'OFFICER', 1, 'RESTRICT test', 'Synthetic test record');

SET @test_report_id = LAST_INSERT_ID();

INSERT INTO report_person
(report_id, person_id, involvement_type, created_by_account_id)
VALUES
(@test_report_id, 1, 'WITNESS', 1);

UPDATE operational_report
SET report_id = @test_report_id + 100000
WHERE report_id = @test_report_id;
"

echo
echo "========================================"
echo "RESULT: $PASS passed, $FAIL failed"
echo "========================================"

[[ "$FAIL" -eq 0 ]]
