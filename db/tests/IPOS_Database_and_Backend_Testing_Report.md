# IPOS Database and Backend Testing Report

**Project:** Integrated Police Operations System (IPOS) / PoliceOps Lesotho  
**Report type:** Development testing record  
**Status:** In progress  
**Last updated:** 8 December 2026  
**Primary validation database:** `ipos_migration_validation_v3`  
**Main database deployment status:** **NOT DEPLOYED**

---

## 1. Purpose

This report records tests performed during IPOS development, why they were performed, expected and observed outcomes, errors encountered, corrections or follow-up actions, and outstanding work.

This is a working technical record. Update it as testing continues. A database constraint test does not, by itself, prove that the corresponding application workflow is implemented or secure.

### Result terminology

- **Passed:** The observed result matched the expected result.
- **Failed:** The test did not produce the expected result.
- **Blocked:** A prerequisite prevented the test from being completed.
- **Pending:** The test has not yet been performed or verified.

An error is a passed result when the test was specifically designed to confirm that invalid data is rejected.

## 2. Scope and environment

### Components covered

- Foundation database schema.
- Backend authentication and protected endpoints.
- Report and case migration schema in `db/003_report_case_schema.sql`.
- Case assignment constraints.
- Case-person relationships.
- Cross-station case authorisation.

### Known environment

| Item | Recorded value |
|---|---|
| Operating system | Ubuntu |
| Database | MySQL |
| Backend framework | FastAPI |
| Validation database | `ipos_migration_validation_v3` |
| Migration | `db/003_report_case_schema.sql` |
| Migration validation record | `db/tests/report_case_migration_validation.md` |
| Foundation test script | `db/tests/test_foundation_schema.sh` |

The migration tests in this report were performed against the isolated validation database, not the main `ipos` database.

### Evidence limitation

This report uses test results recorded in the project history. Where exact commands, timestamps, full error output, or individual test names are unavailable, they are marked as not recorded rather than reconstructed.

## 3. Test summary

| Test area | Recorded result | Notes |
|---|---|---|
| Foundation database schema | 25 passed, 0 failed | Aggregate result from `test_foundation_schema.sh` |
| Authentication and protected backend endpoints | Passed | Individual test inventory is not available in the current record |
| Report and case migration constraints | 67 automated tests passed, 0 failed | Four suites: 31 selected constraint/lifecycle tests, 9 representative invalid-FK tests, 2 representative FK RESTRICT tests, and 25 extended FK tests; see section 6 |
| Case assignment (`case_assignment`) | Database validation completed | Backend officer eligibility remains outstanding |
| Case-person (`case_person`) | 7 tests passed | Isolated validation database |
| Case-station (`case_station`) | 11 tests passed | Isolated validation database |
| Full migration test suite | Pending | Individual groups passing does not prove full-suite completion |
| Migration rollback | Pending | Required before deployment consideration |
| Application permissions for all new tables | Pending | Must be verified |
| End-to-end report-to-case workflow | Pending | Database tests are not end-to-end tests |

## 4. Foundation database schema tests

**Purpose:** Check that the core IPOS database structure is created and validated as expected. The foundation includes core entities such as accounts, roles, officers, stations, persons, and audit records.

**Recorded result:** **25 passed, 0 failed.**

**Test script:** `db/tests/test_foundation_schema.sh`

The available record confirms the aggregate result but does not include all 25 individual test names, expected values, actual values, or individual error-and-fix history.

**Follow-up:** Add the individual cases from the test script or original output when available. Do not infer individual results from the aggregate count.

## 5. Backend authentication and protected endpoint tests

**Purpose:** Check that authentication is required for protected operations and that identity and role-based permissions are applied.

The project record states that the following are implemented:

- Login endpoint: `POST /auth/login`
- Argon2 password hashing
- JWT-based authentication
- Failed-login tracking and lockout behaviour
- Identity and role-based access control
- 29 permissions and four roles
- Health endpoints: `/health` and `/health/database`

Authentication and protected endpoint tests were recorded as passed.

**Evidence limitation:** The available record does not provide a complete test-by-test list, exact request payloads, response codes, or individual failure and fix history. Add the test output or test files when available. The implementation list is not a substitute for test evidence.

## 6. Report and case migration validation

**Purpose:** Verify that the report and case schema enforces its intended relational and data-integrity rules before deployment is considered.

**Migration:** `db/003_report_case_schema.sql`  
**Validation database:** `ipos_migration_validation_v3`

**Dedicated automated test suites**

