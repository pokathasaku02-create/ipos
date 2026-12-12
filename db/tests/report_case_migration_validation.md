# Report and Case Schema Migration Validation

**Migration:** `db/003_report_case_schema.sql`  
**Validation database:** `ipos_migration_validation_v3`  
**Main database:** `ipos`  
**Validation status:** Isolated database validation in progress  
**Last updated:** 2026-12-07

## 1. Scope and environment

The Report and Case schema migration was tested in the separate
`ipos_migration_validation_v3` database.

The migration has NOT been applied to the main `ipos` database.

The migration introduces these nine tables:

- `operational_report`
- `report_person`
- `report_access`
- `report_station_assignment`
- `case_conversion_request`
- `police_case`
- `case_person`
- `case_assignment`
- `case_station`

## 2. Completed validation checks

The following checks have been completed and their outcomes observed.

| Check | Expected result | Observed result |
|---|---|---|
| Duplicate active case-station authorisation | Reject duplicate | Passed |
| Duplicate case reference | Reject duplicate | Passed |
| Duplicate report-to-case relationship | Reject duplicate | Passed |
| Duplicate conversion-request-to-case relationship | Reject duplicate | Passed |
| Mismatched conversion request/report pair | Reject invalid pair | Passed |
| Verify failed mismatched insert left no case record | No matching case row | Passed |

### Composite foreign-key test details

The `police_case` table defines this composite foreign key:

`(conversion_request_id, report_id)` references
`case_conversion_request (conversion_request_id, report_id)`.

Test records:

- Conversion request `6` references report `4`.
- Report `5` exists independently and has no matching conversion request.
- An attempted case insert paired request `6` with report `5`.

Observed result:

- MySQL rejected the insert with error `1452`.
- The reported constraint was `fk_police_case_conversion_report`.
- A subsequent query for case reference `V3-CASE-FK-FAIL` returned no rows.

This confirms that the database rejects a case whose conversion request
and report do not form a valid pair.

## 3. Relevant schema rules inspected

### `case_conversion_request`

- A conversion request must reference an existing report.
- Only one pending conversion request is allowed per report.
- A pending request must not contain decision details.
- An approved request requires a decision-maker and decision time.
- A rejected request requires a decision-maker, decision time, and non-empty rejection reason.
- The request justification cannot be empty.

### `police_case`

- Case references must be unique.
- A report can be linked to only one case.
- A conversion request can be linked to only one case.
- The conversion request/report pair must match.
- The opener and station must reference existing records.
- Closed cases require a closure timestamp.
- Non-closed cases must not have a closure timestamp.
- Closure time cannot precede opening time.

### `report_station_assignment`

- Only one active station assignment is allowed per report.
- Assignment and ending account references must be valid.
- Assignment reason cannot be empty.
- Ending account and ending timestamp must either both be null or both be populated.
- Ending time cannot precede assignment time.

## 4. Workflow considerations

The intended application workflow requires:

1. A report to be received and triaged.
2. A supervisor to assign the report to a station.
3. An officer to submit a conversion request.
4. A supervisor other than the requester to review and decide the request.
5. A formal case to be created only after approval.

Some workflow rules are not enforced directly by the inspected database constraints.
They must also be enforced by backend application logic.

The synthetic request `6` remains pending. It was created by the only active
supervisor account in the validation data. It must not be approved by that
same account.

## 5. Outstanding validation work

- Review any remaining report and case constraint coverage, including untested lifecycle branches and foreign-key relationships not covered by the current targeted tests.
- [x] Create and run the dedicated automated report/case migration test suites: **67 passed, 0 failed across four scripts**. The suites ran against `ipos_report_case_automated_test_20261208`.
- Validate the application-level report assignment and conversion workflow.
- Case-assignment database constraints validated; officer eligibility remains a backend validation requirement; see section 7.
- Case-person relationship validation completed; see section 8.
- Cross-station authorisation history and database constraints validated; see section 9. Backend enforcement of primary-station exclusion and authorised access scope remains outstanding.
- Review migration rollback and deployment procedure.
- Run the full migration test suite before considering deployment.
- Confirm application permissions against the new tables.

### Dedicated automated test suites

**Combined result: 67 passed, 0 failed.**

All four suites ran against the dedicated test database:
`ipos_report_case_automated_test_20261208`.

