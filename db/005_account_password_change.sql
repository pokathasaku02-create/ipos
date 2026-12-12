-- ============================================================================
-- IPOS: MANDATORY FIRST-LOGIN PASSWORD CHANGE
-- Migration: 005_account_password_change.sql
--
-- Purpose:
--   Persist whether an account must change its initial password
--   before accessing normal protected application functionality.
--
-- Compatibility:
--   Existing accounts retain normal access through DEFAULT FALSE.
--   Newly provisioned accounts can explicitly set the flag to TRUE.
--
-- Execute as a MySQL administrator.
-- ============================================================================

ALTER TABLE account
    ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT FALSE
    AFTER is_active;