- Dedicated test database: `ipos_report_case_automated_test_20261208`
- `db/tests/test_report_case_migration.sh`: **31 passed, 0 failed**
- `db/tests/test_report_case_foreign_keys.sh`: **9 passed, 0 failed**
- `db/tests/test_report_case_fk_restrict.sh`: **2 passed, 0 failed**
- `db/tests/test_foundation_foreign_keys_extended.sh`: **25 passed, 0 failed**
- **Combined result: 67 passed, 0 failed across four suites.**

The first suite tested selected database constraints and lifecycle transitions.
The second tested nine representative invalid foreign-key references, with
expected MySQL error 1452. The third tested representative foreign-key
RESTRICT behaviour for parent-row deletion and primary-key updates, with
expected MySQL error 1451. The fourth tested 25 targeted invalid foreign-key
references across foundation and migration tables. All 25 returned the
expected MySQL error 1452.

The final read-only verification confirmed that the synthetic foundation
records remained unchanged: 2 stations, 4 people, 4 accounts and 3 officers.
All nine migration tables contained zero rows. Successful test transactions
were rolled back; expected constraint failures closed their connections and
rolled back their open transactions.

**Coverage limitations:** These tests do not cover every foreign-key column
or relationship, every RESTRICT relationship, application workflows, backend
authorisation, application database permissions, migration rollback, or
deployment procedures. They are not a complete migration test suite.

Application workflows, backend authorisation, migration rollback,
application database permissions, and the full migration suite remain
outstanding.


The migration includes nine tables:

1. `operational_report`
2. `report_person`
3. `report_access`
4. `report_station_assignment`
5. `case_conversion_request`
6. `police_case`
7. `case_person`
8. `case_assignment`
9. `case_station`

### Recorded tests and findings

| Test or check | Why it was performed | Recorded result |
|---|---|---|
| Duplicate active case-station authorisation | Prevent duplicate active authorisations for a case/station pair | Rejected as expected |
| Duplicate case reference | Verify case references are unique | Rejected as expected |
| Duplicate report-to-case relationship | Prevent duplicate report/case relationships | Rejected as expected |
| Duplicate conversion-request-to-case relationship | Prevent duplicate conversion relationships | Rejected as expected |
| Mismatched conversion request/report pair | Prevent a case combining a request with a different report | Rejected by `fk_police_case_conversion_report`, MySQL error 1452 |
| Verify failed mismatched insert | Ensure rejected insert left no invalid case row | No `V3-CASE-FK-FAIL` case row found |
| Conversion-request constraints | Inspect request-table integrity rules | Inspected; detailed test inventory not recorded here |
| `police_case` constraints | Inspect case-table integrity rules | Inspected; detailed test inventory not recorded here |
| `report_station_assignment` constraints | Inspect station-assignment integrity rules | Inspected; detailed test inventory not recorded here |

### Conversion-request workflow note

Synthetic conversion request `6` remains pending in the validation database. It was created by the only active supervisor account in the synthetic validation data. It must not be approved by that same account because the workflow requires a different supervisor to review and decide the request.

### Outstanding work

- Complete validation of remaining report and case table constraints.
- Test application-level report assignment and conversion workflow.
- Review migration rollback and deployment procedure.
- Run the full migration test suite.
- Confirm application permissions against the new tables.

## 7. Case assignment validation (`case_assignment`)

**Purpose:** Check database-enforced rules for case assignment, including one active lead assignment per case, lifecycle consistency, and decision chronology.

### Recorded schema behaviour

- A generated active-case key and unique constraint enforce one active lead assignment per case.
- CHECK constraints enforce consistency among assignment status and lifecycle fields.
- The recommendation reason must be non-empty.
- Chronology rules are enforced by a database constraint.

### Recorded tests

| Test | Why it was performed | Expected result | Observed result |
|---|---|---|---|
| Duplicate active lead assignment | Prevent multiple active lead investigators for a case | Reject duplicate | Passed: MySQL error 1062 |
| APPROVED assignment missing approver or decision time | Prevent incomplete approval records | Reject invalid record | Passed: MySQL error 3819 |
| Incorrect assignment chronology | Prevent inconsistent event ordering | Reject invalid chronology | Passed: MySQL error 3819 |
| Assign account without officer profile | Check whether account FK alone guarantees officer eligibility | Determine whether database rejects or accepts account-only reference | Account 1 was accepted; test transaction rolled back |

### Findings and follow-up

