# PoliceOps Lesotho (IPOS) — Sprint 1 Progress and Handover

> **Document purpose:** technical handover for the student team, supervisor and future contributors.  
> **Project:** PoliceOps Lesotho / Integrated Police Operations System (`ipos`)  
> **Scope of this document:** Sprint 1 only — the shared foundation database schema and its database-level access controls.  
> **Status statement:** Sprint 1's database foundation has been created and tested. The six foundation tables, four seeded roles, append-only audit-log protections, and restricted application database account are covered here. No API or user interface is recorded as built in Sprint 1. Later-sprint work must not be described as completed in this handover.

This document explains what exists, what each part does, why the design choices were made, how to test and install the Sprint 1 database on Ubuntu, and what a future sprint needs to confirm before building on it. It is written for a technically capable reader who is new to this repository. Where the available project files do not prove a fact, the document says **Not yet determined** rather than guessing.

---

## 1. What has been done so far

The following is the completed Sprint 1 work supported by the supplied Sprint 1 SQL files and test script.

1. **A MySQL database foundation is defined.** `001_foundation_schema.sql` creates the `ipos` database if it does not exist and selects it for the remaining statements.
2. **Six foundational tables are defined and created in dependency order:** `role`, `station`, `person`, `account`, `officer` and `audit_log`.
3. **Four standard roles are inserted as reference data:** `CITIZEN`, `OFFICER`, `SUPERVISOR` and `ADMINISTRATOR`.
4. **Relationships and integrity rules are defined.** These include primary keys, foreign keys, unique keys, indexes, an officer duty-status enumeration and `ON DELETE RESTRICT` / `ON UPDATE RESTRICT` rules.
5. **The audit log is protected against edits and deletion.** Two MySQL triggers reject `UPDATE` and `DELETE` statements against `audit_log`.
6. **A restricted application database account is defined.** `002_app_user_permissions.sql` creates `ipos_app` at `localhost` and grants only the permissions listed in that file. It does not grant `DELETE` on the six foundation tables.
7. **A shell test script is provided.** `tests/test_foundation_schema.sh` builds a temporary `ipos_test` database, exercises 25 named checks, and removes the temporary database and test user when it exits.
8. **The test script checks both administrator behaviour and application-user permissions.** This matters because a database rule can work for an administrator but still be incorrectly granted to the application account, or vice versa.

### What is only partially established

- The SQL files and test script define the Sprint 1 database work. The current live contents of a developer's `ipos` database are **Not yet determined from the files supplied for this handover**. Run the verification commands in Section 8 on the target machine before relying on that database.
- The test script contains all 25 test cases, but the latest test-run output was not supplied with the source files inspected for this document. The expected successful summary is `Result: 25 passed, 0 failed`; confirm it on the machine where the repository is installed.
- The SQL defines the data structure and database-level restrictions. It does not, by itself, implement screens, HTTP endpoints, login processing, role-based application checks, report workflows or case workflows.

---

## 2. Folder structure

### 2.1 Sprint 1 structure represented by the supplied project layout

The SQL test script calculates the database folder as the parent directory of its own `tests/` folder. It then looks for `001_foundation_schema.sql` and `002_app_user_permissions.sql` in that parent directory. The intended Sprint 1 layout is therefore:

```text
~/ipos/
└── db/
    ├── 001_foundation_schema.sql
    ├── 002_app_user_permissions.sql
    └── tests/
        └── test_foundation_schema.sh
```

This is the **Sprint 1 database layout**, not a verified exhaustive listing of every file that may exist in a developer's working copy. The supplied source archive contained these three source files, but did not preserve their directory names in the ZIP listing. The layout above is supported by the test script's path calculation and its documented run location. Run `find ~/ipos -maxdepth 4 -type f -print | sort` to record the exact current tree before adding other paths to this table.

### 2.2 Folder and file responsibilities

| Path | What lives here | Why it lives here | What would break if moved or removed |
|---|---|---|---|
| `~/ipos/` | Repository root: the top-level folder for the project. | A single root gives the team one predictable place for project files and makes relative paths reproducible. | Team instructions and commands that assume `~/ipos` would need updating. Removing it would remove the local working copy. |
| `~/ipos/db/` | Database definition scripts and the database test folder. | Separates database structure and database-specific operations from other project concerns. This is a common separation-by-concern convention. | The test script computes this directory as the parent of `tests/`. Moving the SQL files without updating that calculation would make the tests unable to find them. |
| `~/ipos/db/001_foundation_schema.sql` | SQL statements that create the database, six tables, audit triggers and four role rows. | The `001_` prefix is a numbered migration/schema-script convention: it communicates that this is the first database setup step. | The test script expects this exact filename one directory above itself. Installation instructions and any later script that depends on these tables would also need changing. |
| `~/ipos/db/002_app_user_permissions.sql` | SQL statements that create `ipos_app` and grant its table-level permissions. | The `002_` prefix places the application-user setup after the schema it grants access to. Keeping grants separate avoids mixing table creation with account provisioning. | The test script expects this exact filename one directory above itself. Without it, the restricted application account would not be created/configured by the documented setup process. |
| `~/ipos/db/tests/` | Database test scripts. | Tests are separated from deployable schema scripts so a developer does not accidentally treat test code as part of the production schema. This follows the common convention of keeping tests in a dedicated `tests/` directory. | The test script's path calculation and the documented command would need updating. |
| `~/ipos/db/tests/test_foundation_schema.sh` | Bash script that creates an isolated test database, applies both SQL scripts with test names, runs 25 checks and cleans up. | It belongs under `tests/` because it verifies the schema rather than defining the live schema. | It is the only supplied automated test runner for Sprint 1. Moving it changes the path calculation; removing it removes the repeatable 25-check validation. |

**Other repository folders and files:** Not established by the Sprint 1 source set inspected for this document. Do not add a `backend/`, `frontend/`, API or application-code folder to the Sprint 1 tree unless the current repository confirms it exists and contains Sprint 1 work.

---

## 3. Current files and their significance

### 3.1 `db/001_foundation_schema.sql`

#### Path and purpose

`db/001_foundation_schema.sql` is the first database setup script. It creates the `ipos` database when necessary, selects it, creates the six shared foundation tables, installs the audit-log protection triggers and inserts the four standard role rows. Its header identifies MySQL 8.0, InnoDB and `utf8mb4` as the target environment.

The script is **not idempotent as a whole**. *Idempotent* means that running an operation repeatedly has the same safe result as running it once. Although `CREATE DATABASE IF NOT EXISTS` is repeatable, the subsequent `CREATE TABLE` statements are not guarded with `IF NOT EXISTS`. Running the entire script again against a database that already has these tables will produce “table already exists” errors. The file's own header warns that rebuilding an existing development database requires dropping it first. Do not do that to a database containing data you need.

#### What it contains, in order

