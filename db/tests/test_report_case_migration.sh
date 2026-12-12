#!/usr/bin/env bash
set -uo pipefail

DB="ipos_report_case_automated_test_20261208"
MYSQL=(sudo mysql --defaults-file=/etc/mysql/debian.cnf --database="$DB" --batch --raw)

PASS=0
FAIL=0
SQL_FILE="$(mktemp)"
OUT_FILE="$(mktemp)"
ERR_FILE="$(mktemp)"

finish() {
    rm -f "$SQL_FILE" "$OUT_FILE" "$ERR_FILE"
}
trap finish EXIT

printf '%s\n' "IPOS report/case migration automated tests"
printf 'Database: %s\n\n' "$DB"

# Safety checks: this script refuses to create, drop, or clean any database.
if ! sudo mysql --defaults-file=/etc/mysql/debian.cnf -Nse \
    "SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME='$DB'" |
    grep -Fxq "$DB"; then
    echo "SAFETY STOP: dedicated test database does not exist."
    exit 1
fi

TABLE_COUNT="$("${MYSQL[@]}" -Nse \
    "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA='$DB' AND TABLE_TYPE='BASE TABLE'")"

if [[ "$TABLE_COUNT" != "15" ]]; then
    echo "SAFETY STOP: expected 15 tables, found $TABLE_COUNT."
    exit 1
fi

SEED_COUNTS="$("${MYSQL[@]}" -Nse "
SELECT
 (SELECT COUNT(*) FROM role),
 (SELECT COUNT(*) FROM station),
 (SELECT COUNT(*) FROM person),
 (SELECT COUNT(*) FROM account),
 (SELECT COUNT(*) FROM officer)
")"

if [[ "$SEED_COUNTS" != $'4\t2\t4\t4\t3' ]]; then
    echo "SAFETY STOP: seed data does not match the expected untouched baseline."
    echo "Observed counts: $SEED_COUNTS"
    exit 1
fi

echo "Safety checks passed: database exists, 15 tables, expected seed counts."
echo "Each test uses a transaction. Successful tests are rolled back."
echo "Expected constraint failures close their connection and roll back."
echo

run_test() {
    local name="$1"
    local expected="$2"

    cat > "$SQL_FILE"

    {
        printf 'START TRANSACTION;\n'
        cat "$SQL_FILE"
        printf '\nROLLBACK;\n'
    } | "${MYSQL[@]}" >"$OUT_FILE" 2>"$ERR_FILE"
    local rc=$?

    if [[ "$expected" == "SUCCESS" ]]; then
        if [[ $rc -eq 0 ]]; then
            PASS=$((PASS + 1))
            printf 'PASS  %s\n' "$name"
        else
            FAIL=$((FAIL + 1))
            printf 'FAIL  %s (unexpected SQL error)\n' "$name"
            sed -n '1,4p' "$ERR_FILE"
        fi
    else
        if [[ $rc -ne 0 ]] && grep -Eq "$expected" "$ERR_FILE"; then
            PASS=$((PASS + 1))
            printf 'PASS  %s (expected error)\n' "$name"
        else
            FAIL=$((FAIL + 1))
            printf 'FAIL  %s (expected error pattern: %s)\n' "$name" "$expected"
            sed -n '1,4p' "$ERR_FILE"
        fi
    fi
}

# Helper SQL patterns are deliberately repeated in each test so every
# test is independent and can be rolled back without persistent fixtures.

run_test "Operational report: valid insert" SUCCESS <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES
('AUTO-RPT-001','CITIZEN',4,'Automated test report','Synthetic test record');
SQL

run_test "Operational report: duplicate reference rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES
('AUTO-RPT-002','CITIZEN',4,'First report','Synthetic test record');
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES
('AUTO-RPT-002','OFFICER',1,'Duplicate report','Synthetic test record');
SQL

run_test "Operational report: REJECTED without reason rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description, status)
VALUES
('AUTO-RPT-003','CITIZEN',4,'Rejected report','Synthetic test record','REJECTED');
SQL

run_test "Operational report: whitespace rejection reason rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description, status, rejection_reason)
VALUES
('AUTO-RPT-004','CITIZEN',4,'Rejected report','Synthetic test record','REJECTED','   ');
SQL