| Test suite | Script | Result |
|---|---|---:|
| Selected constraints and lifecycle transitions | `db/tests/test_report_case_migration.sh` | 31 passed, 0 failed |
| Representative invalid foreign-key references | `db/tests/test_report_case_foreign_keys.sh` | 9 passed, 0 failed |
| Representative foreign-key RESTRICT behaviour | `db/tests/test_report_case_fk_restrict.sh` | 2 passed, 0 failed |
| Extended foundation and migration foreign-key references | `db/tests/test_foundation_foreign_keys_extended.sh` | 25 passed, 0 failed |
| **Combined** | **Four scripts** | **67 passed, 0 failed** |

The first suite tested selected CHECK constraints, unique constraints and
valid lifecycle transitions across the nine report and case migration tables.
The second tested nine representative invalid foreign-key references,
with the expected MySQL error 1452. The third verified representative
parent-row DELETE and primary-key UPDATE restrictions, with the expected
MySQL error 1451. The fourth tested 25 targeted invalid foreign-key
references across foundation and migration tables, including account,
officer, report, conversion-request, case, case-person, case-assignment and
case-station relationships. All 25 returned the expected MySQL error 1452.

The tests used transactions. Successful test changes were rolled back;
expected constraint failures were tested using connections that closed and
rolled back their open transactions. The final read-only count check confirmed
that the foundation test records remained at 2 stations, 4 people, 4 accounts
and 3 officers, and that all nine migration tables contained zero rows.

**Coverage limitations:** The foreign-key tests do not cover every foreign-key
column or every relationship. The RESTRICT tests cover a representative
relationship, not every foreign key. These suites do not establish that
application workflows, backend authorisation, application database
permissions, migration rollback, or deployment procedures are correct.
They are not a complete migration test suite.

Application-level workflow testing, backend authorisation testing, migration
rollback review, application database permission review, and the full
migration suite remain outstanding.

## 6. Deployment status

**NOT DEPLOYED TO MAIN DATABASE.**

Earlier migration validation work in this document refers to the isolated
validation database `ipos_migration_validation_v3`. The three dedicated
automated test suites documented above ran against
`ipos_report_case_automated_test_20261208`.

Do not treat isolated schema validation as production deployment approval.

## 7. Case assignment validation

### Schema rules inspected

The `case_assignment` table includes:

- A foreign key from `case_id` to `police_case`.
- A foreign key from `officer_account_id` to `account`.
- Foreign keys for the recommending and approving accounts.
- A generated `active_case_id` that contains the case ID only for APPROVED assignments whose `ended_at` is NULL.
- A unique constraint on `active_case_id`, allowing only one active lead assignment per case.
- A CHECK constraint enforcing valid assignment lifecycle fields.
- A CHECK constraint requiring a non-empty recommendation reason.
- A CHECK constraint enforcing assignment timestamp chronology.

### Completed tests

| Test | Expected result | Observed result |
|---|---|---|
| Existing assignment history | Preserve ended assignments | Passed |
| Second active lead for same case | Reject duplicate | Passed |
| APPROVED assignment without approver and decision time | Reject invalid lifecycle | Passed |
| Decision time before recommendation time | Reject invalid chronology | Passed |
| Citizen account without officer profile used as assignee | Reject invalid officer | Failed: insert was accepted |
| Nonexistent case reference (`999999`) | Reject via `fk_case_assignment_case` (error 1452) | PASS |
| Nonexistent assigned officer account (`999999`) | Reject via `fk_case_assignment_officer` (error 1452) | PASS |
| Nonexistent recommending account (`999999`) | Reject via `fk_case_assignment_recommender` (error 1452) | PASS |
| Nonexistent approving account (`999999`) | Reject via `fk_case_assignment_approver` (error 1452) | PASS |

### Officer eligibility finding

The `officer_account_id` foreign key references `account(account_id)`, not
`officer(account_id)`.

A negative test attempted to create a pending assignment for citizen
account `1`, which had no officer profile. MySQL accepted the insert.
The test was rolled back, and a subsequent query confirmed that no
citizen assignment remained.

A synthetic officer profile was created for account `2` in the isolated
validation database:

- Service number: `V3-OFFICER-002`
- Station: `1`
- Rank: `CONSTABLE`
- Duty status: `ON_DUTY`

The database constraint alone does not guarantee that an assigned account
has an officer profile, is active, or has an eligible duty status.
Backend validation must enforce the applicable officer eligibility rules.

### Current validation status

The one-active-lead, assignment lifecycle, and chronology constraints
passed the observed tests.