1. **Header and conventions**
   - Declares MySQL 8.0, InnoDB and `utf8mb4`.
   - Documents the intended table creation order: `role`, `station`, `person`, `account`, `officer`, `audit_log`.
   - Uses singular, `snake_case` table names. `snake_case` means words are lowercase and separated by underscores.
   - Uses `ON DELETE RESTRICT` for foreign keys so referenced records cannot be removed by deleting a parent row.
   - Documents the case- and accent-insensitive collation `utf8mb4_0900_ai_ci`. This means values such as `Ann@x.com` and `ann@x.com` compare as equal for the unique email rule.
2. **Database creation and selection**
   - `CREATE DATABASE IF NOT EXISTS ipos` creates the database if absent.
   - The character set and collation are set at database level.
   - `USE ipos` selects the database for the following statements.
3. **`role` table**
   - Stores the four role definitions as rows, rather than embedding role names in every account or using a database `ENUM`.
   - A unique key prevents duplicate role names.
   - The comment says the table stores role names, while the application's future RBAC (Role-Based Access Control) layer is responsible for deciding what each role may do. The table itself does not implement application permissions.
4. **`station` table**
   - Stores police station reference information: name, district and optional phone.
   - A unique key prevents two stations from having the same name.
5. **`person` table**
   - Stores a real individual's basic details: first name, last name, optional national ID, date of birth, place of stay and phone.
   - National ID is optional because the project may need to record a person who does not have an identity card.
   - If a national ID is supplied, it must be unique. MySQL permits multiple `NULL` values in a unique column, so several people can have an unknown/unrecorded national ID without pretending they share one.
6. **`account` table**
   - Stores login-account data and links each account to one person and one role.
   - `UNIQUE person_id` means one person can have at most one account in this schema.
   - `UNIQUE email` prevents duplicate email addresses. The chosen collation makes the comparison case-insensitive.
   - `password_hash` stores a password hash, not the original password. The SQL does not perform password hashing; that must be done by the application that writes the value.
   - `is_active` supports disabling an account without deleting its history.
   - `failed_attempts` and `locked_until` provide database fields for a future login lockout process. The SQL creates the fields; it does not itself implement the login algorithm.
   - `created_at` is filled with the current timestamp when a row is inserted unless a value is explicitly supplied.
   - Foreign keys require the linked person and role to exist.
7. **`officer` table**
   - Stores police-only details: account, station, service number, officer rank, specialisation and duty status.
   - `officer_rank` is used instead of `rank` because `RANK` is a reserved word in MySQL 8.
   - A unique key on `account_id` means one account can have at most one officer profile.
   - A unique service number prevents two officer records sharing the same service number.
   - `duty_status` is restricted to `ON_DUTY`, `OFF_DUTY` or `ON_LEAVE`.
   - The comment explains that MySQL cannot enforce the cross-table rule “only an account with the OFFICER role may have an officer row” using the simple constraints in this table. The application must check that rule when creating officer accounts/profiles.
8. **`audit_log` table**
   - Stores an event ID, event time, optional actor account, action name, optional entity type and ID, optional IP address and optional JSON details.
   - `actor_id` can be `NULL` for events where there is no known account, such as an attempted login using an unknown email address.
   - `entity_type` and `entity_id` identify the affected item without a foreign key to every possible business table. This allows the log to refer to different kinds of records as the project grows.
   - `entity_id` is text so it can hold a numeric database ID or a human-readable reference such as `CASE-2026-00142`.
   - Indexes support searches by event time, actor/time and entity.
   - If `actor_id` is not null, its foreign key requires the account to exist.
9. **Audit-log triggers**
   - `audit_log_block_update` runs before every row update and raises SQLSTATE `45000`, rejecting the update.
   - `audit_log_block_delete` runs before every row deletion and raises SQLSTATE `45000`, rejecting the delete.
   - These triggers make the table append-only from normal SQL operations: new rows may be inserted, but existing rows cannot be edited or removed through ordinary `UPDATE`/`DELETE`.
   - The second protection layer is the application user's lack of `UPDATE` and `DELETE` grants in `002_app_user_permissions.sql`.
10. **Seed data**
    - Inserts `CITIZEN`, `OFFICER`, `SUPERVISOR` and `ADMINISTRATOR`, with descriptions.
    - Stations and test users are deliberately not inserted here; the file says they belong in a separate seed script and should use synthetic data for tests.

#### Why it belongs in `db/`

It defines database structures and reference data, not test procedures or application code. The numbered filename makes its place in the database setup sequence clear. The test script expects it one directory above `db/tests/`.

### 3.2 `db/002_app_user_permissions.sql`

#### Path and purpose

`db/002_app_user_permissions.sql` provisions the database account that the application should use when connecting to MySQL. The application should not connect as the MySQL administrator (`root`). Instead it connects as `ipos_app`, which has only the permissions granted here. This is the database form of **least privilege**: give a program only the access it needs to do its job.

The script must run after `001_foundation_schema.sql`, because the database and tables must exist before grants can be made. The password placeholder must be replaced at execution time; the real password must not be committed to the repository.

#### What it contains, in order

1. **Header and secure-use instructions**
   - States that it must run after `001`.
   - Explains that the API should connect as `ipos_app`, not root.
   - Warns not to put a real password in the committed SQL file.
   - Shows a way to generate a random password with `openssl rand -hex 24`, read it without echoing it to the terminal, substitute it into the SQL stream and pipe the result to `sudo mysql`.
2. **Application account creation**
   - `CREATE USER IF NOT EXISTS 'ipos_app'@'localhost' IDENTIFIED BY 'CHANGE_ME_BEFORE_USE'`.
   - The account is limited to connections from `localhost`.
   - `IF NOT EXISTS` avoids an error if that database account already exists. It does not rotate or replace an existing account's password.
   - The placeholder is not a usable production secret. It must be replaced before execution.
3. **Role reference-data grant**
   - `GRANT SELECT ON ipos.role` lets the application read role definitions.
   - It does not let the application insert, update or delete role rows. The file's reasoning is that changing roles is a database migration/administrative task, not routine application behaviour.
4. **Business-table grants**
   - `station`, `person`, `account` and `officer` each receive `SELECT`, `INSERT` and `UPDATE`.
   - No `DELETE` privilege is granted. Records are expected to be deactivated or marked rather than removed.
5. **Audit-log grants**
   - `audit_log` receives `SELECT` and `INSERT` only.
   - The application can read the audit history and append new events, but cannot update or delete them.
   - The triggers in `001` also block update/delete, even if someone uses a more privileged account.
6. **`FLUSH PRIVILEGES`**
   - Tells MySQL to reload grant tables. It is included after the grant statements.

#### Roles, grants and triggers: important distinction

- A **role row** such as `OFFICER` is an IPOS business role stored in `ipos.role`.
- A MySQL **grant** is a database permission assigned to the MySQL account `ipos_app`.
- An **audit trigger** is a database rule that automatically runs when an audit row is targeted for update or deletion.
- The four IPOS role rows do not automatically create four MySQL accounts and do not themselves grant SQL permissions.

#### Why it belongs in `db/`

