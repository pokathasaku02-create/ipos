# PROJECT_PROGRESS.md
# Integrated Police Operations System (IPOS) — Complete Project Progress and Handover

**Document status:** In progress — consolidated handover prepared from the supplied repository archive, progress reports, database testing report, development transcript and interface designs.  
**Project repository:** `~/ipos`  
**Evidence cut-off:** 12 December 2026 (latest dated interface screenshots and transcript activity supplied).  
**Audience:** Student team, project supervisor and future maintainers.

> **Status key:** Every work item is labelled **Done**, **In progress** or **Planned**. “Done” means evidence shows the item was implemented or tested; it does not mean the entire module is complete. “In progress” means partial implementation or validation exists. “Planned” means it is designed or proposed but not yet implemented. Where the evidence is insufficient, the text says **Not yet determined** rather than guessing.

---

## 1. Title and executive summary

**Integrated Police Operations System (IPOS) — Complete Project Progress and Handover.** IPOS is a proposed secure police operations and public-service platform for the Lesotho Mounted Police Service, intended to connect citizen reporting with controlled police workflows for reports, cases, people, evidence, stations and administration. **In progress:** the project has moved from its initial MySQL foundation into backend authentication, report-management services and the first Citizen Workspace; the Report and Case schema has been designed and tested in isolated databases, but its deployment state must not be confused with production readiness. The current work stage is the first user-interface implementation and integration checkpoint following the backend/report foundations; a formal sprint number for this exact checkpoint is **Not yet determined**. The main takeaway is that there is a substantial tested database/backend foundation and a visible citizen-facing interface, but the four-role system, evidence/person workflows, complete public portal, operational deployment and final acceptance are not complete.

## 2. Project overview

The project has seven functional modules in its wider scope, plus a public portal. The supplied proposal/scope document naming the official seven module titles was not present in the files available for this handover. The following seven labels are therefore **working functional groupings inferred from the database design and interface wireframes, not confirmed official module names**.

| Functional area | Purpose | Status | Work evidence / scope boundary |
|---|---|---|---|
| 1. Citizen reporting and submission tracking | Allow members of the public to submit reports and view only submissions associated with their own account. | **In progress** | Citizen report service, API routes and Citizen Workspace exist. Anonymous reporting is shown in a wireframe but is not established as implemented. |
| 2. Operational report triage and access | Allow authorised police staff to review reports, assign them to stations and grant/revoke officer access. | **In progress** | Nine-table Report/Case schema and report-related backend services/routes exist. The full workflow and deployment are not complete. |
| 3. Case management and investigation | Convert approved reports into formal cases, manage case status, people and investigator assignments. | **In progress** | `police_case`, `case_person`, `case_assignment` and related schema are designed and validated in isolated databases. End-to-end case workflows are not established as complete. |
| 4. Evidence and chain of custody | Register evidence and preserve a traceable record of collection, storage, transfer, examination and final disposition. | **Planned** | Evidence screens are in the wireframes only. No evidence or custody tables, routes or working screens are present in the supplied source snapshot. |
| 5. Person records | Maintain people connected to reports and cases, with controlled access to personal information. | **In progress** | Foundation `person` table and report/case person-link tables exist. A full person-record search/management module is not implemented. |
| 6. Station and supervisory operations | Support station-based oversight, review queues, station assignment and authorised cross-station access. | **In progress** | `station`, report-station assignment and case-station authorisation structures exist; supervisor report routes exist. Full station management and supervisory workspace are not complete. |
| 7. System administration and audit | Manage accounts/roles/settings and provide an auditable history of sensitive actions. | **In progress** | Foundation account/role/audit schema, permission definitions and audit-writing logic exist. A complete administrator workspace, account-management API and audit viewer are not evidenced in the supplied source snapshot. |
| Public portal | Present IPOS information and public services such as reporting guidance, public alerts and police-station information. | **In progress** | Public website pages and branding assets exist in the source archive. Public alerts and station directory are explicitly shown as not yet connected/implemented in the citizen interface screenshots. |

**Modules with work:** functional areas 1, 2, 3, 5, 6 and 7 have at least some database, backend or interface work; the public portal has frontend work.  
**No implementation evidence:** functional area 4 (Evidence and chain of custody) has design work only. The official module-to-number mapping remains **Not yet determined** and should be checked against the approved project proposal.

## 3. Phase and sprint timeline

The transcript uses “Sprint 1” for the foundation and “Sprint 2” for Report and Case Management. Later work expanded into authentication, backend report workflows and frontend implementation, but the source record does not consistently assign those later tasks formal sprint numbers. The table therefore preserves the known sprint labels and uses descriptive phase names where a numbered sprint is not evidenced.

| Phase/Sprint | Goal | Status | Deliverables | Notes |
|---|---|---|---|---|
| Project initiation and requirements/design | Establish the problem, project scope, system roles and intended workflows. | **In progress** | Project identity and scope; ten low-fidelity role screens; later visual interface direction. | Official seven module names and approved requirements baseline: **Not yet determined** from supplied files. |
| Sprint 1 — Foundation database | Create the shared data foundation and protect core records. | **Done** | Six foundation tables, four seeded roles, audit-log triggers, restricted application DB user and foundation test script. | Recorded foundation run: 25 passed, 0 failed. |
| Sprint 2 — Report and Case Management schema | Design and validate report, access, station assignment, conversion and case relationships. | **In progress** | Nine additional tables in `003_report_case_schema.sql`; permissions script `004`; isolated migration validation and automated SQL tests. | Schema tests passed, but migration report states the main `ipos` database deployment is not approved/completed. Full workflow validation remains open. |
| Backend platform and authentication phase | Establish FastAPI, MySQL connectivity, login, token verification and role/permission controls. | **Done** for core platform; **In progress** for complete identity lifecycle | FastAPI app, settings, SQLAlchemy session, health checks, login, Argon2 hashing, JWT verification, current-user dependency and permission map. | Later transcript records mandatory first-login password change and admin officer creation work; supplied ZIP snapshot does not contain all later files/migrations, see Section 12. |
| Report workflow backend phase | Implement citizen report submission, own-report retrieval, officer access, review and station assignment. | **In progress** | Report services, API routes, schemas, ORM models and report-related tests. | Database and HTTP/service tests exist. Do not infer that all workflow requirements are finished. |
| Frontend/public portal phase | Implement public-facing pages and first authenticated workspace using the agreed visual identity. | **In progress** | React/TypeScript/Vite frontend; public site; Citizen Workspace with dashboard, report form and My Reports; interface assets. | The supplied screenshots show citizen alerts and station pages as not yet implemented. |
| Current integration and acceptance checkpoint | Confirm the integrated Citizen Workspace and its API/database behaviour, resolve remaining configuration/UI issues, and accept the first workspace. | **In progress** | Recorded HTTP proxy checks, authenticated citizen report view and current interface screenshots. | Full acceptance checklist and final browser test record: **Not yet determined**. |
| Officer Workspace and remaining staff workspaces | Deliver officer, supervisor and administrator interfaces and connect their workflows. | **Planned** | Wireframes exist for all roles; supplied archive contains an `OfficerWorkspace` component file, but project history explicitly says the Officer Workspace was not yet created as a working workspace. | Treat the file as incomplete/placeholder until its actual behaviour is reviewed. |
| Evidence, person-record and full operational workflows | Complete the remaining operational modules and public services. | **Planned** | Evidence/custody, full person records, case lifecycle, notices/alerts, station directory and admin audit views. | See Sections 7, 8, 12 and 13. |
| Deployment, security review and final acceptance | Prepare a reviewed deployment, test backup/recovery and complete supervisor acceptance. | **Planned** | Release checklist, deployment procedure, rollback, operational documentation and acceptance evidence. | No production release evidence was supplied. |

## 4. What has been done so far, end to end

### 4.1 Project initiation and interface planning

- **Done:** The project is identified as PoliceOps Lesotho / Integrated Police Operations System (IPOS), intended to support connected police operations and public services in Lesotho.
- **Done:** A low-fidelity interface design file contains ten mobile-width screens for Citizen, Officer, Supervisor and Administrator roles.
- **Done:** The designs describe citizen reporting/status, officer workload/case/evidence, supervisor review/assignment and administrator account/audit functions.
- **In progress:** The visual direction has been refined into the navy, gold and white branded interface shown in the December 2026 screenshots.
- **Not yet determined:** The supplied source set does not include the approved project proposal or a formal requirements traceability matrix. These are needed to confirm official module names, scope and acceptance criteria.

### 4.2 Sprint 1 — Foundation database

- **Done:** `001_foundation_schema.sql` creates the `ipos` database and six foundation tables: `role`, `station`, `person`, `account`, `officer` and `audit_log`.
- **Done:** Four roles are seeded: `CITIZEN`, `OFFICER`, `SUPERVISOR` and `ADMINISTRATOR`.
- **Done:** Primary keys, unique keys, indexes and foreign keys are defined. Foreign keys use restrictive delete/update behaviour to prevent referenced police records from disappearing through cascading deletion.
- **Done:** The audit log is protected by triggers against update and delete.
- **Done:** `002_app_user_permissions.sql` provisions `ipos_app` with restricted table permissions and no `DELETE` grant on the foundation tables.
- **Done:** `test_foundation_schema.sh` runs 25 checks against a disposable database; the transcript and progress documents record 25 passed, 0 failed.
- **Learned:** Schema constraints and application permissions are separate controls. A table constraint does not replace role/permission checks in the application.

### 4.3 Sprint 2 — Report and Case database design and validation

- **Done:** `003_report_case_schema.sql` defines nine additional tables: `operational_report`, `report_person`, `report_access`, `report_station_assignment`, `case_conversion_request`, `police_case`, `case_person`, `case_assignment` and `case_station`.
- **Done:** The migration was applied to isolated validation databases, including `ipos_migration_validation_v3`; the later transcript also records a fresh isolated validation database dated 11 December 2026.
- **Done:** Database constraints were exercised for report references, rejection reasons, report-person involvement, duplicate active report access, report station assignment history, conversion requests, case references, investigator assignment lifecycle and case-station authorisation/revocation.
- **Done:** Four dedicated migration test suites are recorded as 31 + 9 + 2 + 25 = 67 passed, 0 failed. The groups are the main migration constraint/lifecycle suite, representative invalid foreign keys, representative RESTRICT behaviour, and extended foundation/migration foreign-key checks.
- **Done:** Separate case-person validation recorded 7 passed; case-station validation recorded 11 passed.
- **In progress:** Backend policy gaps were identified: the database alone does not ensure that an assigned account has an officer profile or suitable duty status; it does not prevent a case's primary station from also appearing as an additional authorised station; and it does not enforce all station access scope rules.
- **In progress:** The migration report explicitly says the full migration suite, rollback review, permissions verification and application-level report-to-case workflow remain outstanding.
- **Learned:** Successful constraint tests prove only the database rules exercised. They do not prove end-to-end business workflows or deployment readiness.