Officer eligibility remains an identified schema/application validation gap.

## 8. Case-person relationship validation

### Schema rules inspected

The `case_person` table includes:

- A foreign key from `case_id` to `police_case(case_id)`.
- A foreign key from `person_id` to `person(person_id)`.
- A foreign key from `created_by_account_id` to `account(account_id)`.
- A unique constraint on `(case_id, person_id, involvement_type)`.
- A CHECK constraint requiring `involvement_type` to contain at least one non-whitespace character.
- An auto-increment primary key, `case_person_id`.
- Optional `involvement_notes` and an automatically populated `created_at` timestamp.

### Completed tests

| Test | Expected result | Observed result |
|---|---|---|
| Insert valid witness relationship | Accept record | Passed |
| Insert duplicate involvement for same case and person | Reject duplicate | Passed: error 1062, `uq_case_person_involvement` |
| Insert different involvement type for same case and person | Accept record | Passed: WITNESS and VICTIM both recorded |
| Insert whitespace-only involvement type | Reject invalid value | Passed: error 3819, `chk_case_person_involvement` |
| Reference nonexistent case | Reject invalid reference | Passed: error 1452, `fk_case_person_case` |
| Reference nonexistent person | Reject invalid reference | Passed: error 1452, `fk_case_person_person` |
| Reference nonexistent creator account | Reject invalid reference | Passed: error 1452, `fk_case_person_creator` |

### Validation findings

The tests confirm that:

- A person can be linked to an existing case.
- The same person can have multiple involvement types in one case.
- The same involvement type cannot be recorded twice for the same person and case.
- Empty and whitespace-only involvement types are rejected.
- Case, person, and creator account references must exist.

### Current validation status

All seven observed `case_person` tests passed.

The tests were performed against the isolated validation database
`ipos_migration_validation_v3`. They do not represent deployment to the
main database.

## 9. Case-station authorisation validation

### Schema rules inspected

The `case_station` table includes:

- Foreign keys from `case_id`, `station_id`, and `authorised_by_account_id` to their respective parent tables.
- An optional `revoked_by_account_id` foreign key to `account(account_id)`.
- A generated `active_station_id`, populated with the station ID while the authorisation is active and set to NULL after revocation.
- A unique constraint on `(case_id, active_station_id)`, allowing only one active authorisation per case and station.
- A CHECK constraint requiring a non-empty authorisation reason.
- A CHECK constraint requiring the revoking account and revocation timestamp to be set together.
- A CHECK constraint preventing revocation before authorisation.
- Retention of revoked authorisation records for history.

### Completed tests

| Test | Expected result | Observed result |
|---|---|---|
| Insert valid cross-station authorisation for case 2 and station 2 | Accept record | Passed: record 4 created |
| Insert duplicate active authorisation for case 2 and station 2 | Reject duplicate | Passed: error 1062, `uq_case_station_active_authorisation` |
| Revoke an active cross-station authorisation with a valid account and timestamp | Accept revocation and retain history | Passed: record 4 revoked |
| Re-authorise the same station after revocation | Accept new active record and retain old record | Passed: record 6 created; record 4 retained |
| Set revocation timestamp without revoking account | Reject incomplete revocation | Passed: error 3819, `chk_case_station_revocation` |
| Set revocation timestamp earlier than authorisation | Reject invalid chronology | Passed: error 3819, `chk_case_station_revocation_time` |
| Insert whitespace-only authorisation reason | Reject invalid reason | Passed: error 3819, `chk_case_station_reason` |
| Reference nonexistent authorising account | Reject invalid reference | Passed: error 1452, `fk_case_station_authoriser` |
| Reference nonexistent revoking account | Reject invalid reference | Passed: error 1452, `fk_case_station_revoker` |
| Reference nonexistent station using an in-range ID | Reject invalid reference | Passed: error 1452, `fk_case_station_station` |
| Reference nonexistent case | Reject invalid reference | Passed: error 1452, `fk_case_station_case` |

An initial invalid-station test used ID `999999` and returned error 1264 because it exceeded the `SMALLINT UNSIGNED` range. The test was repeated with ID `65535`, which is within range, and correctly returned foreign-key error 1452.

### Cross-station history findings

The validation database contains case `V3-CASE-002`, whose primary station is station `1`.

The final query confirmed:

- Station `2` had an authorisation created at 09:00 and revoked at 11:00 on 2026-01-16.
- A new authorisation for station `2` was created at 12:00 and remains active.
- The revoked record remains in the table alongside the new active record.
- Existing records also show station `1`, the case's primary station, in `case_station`.

The database therefore supports cross-station authorisation history and re-authorisation after revocation. However, it does not prevent the primary station from being recorded as an additional station.

### Backend validation requirements

The migration comments assign the following rules to backend application logic:

- Prevent the primary responsible station (`police_case.station_id`) from being added as an additional station in `case_station`.
- Enforce authorised station access scope when users access case information.
- Enforce the applicable authority to grant and revoke station authorisations.

These are not established by the database constraint tests and remain application-level validation requirements.

### Current validation status

All eleven listed `case_station` database tests passed.

The primary-station exclusion and authorised access-scope rules remain outstanding backend validation requirements.

All tests were performed against the isolated validation database
`ipos_migration_validation_v3`. The migration has not been deployed to the
main database.


## 10. Report station assignment validation — 10/10 passed

Validation database: `ipos_migration_validation_v3`

Table: `report_station_assignment`

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | Duplicate active assignment for the same report | Rejected by `uq_report_station_active_assignment` | PASS |
| 2 | End an active assignment and create a replacement assignment | Both historical and replacement records accepted; transaction rolled back | PASS |
| 3 | Whitespace-only assignment reason | Rejected by `chk_report_station_assignment_reason` | PASS |
| 4 | Ending timestamp without ending account | Rejected by `chk_report_station_assignment_end` | PASS |
| 5 | Ending account without ending timestamp | Rejected by `chk_report_station_assignment_end` | PASS |
| 6 | Ending timestamp earlier than assignment timestamp | Rejected by `chk_report_station_assignment_time` | PASS |
| 7 | Nonexistent report ID | Rejected by `fk_report_station_report` (error 1452) | PASS |
| 8 | Nonexistent station ID within the valid SMALLINT UNSIGNED range | Rejected by `fk_report_station_station` (error 1452) | PASS |
| 9 | Nonexistent assigning account ID | Rejected by `fk_report_station_assigner` (error 1452) | PASS |
| 10 | Nonexistent ending account ID | Rejected by `fk_report_station_ender` (error 1452) | PASS |

### Final data integrity check

The final query returned exactly the two original records:

- Assignment ID 1: historical assignment, ended on 2026-01-17.
- Assignment ID 2: active assignment, with `ended_by_account_id` and `ended_at` both NULL.

No test records remained. The successful reassignment test was rolled back. All expected constraint violations were rejected by MySQL.

**Result: 10/10 tests passed.**

### Implementation notes

- The database enforces one active station assignment per report.
- Assignment history is retained when an assignment is ended.
- An assignment must reference an existing report, station, and assigning account.
- Ending an assignment requires an existing ending account.
- The database enforces paired ending fields and valid assignment chronology.
- The database does not, by these tests alone, establish whether the assigning account has the required supervisor permission. That authorization must be enforced by the backend.



## 11. Case conversion request validation — 11/11 passed

Validation database: `ipos_migration_validation_v3`

Table: `case_conversion_request`

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | Whitespace-only request justification | Rejected by `chk_conversion_justification` (error 3819) | PASS |
| 2 | PENDING request with a decision-maker | Rejected by `chk_conversion_decision` (error 3819) | PASS |
| 3 | PENDING request with a decision timestamp | Rejected by `chk_conversion_decision` (error 3819) | PASS |
| 4 | APPROVED request without decision details | Rejected by `chk_conversion_decision` (error 3819) | PASS |
| 5 | REJECTED request without a rejection reason | Rejected by `chk_conversion_decision` (error 3819) | PASS |
| 6 | REJECTED request with whitespace-only rejection reason | Rejected by `chk_conversion_decision` (error 3819) | PASS |
| 7 | APPROVED request with a rejection reason | Rejected by `chk_conversion_decision` (error 3819) | PASS |
| 8 | Valid REJECTED request with decision details and reason | Accepted; transaction rolled back | PASS |
| 9 | Second PENDING request for the same report | Rejected by `uq_conversion_pending_report` (error 1062) | PASS |
| 10 | New PENDING request after an APPROVED request for the same report | Accepted; transaction rolled back | PASS |
| 11 | PENDING request with both decision-maker and decision timestamp populated | Rejected by `chk_conversion_decision` (error 3819) | PASS |

### Implementation notes