It is a database provisioning script and depends on the schema in `001`. Keeping it separate makes the order and security boundary visible: first create tables, then create the restricted application login and grant access.

### 3.3 `db/tests/test_foundation_schema.sh`

#### Path and purpose

This Bash script checks that the foundation SQL can be applied and that the important database rules behave as intended. It creates a disposable database called `ipos_test` and a temporary MySQL user called `ipos_test_app`. It rewrites the production database/user names in the SQL scripts to the test names, runs the checks, and removes the temporary database and user on exit.

The script uses a cleanup trap so cleanup runs when the script exits, including after many failures. It is still important to read its output and confirm the final summary; do not assume success merely because the command returned to the shell.

#### How the script works

1. `set -u` makes Bash report use of an unset variable as an error.
2. `DIR=...` finds the `db/` directory from the script's own location. This is why the SQL files must remain one level above `tests/`.
3. It defines the temporary database, temporary user and test-only password.
4. It checks whether MySQL root can connect. On the specified Ubuntu setup, root authentication uses `auth_socket` (the MySQL server trusts the operating-system root identity), so the script must be run with `sudo`.
5. `cleanup` drops only `ipos_test` and `ipos_test_app`; it does not drop `ipos` or `ipos_app`.
6. `trap cleanup EXIT` registers cleanup for script exit.
7. `to_test` uses `sed` to replace `ipos` with `ipos_test` and `ipos_app` with `ipos_test_app` in the SQL stream. The original SQL files are not edited.
8. `expect_ok` runs a SQL statement and expects no MySQL error.
9. `expect_err` runs a SQL statement and expects a specific MySQL error number. This is a negative test: the correct result is that the database rejects the invalid operation.
10. It applies `001`, runs T02–T17 as the administrator, applies `002` with the test password, then runs T19–T24 as the restricted app user and T25 as administrator.
11. It prints the pass/fail totals and exits unsuccessfully if any test failed.

#### Why it belongs in `db/tests/`

It validates the SQL files; it is not itself part of the schema. Its path logic explicitly expects the SQL files in `db/`, one directory above the test script. Keeping it under `tests/` makes that relationship clear.

---

## 4. The database schema explained

The foundation contains six tables. A **table** is a named collection of records; a **row** is one record; a **column** is one piece of information stored for each record. A **primary key** uniquely identifies a row. A **foreign key** requires a reference to point to an existing row in another table.

### 4.1 `role`

**Real-world meaning:** the category of IPOS user, such as a citizen, police officer, supervisor or system administrator.

**What one row means:** one named role that can be assigned to an account.

| Column | Purpose |
|---|---|
| `role_id` | Automatically assigned numeric identifier; primary key. |
| `name` | Required role name; unique so the same role cannot be inserted twice. |
| `description` | Optional explanation of the role. |

**Rules and reasoning**

- `role_id` is `TINYINT UNSIGNED`, which is suitable for a small reference list and cannot be negative.
- `name` is unique. A duplicate role name could make account-role assignment ambiguous.
- The four role rows are seeded by `001`.
- The table stores role names, not the full permission matrix. The SQL comment explicitly leaves the question of what each role may do to a future application RBAC layer.
- There is no grant for the application to change roles. The application can read this table only.

### 4.2 `station`

**Real-world meaning:** a police station where officers are based.

**What one row means:** one station with its name, district and optional contact phone.

| Column | Purpose |
|---|---|
| `station_id` | Automatically assigned station identifier; primary key. |
| `name` | Required station name; unique. |
| `district` | Required district name. |
| `phone` | Optional station phone number. |

**Rules and reasoning**

- The unique station name prevents duplicate station records under the chosen collation.
- `district` is required because the station needs an organisational location.
- `phone` is optional because a contact number may not be available at the time a station is entered.
- `officer.station_id` references this table, so a police officer cannot be assigned to a station that does not exist.
- The application may read, insert and update stations, but cannot delete them through `ipos_app`.

### 4.3 `person`

**Real-world meaning:** a human being known to the system, regardless of whether that person has an IPOS login.

**What one row means:** one person's basic identity/contact record.

| Column | Purpose |
|---|---|
| `person_id` | Automatically assigned identifier; primary key. |
| `first_name` | Required first name. |
| `last_name` | Required last name. |
| `national_id` | Optional national identity number; unique when supplied. |
| `date_of_birth` | Optional date of birth. |
| `place_of_stay` | Optional address/place-of-stay text. |
| `phone` | Optional phone number. |

**Rules and reasoning**

- First and last names are required; the other identity/contact fields may be unknown or unavailable.
- National ID is unique but nullable. The SQL comment specifically notes that suspects or other people may not have an ID card. Multiple missing IDs are allowed; duplicate supplied IDs are rejected.
- The account table references `person`. `ON DELETE RESTRICT` means a person who has an account cannot be deleted while that relationship exists.
- The application user has no `DELETE` permission on `person`, even for an unreferenced person. This supports retaining records rather than silently removing them.
- The schema does not define masking or field-level visibility rules. Those must be designed and enforced in the application before sensitive person information is exposed through an API.

### 4.4 `account`

**Real-world meaning:** a login identity used to access IPOS.

**What one row means:** one login account belonging to one person and assigned one IPOS role.

| Column | Purpose |
|---|---|
| `account_id` | Automatically assigned account identifier; primary key. |
| `person_id` | Required link to the person who owns the account. |
| `role_id` | Required link to the account's IPOS role. |
| `email` | Required login email; unique. |
| `password_hash` | Required stored password hash; never the readable password. |
| `is_active` | Boolean account state; defaults to active. |
| `failed_attempts` | Unsigned counter for unsuccessful login attempts; defaults to zero. |
| `locked_until` | Optional date/time until which the account is locked. |
| `created_at` | Creation timestamp, defaulting to the current time. |

**Rules and reasoning**

- `person_id` is unique: the design allows at most one login account per person.
- `email` is unique. The database collation makes case variants compare as equal.
- The role and person foreign keys ensure both referenced records exist.
- `is_active` supports disabling an account without deleting it.
- `failed_attempts` and `locked_until` provide storage for lockout. The database does not decide when to increment or clear these values; application login logic must do that.
- `failed_attempts` is unsigned, so it cannot hold a negative number. The test T25 checks this.
- `password_hash` is only a storage column. The SQL does not hash a password. The application must use a suitable password-hashing algorithm before inserting/updating this field.
- The app account can update account fields because login state and account status may need changes. The database grants do not by themselves limit which account columns the application may update; finer rules belong in application logic.

### 4.5 `officer`

**Real-world meaning:** the police-specific profile for an officer who has an IPOS account.

**What one row means:** one officer profile linked to one account and one station.

| Column | Purpose |
|---|---|
| `officer_id` | Automatically assigned officer-profile identifier; primary key. |
| `account_id` | Required link to the officer's login account; unique. |
| `station_id` | Required link to the officer's station. |
| `service_number` | Required police service number; unique. |
| `officer_rank` | Required rank/title. |
| `specialisation` | Required specialisation; defaults to `GENERAL`. |
| `duty_status` | Required status: `ON_DUTY`, `OFF_DUTY` or `ON_LEAVE`; defaults to `ON_DUTY`. |