run_test "Report person: duplicate involvement rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-005','CITIZEN',4,'Person test','Synthetic test record');
INSERT INTO report_person (report_id,person_id,involvement_type,created_by_account_id)
SELECT report_id,4,'WITNESS',1 FROM operational_report WHERE report_reference='AUTO-RPT-005';
INSERT INTO report_person (report_id,person_id,involvement_type,created_by_account_id)
SELECT report_id,4,'WITNESS',1 FROM operational_report WHERE report_reference='AUTO-RPT-005';
SQL

run_test "Report person: blank involvement rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-006','CITIZEN',4,'Person test','Synthetic test record');
INSERT INTO report_person (report_id,person_id,involvement_type,created_by_account_id)
SELECT report_id,4,'   ',1 FROM operational_report WHERE report_reference='AUTO-RPT-006';
SQL

run_test "Report access: duplicate active grant rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-007','CITIZEN',4,'Access test','Synthetic test record');
INSERT INTO report_access (report_id,officer_account_id,granted_by_account_id)
SELECT report_id,1,3 FROM operational_report WHERE report_reference='AUTO-RPT-007';
INSERT INTO report_access (report_id,officer_account_id,granted_by_account_id)
SELECT report_id,1,3 FROM operational_report WHERE report_reference='AUTO-RPT-007';
SQL

run_test "Report access: revoked grant can be reissued" SUCCESS <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-008','CITIZEN',4,'Access test','Synthetic test record');
INSERT INTO report_access
(report_id,officer_account_id,granted_by_account_id,granted_at,revoked_by_account_id,revoked_at)
SELECT report_id,1,3,'2026-01-01 09:00:00',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-008';
INSERT INTO report_access (report_id,officer_account_id,granted_by_account_id)
SELECT report_id,1,3 FROM operational_report WHERE report_reference='AUTO-RPT-008';
SQL

run_test "Report access: incomplete revocation rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-009','CITIZEN',4,'Access test','Synthetic test record');
INSERT INTO report_access
(report_id,officer_account_id,granted_by_account_id,revoked_at)
SELECT report_id,1,3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-009';
SQL

run_test "Report station assignment: second active assignment rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-010','CITIZEN',4,'Station test','Synthetic test record');
INSERT INTO report_station_assignment
(report_id,station_id,assigned_by_account_id,assignment_reason)
SELECT report_id,1,3,'Initial assignment'
FROM operational_report WHERE report_reference='AUTO-RPT-010';
INSERT INTO report_station_assignment
(report_id,station_id,assigned_by_account_id,assignment_reason)
SELECT report_id,2,3,'Second assignment'
FROM operational_report WHERE report_reference='AUTO-RPT-010';
SQL

run_test "Report station assignment: ended assignment can be replaced" SUCCESS <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-011','CITIZEN',4,'Station test','Synthetic test record');
INSERT INTO report_station_assignment
(report_id,station_id,assigned_by_account_id,assigned_at,ended_by_account_id,ended_at,assignment_reason)
SELECT report_id,1,3,'2026-01-01 09:00:00',3,'2026-01-02 09:00:00','First assignment ended'
FROM operational_report WHERE report_reference='AUTO-RPT-011';
INSERT INTO report_station_assignment
(report_id,station_id,assigned_by_account_id,assignment_reason)
SELECT report_id,2,3,'Replacement assignment'
FROM operational_report WHERE report_reference='AUTO-RPT-011';
SQL

run_test "Report station assignment: blank reason rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-012','CITIZEN',4,'Station test','Synthetic test record');
INSERT INTO report_station_assignment
(report_id,station_id,assigned_by_account_id,assignment_reason)
SELECT report_id,1,3,'   '
FROM operational_report WHERE report_reference='AUTO-RPT-012';
SQL

run_test "Conversion request: valid pending request" SUCCESS <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-013','CITIZEN',4,'Conversion test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification)
SELECT report_id,1,'Synthetic conversion justification'
FROM operational_report WHERE report_reference='AUTO-RPT-013';
SQL