- A conversion request must contain a meaningful justification.
- A PENDING request cannot contain decision details.
- An APPROVED request requires a decision-maker and decision timestamp, and cannot contain a rejection reason.
- A REJECTED request requires a decision-maker, decision timestamp, and meaningful rejection reason.
- A report can have only one pending conversion request at a time.
- A new pending request is allowed after an earlier request for the same report has been approved.
- The valid rejection test was rolled back; no permanent test record was created.

**Result: 11/11 tests passed.**

## 12. Police case closure validation — 4/4 passed

Validation database: `ipos_migration_validation_v3`

Table: `police_case`

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | CLOSED case without a closure timestamp | Rejected by `chk_police_case_closure` (error 3819) | PASS |
| 2 | OPEN case with a closure timestamp | Rejected by `chk_police_case_closure` (error 3819) | PASS |
| 3 | Closure timestamp earlier than opening timestamp | Rejected by `chk_police_case_closure_time` (error 3819) | PASS |
| 4 | Valid CLOSED case with closure after opening | Accepted; transaction rolled back | PASS |

### Implementation notes

- A CLOSED case must have a closure timestamp.
- A case that is not CLOSED must not have a closure timestamp.
- A closure timestamp cannot precede the case opening timestamp.
- The valid closure test was rolled back; no permanent test case was created.
- The database foreign key does not enforce that the conversion request is APPROVED before a case is created. The backend must enforce this business rule.

**Result: 4/4 tests passed.**

## 13. Formal case relationship, uniqueness and foreign-key validation — 6/6 passed

Validation database: `ipos_migration_validation_v3`

Table: `police_case`

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | Case uses a conversion request belonging to a different report | Rejected by `fk_police_case_conversion_report` (error 1452) | PASS |
| 2 | Second case uses an already-linked conversion request | Rejected by `uq_police_case_conversion_request` (error 1062) | PASS |
| 3 | Second case uses an already-linked report but a different temporary approved request | Rejected by `uq_police_case_report` (error 1062) | PASS |
| 4 | Case references a nonexistent opening account | Rejected by `fk_police_case_opener` (error 1452) | PASS |
| 5 | Case references a nonexistent station using an in-range station ID | Rejected by `fk_police_case_station` (error 1452) | PASS |
| 6 | Second case uses an existing case reference | Rejected by `uq_police_case_reference` (error 1062) | PASS |

### Implementation notes

- A formal case must reference the same report as its conversion request.
- A conversion request can be linked to only one formal case.
- An operational report can have only one formal case.
- The opener foreign key rejects an account ID that does not exist.
- The station foreign key rejects a station ID that does not exist, even when the value is within the column's numeric range.
- Case references must be unique; duplicate references are rejected by `uq_police_case_reference`.
- The temporary approved requests used for the duplicate-report, opener and station tests were rolled back. No permanent test records were created.
- `fk_police_case_report` is separately defined, but the composite `fk_police_case_conversion_report` also requires the case report ID to match the report referenced by its conversion request. An independent failure of the report foreign key cannot be isolated while satisfying the composite relationship. Its coverage is therefore through the composite relationship test, not a separate test.
- The database does not enforce that the conversion request is APPROVED before a formal case is created. The backend must enforce this business rule.

**Result: 6/6 tests passed.**

## 14. Report access validation — 10/10 passed

Validation database: `ipos_migration_validation_v3`

Table: `report_access`

### Schema rules inspected

- Every access grant must reference an existing operational report.
- Every officer receiving access must reference an existing account.
- Every granting account must reference an existing account.
- Every revoking account, when supplied, must reference an existing account.
- Only one active access grant is allowed per report and officer.
- Revoked grants remain in the table as historical records.
- Revocation account and timestamp must either both be NULL or both be populated.
- Revocation time cannot precede grant time.

### Completed tests

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | Revocation timestamp without revoking account | Rejected by `chk_report_access_revocation` (error 3819) | PASS |
| 2 | Revoking account without revocation timestamp | Rejected by `chk_report_access_revocation` (error 3819) | PASS |
| 3 | Revocation timestamp earlier than grant timestamp | Rejected by `chk_report_access_revocation_time` (error 3819) | PASS |
| 4 | Valid active access grant | Accepted; transaction rolled back | PASS |
| 5 | Duplicate active grant for the same report and officer | Rejected by `uq_report_access_active_officer` (error 1062) | PASS |
| 6 | Re-grant access after revocation | Accepted; revoked and active records visible together; transaction rolled back | PASS |
| 7 | Nonexistent report reference | Rejected by `fk_report_access_report` (error 1452) | PASS |
| 8 | Nonexistent officer account | Rejected by `fk_report_access_officer` (error 1452) | PASS |
| 9 | Nonexistent granting account | Rejected by `fk_report_access_grantor` (error 1452) | PASS |
| 10 | Nonexistent revoking account | Rejected by `fk_report_access_revoker` (error 1452) | PASS |