### 4.4 Backend platform, authentication and authorisation

- **Done:** A Python virtual environment and pinned `requirements.txt` were established.
- **Done:** FastAPI application startup and database connectivity were implemented through SQLAlchemy and PyMySQL.
- **Done:** `/health` and `/health/database` were implemented; development history records successful health checks and a test where database unavailability was reported without leaking internal connection details.
- **Done:** Login uses Argon2 password hashing and JWT bearer tokens.
- **Done:** The authentication service checks active/locked status, tracks failed attempts and applies lockout behaviour. Generic login errors avoid disclosing whether an email exists.
- **Done:** The current-user dependency verifies tokens and reloads the account and current role from MySQL.
- **Done:** A central permission module defines four roles and a permission-to-role mapping. The later source snapshot has 30 permission identifiers; an earlier progress checkpoint recorded 29. **In progress:** the canonical permission count and current permission matrix must be reconciled against the current working tree.
- **Done (recorded in transcript):** Officer-account creation was designed/implemented through an administrator-only workflow with server-assigned OFFICER role, station validation, secure temporary password generation, Argon2 hashing and audit logging.
- **Done (recorded in transcript):** Mandatory first-login password change was implemented, including a `must_change_password` field, a protected password-change route and frontend flow.
- **In progress:** The uploaded ZIP snapshot does not include the later migration `005_account_password_change.sql`, officer-account API/service files, password service files or the corresponding later tests. The transcript describes this work, but the archive is not a complete source snapshot of that later state. Reconcile the working repository before using exact commands or file descriptions.

### 4.5 Report workflow backend

- **Done:** Report ORM models and request/response schemas exist in the supplied source archive.
- **Done:** Services exist for report registration, citizen submission and own-report retrieval, report review, station assignment, access grants/revocation and accessible-report viewing.
- **Done:** The source snapshot registers report routes for officer report creation, citizen report submission, own reports, accessible report listing/detail, supervisor review, station assignment, report access grant and access revocation. The exact route inventory is in Section 8.
- **Done:** Tests exist for authorization, citizen report service/HTTP, report review, report access, report station assignment and report viewing.
- **In progress:** The end-to-end conversion request and formal case creation workflow is not established as complete by the supplied backend route inventory.

### 4.6 Frontend and public portal

- **Done:** The frontend uses React, TypeScript, Vite and React Router.
- **Done:** Public-facing pages, brand assets and the public website layout exist in the source archive.
- **Done:** The Citizen Workspace includes a dashboard, incident-report form and My Reports view, according to the screenshots and project history.
- **Done:** The citizen report form sends title and description as required fields, with incident location and date/time optional; the backend uses authenticated Bearer tokens for protected calls.
- **Done:** The transcript records a successful live-database citizen report submission and retrieval test on the then-current working machine, with an audit event verified by an administrator query.
- **Done:** The December 11 integration check recorded HTTP 200 from the database health endpoint through the Vite proxy and HTTP 401 for unauthenticated `/reports/mine`, as expected.
- **In progress:** The browser-level final acceptance of the Citizen Workspace is not fully established by the supplied evidence. The latest transcript section inspected begins browser verification and the screenshots show a citizen session with one report, but no complete test record for every screen and error state was supplied.
- **Planned:** Public alerts and the police station directory need verified data sources and working integration. The screenshots explicitly show these services as not yet connected to the citizen workspace.
- **Planned:** Officer, Supervisor and Administrator workspaces must be implemented and verified. The wireframes are design references, not proof of completed workspaces.

## 5. Folder structure

### 5.1 Supplied repository archive tree

The ZIP archive `ipos.zip` was inspected. The tree below reflects the archive contents, excluding generated dependency trees (`.venv/`, `node_modules/`), Git internals and Python bytecode caches. It is an archive snapshot, not a live inspection of the developer's current machine. The working tree may have later changes described in the transcript.

```text
~/ipos/
├── .env                         [present in supplied archive; secret values not reproduced]
├── .env.example
├── .gitignore
├── PROGRESS.md
├── requirements.txt
├── backend/
│   ├── __init__.py
│   └── app/
│       ├── __init__.py
│       ├── main.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── auth.py
│       │   ├── auth.py.role-routing-backup
│       │   └── reports.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── authorization.py
│       │   ├── config.py
│       │   ├── dependencies.py
│       │   ├── permissions.py
│       │   └── security.py
│       ├── db/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── dependencies.py
│       │   └── session.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── account.py
│       │   ├── audit_log.py
│       │   ├── officer.py
│       │   ├── operational_report.py
│       │   ├── person.py
│       │   ├── report_access.py
│       │   ├── report_station_assignment.py
│       │   ├── role.py
│       │   └── station.py
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── auth.py
│       │   ├── auth.py.role-routing-backup
│       │   ├── operational_report.py
│       │   └── report_access.py
│       └── services/
│           ├── __init__.py
│           ├── auth_service.py
│           ├── citizen_report_service.py
│           ├── report_access_service.py
│           ├── report_assignment_service.py
│           ├── report_review_service.py
│           ├── report_service.py
│           └── report_view_service.py
├── db/
│   ├── 001_foundation_schema.sql
│   ├── 002_app_user_permissions.sql
│   ├── 003_report_case_schema.sql
│   ├── 003_report_case_schema.sql.before-chronology
│   ├── 004_report_case_permissions.sql
│   └── tests/
│       ├── IPOS_Database_and_Backend_Testing_Report.md
│       ├── IPOS_Database_and_Backend_Testing_Report.md.backup
│       ├── report_case_migration_validation.md
│       ├── report_case_migration_validation.md.before_additional_constraint_tests.bak
│       ├── report_case_migration_validation.md.pre_67_test_update_20261208_225206
│       ├── report_case_migration_validation.md.pre_automated_suite_20261208
│       ├── report_case_migration_validation.md.pre_database_wording_fix_20261208_194056
│       ├── report_case_migration_validation.md.pre_fk_validation_20261208_192915
│       ├── test_foundation_foreign_keys_extended.sh
│       ├── test_foundation_schema.sh
│       ├── test_report_case_fk_restrict.sh
│       ├── test_report_case_foreign_keys.sh
│       ├── test_report_case_migration.py
│       └── test_report_case_migration.sh
└── frontend/
    ├── .gitignore
    ├── .oxlintrc.json
    ├── README.md
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── tsconfig.json
    ├── tsconfig.app.json
    ├── tsconfig.node.json
    ├── vite.config.ts
    ├── vite.config.ts.login-backup
    ├── public/
    │   ├── favicon.svg
    │   ├── icons.svg
    │   └── images/
    │       ├── hero-community-policing.jpeg
    │       ├── hero-mounted-police.jpeg
    │       ├── hero-police-rescue.jpg
    │       ├── hero-police-vehicles.png
    │       ├── lmps-crest.png
    │       └── lmps-parade.webp
    └── src/
        ├── App.css
        ├── App.css.login-backup
        ├── App.css.role-routing-backup
        ├── App.tsx
        ├── App.tsx.login-backup
        ├── App.tsx.role-routing-backup
        ├── AuthContext.tsx
        ├── AuthProvider.tsx
        ├── HomePage.tsx
        ├── authTypes.ts
        ├── index.css
        ├── main.tsx
        ├── main.tsx.role-routing-backup
        ├── useAuth.ts
        ├── assets/
        │   ├── hero.png
        │   ├── react.svg
        │   └── vite.svg
        └── components/
            ├── CitizenWorkspace.tsx
            ├── OfficerWorkspace.tsx
            └── OfficerWorkspace.css
```

**Planned folders not present in the archive:** evidence/custody services and models; case/person-record services and screens beyond the current report/person relationship structures; supervisor workspace; administrator workspace; deployment/operations scripts; and a formal documentation folder. These are not shown as existing folders.

### 5.2 Folder and significant-file guide

| Path | What lives here | Why it lives here | What would break if moved or removed |
|---|---|---|---|
| `~/ipos/` | Repository root. | Standard single root for source, database scripts and setup files. | Project commands and relative paths would need updating. |
| `.env` | Local database/JWT/application settings. | Environment-specific secrets stay outside source code and should not be committed. | Backend configuration may fail or connect to the wrong database. |
| `.env.example` | Safe configuration template. | Documents required setting names without sharing secret values. | New developers would lack a reliable configuration template. |
| `.gitignore` | Root Git ignore rules. | Keeps secrets, environments and generated files out of version control. | Sensitive/local files could be committed accidentally. |
| `requirements.txt` | Pinned Python packages. | Standard Python dependency manifest for reproducible installation. | Backend setup could install incompatible package versions. |
| `.venv/` | Local Python environment (present in archive). | Isolates project dependencies; generated rather than source-controlled. | Recreate using `requirements.txt`; do not copy between operating systems. |
| `backend/` | Python backend package. | Separates server-side code from SQL and browser code. | Uvicorn import path `backend.app.main:app` would fail if package layout changed without config updates. |
| `backend/app/api/` | FastAPI route modules. | Separates HTTP interface from business logic. | Routes would no longer be registered or importable. |
| `backend/app/core/` | Configuration, security, identity and permissions. | Shared security rules belong in one central layer. | Authentication and access-control dependencies would fail or diverge. |
| `backend/app/db/` | SQLAlchemy base, engine/session and request DB dependency. | Centralises database connection/session lifecycle. | ORM registration and request database access would fail. |
| `backend/app/models/` | SQLAlchemy table mappings. | Keeps database mappings separate from request/response schemas. | Queries and ORM relationships would fail. |
| `backend/app/schemas/` | Pydantic request/response models. | Validates API input and shapes output. | API validation and response serialisation would fail. |
| `backend/app/services/` | Business-operation functions. | Keeps workflow logic out of HTTP handlers. | Routes would lose the operations they delegate to. |
| `backend/tests/` | Python unit and HTTP tests. | Standard dedicated test directory. | Automated verification and regression protection would be reduced. |
| `db/` | SQL schema/migration and grants. | Separates database lifecycle from application code. | Database setup and permissions would be lost. |
| `db/tests/` | Shell/Python database test scripts and test reports. | Tests are not deployment migrations; test data is isolated. | Schema validation and recorded evidence would be lost. |
| `frontend/` | React/Vite application. | Independent browser client with its own dependency/build lifecycle. | Public portal and workspace would not build. |
| `frontend/src/` | TypeScript/React application source. | Standard frontend source directory. | Application entry, pages and styles would be unavailable. |
| `frontend/src/components/` | Workspace components. | Reusable/page-level UI components kept separate from app routing. | Citizen workspace component would be unavailable. |
| `frontend/src/assets/` | Imported build assets and starter images/icons. | Vite bundles imported assets from this location. | Imports referencing removed assets would fail. |
| `frontend/public/` | Static images, crest, favicon and icon sprite. | Public assets are served without import processing. | Branding and page imagery would disappear or return 404. |
| `frontend/dist/` | Built frontend output, present in the ZIP archive. | Vite convention for production build output. | Rebuild with `npm run build`; it is generated output, not source of truth. |
| `node_modules/` | Installed JavaScript dependencies, present in archive. | Generated by npm from the lockfile. | Recreate with `npm ci`; do not hand-edit. |
| `backend/app/api/auth.py.role-routing-backup` and `frontend/src/*backup*` | Historical backup copies. | Not standard runtime source; retained as local recovery artifacts. | Removing them should not affect imports if no code references them, but verify Git/history before cleanup. |
| `db/003_report_case_schema.sql.before-chronology` and report `.bak`/`.pre_*` files | Earlier versions of schema/report documents. | Historical backups, not active migrations. | Removing them loses local comparison material; they should not be executed as current migrations. |
| `backend/app/components/OfficerWorkspace.*` | No such path. | **Planned:** staff workspaces should be created under `frontend/src/components/` following current frontend convention. | No runtime impact until implemented. |