**Rules and reasoning**

- A unique `account_id` means one account cannot have multiple officer profiles.
- A unique service number prevents two officer records from sharing the same official number.
- The station foreign key prevents an officer profile from referring to a nonexistent station.
- `officer_rank` avoids using `rank`, which MySQL 8 reserves as a keyword.
- `specialisation` gives later investigator-selection logic a structured field to use rather than relying only on free text elsewhere.
- The `ENUM` restricts duty status to the three listed values.
- The SQL comments explicitly say the database cannot enforce the cross-table rule that only an OFFICER-role account has an officer row. The application must check this when creating or changing an officer profile.

### 4.6 `audit_log`

**Real-world meaning:** a record of important actions performed in or against IPOS.

**What one row means:** one event, such as a successful login, failed login or viewing a record.

| Column | Purpose |
|---|---|
| `audit_id` | Automatically assigned event identifier; primary key. |
| `occurred_at` | Event time, defaulting to current time with fractional-second precision. |
| `actor_id` | Optional account that performed the action. Null is allowed when no account is known. |
| `action` | Required event/action name. |
| `entity_type` | Optional type of record affected, such as `account`. |
| `entity_id` | Optional text identifier for the affected record. |
| `ip_address` | Optional source IP address. |
| `details` | Optional JSON object containing additional event details. |

**Rules and reasoning**

- The actor foreign key ensures a supplied actor ID refers to an existing account. It is nullable so events involving unknown users can still be recorded.
- There is deliberately no foreign key from `entity_type`/`entity_id` to every business table. One audit log is intended to describe different kinds of records as the system grows. A single foreign key could not point to several unrelated tables.
- `entity_id` is text so it can store either numeric IDs or readable references/codes.
- Three indexes support common audit searches: by time, by actor and time, and by entity.
- The table is append-only: records can be added but not edited or deleted through ordinary SQL. This preserves the event history. If an event was recorded incorrectly, the safer approach is to add a correcting event rather than rewrite the original evidence.
- Append-only protection has two layers: triggers block updates/deletes for all users, and the application user has no update/delete grants on this table.
- This is not a tamper-proof external audit system. A sufficiently privileged database administrator could alter the database objects or data. The design protects against ordinary application-level modification, not every possible administrator compromise.

### 4.7 Foreign-key delete/update behaviour

Every foreign key in the six-table schema uses `ON DELETE RESTRICT ON UPDATE RESTRICT`.

- **Delete restrict** means MySQL refuses to delete a parent row while another row refers to it.
- **Update restrict** means MySQL refuses to change a referenced key while child rows depend on it.
- The choice prevents a parent deletion from silently cascading through linked police records.
- It also means normal account closure should use `is_active = FALSE`, not deletion. This preserves links from officer profiles and audit history.
- The application database account has no `DELETE` privilege as a second safeguard. The foreign keys and grants protect different layers: the foreign keys protect relationships for any user; grants limit what the application login can request.

---

## 5. The API

### 5.1 Existing API endpoints

**No API endpoint is recorded as built in Sprint 1.** The supplied Sprint 1 source set contains SQL schema files and a Bash database test script; it does not contain API route code. Therefore there are no existing HTTP methods, paths, response bodies or role restrictions to document as implemented.

Do not tell a reviewer that login, citizen submission or case endpoints exist based only on the presence of `account`, `role` or other database tables. A table is storage; an API endpoint is application code that receives an HTTP request and performs an operation.

### 5.2 Planned API surface — not yet built

The following is a **planning outline only**, inferred from the six foundation tables and the project module names. It is not an approved endpoint specification and must be refined in a later sprint before implementation. The database schema alone does not determine final URL names, HTTP response formats, validation rules or exact role permissions.

| Planned capability (not built) | Possible method/path | Main tables likely involved | Access decision still required |
|---|---|---|---|
| Read health/status | `GET /health` | None | Whether this is public or restricted. |
| Create a citizen/person record | `POST /persons` | `person` | Which registration fields are public and how duplicate identities are reviewed. |
| Read or update a person's permitted details | `GET/PATCH /persons/{person_id}` | `person` | Which role may see which fields; whether a citizen can access only their own record. |
| Create a login account | `POST /accounts` | `person`, `account`, `role` | Whether self-registration is limited to CITIZEN and who may create staff accounts. |
| Login | `POST /auth/login` | `account`, `role` | Authentication rules, password hashing, lockout and token design are not defined by these SQL files. |
| Deactivate/reactivate an account | `PATCH /accounts/{account_id}/status` | `account`, `audit_log` | Which role may change account status and which changes must be audited. |
| Read stations | `GET /stations` | `station` | Which station information is public to authenticated users. |
| Create/update station | `POST/PATCH /stations` | `station`, `audit_log` | Which administrative role may maintain station reference data. |
| Create an officer profile | `POST /officers` | `officer`, `account`, `station`, `person` | Must enforce that the linked account has the OFFICER role; this cross-table rule is not enforced by the schema. |
| Read officer profiles | `GET /officers/{officer_id}` | `officer`, `account`, `person`, `station` | Which staff roles may view which officer fields. |
| Read audit events | `GET /audit-log` | `audit_log`, possibly `account` | Who may inspect audit history and which fields may be returned. |

**Not yet determined:** final endpoint paths, request/response schemas, authentication mechanism, exact role-to-endpoint matrix, pagination, filtering, validation and error formats. These need a documented API design before implementation.

The Report/Case, Evidence and full Citizen Portal endpoints are outside the Sprint 1 implementation and are not listed as existing functionality here.

---

## 6. The tests

### 6.1 Overall approach

The test script uses a disposable database called `ipos_test` and a disposable MySQL user called `ipos_test_app`. It does not intentionally run tests against the working `ipos` database or the real `ipos_app` user. It first applies the schema using a rewritten database name, then tests valid operations and invalid operations. For a negative test, the expected result is a specific MySQL error: the test passes when MySQL rejects the invalid action. It then applies the application-user grants using the test account and checks what that restricted account can and cannot do. A cleanup trap drops the test database and test user when the script exits.

The 25 test identifiers and their SQL statements are present in `test_foundation_schema.sh`. The descriptions below explain the real-world purpose of each check. A passing negative test means the database refused the operation; it does not mean the invalid operation succeeded.

### 6.2 Test-by-test list

1. **T01 — schema applies cleanly**
   - **Checks:** `001_foundation_schema.sql` can create the test database, six tables, triggers and seed roles without a MySQL error.
   - **Why it matters:** a fresh team member must be able to build the same foundation from the checked-in script.
   - **If broken:** the database cannot be reliably installed; later tests and application work cannot start.