The database foreign key to `account` does not prove that an assignee has an active officer profile or is on duty. The diagnostic test using citizen account `1` demonstrated this gap. The test transaction was rolled back.

A synthetic officer profile for account `2` was created in the isolated validation database for subsequent testing.

**No database fix is recorded for officer eligibility.** Backend logic must validate that an assignee has an eligible, active officer profile and the required duty status.

**Current status:** Database constraints were validated in the recorded tests. Backend officer eligibility validation remains outstanding.

## 8. Case-person relationship validation (`case_person`)

**Purpose:** Check that people can be associated with cases while preserving valid references, preventing duplicate involvement records of the same type, and rejecting blank involvement types.

### Recorded schema rules

- `case_id` references `police_case`.
- `person_id` references `person`.
- `created_by_account_id` references `account`.
- Unique key on `(case_id, person_id, involvement_type)`.
- CHECK constraint requires a non-whitespace `involvement_type`.

### Completed tests

| Test | Why it was performed | Expected result | Observed result |
|---|---|---|---|
| Insert valid witness relationship | Confirm a valid person can be linked to a case | Accept | Passed |
| Insert duplicate involvement for same case and person | Prevent duplicate same-type relationship | Reject | Passed: error 1062, `uq_case_person_involvement` |
| Insert different involvement type for same case and person | Confirm different involvement types are allowed | Accept | Passed: WITNESS and VICTIM both recorded |
| Insert whitespace-only involvement type | Reject blank relationship type | Reject | Passed: error 3819, `chk_case_person_involvement` |
| Reference nonexistent case | Enforce case referential integrity | Reject | Passed: error 1452, `fk_case_person_case` |
| Reference nonexistent person | Enforce person referential integrity | Reject | Passed: error 1452, `fk_case_person_person` |
| Reference nonexistent creator account | Enforce creator referential integrity | Reject | Passed: error 1452, `fk_case_person_creator` |

### Findings

- A person can be linked to an existing case.
- The same person can have different involvement types in one case.
- The same involvement type cannot be recorded twice for the same person and case.
- Blank and whitespace-only involvement types are rejected.
- Case, person, and creator account references must exist.

**Current status:** All seven observed tests passed. Tests were performed against `ipos_migration_validation_v3`, not the main database.

## 9. Case-station authorisation validation (`case_station`)

**Purpose:** Check cross-station authorisation integrity, duplicate prevention, revocation consistency, chronological validity, and retention of authorisation history.

### Recorded schema rules

- Foreign keys validate the case, station, authorising account, and optional revoking account.
- Generated `active_station_id` is populated while an authorisation is active and becomes NULL after revocation.
- Unique key on `(case_id, active_station_id)` permits only one active authorisation per case and station.
- CHECK constraint requires a non-empty authorisation reason.
- CHECK constraint requires the revoking account and revocation timestamp to be set together.
- CHECK constraint prevents revocation before authorisation.

### Completed tests

| Test | Why it was performed | Expected result | Observed result |
|---|---|---|---|
| Insert valid cross-station authorisation for case 2 and station 2 | Confirm a valid additional station can be authorised | Accept | Passed: record 4 created |
| Insert duplicate active authorisation for case 2 and station 2 | Prevent duplicate active authorisation | Reject | Passed: error 1062, `uq_case_station_active_authorisation` |
| Revoke active cross-station authorisation | Confirm revocation details can be recorded | Accept valid revocation | Passed: record 4 revoked |
| Re-authorise same station after revocation | Confirm history is retained and new active authorisation is allowed | Accept new record | Passed: record 6 created; record 4 retained |
| Set revocation timestamp without revoking account | Enforce paired revocation fields | Reject | Passed: error 3819, `chk_case_station_revocation` |
| Set revocation timestamp earlier than authorisation | Enforce chronology | Reject | Passed: error 3819, `chk_case_station_revocation_time` |
| Insert whitespace-only authorisation reason | Reject blank reason | Reject | Passed: error 3819, `chk_case_station_reason` |
| Reference nonexistent authorising account | Enforce authoriser referential integrity | Reject | Passed: error 1452, `fk_case_station_authoriser` |
| Reference nonexistent revoking account | Enforce revoker referential integrity | Reject | Passed: error 1452, `fk_case_station_revoker` |
| Reference nonexistent station using in-range ID `65535` | Enforce station referential integrity | Reject | Passed: error 1452, `fk_case_station_station` |
| Reference nonexistent case | Enforce case referential integrity | Reject | Passed: error 1452, `fk_case_station_case` |