### 5.3 Significant files not in the supplied ZIP snapshot

| Path | What should live here | Why it belongs there | What would break if absent | Status |
|---|---|---|---|---|
| `db/005_account_password_change.sql` | The mandatory-first-login password-change migration described in the later transcript. | Numbered SQL migration convention, after migrations 001–004. | Accounts may lack the `must_change_password` field required by the later backend version. | **In progress — described in transcript, absent from supplied ZIP; verify current working tree.** |
| `backend/app/services/password_service.py` | Password change rules and audit operation described in transcript. | Business logic belongs in `services/`. | Password-change route would lack its service implementation. | **In progress — described in transcript, absent from supplied ZIP.** |
| `backend/app/services/officer_account_service.py` | Officer-account provisioning described in transcript. | Account creation workflow belongs in `services/`. | Admin officer creation route would lack its service. | **In progress — described in transcript, absent from supplied ZIP.** |
| `backend/tests/` password/admin officer tests | Tests described in later development history. | Tests belong alongside backend tests. | Regressions in later features would not be covered. | **In progress — later test count recorded in transcript; exact files absent from ZIP.** |
| `PROJECT_PROGRESS.md` | This complete handover document. | Repository-root project documentation convention. | Future contributors would lack this consolidated project status. | **Done in this deliverable; copy to `~/ipos/PROJECT_PROGRESS.md`.** |

## 6. Files and their significance

This section documents the active source files visible in the supplied ZIP archive. Generated files, backups and historical report snapshots are identified separately in Section 5. Exact content of every backup copy is not treated as active implementation.

### 6.1 Root files

| Path | Purpose and contents | Why this location | Status |
|---|---|---|---|
| `.env` | Local secrets and settings used by `config.py`, including DB connection and token settings. Values are deliberately not reproduced. | Repository root is the configuration base used by the application. | **In progress — present in archive; verify it is excluded from Git and rotate any exposed secrets if the archive was shared.** |
| `.env.example` | Template for required environment variable names without real secrets. | Root-level setup convention. | **Done** |
| `.gitignore` | Excludes local environment/configuration and generated files from Git. | Root-level Git convention. | **Done — review against current `.env`, `.venv`, `node_modules`, caches and build outputs.** |
| `requirements.txt` | Pins FastAPI, Uvicorn, SQLAlchemy, PyMySQL, pydantic-settings, pwdlib with Argon2, PyJWT and HTTP test client dependency. | Standard Python dependency manifest. | **Done** |
| `PROGRESS.md` | Earlier Sprint 1 handover, limited to foundation database. | Root-level project handover. | **Done — historical; this document supersedes it as the whole-project progress view.** |

### 6.2 Database SQL files

#### `db/001_foundation_schema.sql`

**Purpose:** Creates the `ipos` database and the six foundational tables in dependency order, adds audit protection and inserts four roles.

**Contents, in order:**
1. MySQL/InnoDB/`utf8mb4` header and naming/foreign-key conventions.
2. Database creation and `USE ipos`.
3. `role`: reference list of roles; `role_id` primary key and unique `name`.
4. `station`: station name, district and optional phone; unique station name.
5. `person`: personal identity fields; optional national ID with uniqueness when supplied.
6. `account`: login identity, password hash, active state, failed attempts and lockout timestamp; unique person and email; foreign keys to person and role.
7. `officer`: police-only profile linked one-to-one to account and to a station; unique service number; rank, specialisation and duty status enum (`ON_DUTY`, `OFF_DUTY`, `ON_LEAVE`).
8. `audit_log`: event ID/time, nullable actor, action, entity reference, IP address and JSON details; actor FK to account.
9. `audit_log_block_update` and `audit_log_block_delete` triggers: reject changes/deletion with SQLSTATE `45000`.
10. Four seed role rows.

**Rules and rationale:** All six tables use InnoDB. Foreign keys use `ON DELETE RESTRICT` and `ON UPDATE RESTRICT`. Persons/accounts and police records must not silently disappear through cascade. Account deactivation is preferred to deleting an account. The audit log deliberately has no foreign key from `entity_type/entity_id` to one specific business table because it must be able to refer to many kinds of entities as the system grows. The audit actor is nullable to record events such as failed login for an unknown email. The audit log is append-only at the database trigger layer and is also protected by limited application grants in `002`.

**Status:** **Done — implemented and 25 foundation checks recorded as passing.**

#### `db/002_app_user_permissions.sql`

**Purpose:** Creates the local MySQL application user `ipos_app` and grants only the SQL operations required by the foundation application.

**Contents:** Creates the user at `localhost`; grants `SELECT` on `role`; `SELECT, INSERT, UPDATE` on `station`, `person`, `account` and `officer`; grants `SELECT, INSERT` on `audit_log`. No `DELETE`, `DROP`, `ALTER` or global administrative grants are given.

**Reasoning:** Least privilege limits the damage if the application account is compromised. In particular, the app cannot delete foundation records or alter/delete audit history. `audit_log` is insert-only for the application account.

**Status:** **Done — foundation permissions were tested.**

#### `db/003_report_case_schema.sql`

**Purpose:** Defines nine additional report and case-management tables. It is a migration, not part of the six-table foundation.

**Contents:** See Section 7 for each table's meaning, columns and constraints. The migration uses unique references, foreign keys, CHECK constraints, generated columns and unique indexes to enforce lifecycle rules and preserve assignment/access history.

**Reasoning:** Keep report and case data separate from the initial identity foundation, and add the schema as a numbered migration. Historical assignment/access records are retained; active records are represented through nullable generated keys and unique indexes rather than overwriting history.

**Status:** **In progress — migration is built and tested in isolated databases; not approved as deployed to the main `ipos` database.**

#### `db/004_report_case_permissions.sql`

**Purpose:** Adds application-user grants for the nine Report/Case tables.

**Contents:** Grants `SELECT, INSERT, UPDATE` on each of the nine new tables to `ipos_app`; no `DELETE` or schema-administration grants.

**Reasoning:** Extends least-privilege permissions to the new schema while preserving the no-delete policy.

**Status:** **In progress — file exists, but the testing report lists application permissions against all new tables as pending and the migration is not deployed to main DB.**

### 6.3 Database test and evidence files

| Path | Purpose / contents | Status |
|---|---|---|
| `db/tests/test_foundation_schema.sh` | Creates a disposable test database and test app user, applies migrations under test names, checks expected successes and expected rejections, and cleans up temporary test objects. It exercises 25 foundation checks. | **Done — recorded 25 passed, 0 failed.** |
| `db/tests/test_foundation_foreign_keys_extended.sh` | Extended foreign-key tests across foundation and migration tables. | **Done — recorded 25 passed, 0 failed in the 67-test migration validation group.** |
| `db/tests/test_report_case_migration.sh` | Runs selected Report/Case uniqueness, lifecycle and CHECK-constraint scenarios in a dedicated test database. It includes safety checks and rolls back successful test transactions. | **Done — recorded 31 passed, 0 failed.** |
| `db/tests/test_report_case_foreign_keys.sh` | Tests representative invalid foreign-key references and expects MySQL error 1452. | **Done — recorded 9 passed, 0 failed.** |
| `db/tests/test_report_case_fk_restrict.sh` | Tests representative parent deletion and key-update restrictions, expecting MySQL error 1451. | **Done — recorded 2 passed, 0 failed.** |
| `db/tests/test_report_case_migration.py` | Python migration test runner/helper for migration validation. | **In progress — file exists; exact standalone execution/result is not separately established.** |
| `db/tests/report_case_migration_validation.md` | Detailed chronological record of schema checks, case assignment, case-person and case-station validation and identified application gaps. | **Done as a working test record; not a deployment approval.** |
| `db/tests/IPOS_Database_and_Backend_Testing_Report.md` | Consolidated database/backend testing report, last updated 8 December 2026 in the file. Records 67 migration SQL tests, 7 case-person tests, 11 case-station tests, limitations and main DB not deployed. | **Done as a test report; still marked In progress.** |
| `*.backup`, `*.bak`, `*.before-*`, `*.pre_*` | Historical versions of scripts/reports. They are not the active test runners or migration files. | **Done — archive artifacts; do not execute as current migrations.** |

### 6.4 Backend files

