-- ============================================================================
-- IPOS: REPORT AND CASE MANAGEMENT APPLICATION PERMISSIONS
-- Migration: 004_report_case_permissions.sql
--
-- Run only AFTER 003_report_case_schema.sql has been reviewed and deployed.
-- Execute as a MySQL administrator.
--
-- Least-privilege policy:
--   SELECT, INSERT, UPDATE only.
--   No DELETE, DROP, ALTER, or administrative privileges.
-- ============================================================================

GRANT SELECT, INSERT, UPDATE
ON ipos.operational_report TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.report_person TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.report_access TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.report_station_assignment TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.case_conversion_request TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.police_case TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.case_person TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.case_assignment TO 'ipos_app'@'localhost';

GRANT SELECT, INSERT, UPDATE
ON ipos.case_station TO 'ipos_app'@'localhost';