### Implementation notes

- The generated `active_officer_account_id` is populated for active grants and NULL for revoked grants.
- The unique key `uq_report_access_active_officer` prevents duplicate active access while permitting historical revoked records.
- The database validates account references but does not determine whether an account has permission to grant or revoke access.
- The backend must enforce the required authority for granting and revoking report access.
- Test transactions were rolled back. No test records were intentionally retained.

**Result: 10/10 tests passed.**

All tests were performed against the isolated validation database
`ipos_migration_validation_v3`. The migration has not been deployed to the
main database.

## 15. Operational report foreign-key validation — 2/2 passed

Validation database: `ipos_migration_validation_v3`

Table: `operational_report`

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | Reference nonexistent submitting account (`999999`) | Rejected by `fk_operational_report_submitter` (error 1452) | PASS |
| 2 | Reference nonexistent station (`65535`, within the SMALLINT UNSIGNED range) | Rejected by `fk_operational_report_station` (error 1452) | PASS |

### Implementation notes

- Every operational report must reference an existing submitting account.
- A report with a station assignment must reference an existing station.
- Both invalid references were rejected by their respective foreign keys.
- No test records were inserted.

**Result: 2/2 tests passed.**

### Additional CHECK constraint validation — 2/2 passed

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 3 | Insert a report with `REJECTED` status and a NULL rejection reason | Rejected by `chk_operational_report_rejection` (error 3819) | PASS |
| 4 | Insert a report with `REJECTED` status and a whitespace-only rejection reason | Rejected by `chk_operational_report_rejection` (error 3819) | PASS |

- Both invalid rejection states were rejected by the database CHECK constraint.
- No test records were retained.

**Additional result: 2/2 tests passed.**

## 16. Report-person foreign-key validation — 3/3 passed

Validation database: `ipos_migration_validation_v3`

Table: `report_person`

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | Reference nonexistent report (`999999`) | Rejected by `fk_report_person_report` (error 1452) | PASS |
| 2 | Reference nonexistent person (`999999`) | Rejected by `fk_report_person_person` (error 1452) | PASS |
| 3 | Reference nonexistent creator account (`999999`) | Rejected by `fk_report_person_creator` (error 1452) | PASS |

### Implementation notes

- Every report-person relationship must reference an existing operational report.
- Every linked person must exist in the `person` table.
- Every record must reference an existing creator account.
- All three invalid references were rejected by their respective foreign keys.
- No test records were inserted.

**Result: 3/3 tests passed.**

### Additional uniqueness and CHECK constraint validation — 2/2 passed

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 4 | Insert the same report, person and involvement type twice | Second insert rejected by `uq_report_person_involvement` (error 1062) | PASS |
| 5 | Insert a whitespace-only involvement type | Rejected by `chk_report_person_involvement` (error 3819) | PASS |

- The unique constraint prevents duplicate involvement records for the same report, person and involvement type.
- The CHECK constraint rejects whitespace-only involvement types.
- The duplicate test's first temporary insert was rolled back when the second insert failed. No test records were retained.

**Additional result: 2/2 tests passed.**


## 17. Case-conversion-request foreign-key validation — 3/3 passed

Validation database: `ipos_migration_validation_v3`

Table: `case_conversion_request`

| Test | Validation | Expected result | Outcome |
|---|---|---|---|
| 1 | Reference nonexistent operational report (`999999`) | Rejected by `fk_conversion_report` (error 1452) | PASS |
| 2 | Reference nonexistent requester account (`999999`) | Rejected by `fk_conversion_requester` (error 1452) | PASS |
| 3 | Reference nonexistent decision-maker account (`999999`) | Rejected by `fk_conversion_decider` (error 1452) | PASS |

### Implementation notes

- Every conversion request must reference an existing operational report.
- Every request must reference an existing requester account.
- When a decision-maker is recorded, that account must exist.
- All three invalid references were rejected by their respective foreign keys.
- No test records were inserted.

**Result: 3/3 tests passed.**