| Path | Purpose and contents | Status |
|---|---|---|
| `backend/app/main.py` | Creates the FastAPI application, registers authentication and report routers, exposes `/health` and `/health/database`. Database health runs `SELECT 1` and returns a generic 503 if unavailable. | **Done** |
| `backend/app/api/auth.py` | Defines `POST /auth/login` and `GET /auth/me`; validates login input, calls the authentication service and returns bearer token/current user response. | **Done in supplied snapshot; later password-change route is described in transcript but not in this file snapshot.** |
| `backend/app/api/reports.py` | Defines report creation, citizen submission, own-report retrieval, accessible report list/detail, supervisor station assignment, review, access grant and access revoke routes. Delegates to services. | **Done for listed routes; broader case/evidence APIs are planned.** |
| `backend/app/core/config.py` | Loads application settings from environment/private `.env`, including database and security settings. | **Done** |
| `backend/app/core/security.py` | Password hashing/verification and JWT token utilities. | **Done** |
| `backend/app/core/dependencies.py` | Resolves and validates the current authenticated account from a bearer token and database. | **Done** |
| `backend/app/core/authorization.py` | Reusable role/permission dependency helpers for route protection. | **Done** |
| `backend/app/core/permissions.py` | Defines role and permission identifiers and maps general permissions to roles. Does not itself implement record-level scope. | **Done; permission count differs between historical checkpoints and supplied archive, see Section 12.** |
| `backend/app/db/base.py` | Defines SQLAlchemy declarative base and model registration imports. | **Done** |
| `backend/app/db/session.py` | Creates SQLAlchemy engine and session factory using configured database URL. | **Done** |
| `backend/app/db/dependencies.py` | Provides request-scoped database session dependency and closes the session after use. | **Done** |
| `backend/app/models/account.py` | Maps account fields to the MySQL account table. | **Done in supplied snapshot; later `must_change_password` field is not present in archive snapshot.** |
| `backend/app/models/audit_log.py` | Maps audit event fields to `audit_log`. | **Done** |
| `backend/app/models/officer.py` | Maps officer profile, station, service number, rank, specialisation and duty status. | **Done** |
| `backend/app/models/operational_report.py` | Maps operational report data. | **Done** |
| `backend/app/models/person.py` | Maps personal identity fields. | **Done** |
| `backend/app/models/report_access.py` | Maps report access grants and revocation history. | **Done** |
| `backend/app/models/report_station_assignment.py` | Maps report-to-station assignment history. | **Done** |
| `backend/app/models/role.py` | Maps role reference data. | **Done** |
| `backend/app/models/station.py` | Maps police station data. | **Done** |
| `backend/app/schemas/auth.py` | Pydantic login, token and current-user request/response shapes. | **Done in supplied snapshot.** |
| `backend/app/schemas/operational_report.py` | Pydantic report submission/response and station assignment structures. | **Done** |
| `backend/app/schemas/report_access.py` | Pydantic report-access grant/response structures. | **Done** |
| `backend/app/services/auth_service.py` | Authenticates account credentials, checks status/lockout, updates failed attempts and issues token. | **Done** |
| `backend/app/services/report_service.py` | Registers an operational report for an authorised officer. | **Done** |
| `backend/app/services/citizen_report_service.py` | Submits a citizen report with server-derived citizen identity and lists only that citizen's reports. | **Done** |
| `backend/app/services/report_review_service.py` | Starts review of a pending report and records audit information. | **Done** |
| `backend/app/services/report_assignment_service.py` | Assigns a report to a station, preserves assignment history and records audit information. | **Done** |
| `backend/app/services/report_access_service.py` | Grants and revokes officer access to a report while retaining history. | **Done** |
| `backend/app/services/report_view_service.py` | Lists and retrieves reports to which an officer has active access. | **Done** |
| `__init__.py` files | Mark directories as Python packages and/or expose model registrations. | **Done** |
| `*.role-routing-backup` | Historical copies of auth/schema code, not active imports by their suffix. | **Done as backup only; verify before cleanup.** |

### 6.5 Frontend files

| Path | Purpose and contents | Status |
|---|---|---|
| `frontend/package.json` | Declares React 19, React DOM, React Router 7, TypeScript, Vite and Oxlint; scripts include `dev`, `build`, `lint` and `preview`. | **Done** |
| `frontend/package-lock.json` | Locks exact npm dependency tree for reproducible installs. | **Done** |
| `frontend/index.html` | Vite HTML entry document. | **Done** |
| `frontend/vite.config.ts` | Configures Vite and the development API proxy. | **Done; verify target port against backend launch command before changing it.** |
| `frontend/tsconfig*.json` | TypeScript compiler settings for app and build tooling. | **Done** |
| `frontend/.oxlintrc.json` | Oxlint rules/configuration. | **Done** |
| `frontend/README.md` | Starter frontend documentation. | **In progress — inspect/update to reflect IPOS rather than generic starter content if necessary.** |
| `frontend/src/main.tsx` | Browser entry point; mounts the React application and providers. | **Done** |
| `frontend/src/App.tsx` | Main page and route composition. | **Done** |
| `frontend/src/HomePage.tsx` | Public landing/home page content. | **Done** |
| `frontend/src/App.css`, `index.css` | Application and global visual styling. | **Done** |
| `frontend/src/AuthProvider.tsx`, `AuthContext.tsx`, `useAuth.ts`, `authTypes.ts` | Authentication state/context, typed user/token data and React hook. | **Done; session persistence is memory-only in the documented implementation.** |
| `frontend/src/components/CitizenWorkspace.tsx` | Citizen dashboard, incident report form and own reports interface. | **Done as the first workspace; final browser acceptance remains In progress.** |
| `frontend/src/components/OfficerWorkspace.tsx`, `OfficerWorkspace.css` | Officer workspace-named files exist in archive, but project history says the working Officer Workspace was not yet created. | **Planned / placeholder until code is reviewed and demonstrated.** |
| `frontend/public/images/*` | Police crest, parade and hero imagery for branded public site. | **Done** |
| `frontend/public/favicon.svg`, `icons.svg` | Browser favicon and icon sprite. | **Done** |
| `frontend/src/assets/*` | Imported images and Vite/React starter assets. | **Done; starter assets may be removable only after import checks.** |
| `frontend/dist/` | Compiled static site output, included in ZIP. | **Done as a build artifact; regenerate from source.** |
| `frontend/src/*.backup` and `vite.config.ts.login-backup` | Historical copies from earlier frontend iterations. | **Done as backup artifacts, not runtime source.** |

### 6.6 Files that do not exist in the supplied archive

- **Planned:** evidence model/service/routes and custody-event persistence.
- **Planned:** attachment upload/storage service and malware/content validation policy.
- **Planned:** formal case conversion API and complete case workflow routes.
- **Planned:** person-record search/management API and UI.
- **Planned:** public alert/notice management API and citizen display integration.
- **Planned:** police-station directory API and verified station dataset.
- **Planned:** supervisor and administrator workspace components.
- **Planned:** deployment, backup, restore and production configuration files.
- **In progress:** later password-change and officer-account implementation files described in transcript but absent from ZIP snapshot (Section 5.3).

## 7. Database schema explained

### 7.1 Schema status and deployment boundary

The foundation migration defines six tables. The Report/Case migration defines nine additional tables. The testing report states that the Report/Case migration was validated in isolated databases and was **not deployed to the main `ipos` database** at the time of that report. Later work used another isolated validation database. Before anyone treats the main database as current, inspect it directly and record its migration state.

The requested future entities `Evidence`, `CustodyEvent`, `Attachment`, `Notice` and `PersonAlias` are not present in the supplied active SQL migration. They are design targets only. `Report`, `Case` and `CaseParty` correspond broadly to existing tables, but the implemented names are `operational_report`, `police_case`, `report_person` and `case_person`; do not create duplicate tables just because the conceptual ERD uses different labels.

### 7.2 Foundation tables

#### `role`

- **Real-world thing:** a category of system user.
- **One row means:** one role such as CITIZEN, OFFICER, SUPERVISOR or ADMINISTRATOR.
- **Columns:** `role_id` (primary key), `name` (unique role code), `description` (optional explanation).
- **Rules:** unique role name; referenced by `account`; delete/update restricted.
- **Reason:** role names are reference data, while the application permission matrix controls actions.
- **Status:** **Done — built in `001_foundation_schema.sql`.**

#### `station`

- **Real-world thing:** a police station.
- **One row means:** one station and its district/contact information.
- **Columns:** `station_id` (primary key), `name` (unique), `district`, optional `phone`.
- **Rules:** unique station name; referenced by officer, report and case structures; parent deletion/update restricted.
- **Reason:** station identity is shared across officer profiles and operational allocation.
- **Status:** **Done — built in foundation schema.**

#### `person`

- **Real-world thing:** a real individual known to IPOS, whether or not that person has a login account.
- **One row means:** one individual.
- **Columns:** `person_id`, `first_name`, `last_name`, optional `national_id`, optional `date_of_birth`, optional `place_of_stay`, optional `phone`.
- **Rules:** primary key; `national_id` unique when non-NULL; referenced by account and report/case person links; delete/update restricted through references.
- **Reason:** not every person connected to a police report is a system user. National ID is optional because a person may not have identity documentation; unique values prevent duplicate identity numbers.
- **Status:** **Done — built in foundation schema.**

#### `account`

- **Real-world thing:** an authenticated IPOS login.
- **One row means:** one account linked to one person and one role.
- **Columns:** `account_id`, `person_id`, `role_id`, `email`, `password_hash`, `is_active`, `failed_attempts`, `locked_until`, `created_at`.
- **Rules:** one account per person (`uq_account_person`); unique email (`uq_account_email`, using case/accent-insensitive collation); foreign keys to person and role; restrictive delete/update.
- **Reason:** identity/person details are separated from credentials. Passwords are never stored in plaintext; inactive accounts are disabled rather than deleted.
- **Status:** **Done — built in foundation schema.** Later `must_change_password` addition is **In progress** because transcript records it but the supplied archive lacks its migration/model update.

#### `officer`

- **Real-world thing:** police-specific employment/service profile for an account.
- **One row means:** one officer's official profile.
- **Columns:** `officer_id`, `account_id`, `station_id`, `service_number`, `officer_rank`, `specialisation`, `duty_status`.
- **Rules:** one officer profile per account; unique service number; foreign keys to account and station; duty status limited to `ON_DUTY`, `OFF_DUTY`, `ON_LEAVE`; restrictive delete/update.
- **Reason:** officer attributes do not belong on every citizen account. `officer_rank` avoids the MySQL reserved word `RANK`. Cross-table rule “only OFFICER-role accounts have officer profiles” must be enforced in application logic.
- **Status:** **Done — built in foundation schema.**

#### `audit_log`

- **Real-world thing:** security and operational event history.
- **One row means:** one recorded action/event.
- **Columns:** `audit_id`, `occurred_at`, nullable `actor_id`, `action`, nullable `entity_type`, nullable `entity_id`, nullable `ip_address`, nullable JSON `details`.
- **Rules:** primary key; indexes by time, actor/time and entity; optional actor foreign key; `BEFORE UPDATE` and `BEFORE DELETE` triggers reject changes; app user has insert but not update/delete rights.
- **Reason:** append-only history makes later alteration harder and supports investigations. Entity references are polymorphic text rather than a single FK because events can concern different entity types. A NULL actor supports unknown-user events such as failed login.
- **Status:** **Done — built and protected by triggers/grants.**

### 7.3 Report and Case tables

#### `operational_report` — conceptual Report

- **Real-world thing:** an incident/operational report submitted by a citizen or officer.
- **One row means:** one submitted report.
- **Columns:** `report_id`, unique `report_reference`, `source_type` (`CITIZEN`/`OFFICER`), `submitted_by_account_id`, `report_title`, `description`, optional `incident_datetime`, optional `incident_location`, optional `station_id`, `status`, optional `rejection_reason`, `created_at`, `updated_at`.
- **Rules:** unique report reference; submitter FK to account; optional station FK; restrictive delete/update; CHECK requires a nonblank rejection reason when status is `REJECTED`; status enum includes `PENDING_TRIAGE`, `UNDER_REVIEW`, `ASSIGNED`, `CASE_CONVERSION_PENDING`, `DUPLICATE`, `REJECTED`, `CLOSED`.
- **Reason:** server-derived submitter identity prevents a client claiming another account; rejection reason preserves accountability.
- **Status:** **In progress — schema built/tested in isolation; main DB deployment not established.**

