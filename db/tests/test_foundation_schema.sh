#!/usr/bin/env bash
# Tests for the IPOS Sprint 1 foundation schema.
#
# Ubuntu usage (run from the ipos/db folder):
#     sudo bash tests/test_foundation_schema.sh
#
# SAFETY: the tests run in a SEPARATE database called ipos_test, with its
# own user ipos_test_app. Your real `ipos` database and `ipos_app` user are
# never touched. The test database and user are removed when the script
# finishes, even if a test fails.
#
# WHY sudo: on Ubuntu, MySQL's root account has no password; it trusts the
# operating-system identity (auth_socket), so only the OS root user (sudo)
# can log in as MySQL root.
set -uo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
TEST_DB="ipos_test"
TEST_USER="ipos_test_app"
APP_PW="test_only_pw"

ADMIN=(sudo mysql --defaults-file=/etc/mysql/debian.cnf)
ADM=("${ADMIN[@]}" "$TEST_DB")
APP=(mysql -u"$TEST_USER" -p"$APP_PW" "$TEST_DB")
pass=0; fail=0

if ! "${ADMIN[@]}" -e "SELECT 1" >/dev/null 2>&1; then
  echo "Cannot connect using the configured MySQL administrator credentials."
  echo "Check /etc/mysql/debian.cnf and MySQL service status."
  echo "Run: sudo bash $0"
  exit 2
fi

cleanup() {
  "${ADMIN[@]}" -e "DROP DATABASE IF EXISTS $TEST_DB; DROP USER IF EXISTS '$TEST_USER'@'localhost';" >/dev/null 2>&1
}
trap cleanup EXIT
cleanup

# Rewrites the real names (ipos, ipos_app) to the test names so the
# production-style scripts can be tested without touching the real ones.
to_test() { sed -E "s/\bipos_app\b/$TEST_USER/g; s/\bipos\b/$TEST_DB/g" "$@"; }

run() { local -n c=$1; "${c[@]}" -e "$2" 2>&1; }

expect_ok() {   # name  client  SQL
  local out status
  if out="$(run "$2" "$3")"; then
    echo "PASS  $1"; pass=$((pass+1))
  else
    status=$?
    echo "FAIL  $1  (exit $status) -> ${out:-<no output>}"
    fail=$((fail+1))
  fi
}
expect_err() {  # name  client  ERRNO  SQL
  local out status
  if out="$(run "$2" "$4")"; then status=0; else status=$?; fi
  if [ "$status" -ne 0 ] && printf '%s\\n' "$out" | grep -q "^ERROR $3 "; then
    echo "PASS  $1  (rejected with error $3)"; pass=$((pass+1))
  else
    echo "FAIL  $1  -> expected error $3, got: ${out:-<no error>}"
    fail=$((fail+1))
  fi
}

echo "== Build (in database $TEST_DB) =="
if out="$(to_test "$DIR/001_foundation_schema.sql" | "${ADMIN[@]}" 2>&1)"; then
  echo "PASS  T01 schema applies cleanly"; pass=$((pass+1))
else
  echo "FAIL  T01 schema applies cleanly -> $out"
  exit 1
fi

echo "== Reference data and constraints (as administrator) =="
n="$("${ADM[@]}" -N -e 'SELECT COUNT(*) FROM role')"
[ "$n" = "4" ] && { echo "PASS  T02 four roles seeded"; pass=$((pass+1)); } || { echo "FAIL  T02 roles=$n"; fail=$((fail+1)); }

expect_ok  "T03 insert person + citizen account" ADM \
 "INSERT INTO person (first_name,last_name,national_id) VALUES ('Thabo','Mokoena','ID-0001');
  INSERT INTO account (person_id,role_id,email,password_hash) VALUES (1,1,'thabo@example.com','x');"
expect_err "T04 duplicate email rejected" ADM 1062 \
 "INSERT INTO person (first_name,last_name) VALUES ('A','B');
  INSERT INTO account (person_id,role_id,email,password_hash) VALUES (LAST_INSERT_ID(),1,'thabo@example.com','x');"
expect_err "T05 email uniqueness ignores letter case" ADM 1062 \
 "INSERT INTO person (first_name,last_name) VALUES ('C','D');
  INSERT INTO account (person_id,role_id,email,password_hash) VALUES (LAST_INSERT_ID(),1,'THABO@EXAMPLE.COM','x');"
expect_err "T06 a person cannot have two accounts" ADM 1062 \
 "INSERT INTO account (person_id,role_id,email,password_hash) VALUES (1,1,'second@example.com','x');"
