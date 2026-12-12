-- =====================================================================
-- IPOS Sprint 1: least-privilege database user for the application
-- Run AFTER 001_foundation_schema.sql, as a MySQL administrator.
--
-- The API connects as ipos_app, never as root. If the API is ever
-- compromised or has a bug, the database itself still refuses the
-- dangerous operations.
--
-- IMPORTANT: never put the real password in this file (it is committed to
-- Git). Ubuntu way, which substitutes it on the fly:
--     openssl rand -hex 24        (generates a password; save it for .env)
--     read -rsp "App DB password: " APP_PW; echo
--     sed "s/CHANGE_ME_BEFORE_USE/$APP_PW/" 002_app_user_permissions.sql | sudo mysql
-- =====================================================================

CREATE USER IF NOT EXISTS 'ipos_app'@'localhost'
  IDENTIFIED BY 'CHANGE_ME_BEFORE_USE';

-- Reference data the application only reads (changing roles is a
-- migration, not something the running app does).
GRANT SELECT ON ipos.role TO 'ipos_app'@'localhost';

-- Business tables: read, create, change. No DELETE on any table:
-- records are deactivated or marked, not removed.
GRANT SELECT, INSERT, UPDATE ON ipos.station TO 'ipos_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON ipos.person  TO 'ipos_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON ipos.account TO 'ipos_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON ipos.officer TO 'ipos_app'@'localhost';

-- Audit log: read and append only.
GRANT SELECT, INSERT ON ipos.audit_log TO 'ipos_app'@'localhost';

FLUSH PRIVILEGES;