2. **T02 — four roles seeded**
   - **Checks:** exactly four rows exist in `role` after the schema is applied.
   - **Why it matters:** the initial account categories must be present and consistent.
   - **If broken:** accounts may not be assignable to the intended categories, or the reference data may be incomplete.
   - **Easy to misunderstand:** this checks that four role rows exist; it does not test the permissions each role should have in a future application.

3. **T03 — insert person + citizen account**
   - **Checks:** a person can be inserted and then linked to an account with a valid role.
   - **Why it matters:** the basic relationship between a human identity, login account and role must work.
   - **If broken:** legitimate users could not be registered with an account.

4. **T04 — duplicate email rejected**
   - **Checks:** a second account cannot reuse an email address already stored.
   - **Why it matters:** an email used as a login identifier must point to one account.
   - **If broken:** login lookup could become ambiguous and account ownership could be confused.

5. **T05 — email uniqueness ignores letter case**
   - **Checks:** `THABO@EXAMPLE.COM` is rejected when `thabo@example.com` already exists.
   - **Why it matters:** email addresses should not become duplicate accounts merely because someone changes capitalisation.
   - **If broken:** a user might create what appears to be a second account using a case variation of the same email.

6. **T06 — a person cannot have two accounts**
   - **Checks:** the same `person_id` cannot be linked to a second account.
   - **Why it matters:** the foundation design assumes one login account per person.
   - **If broken:** one person could have multiple accounts and conflicting roles or access histories.

7. **T07 — many people may have no national_id (`NULL`)**
   - **Checks:** more than one person can be inserted with `national_id` omitted.
   - **Why it matters:** a person may not have an identity document, or the number may not yet be known.
   - **If broken:** the system could be forced to invent or incorrectly reuse identity numbers for people whose IDs are unavailable.
   - **Easy to misunderstand:** this does not permit duplicate actual national ID values; it tests that missing values can be repeated.

8. **T08 — duplicate national_id rejected**
   - **Checks:** a second person cannot use an existing non-null national ID.
   - **Why it matters:** a national ID should identify one person in this data model.
   - **If broken:** identity matching could associate records with the wrong person.

9. **T09 — account with unknown role rejected**
   - **Checks:** an account cannot refer to a `role_id` that does not exist.
   - **Why it matters:** every account must have a valid role reference.
   - **If broken:** accounts could exist with undefined access categories.

10. **T10 — station + officer account + officer profile**
    - **Checks:** a station, person, OFFICER-role account and linked officer profile can be inserted in the expected relationship.
    - **Why it matters:** the core staff identity structure must support an officer being based at a real station.
    - **If broken:** the database could not represent a valid officer profile.
    - **Easy to misunderstand:** it proves the valid insert path works; it does not prove the database rejects every non-OFFICER account from receiving an officer profile. The SQL comment says that cross-table rule must be enforced by the application.

11. **T11 — duplicate service number rejected**
    - **Checks:** two officer profiles cannot use the same service number.
    - **Why it matters:** a service number must identify one officer profile.
    - **If broken:** official officer references could point to more than one person.

12. **T12 — invalid duty_status rejected**
    - **Checks:** setting duty status to `ASLEEP` is rejected because it is not one of the allowed `ENUM` values.
    - **Why it matters:** downstream logic needs a known set of duty states.
    - **If broken:** reports or staff allocation could encounter unexpected status values.
    - **Easy to misunderstand:** this tests the allowed value list, not whether the person is genuinely on duty in the real world.

13. **T13 — referenced person cannot be deleted**
    - **Checks:** deleting a person who is referenced by an account is rejected by the foreign key.
    - **Why it matters:** deleting a person must not leave an account pointing to a missing identity.
    - **If broken:** account records could become orphaned and audit/accountability links could be damaged.

14. **T14 — audit entry with no actor, and with an actor**
    - **Checks:** the audit log accepts one event with a null actor and another event linked to an existing account.
    - **Why it matters:** the system needs to record both known-user actions and events where no account can be identified.
    - **If broken:** failed attempts involving unknown users might not be recordable, or normal actor links might fail.

15. **T15 — audit entry with unknown actor rejected**
    - **Checks:** an audit row cannot refer to an account ID that does not exist.
    - **Why it matters:** when an actor is supplied, the identity link must be valid.
    - **If broken:** audit records could attribute actions to nonexistent accounts.

16. **T16 — trigger blocks UPDATE even for administrator**
    - **Checks:** the `audit_log_block_update` trigger rejects changing an existing audit row, even when the SQL client is the database administrator.
    - **Why it matters:** ordinary database updates must not rewrite the recorded history.
    - **If broken:** an existing event could be altered after the fact.
    - **Easy to misunderstand:** this is a trigger-level check. It is separate from the app user's lack of `UPDATE` privilege.

17. **T17 — trigger blocks DELETE even for administrator**
    - **Checks:** the `audit_log_block_delete` trigger rejects deleting an audit row, even for the administrator connection used by the test.
    - **Why it matters:** an event should not disappear through an ordinary delete statement.
    - **If broken:** audit history could be erased.
    - **Easy to misunderstand:** a database administrator with power to drop/replace the trigger or otherwise alter the database can still defeat this protection. It is not an external immutable archive.

18. **T18 — permissions script applies cleanly**
    - **Checks:** the rewritten `002_app_user_permissions.sql` can create the test application user and apply the grants without a MySQL error.
    - **Why it matters:** the restricted application account must be provisioned repeatably.
    - **If broken:** the application may be unable to connect or may have an incomplete permission setup.

19. **T19 — app user can append to audit_log**
    - **Checks:** `ipos_test_app` can insert a new audit event.
    - **Why it matters:** application operations must be able to record their actions.
    - **If broken:** the application could perform work without being able to append the required audit record.

20. **T20 — app user cannot UPDATE audit_log (privilege)**
    - **Checks:** MySQL rejects an audit update by the application user because it has no `UPDATE` grant.
    - **Why it matters:** the application account should not be able to rewrite audit history.
    - **If broken:** a compromised application connection could alter existing events if no other protection stopped it.

21. **T21 — app user cannot DELETE audit_log (privilege)**
    - **Checks:** MySQL rejects an audit delete by the application user because it has no `DELETE` grant.
    - **Why it matters:** the application should not erase audit records.
    - **If broken:** a compromised application connection could try to remove its audit trail.

22. **T22 — app user cannot DELETE a person (privilege)**
    - **Checks:** MySQL rejects a person deletion by the application user because it has no `DELETE` grant.
    - **Why it matters:** normal application operations should preserve person records and their history.
    - **If broken:** application code or an attacker using its database credentials could delete identity records that should be retained.

23. **T23 — app user cannot change roles (privilege)**
    - **Checks:** MySQL rejects inserting a new role using the application account because it has only `SELECT` on `role`.
    - **Why it matters:** role definitions are controlled reference data, not something ordinary application requests should silently create.
    - **If broken:** application code could create unexpected role categories and potentially undermine access-control assumptions.