#### `report_person` — conceptual ReportParty link

- **Real-world thing:** a person's involvement in a report.
- **One row means:** one person linked to one report with a particular involvement type.
- **Columns:** `report_person_id`, `report_id`, `person_id`, `involvement_type`, optional `involvement_notes`, `created_by_account_id`, `created_at`.
- **Rules:** unique `(report_id, person_id, involvement_type)`; FKs to report, person and creator account; nonblank involvement type; restrictive deletes/updates.
- **Reason:** a many-to-many link supports multiple people and multiple roles without duplicating the report or person.
- **Status:** **In progress — schema built/tested in isolation.**

#### `report_access`

- **Real-world thing:** a time-bounded grant allowing an officer to access a report.
- **One row means:** one grant, with optional revocation details.
- **Columns:** `report_access_id`, `report_id`, `officer_account_id`, `granted_by_account_id`, `granted_at`, nullable `revoked_by_account_id`, nullable `revoked_at`, generated `active_officer_account_id`.
- **Rules:** generated active key equals officer account only while not revoked; unique `(report_id, active_officer_account_id)` prevents duplicate active grants; paired revocation fields must both be NULL or both present; revocation cannot predate grant; FKs to report/accounts.
- **Reason:** revoking and regranting creates history instead of overwriting the old grant.
- **Status:** **In progress — schema built/tested in isolation; report access service/routes also exist.**

#### `report_station_assignment`

- **Real-world thing:** assignment history for the station responsible for a report.
- **One row means:** one assignment period to one station.
- **Columns:** `report_station_assignment_id`, `report_id`, `station_id`, `assigned_by_account_id`, `assigned_at`, nullable `ended_by_account_id`, nullable `ended_at`, `assignment_reason`, generated `active_report_id`.
- **Rules:** unique generated active report key permits only one active station assignment per report; end actor/time must be both NULL or both present; reason must not be blank; end time cannot predate assignment; FKs to report/station/accounts.
- **Reason:** preserves previous station assignments while allowing a new active assignment.
- **Status:** **In progress — schema and supervisor service/route exist; isolated validation recorded.**

#### `case_conversion_request`

- **Real-world thing:** formal request to convert an operational report into a police case.
- **One row means:** one request and its decision history.
- **Columns:** `conversion_request_id`, `report_id`, `requested_by_account_id`, `request_justification`, `request_status` (`PENDING`, `APPROVED`, `REJECTED`), `requested_at`, optional `decided_by_account_id`, optional `decision_at`, optional `rejection_reason`, generated `pending_report_id`.
- **Rules:** unique generated pending report key allows only one pending request per report; unique `(conversion_request_id, report_id)` supports a composite FK; CHECK aligns decision fields with status; justification must not be blank; FKs to report and accounts.
- **Reason:** approval/rejection must be explicit and complete; the generated key allows later requests after a previous request is decided.
- **Status:** **In progress — schema validated; complete API workflow not established.**

#### `police_case` — conceptual Case

- **Real-world thing:** a formal police investigation/case opened from an approved conversion request.
- **One row means:** one case.
- **Columns:** `case_id`, unique `case_reference`, `conversion_request_id`, `report_id`, `station_id`, `case_title`, optional `case_summary`, `case_status` (`OPEN`, `UNDER_INVESTIGATION`, `PENDING_REVIEW`, `CLOSED`, `REOPENED`), `opened_by_account_id`, `opened_at`, optional `closed_at`.
- **Rules:** unique case reference; one case per conversion request and per report; composite FK ensures the conversion request belongs to the same report; FKs to report/station/opener; CHECK requires `closed_at` exactly when status is `CLOSED`; closure cannot predate opening.
- **Reason:** composite FK prevents a case being linked to a conversion request for a different report.
- **Status:** **In progress — schema validated in isolation; full case API/workflow not established.**

#### `case_person` — conceptual CaseParty link

- **Real-world thing:** a person's involvement in a formal case.
- **One row means:** one person linked to one case in a specified role.
- **Columns:** `case_person_id`, `case_id`, `person_id`, `involvement_type`, optional `involvement_notes`, `created_by_account_id`, `created_at`.
- **Rules:** unique `(case_id, person_id, involvement_type)`; FKs to case/person/creator; nonblank involvement type; restrictive deletes/updates.
- **Reason:** supports multiple parties and roles without duplicating core person records.
- **Status:** **In progress — schema validated in isolation; person-management workflow not complete.**

#### `case_assignment`

- **Real-world thing:** investigator assignment/recommendation history for a case.
- **One row means:** one proposed/approved/rejected/ended assignment to an officer account.
- **Columns:** `case_assignment_id`, `case_id`, `officer_account_id`, `recommended_by_account_id`, optional `approved_by_account_id`, `assignment_status` (`PENDING`, `APPROVED`, `REJECTED`, `ENDED`), `recommendation_reason`, optional `decision_reason`, `recommended_at`, optional `decided_at`, optional `started_at`, optional `ended_at`, generated `active_case_id`.
- **Rules:** unique generated active case key enforces at most one active approved lead assignment per case; CHECK enforces status/approval/timestamp combinations; recommendation reason nonblank; chronology checks decision >= recommendation, start >= decision, end >= start; FKs to case and accounts.
- **Reason:** assignment history remains visible and one active lead investigator is enforced. The database FK alone does not prove the target account is an officer; backend must check officer profile and duty status.
- **Status:** **In progress — database rules tested; backend eligibility and complete approval workflow remain open.**

#### `case_station`

- **Real-world thing:** additional station authorisation for a case beyond its primary station.
- **One row means:** one station authorisation period.
- **Columns:** `case_station_id`, `case_id`, `station_id`, `authorised_by_account_id`, `authorised_at`, optional `revoked_by_account_id`, optional `revoked_at`, `authorisation_reason`, generated `active_station_id`.
- **Rules:** unique `(case_id, active_station_id)` prevents duplicate active authorisation for the same station/case; revocation actor/time paired; reason nonblank; revocation cannot predate authorisation; FKs to case/station/authorising/revoking accounts.
- **Reason:** supports cross-station collaboration while retaining grant/revocation history. The schema does not currently prevent the primary case station from also being added here; backend validation must close that gap.
- **Status:** **In progress — 11 database tests recorded as passed; application-level exclusion and access scope remain open.**

### 7.4 Designed entities not yet built as separate tables

| Requested conceptual entity | Meaning and intended row | Expected columns/rules | Status |
|---|---|---|---|
| Report | One operational incident report. | Implemented as `operational_report`; see above. | **In progress — implemented under a different physical table name.** |
| Case | One formal police case. | Implemented as `police_case`; see above. | **In progress — implemented under a different physical table name.** |
| CaseParty | One person’s role in a case. | Implemented as `case_person`; see above. | **In progress — implemented under a different physical table name.** |
| Evidence | One physical or digital item associated with an investigation. | Table/columns, evidence identifier, classification, location, condition, collector and case link: **Not yet determined**. | **Planned** |
| CustodyEvent | One custody action affecting evidence (collection, receipt, transfer, examination, return or disposal). | Event actor, time, from/to holder/location, action, reason, signature/verification: **Not yet determined**. | **Planned** |
| Attachment | One uploaded file linked to a report, case, person or evidence item. | Storage reference, media type, size, hash, uploader, time, scan status and parent relation: **Not yet determined**. | **Planned** |
| Notice | One public alert/announcement approved for release. | Title, body, audience, validity period, approval, publication status and publisher: **Not yet determined**. | **Planned** |
| PersonAlias | One alternate name/identifier for a person. | Alias value/type, source, validity and creator: **Not yet determined**. | **Planned** |

### 7.5 Important database design decisions

- **Append-only audit:** audit rows cannot be updated/deleted by triggers, and the application account lacks those grants. This preserves an event trail.
- **No-delete policy:** restrictive foreign keys and absence of app DELETE grants reduce accidental or malicious removal of police records. Accounts should be deactivated, not deleted.
- **Application least privilege:** application grants are narrower than database administrator rights.
- **Generated active keys:** generated columns plus unique indexes allow many historical rows but only one active row for a defined relationship.
- **Cross-table business rules:** MySQL constraints do not enforce every role/duty/scope rule; the backend must enforce officer eligibility, supervisor separation of duties and station access.

## 8. The API

### 8.1 Existing API routes in the supplied source archive

The route table below reflects the route decorators in `backend/app/main.py`, `backend/app/api/auth.py` and `backend/app/api/reports.py`. “Returns” describes the response model/status evident in the source. Tables are based on the service/model responsibilities; where exact ORM write details are not proven, they are labelled accordingly.

| Method and path | Purpose | Who may call | Returns | Tables touched | Status |
|---|---|---|---|---|---|
| `GET /health` | Confirms the FastAPI process is running. | Public; no auth dependency in route. | HTTP 200 JSON `{status, application}`. | None. | **Done** |
| `GET /health/database` | Executes a harmless DB query and reports connectivity. | Public; no auth dependency in route. | HTTP 200 healthy JSON or HTTP 503 generic unavailable JSON. | No business table; executes `SELECT 1`. | **Done** |
| `POST /auth/login` | Verifies credentials and issues a bearer token. | Public login route; credentials required. | HTTP 200 `TokenResponse`; HTTP 401 generic failure. | `account`; reads related `role` and writes failed-attempt/lockout state as required; audit event handling is described in service history. | **Done** |
| `GET /auth/me` | Returns the current authenticated account identity and role. | Any authenticated active account. | HTTP 200 current-user response. | `account`, `person`, `role` (identity resolution). | **Done** |
| `POST /reports` | Registers an operational report as an authorised officer. | Role/permission with `REGISTER_OPERATIONAL_REPORT`. | HTTP 201 `OperationalReportResponse`. | `operational_report`, `audit_log`; exact ancillary reads depend on service. | **Done** |
| `POST /reports/citizen` | Submits a report as the authenticated citizen. | Authenticated user with `SUBMIT_CIVILIAN_REPORT`. | HTTP 201 `OperationalReportResponse`. | `operational_report`, `audit_log`. | **Done** |
| `GET /reports/mine` | Lists only reports submitted by the authenticated citizen. | Authenticated user with `VIEW_OWN_SUBMISSIONS`. | HTTP 200 list of `OperationalReportResponse`. | `operational_report`. | **Done** |
| `GET /reports` | Lists reports for which the authenticated officer has active access. | Authenticated user with `VIEW_OPERATIONAL_REPORT`. | HTTP 200 list of `OperationalReportResponse`. | `operational_report`, `report_access`. | **Done** |
| `GET /reports/{report_id}` | Retrieves a report only when the current officer has active access. | Authenticated user with `VIEW_OPERATIONAL_REPORT`. | HTTP 200 `OperationalReportResponse`; access failures are denied by service. | `operational_report`, `report_access`. | **Done** |
| `POST /reports/{report_id}/station-assignment` | Assigns report to a station and preserves prior assignment history. | `SUPERVISOR` role (route uses `require_roles`). | HTTP 201 `ReportStationAssignmentResponse`. | `operational_report`, `report_station_assignment`, `audit_log`; station/account lookups. | **Done** |
| `POST /reports/{report_id}/review` | Starts review of a pending report. | `SUPERVISOR` role. | HTTP 200 `OperationalReportResponse`. | `operational_report`, `audit_log`. | **Done** |
| `POST /reports/{report_id}/access` | Grants an officer access to a report. | `SUPERVISOR` role. | HTTP 201 `ReportAccessResponse`. | `report_access`, `operational_report`, `officer`/`account` checks, `audit_log`. | **Done** |
| `DELETE /reports/{report_id}/access/{officer_account_id}` | Revokes an officer's active report access while preserving the access row. | `SUPERVISOR` role. | HTTP 200 `ReportAccessResponse`. | `report_access`, `audit_log`. | **Done** |