run_test "Conversion request: second pending request rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-014','CITIZEN',4,'Conversion test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification)
SELECT report_id,1,'First pending request'
FROM operational_report WHERE report_reference='AUTO-RPT-014';
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification)
SELECT report_id,2,'Second pending request'
FROM operational_report WHERE report_reference='AUTO-RPT-014';
SQL

run_test "Conversion request: new pending request after approval allowed" SUCCESS <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-015','CITIZEN',4,'Conversion test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved request','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-015';
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification)
SELECT report_id,2,'New pending request after approval'
FROM operational_report WHERE report_reference='AUTO-RPT-015';
SQL

run_test "Conversion request: pending request with decision details rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-016','CITIZEN',4,'Conversion test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,decided_by_account_id)
SELECT report_id,1,'Pending request with invalid decision',3
FROM operational_report WHERE report_reference='AUTO-RPT-016';
SQL

run_test "Conversion request: blank justification rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-017','CITIZEN',4,'Conversion test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification)
SELECT report_id,1,'   '
FROM operational_report WHERE report_reference='AUTO-RPT-017';
SQL

run_test "Police case: valid approved conversion relationship" SUCCESS <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-018','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-018';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-018',c.conversion_request_id,c.report_id,1,'Synthetic case',3
FROM case_conversion_request c
JOIN operational_report r ON r.report_id=c.report_id
WHERE r.report_reference='AUTO-RPT-018';
SQL