### Error encountered and correction

An initial invalid-station test used ID `999999`. MySQL returned error `1264` because the value exceeded the `SMALLINT UNSIGNED` range. This did not test the foreign key.

The test was repeated using `65535`, which is within the column's numeric range but does not identify an existing station. MySQL then returned error `1452` from `fk_case_station_station`, confirming that the foreign key rejects a nonexistent station.

### History verification

The final query for case `V3-CASE-002` showed:

- Primary station: `1`.
- Station `2` authorisation record `4`: authorised at 09:00 and revoked at 11:00 on 2026-01-16.
- Station `2` authorisation record `6`: authorised at 12:00 on 2026-01-16 and still active.
- The revoked record remained stored alongside the new active record.

### Application-level gap

The database does not prevent the case's primary station from also being entered in `case_station`. Existing validation data includes station `1` in `case_station` even though it is the primary station for the case.

The backend must:

- Prevent the primary responsible station (`police_case.station_id`) from being added as an additional station.
- Enforce authorised station access scope when users access case information.
- Enforce permissions for granting and revoking station authorisations.

These requirements were not proven by the database tests and remain outstanding.

**Current status:** All eleven listed database tests passed. Primary-station exclusion and authorised access-scope requirements remain backend validation work.

## 10. Errors, corrections, and diagnostic findings

| Reference | What happened | Interpretation | Correction or follow-up |
|---|---|---|---|
| Station range test | Station ID `999999` returned MySQL error 1264 | Value was outside `SMALLINT UNSIGNED` range; FK was not tested | Retested with in-range nonexistent ID `65535`; FK rejected it with error 1452 |
| Case assignment eligibility | Citizen account `1` without officer profile was accepted as assignee | Account FK alone does not enforce officer eligibility | Test transaction rolled back; backend must validate officer profile and duty status |
| Case-station primary station | Primary station `1` exists in `case_station` for a case whose primary station is `1` | Schema does not enforce primary-station exclusion | Backend must prevent this and enforce access scope |
| Conversion request reviewer | Request `6` is pending and was created by the only active supervisor in test data | Same requester must not decide the request | Do not approve using that supervisor; use a different eligible supervisor when available |

The constraint errors in sections 7–9 were expected outcomes of negative tests. They are not application defects merely because MySQL returned an error.

## 11. Outstanding tests and work

- [x] Validate the documented report and case database constraints; results are recorded in the migration validation document and this report.
- [x] Create and run the dedicated automated report/case migration test suites: **67 passed, 0 failed across four scripts**. The test database was checked after execution; all nine migration tables contained zero test rows.
- [ ] Validate application-level report assignment and reassignment.
- [ ] Validate the report conversion request workflow.
- [ ] Verify that a requester cannot decide their own conversion request.
- [ ] Verify that a different authorised supervisor can approve or reject a request.
- [ ] Verify formal case creation occurs only after approval.
- [ ] Validate lead-investigator eligibility in backend logic, including officer profile and duty status.
- [ ] Validate backend exclusion of the primary station from additional-station authorisations.
- [ ] Validate station-scoped access to cases and case information.
- [ ] Validate permissions for granting and revoking station authorisations.
- [ ] Review and test migration rollback.
- [ ] Verify application database permissions against every new table.
- [ ] Run the full migration test suite.
- [ ] Record exact commands, expected output, actual output, and retest evidence for each remaining test.

## 12. Deployment status and release decision

**Current status: NOT DEPLOYED TO MAIN DATABASE.**

Earlier report and case migration validation work refers to the isolated database `ipos_migration_validation_v3`. The three dedicated automated test suites in section 6 ran against `ipos_report_case_automated_test_20261208`.

Passing isolated schema tests is not production deployment approval. Do not run the migration against the main database until the remaining validation, rollback review, permission review, and deployment procedure have been completed and reviewed.

## 13. How to maintain this report

For every new test, record:

1. Test ID and date.
2. Component and requirement being tested.
3. Reason for the test.
4. Preconditions and test data used.
5. Command, SQL statement, or API request executed.
6. Expected result.
7. Actual result, including exact error code and constraint name where applicable.
8. Pass/fail/blocked status.
9. Fix or explanation, if something unexpected occurred.
10. Retest result and evidence.

Do not describe an expected rejection as a defect. Do not describe a backend requirement as completed merely because a related database constraint passed. Keep the migration validation checklist and this detailed report aligned.

---

**End of current report.** This document remains in progress and must be updated as additional tests are completed.