**Important:** the HTTP method `DELETE` on the access URL represents a logical revocation operation; the service preserves history by recording revocation rather than physically deleting the row. This is consistent with the schema's history design.

### 8.2 Later endpoints described in transcript but not verified in the supplied source archive

| Method and path | Purpose | Who may call | Returns | Tables touched | Status |
|---|---|---|---|---|---|
| `POST /auth/change-password` | Changes a user's password and clears mandatory-change state after validation. | Authenticated account allowed through the password-change exception to the forced-change guard. | Exact response schema: **Not yet determined** from archive. | `account`, `audit_log`. | **In progress — described in transcript; verify current source before use.** |
| `POST /admin/officers` | Creates an officer account, person and officer profile; generates a temporary password. | Administrator only, permission `CREATE_OFFICER_ACCOUNTS`. | Transcript says temporary password returned once; exact response schema: **Not yet determined**. | `person`, `account`, `officer`, `audit_log`. | **In progress — described in transcript; route/service files absent from archive.** |

### 8.3 Planned API surface

These routes are requirements/design targets, not existing endpoints. Exact URL paths, payloads, response schemas and role matrix are **Not yet determined** and must be agreed before implementation.

| Method and path | Purpose | Who should call | Returns | Tables/entities | Status |
|---|---|---|---|---|---|
| `POST /auth/register` (candidate path) | Register a citizen account if self-registration is approved. | Public. | Account creation result. | `person`, `account`, `role`, `audit_log`. | **Planned — path provisional, approval needed.** |
| `POST /reports/{id}/conversion-requests` (candidate path) | Request conversion of a report into a case. | Authorised supervisor or approved role; exact role **Not yet determined**. | Conversion request. | `case_conversion_request`, `operational_report`, `audit_log`. | **Planned** |
| `POST /conversion-requests/{id}/decision` (candidate path) | Approve/reject conversion with separation-of-duties check. | A different authorised supervisor. | Decision and audit result. | `case_conversion_request`, `audit_log`. | **Planned** |
| `POST /cases` (candidate path) | Create a formal case after an approved conversion request. | Authorised supervisor/service workflow. | Case record. | `police_case`, `case_conversion_request`, `operational_report`, `audit_log`. | **Planned** |
| `/cases` GET/detail/status routes | Search/list cases within authorised scope and update case status. | Officers/supervisors according to assigned case and station scope. | Case records/status. | `police_case`, `case_assignment`, `case_station`, `audit_log`. | **Planned** |
| `/cases/{id}/people` routes | Add, view or update people linked to a case. | Assigned officer/supervisor according to scope. | Case-person links. | `case_person`, `person`, `audit_log`. | **Planned** |
| `/cases/{id}/assignments` routes | Recommend, approve, reject, end or reassign lead investigator. | Recommender and separate authorised approver according to policy. | Assignment history. | `case_assignment`, `officer`, `account`, `audit_log`. | **Planned** |
| `/cases/{id}/stations` routes | Grant/revoke additional station access. | Authorised supervisor. | Authorisation history. | `case_station`, `station`, `audit_log`. | **Planned** |
| `/evidence` and `/cases/{id}/evidence` routes | Register evidence and link it to cases. | Assigned officer/supervisor. | Evidence record. | **Planned** Evidence table, `police_case`, `audit_log`. | **Planned** |
| `/evidence/{id}/custody-events` routes | Record each custody transfer or action. | Authorised evidence custodian. | Custody event. | **Planned** Evidence and CustodyEvent tables, `audit_log`. | **Planned** |
| `/attachments` routes | Upload and retrieve permitted attachments. | Authenticated users according to parent record access. | File metadata and secure retrieval reference. | **Planned** Attachment metadata, parent entity, `audit_log`. | **Planned** |
| `/persons` search/detail routes | Search people and display permitted identity information. | Role and record-scope restricted. | Privacy-filtered person results. | `person`, `report_person`, `case_person`, future `person_alias`. | **Planned** |
| `/notices` or `/public-alerts` routes | Publish and retrieve approved public alerts. | Administrators/supervisors publish; public reads published notices. | Notice list/detail. | **Planned** Notice table, `audit_log`. | **Planned** |
| `/stations` routes | Maintain verified station directory and contacts. | Admin manages; public reads approved directory. | Station list/detail. | `station`, `audit_log`. | **Planned** |
| `/admin/accounts` routes | Manage accounts, status and role assignment. | Administrator with specific permissions. | Account summaries. | `account`, `person`, `role`, `audit_log`. | **Planned** |
| `/admin/audit-log` routes | Search/filter/export audit history. | Authorised administrator/auditor. | Read-only audit records/export. | `audit_log`. | **Planned** |

## 9. The tests

Testing has been performed at database, service, HTTP and frontend build levels. A database constraint test proves that MySQL rejects or accepts specific data; a service test proves business logic under defined inputs; an HTTP test checks route, authentication and response behaviour; a frontend build proves TypeScript compilation and bundling, not that every browser workflow works. Tests against isolated databases must not be presented as production database deployment tests.

### 9.1 Database tests

1. **`test_foundation_schema.sh` — foundation schema and grants.** Checks the six-table foundation, role seed data, uniqueness, foreign keys, officer constraints, audit immutability and restricted app-user privileges. These rules protect identity and police records; failure could allow duplicate identities, orphan records or audit tampering. **Status: Done — 25 passed, 0 failed.**
2. **`test_report_case_migration.sh` — report/case constraints and lifecycle.** Checks report validity, unique references, rejection reasons, report-person uniqueness, active report access, station assignment lifecycle, conversion request states, case uniqueness and assignment rules. These rules prevent inconsistent report/case histories. **Status: Done — 31 passed, 0 failed.**
3. **`test_report_case_foreign_keys.sh` — representative invalid foreign keys.** Checks that references to nonexistent parents are rejected. This prevents records pointing to nonexistent people, accounts, reports, stations or cases. **Status: Done — 9 passed, 0 failed.**
4. **`test_report_case_fk_restrict.sh` — representative delete/update restrictions.** Checks that referenced parent records cannot be deleted or have keys changed. This protects record continuity. **Status: Done — 2 passed, 0 failed.**
5. **`test_foundation_foreign_keys_extended.sh` — extended foreign-key coverage.** Checks 25 additional invalid references across foundation and report/case structures. This reduces the chance of orphaned police records. **Status: Done — 25 passed, 0 failed.**
6. **Case-person validation group — `case_person`.** Seven recorded database tests exercise uniqueness, valid/invalid person/case/creator references and involvement requirements. This protects correct party linkage. **Status: Done — 7 passed.**
7. **Case-station validation group — `case_station`.** Eleven recorded database tests exercise active uniqueness, revocation lifecycle, reason, chronology and foreign keys. This protects station authorisation history. **Status: Done — 11 passed.**
8. **Case assignment validation — `case_assignment`.** Tests include one active approved lead assignment, approval lifecycle fields, chronology and invalid references; database acceptance of a citizen account as assignee exposed a backend eligibility gap. This matters because only eligible officers should lead cases. **Status: In progress — database checks recorded, backend officer-profile/duty-status enforcement remains open.**

**Recorded totals:** the four dedicated automated SQL suites total 67 passed, 0 failed. The separate 7 case-person and 11 case-station validations are reported separately and should not be added to the 67 as though they were part of the same formal suite. Foundation's 25 tests are also separate.

### 9.2 Backend tests

The supplied ZIP contains 16 backend test modules:

1. **`test_authorization.py`** — permission matrix and configuration rules; invalid roles/permissions should fail closed. **Status: Done.**
2. **`test_authorization_http.py`** — HTTP access-control behaviour for protected routes. **Status: Done.**
3. **`test_citizen_report_service.py`** — citizen report service rules, server identity and own-report retrieval. **Status: Done.**
4. **`test_citizen_reports_http.py`** — citizen report HTTP endpoint authentication/response behaviour. **Status: Done.**
5. **`test_report_access_failures.py`** — invalid/unauthorised report-access grant/revoke cases and rollback behaviour. **Status: Done.**
6. **`test_report_access_http.py`** — report access grant/revocation route behaviour. **Status: Done.**
7. **`test_report_access_integration.py`** — database-backed report-access integration. **Status: Done.**
8. **`test_report_review_failures.py`** — invalid review state and audit-failure rollback. **Status: Done.**
9. **`test_report_review_http.py`** — report review route behaviour and permissions. **Status: Done.**
10. **`test_report_review_integration.py`** — database-backed report review workflow. **Status: Done.**
11. **`test_report_station_assignment_failures.py`** — invalid station and audit-failure rollback cases. **Status: Done.**
12. **`test_report_station_assignment_http.py`** — station assignment HTTP behaviour and supervisor access. **Status: Done.**
13. **`test_report_station_assignment_integration.py`** — database-backed station assignment behaviour. **Status: Done.**
14. **`test_report_view_api_integration.py`** — report view API/database integration. **Status: Done.**
15. **`test_report_view_api_integration.py`** — API/database integration for report viewing. **Status: Done.**
16. **`test_report_view_http.py` and `test_report_view_integration.py`** — HTTP and database-backed access filtering. **Status: Done.**

**Historical result:** the project transcript records 64 passing backend unit/HTTP cases and eight separate DB-dependent integration script runs. This is not “72 tests” and is not proof that every file in the ZIP passed on the same run. **Status: Done for the recorded run; rerun on the current tree before release.**

### 9.3 Frontend checks