run_test "Police case: mismatched conversion request/report rejected" 'ERROR 1452' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES
('AUTO-RPT-019A','CITIZEN',4,'Case test A','Synthetic test record'),
('AUTO-RPT-019B','CITIZEN',4,'Case test B','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-019A';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-019',c.conversion_request_id,r.report_id,1,'Mismatched case',3
FROM case_conversion_request c
JOIN operational_report r ON r.report_reference='AUTO-RPT-019B'
WHERE c.report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-019A');
SQL

run_test "Police case: CLOSED without closed_at rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-020','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-020';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,case_status,opened_by_account_id)
SELECT 'AUTO-CASE-020',conversion_request_id,report_id,1,'Invalid closure','CLOSED',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-020');
SQL

run_test "Police case: closed_at before opened_at rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-021','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-021';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,case_status,opened_by_account_id,opened_at,closed_at)
SELECT 'AUTO-CASE-021',conversion_request_id,report_id,1,'Invalid closure time','CLOSED',3,'2026-01-03 09:00:00','2026-01-02 09:00:00'
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-021');
SQL

run_test "Case person: duplicate involvement rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-022','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-022';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-022',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-022');
INSERT INTO case_person (case_id,person_id,involvement_type,created_by_account_id)
SELECT case_id,4,'WITNESS',3 FROM police_case WHERE case_reference='AUTO-CASE-022';
INSERT INTO case_person (case_id,person_id,involvement_type,created_by_account_id)
SELECT case_id,4,'WITNESS',3 FROM police_case WHERE case_reference='AUTO-CASE-022';
SQL

run_test "Case person: blank involvement rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-023','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-023';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-023',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-023');
INSERT INTO case_person (case_id,person_id,involvement_type,created_by_account_id)
SELECT case_id,4,'   ',3 FROM police_case WHERE case_reference='AUTO-CASE-023';
SQL

run_test "Case assignment: second active approved lead rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-024','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-024';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-024',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-024');
INSERT INTO case_assignment
(case_id,officer_account_id,recommended_by_account_id,approved_by_account_id,assignment_status,recommendation_reason,recommended_at,decided_at,started_at)
SELECT case_id,1,3,3,'APPROVED','First lead assignment','2026-01-02 09:00:00','2026-01-02 10:00:00','2026-01-02 10:00:00'
FROM police_case WHERE case_reference='AUTO-CASE-024';
INSERT INTO case_assignment
(case_id,officer_account_id,recommended_by_account_id,approved_by_account_id,assignment_status,recommendation_reason,recommended_at,decided_at,started_at)
SELECT case_id,2,3,3,'APPROVED','Second lead assignment','2026-01-02 09:00:00','2026-01-02 10:00:00','2026-01-02 10:00:00'
FROM police_case WHERE case_reference='AUTO-CASE-024';
SQL

run_test "Case assignment: approved without decision details rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-025','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-025';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-025',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-025');
INSERT INTO case_assignment
(case_id,officer_account_id,recommended_by_account_id,assignment_status,recommendation_reason)
SELECT case_id,1,3,'APPROVED','Invalid approval'
FROM police_case WHERE case_reference='AUTO-CASE-025';
SQL

run_test "Case assignment: blank recommendation rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-026','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-026';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-026',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-026');
INSERT INTO case_assignment
(case_id,officer_account_id,recommended_by_account_id,recommendation_reason)
SELECT case_id,1,3,'   '
FROM police_case WHERE case_reference='AUTO-CASE-026';
SQL

run_test "Case assignment: decision before recommendation rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-027','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-027';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-027',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-027');
INSERT INTO case_assignment
(case_id,officer_account_id,recommended_by_account_id,approved_by_account_id,assignment_status,recommendation_reason,recommended_at,decided_at,started_at)
SELECT case_id,1,3,3,'APPROVED','Invalid chronology','2026-01-03 10:00:00','2026-01-02 10:00:00','2026-01-03 11:00:00'
FROM police_case WHERE case_reference='AUTO-CASE-027';
SQL

run_test "Case station: duplicate active authorisation rejected" 'ERROR 1062' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-028','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-028';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-028',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-028');
INSERT INTO case_station
(case_id,station_id,authorised_by_account_id,authorisation_reason)
SELECT case_id,2,3,'First authorisation'
FROM police_case WHERE case_reference='AUTO-CASE-028';
INSERT INTO case_station
(case_id,station_id,authorised_by_account_id,authorisation_reason)
SELECT case_id,2,3,'Duplicate authorisation'
FROM police_case WHERE case_reference='AUTO-CASE-028';
SQL

run_test "Case station: revoked authorisation can be reissued" SUCCESS <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-029','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-029';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-029',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-029');
INSERT INTO case_station
(case_id,station_id,authorised_by_account_id,authorised_at,revoked_by_account_id,revoked_at,authorisation_reason)
SELECT case_id,2,3,'2026-01-01 09:00:00',3,'2026-01-02 09:00:00','First authorisation revoked'
FROM police_case WHERE case_reference='AUTO-CASE-029';
INSERT INTO case_station
(case_id,station_id,authorised_by_account_id,authorisation_reason)
SELECT case_id,2,3,'Replacement authorisation'
FROM police_case WHERE case_reference='AUTO-CASE-029';
SQL

run_test "Case station: incomplete revocation rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-030','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-030';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-030',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-030');
INSERT INTO case_station
(case_id,station_id,authorised_by_account_id,revoked_at,authorisation_reason)
SELECT case_id,2,3,'2026-01-02 09:00:00','Invalid revocation'
FROM police_case WHERE case_reference='AUTO-CASE-030';
SQL

run_test "Case station: blank authorisation reason rejected" 'ERROR 3819' <<'SQL'
INSERT INTO operational_report
(report_reference, source_type, submitted_by_account_id, report_title, description)
VALUES ('AUTO-RPT-031','CITIZEN',4,'Case test','Synthetic test record');
INSERT INTO case_conversion_request
(report_id,requested_by_account_id,request_justification,request_status,decided_by_account_id,decision_at)
SELECT report_id,1,'Approved conversion','APPROVED',3,'2026-01-02 09:00:00'
FROM operational_report WHERE report_reference='AUTO-RPT-031';
INSERT INTO police_case
(case_reference,conversion_request_id,report_id,station_id,case_title,opened_by_account_id)
SELECT 'AUTO-CASE-031',conversion_request_id,report_id,1,'Synthetic case',3
FROM case_conversion_request WHERE report_id=(SELECT report_id FROM operational_report WHERE report_reference='AUTO-RPT-031');
INSERT INTO case_station
(case_id,station_id,authorised_by_account_id,authorisation_reason)
SELECT case_id,2,3,'   '
FROM police_case WHERE case_reference='AUTO-CASE-031';
SQL

echo
echo "========================================"
printf 'RESULT: %s passed, %s failed\n' "$PASS" "$FAIL"
echo "========================================"

if [[ "$FAIL" -gt 0 ]]; then
    exit 1
fi