24. **T24 — app user can update account lock fields**
    - **Checks:** the application user can update `failed_attempts` and `locked_until` in `account`.
    - **Why it matters:** a future login process needs to record failed attempts and lockout state.
    - **If broken:** the application could not maintain the database fields needed for account lockout.
    - **Easy to misunderstand:** this tests database permission to update the account row. It does not test a complete login or lockout algorithm.

25. **T25 — failed_attempts cannot go below zero**
    - **Checks:** decrementing a zero `failed_attempts` value is rejected because the column is unsigned.
    - **Why it matters:** a failed-login counter cannot meaningfully be negative.
    - **If broken:** counter logic could store nonsensical values and make lockout decisions unreliable.

---

## 7. How to run everything on a fresh Ubuntu machine

These steps assume Ubuntu, MySQL 8.0 installed from Ubuntu's `apt` packages, MySQL database name `ipos`, MySQL root access through `sudo mysql`, and the repository at `~/ipos`.

**Why `sudo` is needed:** the supplied script uses `mysql -uroot` without a password. On the specified Ubuntu configuration, MySQL root uses `auth_socket` authentication: MySQL trusts the operating-system root identity. Running the command with `sudo` makes the process run as OS root. If the machine was configured differently, the authentication method may differ; check the local MySQL setup rather than putting a root password in this document.

### Step 1 — update Ubuntu package information

```bash
sudo apt update
```

**Expected:** package lists are fetched successfully. The exact number of packages and mirrors varies.

### Step 2 — install MySQL server and client

```bash
sudo apt install -y mysql-server mysql-client
```

**Expected:** apt reports that the packages were installed or are already at the newest available version.

### Step 3 — start and enable the MySQL service

```bash
sudo systemctl enable --now mysql
```

**Expected:** no error; the MySQL service is started and configured to start at boot.

### Step 4 — verify the MySQL service

```bash
sudo systemctl is-active mysql
```

**Expected:**

```text
active
```

### Step 5 — verify the MySQL version

```bash
mysql --version
```

**Expected:** output identifies the installed MySQL client. Confirm that the server you are using is the intended MySQL 8.0 installation; client and server version strings can differ.

### Step 6 — verify administrator login

```bash
sudo mysql -e "SELECT VERSION() AS mysql_version, CURRENT_USER() AS mysql_user;"
```

**Expected:** one result row showing the server version and a MySQL administrator identity (commonly `root@localhost`). If this fails, stop and resolve MySQL authentication before running the test script.

### Step 7 — place the Sprint 1 files in the expected repository layout

If the repository has already been cloned or copied to `~/ipos`, first inspect it:

```bash
find ~/ipos -maxdepth 4 -type f -print | sort
```

**Expected:** the listing includes these three paths:

```text
/home/<your-user>/ipos/db/001_foundation_schema.sql
/home/<your-user>/ipos/db/002_app_user_permissions.sql
/home/<your-user>/ipos/db/tests/test_foundation_schema.sh
```

If you are creating the layout from the three supplied files, create the folders:

```bash
mkdir -p ~/ipos/db/tests
```

**Expected:** no output and no error.

Copy the files into these exact destinations using your file manager or the source-control checkout:

```text
001_foundation_schema.sql     -> ~/ipos/db/001_foundation_schema.sql
002_app_user_permissions.sql -> ~/ipos/db/002_app_user_permissions.sql
test_foundation_schema.sh    -> ~/ipos/db/tests/test_foundation_schema.sh
```

**Expected:** all three files exist at those paths. The ZIP supplied for this handover listed the files at its archive root, so the extraction/copy step must place them into the layout above.

Verify the files:

```bash
ls -l ~/ipos/db/001_foundation_schema.sql ~/ipos/db/002_app_user_permissions.sql ~/ipos/db/tests/test_foundation_schema.sh
```

**Expected:** three file entries, with non-zero file sizes.

### Step 8 — run the 25 isolated database tests

```bash
cd ~/ipos
```

**Expected:** the shell's working directory becomes the repository root.

```bash
sudo bash db/tests/test_foundation_schema.sh
```

**Expected:** output lists `PASS T01` through `PASS T25`, followed by:

```text
Result: 25 passed, 0 failed
(Test database ipos_test and user ipos_test_app are removed now.)
```

If any test says `FAIL`, do not proceed as if the schema has passed. Keep the complete output and investigate the first failure. The script should clean up `ipos_test` and `ipos_test_app` on exit.

### Step 9 — create the development database

**Warning:** the following applies the foundation schema to `ipos`. Do not run it against a database containing data you need. The script creates tables without `IF NOT EXISTS`, so it is not a safe repeatable upgrade script.

```bash
sudo mysql < ~/ipos/db/001_foundation_schema.sql
```

**Expected:** normally no output when successful. MySQL errors, if any, are printed to the terminal.

Verify the database and six tables:

```bash
sudo mysql -e "USE ipos; SHOW TABLES;"
```

**Expected:** six table names:

```text
account
audit_log
officer
person
role
station
```

Verify the four seeded roles:

```bash
sudo mysql ipos -e "SELECT role_id, name, description FROM role ORDER BY role_id;"
```

**Expected:** four rows named `CITIZEN`, `OFFICER`, `SUPERVISOR` and `ADMINISTRATOR`.

### Step 10 — create the restricted application database user

First generate a strong random password and save it in your approved local secret store or password manager. Do not put the real password in the SQL file or commit it to Git.

```bash
openssl rand -hex 24
```

**Expected:** a 48-character hexadecimal password. Treat it as a secret.

Run the following in the same terminal. It prompts without displaying the password, substitutes it into the SQL stream and sends the resulting SQL to MySQL. It does not write the substituted SQL to a file.

```bash
read -rsp "Enter the new ipos_app password: " APP_PW; echo; sed "s/CHANGE_ME_BEFORE_USE/$APP_PW/" ~/ipos/db/002_app_user_permissions.sql | sudo mysql; unset APP_PW
```

**Expected:** normally no output and no MySQL error. If an error appears, stop and inspect it; do not assume the grants were applied.

Verify the account grants:

```bash
sudo mysql -e "SHOW GRANTS FOR 'ipos_app'@'localhost';"
```

**Expected:** grants consistent with `002_app_user_permissions.sql`: `SELECT` on `ipos.role`; `SELECT, INSERT, UPDATE` on `station`, `person`, `account`, `officer`; and `SELECT, INSERT` on `audit_log`. There should be no `DELETE` grant and no global `ALL PRIVILEGES` grant.

### Step 11 — verify the database tables and triggers

```bash
sudo mysql ipos -e "SHOW TRIGGERS;"
```

**Expected:** two triggers on `audit_log`: `audit_log_block_update` and `audit_log_block_delete`.

```bash
sudo mysql ipos -e "SHOW TABLE STATUS;"
```

**Expected:** the six foundation tables are present and use InnoDB. Exact formatting and metadata vary by MySQL version.

---

## 8. Decisions made and alternatives rejected