- **`npm run build`: Done** — transcript records successful TypeScript/Vite production builds, including a build after the Citizen Workspace changes.
- **`npm run lint`: In progress** — command was used in development, but a final current-tree lint result is not established in the supplied evidence.
- **Browser-level Citizen Workspace: In progress** — screenshots show rendered pages and a signed-in citizen with one report. A complete scripted browser test for all paths, validation messages, network failures and responsive breakpoints is not supplied.
- **Officer/Supervisor/Administrator browser tests: Planned** — working workspaces are not yet accepted.

### 9.4 Tests planned for future work

- **Planned:** end-to-end conversion request, separation-of-duties and formal case creation tests.
- **Planned:** investigator eligibility, workload/duty status and lead reassignment tests.
- **Planned:** primary-station exclusion and cross-station case access tests.
- **Planned:** evidence custody lifecycle, tamper detection and attachment security tests.
- **Planned:** person-record privacy/field-level access tests.
- **Planned:** migration rollback, full migration suite and application grants against all new tables.
- **Planned:** frontend browser tests and role-by-role access-control tests.
- **Planned:** backup/restore, deployment, logging, rate-limiting and security review.

## 10. How to run everything

These instructions are for a new Ubuntu machine. They distinguish existing work from steps that depend on an unverified current repository state. The supplied archive includes `.env`, but it must not be copied/shared as a source of credentials; create a fresh local `.env` from `.env.example` and use new secrets. Commands below assume the repository is at `~/ipos`.

### 10.1 Install system prerequisites — existing technology stack

1. Update Ubuntu package metadata. **Expected:** package index update completes without errors.

```bash
sudo apt update
```

2. Install MySQL server/client, Python tooling, virtual-environment support, Git, Node.js and npm. **Expected:** packages install; exact Node.js version must satisfy the installed Vite version's engine requirement.

```bash
sudo apt install -y mysql-server mysql-client python3 python3-venv python3-pip git nodejs npm
```

`sudo` is required because installing operating-system packages and starting the system MySQL service modify protected system directories/services. It is not required for ordinary project commands after setup.

3. Start and enable MySQL. **Expected:** service reports `active (running)`.

```bash
sudo systemctl enable --now mysql
```

4. Check MySQL. **Expected:** a MySQL 8.x version string. Development history recorded MySQL 8.4.13 on the developer machine; a new machine may differ.

```bash
sudo mysql --defaults-file=/etc/mysql/debian.cnf -e "SELECT VERSION();"
```

### 10.2 Place the repository

**Existing work:** the supplied archive is `ipos.zip`. Extract it into the home directory so the root is `~/ipos`.

```bash
cd ~
unzip /path/to/ipos.zip
```

**Expected:** `~/ipos/` exists. The exact archive extraction command depends on where the team stores the ZIP; `/path/to/ipos.zip` is a placeholder and must be replaced.

Confirm the key directories. **Expected:** `backend`, `db` and `frontend` are listed.

```bash
cd ~/ipos
find . -maxdepth 2 -type d -not -path './.git*' -not -path './.venv*' -not -path './frontend/node_modules*' | sort
```

### 10.3 Configure the database — foundation work

**Existing work:** apply foundation SQL only to a fresh development database or a deliberately backed-up environment. Do not blindly rerun it against a database with data because table creation is not fully idempotent.

1. Apply the foundation schema. **Expected:** no SQL errors; six foundation tables are created and four roles inserted.

```bash
sudo mysql --defaults-file=/etc/mysql/debian.cnf < db/001_foundation_schema.sql
```

2. Create the application database user and foundation grants. **Expected:** no SQL errors.

```bash
sudo mysql --defaults-file=/etc/mysql/debian.cnf < db/002_app_user_permissions.sql
```

3. Verify the six tables. **Expected:** `account`, `audit_log`, `officer`, `person`, `role`, `station`.

```bash
sudo mysql --defaults-file=/etc/mysql/debian.cnf ipos -e "SHOW TABLES;"
```

4. Verify role seed data. **Expected:** four role names.

```bash
sudo mysql --defaults-file=/etc/mysql/debian.cnf ipos -e "SELECT role_id, name FROM role ORDER BY role_id;"
```

**Report/Case migration:** do not apply `003_report_case_schema.sql` or `004_report_case_permissions.sql` to the main `ipos` database as part of fresh setup until the team has completed the outstanding deployment, rollback, permission and workflow reviews. They have been validated in isolated databases; the testing report says main deployment is not complete.

### 10.4 Run database tests — existing work

1. Run the foundation test script. **Expected:** `25 passed, 0 failed`. It uses `sudo` because the test script connects as MySQL root through Ubuntu's socket-authenticated administrative configuration and creates/drops only its own disposable test database/user.

```bash
cd ~/ipos
sudo ./db/tests/test_foundation_schema.sh
```

2. Run the extended foreign-key tests only when their dedicated test database prerequisites have been met. **Expected:** recorded suite result 25 passed, 0 failed; the script may stop if its preconditions are absent.

```bash
cd ~/ipos
sudo ./db/tests/test_foundation_foreign_keys_extended.sh
```

3. Report/Case tests use a dedicated test database and have safety checks. The report migration test script refuses to create/drop/clean the test database; it requires the named database to exist with expected table/seed counts. **Expected:** recorded historical results are 31, 9 and 2 passed in their respective scripts. Recreate the dedicated database from the approved setup procedure before running them; exact current provisioning command should be taken from the current validation notes.

```bash
cd ~/ipos
sudo ./db/tests/test_report_case_migration.sh
```

```bash
cd ~/ipos
sudo ./db/tests/test_report_case_foreign_keys.sh
```

```bash
cd ~/ipos
sudo ./db/tests/test_report_case_fk_restrict.sh
```

**Not yet determined:** a single fully documented fresh-machine command sequence that provisions every test database and seed row for all Report/Case scripts. The current test scripts and `report_case_migration_validation.md` are needed to reconstruct and verify that sequence before onboarding a new developer.

### 10.5 Set up and run the backend — existing work

1. Create a Python virtual environment. **Expected:** `.venv/` appears in `~/ipos`.

```bash
cd ~/ipos
python3 -m venv .venv
```

2. Activate it. **Expected:** shell prompt is prefixed with `(.venv)`.

```bash
source .venv/bin/activate
```

3. Install pinned dependencies. **Expected:** pip reports successful installation of the packages in `requirements.txt`.

```bash
python -m pip install --upgrade pip
```

```bash
python -m pip install -r requirements.txt
```

4. Create a private local environment file. **Expected:** `.env` exists and contains the required setting names with locally generated values. Copying the archive's `.env` is not recommended.

```bash
cp .env.example .env
```

5. Edit `.env` locally using a text editor; do not commit or share it. **Expected:** DB host/name/user/password and token settings match the local machine. Exact required variable list is defined in `backend/app/core/config.py`; check that file rather than inventing names.

```bash
nano .env
```

6. Start the API. **Expected:** Uvicorn reports application startup complete and listens on `127.0.0.1:8000`, provided `.env` and MySQL are configured correctly.

```bash
cd ~/ipos
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

7. In a second terminal, check application health. **Expected:** HTTP 200 and JSON status `healthy`.

```bash
curl -i http://127.0.0.1:8000/health
```

8. Check database health. **Expected:** HTTP 200 and `{"status":"healthy","database":"connected"}` when DB credentials and grants are correct; HTTP 503 when unavailable.

```bash
curl -i http://127.0.0.1:8000/health/database
```

9. Open generated development API documentation. **Expected:** FastAPI Swagger UI lists the routes registered in the running application.

```text
http://127.0.0.1:8000/docs
```

### 10.6 Set up and run the frontend — existing work

1. Install JavaScript dependencies from the lockfile. **Expected:** npm installs the versions in `package-lock.json`.

```bash
cd ~/ipos/frontend
npm ci
```

2. Build the frontend. **Expected:** TypeScript compilation and Vite build complete successfully and output is written to `dist/`.

```bash
npm run build
```

3. Run lint. **Expected:** Oxlint completes with no reported errors; current final result is not established, so record the actual output.

```bash
npm run lint
```

4. Start the development server. **Expected:** Vite prints a local URL, historically `http://127.0.0.1:5173/` or a localhost equivalent.

```bash
npm run dev
```

5. Open the local site in a browser. **Expected:** public IPOS website loads; authenticated Citizen Workspace requires a valid local citizen account.

```text
http://127.0.0.1:5173/
```

**Configuration check:** the transcript found a potential mismatch between the Vite proxy target and backend port during one test attempt. Confirm `frontend/vite.config.ts` points to the actual backend port before concluding proxy failure is an application defect.

### 10.7 Work not yet runnable as a complete system

- **Planned:** evidence/custody, full case conversion, person records, notices, station directory and staff workspace setup cannot be run end-to-end because those modules are not complete.
- **In progress:** password-change and officer-account routes are described in the transcript but absent from the supplied ZIP snapshot; use the current working repository, not the archive, to run them.
- **Planned:** production deployment, reverse proxy, TLS, production secrets, backup/restore and monitoring steps are not documented as ready. Do not treat the development server commands above as production deployment instructions.

## 11. Decisions made and alternatives rejected