expect_ok  "T07 many people may have no national_id (NULL)" ADM \
 "INSERT INTO person (first_name,last_name) VALUES ('N1','X'),('N2','Y');"
expect_err "T08 duplicate national_id rejected" ADM 1062 \
 "INSERT INTO person (first_name,last_name,national_id) VALUES ('Dup','Id','ID-0001');"
expect_err "T09 account with unknown role rejected" ADM 1452 \
 "INSERT INTO person (first_name,last_name) VALUES ('E','F');
  INSERT INTO account (person_id,role_id,email,password_hash) VALUES (LAST_INSERT_ID(),99,'e@example.com','x');"

echo "== Officer =="
expect_ok  "T10 station + officer account + officer profile" ADM \
 "INSERT INTO station (name,district) VALUES ('Maseru Central','Maseru');
  INSERT INTO person (first_name,last_name) VALUES ('Lineo','Mphutlane');
  SET @p = LAST_INSERT_ID();
  INSERT INTO account (person_id,role_id,email,password_hash) VALUES (@p,2,'lineo@example.com','x');
  INSERT INTO officer (account_id,station_id,service_number,officer_rank)
    VALUES (LAST_INSERT_ID(),1,'LMPS-001','Constable');"
expect_err "T11 duplicate service number rejected" ADM 1062 \
 "INSERT INTO person (first_name,last_name) VALUES ('G','H');
  SET @p = LAST_INSERT_ID();
  INSERT INTO account (person_id,role_id,email,password_hash) VALUES (@p,2,'g@example.com','x');
  INSERT INTO officer (account_id,station_id,service_number,officer_rank)
    VALUES (LAST_INSERT_ID(),1,'LMPS-001','Sergeant');"
expect_err "T12 invalid duty_status rejected" ADM 1265 \
 "UPDATE officer SET duty_status='ASLEEP' WHERE officer_id=1;"
expect_err "T13 referenced person cannot be deleted" ADM 1451 \
 "DELETE FROM person WHERE person_id=1;"

echo "== Audit log =="
expect_ok  "T14 audit entry with no actor, and with an actor" ADM \
 "INSERT INTO audit_log (action,details) VALUES ('LOGIN_FAILED', JSON_OBJECT('email','nobody@example.com'));
  INSERT INTO audit_log (actor_id,action,entity_type,entity_id) VALUES (1,'LOGIN_SUCCESS','account','1');"
expect_err "T15 audit entry with unknown actor rejected" ADM 1452 \
 "INSERT INTO audit_log (actor_id,action) VALUES (9999,'LOGIN_SUCCESS');"
expect_err "T16 trigger blocks UPDATE even for administrator" ADM 1644 \
 "UPDATE audit_log SET action='TAMPERED' WHERE audit_id=1;"
expect_err "T17 trigger blocks DELETE even for administrator" ADM 1644 \
 "DELETE FROM audit_log WHERE audit_id=1;"

echo "== Application user (least privilege) =="
if out="$(to_test "$DIR/002_app_user_permissions.sql" | sed "s/CHANGE_ME_BEFORE_USE/$APP_PW/" | "${ADMIN[@]}" 2>&1)"; then
  echo "PASS  T18 permissions script applies cleanly"; pass=$((pass+1))
else
  echo "FAIL  T18 permissions script -> $out"
  fail=$((fail+1))
fi
expect_ok  "T19 app user can append to audit_log" APP \
 "INSERT INTO audit_log (actor_id,action) VALUES (1,'PERSON_VIEWED');"
expect_err "T20 app user cannot UPDATE audit_log (privilege)" APP 1142 \
 "UPDATE audit_log SET action='X' WHERE audit_id=1;"
expect_err "T21 app user cannot DELETE audit_log (privilege)" APP 1142 \
 "DELETE FROM audit_log WHERE audit_id=1;"
expect_err "T22 app user cannot DELETE a person (privilege)" APP 1142 \
 "DELETE FROM person WHERE person_id=2;"
expect_err "T23 app user cannot change roles (privilege)" APP 1142 \
 "INSERT INTO role (name) VALUES ('ROOT');"
expect_ok  "T24 app user can update account lock fields" APP \
 "UPDATE account SET failed_attempts=3, locked_until=NOW() WHERE account_id=1;"
expect_err "T25 failed_attempts cannot go below zero" ADM 1690 \
 "UPDATE account SET failed_attempts = failed_attempts - 1 WHERE failed_attempts=0;"

echo
echo "Result: $pass passed, $fail failed"
echo "(Test database $TEST_DB and user $TEST_USER are removed now.)"
[ "$fail" -eq 0 ]