The table below records decisions visible in the Sprint 1 SQL and its comments. Where an alternative is described as “considered”, it is an engineering alternative implied by the design choice; the source files do not prove that a formal team vote or comparison was recorded.

| Decision | Reasoning | Alternatives considered | Why they were rejected / trade-off |
|---|---|---|---|
| Use MySQL 8.0 with InnoDB. | The schema uses relational constraints, transactions and triggers. InnoDB supports the required foreign keys and transactional behaviour. | A file-based database or a database engine without the same relational features. | They would not provide the same target database behaviour or deployment model. The proposal's formal database comparison is **Not yet determined** from the files inspected. |
| Use `utf8mb4` and `utf8mb4_0900_ai_ci`. | Supports broad Unicode text and case/accent-insensitive comparisons. | A narrower character set or case-sensitive collation. | A narrower character set could fail on valid names; case-sensitive email uniqueness could allow case-only duplicates. Accent-insensitive comparison is a trade-off and should be reviewed for any field where accents must distinguish values. |
| Use singular `snake_case` table names. | Gives a consistent, readable SQL naming convention. | Plural names or mixed naming styles. | No technical blocker is documented; consistency is the reason. The ERD may use PascalCase, while SQL uses this convention. |
| Create tables in dependency order. | Parent/reference tables must exist before tables that reference them. | Create tables in arbitrary order and add relationships later. | That would require extra alteration steps and make the initial setup harder to follow. |
| Store roles as rows in `role`. | Role definitions are reference data and can be changed through controlled database changes without changing the table structure. | A database `ENUM` or hard-coded role names in each table. | Those approaches make adding/changing a role require schema or code changes. Application permissions are still a separate concern. |
| Keep role permissions out of the database schema. | The SQL comment assigns permission enforcement to the application's future RBAC layer. | Encode all role actions as database grants or a complete permission matrix in this schema. | Database grants are for MySQL accounts, not directly for individual IPOS users. The full application permission design is not yet specified in Sprint 1. |
| Separate `person` from `account`. | A human identity and a login credential are different concepts; not every known person necessarily needs a login. | Put identity and login fields in one table. | That would force every person to be represented as a login account and mix personal data with authentication data. |
| Allow national ID to be nullable but unique when present. | Some people may not have an ID card or the number may be unknown. Supplied IDs should not be duplicated. | Make national ID mandatory, or allow duplicates. | Mandatory IDs would block recording people without one; duplicates would undermine identity matching. |
| Allow at most one account per person. | The initial model assumes one login identity per person. | Allow multiple accounts linked to the same person. | Multiple accounts could create conflicting roles and complicate access/audit history. Whether a future use case needs multiple accounts is an open question. |
| Use a unique email with case-insensitive collation. | Prevents case-only duplicate login identifiers. | Case-sensitive uniqueness. | Case-sensitive uniqueness could treat different capitalisation as separate accounts even when users consider them the same email. |
| Store a password hash, not a password. | Reduces damage if the account table is exposed. | Store the readable password. | Plain-text password storage is unsafe and was rejected. Hash generation itself must happen in application code; SQL only stores the hash value. |
| Include `is_active` rather than relying on deletion. | Allows account access to be disabled while retaining links and history. | Delete accounts when access is no longer needed. | Deletion can break references and erase accountability. |
| Include failed-login fields in `account`. | Provides places to store a failure counter and lockout expiry. | Keep no lockout state, or store it elsewhere. | The schema anticipates a lockout feature, but the actual login behaviour is not implemented by Sprint 1 SQL. |
| Use `officer` as a separate table. | Officer-only fields should not be required for citizens or other people. | Put officer rank, service number and duty status on `person` or `account`. | Those fields apply only to officers; putting them on all people/accounts would create irrelevant nullable columns. |
| Name the column `officer_rank`. | Avoids MySQL's reserved word `RANK`. | Name it `rank`. | The latter can conflict with SQL syntax and require quoting. |
| Use an `ENUM` for officer duty status. | Limits values to the three defined states. | Free-text status. | Free text allows spelling variants and unsupported states. Adding new states later requires a controlled schema change. |
| Use foreign keys with `ON DELETE RESTRICT` and `ON UPDATE RESTRICT`. | Prevents deletion or key changes that would leave linked records inconsistent. | Cascading deletes or setting references to null. | Cascading deletion could remove or detach important police records. Nulling required references would weaken the model. |
| Make audit events append-only with triggers and grants. | Existing events should not be silently rewritten or removed by normal application operations. Two layers protect the log. | Allow edits/deletes or rely only on application code. | Application-only restrictions can be bypassed by direct SQL. Triggers plus restricted grants add database-level protection. They do not protect against a fully privileged DBA replacing the triggers. |
| Keep audit `entity_type` and `entity_id` polymorphic, without a foreign key to every entity table. | One log can describe different kinds of records, including future entities. | Create separate audit tables or force one foreign key to one entity table. | Separate logs fragment history; one FK cannot refer to several unrelated tables. Trade-off: the database cannot verify that every `entity_id` exists in its named entity table. |
| Allow null `actor_id` in audit events. | Some events, such as unknown-email login attempts, have no known account actor. | Require every event to have an account ID. | That would prevent recording security events where the user is not yet identified. |
| Keep schema and application grants in separate numbered SQL files. | Separates structure creation from application-account provisioning and makes execution order clear. | Put all DDL and grants in one large script. | Separation makes privileges easier to review and reduces the chance of accidentally running account provisioning as part of unrelated schema edits. |
| Give the application user only the required table-level grants. | Limits damage if application credentials are exposed or code has a bug. | Let the application connect as MySQL root or grant broad database privileges. | Root/global privileges would let an application compromise or destroy the whole database. |
| Do not grant `DELETE` to the application user. | The design expects records to be deactivated or marked, not removed. | Grant `DELETE` on business tables. | Deletion risks losing records and history. This may need carefully controlled archival/retention procedures later. |
| Give `ipos_app` read-only access to `role`. | Role definitions are controlled reference data; the running application should not create or change role categories. | Grant `INSERT`/`UPDATE` on role. | Routine application operations should not be able to create unexpected role types. |
| Test against `ipos_test`, not `ipos`. | The test suite must be safe to run repeatedly without changing working data. | Run the test statements directly against the development database. | Test inserts/deletes would pollute or damage the working database. |
| Use a cleanup trap in the test script. | The temporary database/user should be removed when the test script exits. | Depend on the developer to clean up manually. | Manual cleanup is easy to forget. A process termination that prevents the shell trap from running remains a possible cleanup risk; check for leftovers if the terminal/session is forcibly killed. |

---

## 9. Known limitations and open questions