| Phase/Sprint | Decision | Reasoning | Alternatives considered | Why rejected |
|---|---|---|---|---|
| Sprint 1 | Use MySQL 8 with InnoDB and `utf8mb4`. | Relational integrity, transactions, Unicode support and CHECK/trigger features are required. | Flat files or non-relational storage. | Would not provide the same FK/transaction enforcement for linked police records. |
| Sprint 1 | Use singular `snake_case` table names. | Consistent SQL naming and predictable mapping. | PascalCase/plural names. | Existing SQL convention and ERD mapping use singular snake_case. |
| Sprint 1 | Store roles as rows in `role`, not account enum values. | Role metadata can be managed without changing account column type. | Hard-coded role enum in account. | Less flexible and duplicates role definitions. |
| Sprint 1 | Separate `person`, `account` and `officer`. | A person may exist without login; an officer has additional police-specific attributes. | Put all identity and officer fields in one account table. | Creates irrelevant nullable fields and mixes identity with authentication/employment. |
| Sprint 1 | Use restrictive foreign keys and no app DELETE grant. | Preserve police record continuity and avoid accidental deletion. | Cascading deletion or broad CRUD grants. | Would allow linked records/history to disappear. |
| Sprint 1 | Make audit log append-only using triggers and grants. | Protect historical event integrity at two database layers. | Allow normal update/delete or rely only on UI hiding controls. | UI-only restrictions can be bypassed; mutable audit history is not trustworthy. |
| Sprint 1 | Allow nullable audit actor and polymorphic entity reference. | Record unknown actors and events for multiple entity types. | Require actor FK and one entity FK. | Unknown login attempts have no account; one FK cannot cover all entity tables. |
| Sprint 2 | Separate Report/Case schema into migration `003`. | Preserve foundation migration and add business entities in sequence. | Modify foundation migration in place. | Makes upgrade history harder to understand and validate. |
| Sprint 2 | Keep assignment/access revocation history instead of deleting rows. | Preserve who granted/ended access and when. | Overwrite current assignment or physically delete grant. | Destroys operational history. |
| Sprint 2 | Use generated active keys plus unique indexes. | Enforce one active assignment/grant while allowing multiple historical rows. | Application-only duplicate checks. | Concurrent requests could bypass a check; DB unique index is authoritative. |
| Sprint 2 | Use composite FK for case conversion request/report pair. | Ensure case references a request for the same report. | Separate FKs only. | Separate FKs could allow a mismatched pair. |
| Backend | Use FastAPI with SQLAlchemy and PyMySQL. | Python API framework and ORM separate HTTP, data mapping and DB access. | Direct SQL in route handlers. | Would duplicate connection and query logic across endpoints. |
| Backend | Use Argon2 password hashing. | One-way password verification designed to resist guessing. | Plaintext or reversible encryption. | Plaintext exposes credentials; reversible encryption is not password storage. |
| Backend | Use JWT bearer authentication. | Allows clients to present signed access tokens on protected calls. | Send email/password on every request. | Repeated credential exposure and no compact authenticated session token. |
| Backend | Reload current account role from database on protected requests. | Role changes/deactivation should take effect without trusting stale token claims. | Trust role embedded in token until expiry. | A changed role could remain effective in an old token. |
| Backend | Centralise role/permission identifiers. | Consistent names and testable policy mapping. | Inline role strings in every route. | Increases drift and inconsistent authorisation. |
| Backend | Use generic login failure response and dummy hash for unknown emails. | Reduce account enumeration and obvious timing differences. | Distinct messages for unknown email/wrong password. | Reveals account existence. |
| Frontend | Use React, TypeScript, Vite and React Router. | Component UI, type checking, fast development/build and client-side routes. | Server-rendered templates or plain static HTML. | Would not match the chosen interactive frontend architecture. |
| Frontend | Build Citizen Workspace first. | Establish public-to-authenticated citizen reporting path before staff screens. | Build all role workspaces simultaneously. | Would increase integration scope before core citizen/report flow is stable. |
| Frontend | Follow navy/gold/white LMPS visual identity from supplied designs. | Consistent police-service branding and visual continuity. | Generic starter theme. | Does not match the approved design direction shown by the team. |
| Integration | Test migration on isolated databases before main DB deployment. | Protect existing data and separate validation from production. | Apply unverified migration directly to `ipos`. | Unsafe; schema test failure could affect real development data. |

## 12. Risks, known limitations and open questions

| Risk / limitation | Current evidence and impact | Mitigation / information needed | Status |
|---|---|---|---|
| Archive is not the latest complete source snapshot | Transcript records password change and officer-account work that are absent from `ipos.zip`; later model/route files may differ. | Compare live `~/ipos` with archive, record `git status`, migrations and route inventory; rebuild file table from actual working tree. | **In progress** |
| Main DB migration state is unknown | Testing report says Report/Case migration is not deployed to main DB; later isolated validation exists. | Inspect `SHOW TABLES`, migration history and grants on main `ipos`; do not infer deployment. | **In progress** |
| Official seven module names are not supplied | Interface design and schema imply functional groupings, but official scope document was not present. | Add approved proposal/module list and map each functional grouping to it. | **Not yet determined** |
| Formal current sprint number is unclear | Transcript clearly names Sprint 1 and Sprint 2; later backend/frontend work lacks a consistently recorded sprint number. | Agree a project phase/sprint baseline with supervisor and update timeline. | **Not yet determined** |
| Evidence module absent | No Evidence/CustodyEvent/Attachment table or route in archive. | Design evidence lifecycle, custody actors, locations, integrity hashes, access rules and retention before implementation. | **Planned** |
| Person-record privacy model incomplete | Person table and links exist, but full search and field-level privacy controls are not implemented. | Define role/need-to-know rules, audit every access and mask citizen-visible fields. | **Planned** |
| Case assignment eligibility is not fully enforced by DB | Test report found a non-officer account could satisfy an account FK as assignee. | Backend must require officer profile, eligible duty status, role and workload checks; add tests. | **In progress** |
| Primary station may be duplicated as additional station | Validation found schema allows primary station in `case_station`. | Add backend validation and a regression test; consider DB-level design if safe. | **In progress** |
| Cross-station access rules incomplete | Database authorisation rows exist, but complete record-scope enforcement is outstanding. | Define access matrix and enforce it on every case query and mutation. | **Planned** |
| Self-approval/separation of duties | Conversion request history identifies a requester who must not decide their own request; full workflow route not complete. | Require a different authorised supervisor and test same-user rejection. | **Planned** |
| Frontend auth is memory-only | Historical implementation loses session on browser refresh. | Decide secure session strategy; avoid localStorage for long-lived sensitive tokens without threat analysis. | **In progress** |
| Citizen public alerts/station pages are placeholders | Screenshots explicitly say data is not connected/not yet implemented. | Establish verified data ownership, publishing approval and update process. | **Planned** |
| Password-change migration/source mismatch | Transcript says `must_change_password` migration and route were implemented; supplied ZIP lacks migration and model field. | Verify actual live files and DB column before running app or writing final migration documentation. | **In progress** |
| Permission count inconsistency | Older handover records 29; later supplied permission module has 30 permission identifiers. | Generate count from current enum and update permission matrix/tests/documentation. | **In progress** |
| Full automated test run not evidenced for exact ZIP | Historical 64 unit/HTTP cases plus eight integration runs recorded; current archive may differ. | Run all tests on the current tree and preserve complete output with date/database. | **In progress** |
| Production readiness not established | No deployment/release/backup/restore evidence supplied. | Add environment hardening, TLS, secrets rotation, backups, restore drill, monitoring and supervisor sign-off. | **Planned** |
| Database setup scripts are not all safely repeatable | Foundation script creates tables without `IF NOT EXISTS`; re-running can fail. | Use fresh DB for setup; create documented migrations and backups before schema changes. | **In progress** |
| Test DB provisioning steps incomplete in handover | Some migration test scripts require pre-existing DB/table/seed counts and do not create them. | Document one safe provisioning/reset script with strict database-name guardrails. | **In progress** |
| Attachment security and evidence integrity not designed | Uploads introduce malware, tampering, storage and chain-of-custody risks. | Define file size/type validation, malware scanning, immutable hashes, storage access, retention and audit. | **Planned** |

### 12.1 Assumptions explicitly made in this document

1. **Assumption — working module groupings:** the seven functional areas in Section 2 are provisional groupings derived from supplied schema and wireframes, not official module titles.
2. **Assumption — current integration phase:** the latest visible work is described as the Citizen Workspace integration/acceptance checkpoint because transcript activity and screenshots show this stage; formal sprint number is not established.
3. **Assumption — archive tree represents a repository snapshot:** the ZIP is used as the exact source-tree evidence, but its capture time/version is not recorded. Transcript-described later work may have changed the live tree.
4. **Assumption — route table database touches:** where service names and table models make likely read/write relationships clear, those are stated; exact SQL statement coverage should be confirmed by inspecting the current service files before formal API contract publication.
5. **Not yet determined:** whether the live `~/ipos` repository currently contains additional files, migrations or changes beyond the supplied archive and transcript.

## 13. Next steps

1. **Reconcile the live repository with the uploaded ZIP and transcript.** Confirm current files, migration numbers, permission count, exact routes, current DB schema and `git status`; this resolves the version mismatch that affects every later handover task.
2. **Verify main and validation database states safely.** Record which migrations exist in `ipos`, which exist only in isolated test databases, and confirm `ipos_app` grants; this prevents accidental deployment or false claims.
3. **Complete Citizen Workspace acceptance.** Run the current API/frontend together and test dashboard, report submission, My Reports, validation, authentication failure and refresh behaviour; capture evidence for supervisor sign-off.
4. **Finish the Report-to-Case workflow and its access rules.** Implement/verify conversion approval with separation of duties, case creation, eligible investigator assignment, primary-station exclusion and station-scoped access; these are essential operational controls.
5. **Agree and implement the next staff-facing scope.** Confirm the official seven module names with the proposal/supervisor, then prioritise Officer Workspace before supervisor/admin/evidence work according to the approved requirements.

## 14. Glossary

- **API:** Application Programming Interface; the defined HTTP operations clients use to communicate with the backend.
- **Argon2:** A password-hashing algorithm designed to make password guessing expensive.
- **Audit log:** A record of who performed an action, what was affected and when.
- **Authentication:** Checking who a user is.
- **Authorisation:** Checking what an authenticated user is allowed to do.
- **Backend:** Server-side code that applies rules and reads/writes data.
- **Bearer token:** A token sent by a client to prove it has an authenticated session.
- **Check constraint:** A database rule that accepts only rows satisfying a condition.
- **Composite foreign key:** A foreign key made from more than one column.
- **CRUD:** Create, Read, Update and Delete operations.
- **Database migration:** A versioned SQL change that creates or changes database structure.
- **Foreign key (FK):** A rule requiring a referenced row to exist in another table.
- **Generated column:** A database column whose value is calculated from other columns.
- **HTTP:** The protocol used for browser/API requests and responses.
- **InnoDB:** MySQL's transactional storage engine, supporting transactions and foreign keys.
- **In-memory session:** Application state held in browser memory and lost on refresh/close.
- **InnoDB transaction:** A group of database operations committed together or rolled back together.
- **JWT:** JSON Web Token; a signed token carrying identity/session claims.
- **Least privilege:** Giving a user or application only the permissions it needs.
- **Migration rollback:** Reversing a database change safely.
- **ORM:** Object-Relational Mapper; maps application objects to database tables.
- **Pydantic:** Python library used to validate and serialise data structures.
- **Primary key:** Column or columns that uniquely identify a row.
- **RBAC:** Role-Based Access Control; permissions are grouped and assigned to roles.
- **React:** JavaScript library for building component-based user interfaces.
- **REST API:** HTTP interface organised around resources and standard methods.
- **SQL:** Structured Query Language used to define and operate relational databases.
- **SQLAlchemy:** Python library for database access and object-relational mapping.
- **Transaction:** A set of database operations treated as one unit.
- **TypeScript:** JavaScript with a static type system.
- **Uvicorn:** ASGI server used to run the FastAPI application.
- **Vite:** Frontend development server and build tool.
- **Wireframe:** A simplified screen layout showing structure and intended interactions.
- **Workspace:** A role-specific area of the application, such as the Citizen Workspace.
- **Unique index:** Database rule preventing duplicate values for the indexed column(s).
- **`utf8mb4`:** MySQL character set capable of storing full Unicode text.

---

**End of document.**