1. **Exact live repository tree — Not yet determined.** The supplied source archive listed the three SQL/test files without their original folder paths. The intended `db/` layout is supported by the test script's path logic and instructions, but the current checkout must be confirmed with `find ~/ipos -maxdepth 4 -type f -print | sort`.
2. **Current live database state — Not yet determined.** The SQL describes what should exist. Run `SHOW TABLES`, `SHOW TRIGGERS` and role queries against the developer's `ipos` database to confirm what is currently installed.
3. **Latest 25-test run — Not independently confirmed here.** The script contains 25 tests. Run it and preserve the terminal output as test evidence.
4. **API — not built in Sprint 1.** There are no HTTP endpoints to document as existing.
5. **User interface — not built in Sprint 1.** No citizen portal or police staff screens are part of the Sprint 1 source set.
6. **Password hashing — not implemented by SQL.** The schema has a `password_hash` column, but the application must choose and use a secure password-hashing method.
7. **Login and lockout behaviour — not implemented by SQL.** The database stores `failed_attempts` and `locked_until`; the application must implement the rules that update them safely.
8. **Role-to-permission matrix — not implemented by these SQL files.** The `role` table stores role names. The future application must define which actions each role may perform.
9. **Officer-role cross-table rule — not enforced by the database schema.** The application must ensure that only an account with the OFFICER role receives an officer profile.
10. **Audit log retention and backup — Not yet determined.** Append-only triggers prevent normal update/delete statements, but a backup, retention, export and administrator-access policy still needs to be decided.
11. **Audit event catalogue — Not yet determined.** The schema has a general `action` column, but the full approved list of event names and required details has not been supplied.
12. **Personal-data privacy rules — Not yet determined.** The schema stores national ID, date of birth, place of stay and phone. Which roles may view each field, whether values must be masked, and how long data is retained need formal decisions.
13. **Multiple accounts per person — assumed not allowed.** The unique constraint enforces one account per person. Confirm whether this matches all expected Lesotho Police Service use cases.
14. **Email as login identifier — assumed.** The schema makes email unique, but whether every account must use email as its login identifier should be confirmed.
15. **Station uniqueness — current rule is unique station name only.** Whether station names are globally unique across districts, or whether a composite uniqueness rule is needed, is not established.
16. **Officer specialisation vocabulary — currently free text with default `GENERAL`.** A controlled list may be needed later if investigator matching depends on it.
17. **Account lockout thresholds — Not determined by Sprint 1 SQL.** The schema stores the counter and lock expiry but does not specify a maximum attempt count or lock duration.
18. **Database version confirmation — environment context says MySQL 8.0 from apt.** Verify the actual server version on each machine. The collation `utf8mb4_0900_ai_ci` requires a compatible MySQL version.
19. **Migration/rebuild process — only the initial creation scripts are present here.** A formal upgrade strategy, migration tracking table and backup/rollback procedure are not shown in the Sprint 1 source set.
20. **`002` password lifecycle — Not yet determined.** `CREATE USER IF NOT EXISTS` does not change the password of an account that already exists. A documented password rotation process is still needed.
21. **MySQL administrator threat model — limited.** Triggers and grants protect against ordinary application actions, not a database administrator who can alter the schema, drop triggers or restore modified data.
22. **Test cleanup after forced termination — not guaranteed.** The EXIT trap handles normal script exit and many errors, but an abrupt kill or machine shutdown can leave `ipos_test` or `ipos_test_app` behind. Check before rerunning if the prior run was interrupted.

### Sprint 2 entry checks

Before starting the next sprint, the team should:

- Confirm the actual repository tree and ensure the three Sprint 1 files are in the expected locations.
- Run the full test script and save the output.
- Verify the main `ipos` database has the expected six tables, four roles and two audit triggers.
- Verify the `ipos_app` grants and confirm no placeholder password remains in use.
- Agree the role-to-permission matrix and privacy rules before exposing person/account data through an API.
- Decide the API design, including authentication, validation, error responses and audit events.
- Decide how future schema changes will be versioned, backed up, applied and rolled back.

---

## 10. Glossary

- **`auth_socket`** — MySQL authentication method that allows a local operating-system user (commonly root via `sudo`) to authenticate through the Unix socket rather than supplying a MySQL password.
- **Account** — A login identity that a person uses to access the system.
- **Append-only** — A record store where new entries may be added but existing entries are not edited or deleted through normal operations.
- **API (Application Programming Interface)** — A defined way for another program or a user interface to request data or an operation from the backend.
- **Bash** — A command-line shell language used by the Sprint 1 test script.
- **Collation** — The rules MySQL uses to compare and sort text, including whether letter case and accents matter.
- **Constraint** — A database rule that prevents invalid or inconsistent data.
- **DDL (Data Definition Language)** — SQL commands that create or change database structures, such as tables and triggers.
- **ENUM** — A column type restricted to one value from a defined list.
- **Foreign key** — A rule requiring a value to refer to an existing row in another table.
- **Grant** — A MySQL permission given to a database user.
- **Idempotent** — Safe to run more than once without changing the result after the first successful run.
- **InnoDB** — MySQL's transactional storage engine that supports foreign keys and row-level locking.
- **Index** — A database structure that helps MySQL find rows more efficiently; a unique index also prevents duplicate values.
- **JSON** — A structured text format for storing data as named fields and values.
- **Least privilege** — Giving a user or program only the permissions it needs, and no broader access.
- **Migration** — A recorded, ordered database change. The numbered SQL files follow a migration-style convention, although a migration tracking tool/table is not shown here.
- **MySQL administrator** — A privileged MySQL account able to manage databases, users and permissions.
- **Primary key** — A column or set of columns that uniquely identifies each row in a table.
- **RBAC (Role-Based Access Control)** — An access-control approach where a user's role determines which actions the user may perform.
- **Reference data** — Relatively stable data used by other records, such as the four role names.
- **Repository** — The project files and their version-controlled history.
- **`RESTRICT`** — A foreign-key action that rejects a parent delete or key update when related rows depend on it.
- **Seed data** — Initial rows inserted to make required reference values available.
- **SQL (Structured Query Language)** — The language used to create, query and change relational databases.
- **SQLSTATE** — A standard code category used by SQL systems to describe an error or condition.
- **Table** — A named collection of related records made up of rows and columns.
- **Trigger** — Database code that runs automatically when a specified event, such as an update or delete, occurs.
- **Unique key / unique constraint** — A rule that prevents duplicate values in the indexed column or column combination.
- **`utf8mb4`** — MySQL character set that supports Unicode text, including four-byte characters.
- **`NULL`** — A special database value meaning that information is missing, unknown or not supplied; it is not the same as an empty string or zero.
- **`sudo`** — Ubuntu command that runs a process with elevated operating-system privileges.
- **Transaction** — A group of database operations treated as one unit so they can be committed or rolled back together.
- **`localhost`** — The same machine on which the database server is running.
- **Test database** — A separate database used for checks so test records do not affect the working database.

---

## Handover boundary

This document records **Sprint 1 only**. The six-table foundation schema and its database access-control/test scripts are the work covered here. The existence of a database field that anticipates a future feature does not mean that feature has been implemented. In particular, account lockout fields do not equal a working login system, role rows do not equal a complete permission system, and audit-log storage does not equal a finished audit API. Future contributors should treat those as implementation work for later sprints.
