-- =====================================================================
-- IPOS Sprint 1: shared foundation schema
-- Target: MySQL 8.0, InnoDB, utf8mb4
-- Ubuntu:   sudo mysql < 001_foundation_schema.sql
--   (sudo, because Ubuntu's MySQL root account logs in by operating-system
--   identity, not by password. Not idempotent: to rebuild an existing
--   development database run  sudo mysql -e "DROP DATABASE ipos;"  first.)
--
-- Tables (in dependency order): role, station, person, account,
--                               officer, audit_log
--
-- Conventions
--  * snake_case, singular table names (the ERD shows them in PascalCase)
--  * Every foreign key is ON DELETE RESTRICT: a row that is still
--    referenced can never be deleted. Police records must not vanish
--    through a cascade. Accounts are deactivated (is_active = 0), never
--    deleted.
--  * Collation utf8mb4_0900_ai_ci is case- and accent-insensitive, so
--    'Ann@x.com' and 'ann@x.com' count as the same email for UNIQUE.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS ipos
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE ipos;

-- ---------------------------------------------------------------------
-- role: the four roles. Stored as rows (not hard-coded) so the ERD stays
-- the same if a role is ever added. What each role may DO is enforced in
-- the application's RBAC layer, not here.
-- ---------------------------------------------------------------------
CREATE TABLE role (
  role_id     TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name        VARCHAR(30)      NOT NULL,
  description VARCHAR(200)     NULL,
  PRIMARY KEY (role_id),
  UNIQUE KEY uq_role_name (name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- station: where officers are based.
-- ---------------------------------------------------------------------
CREATE TABLE station (
  station_id SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name       VARCHAR(100)      NOT NULL,
  district   VARCHAR(50)       NOT NULL,
  phone      VARCHAR(20)       NULL,
  PRIMARY KEY (station_id),
  UNIQUE KEY uq_station_name (name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- person: any real individual the system knows about. national_id is
-- optional (a suspect may have no ID card) but unique when present:
-- MySQL allows many NULLs in a UNIQUE column, but not two equal values.
-- ---------------------------------------------------------------------
CREATE TABLE person (
  person_id     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  first_name    VARCHAR(100) NOT NULL,
  last_name     VARCHAR(100) NOT NULL,
  national_id   VARCHAR(30)  NULL,
  date_of_birth DATE         NULL,
  place_of_stay VARCHAR(255) NULL,
  phone         VARCHAR(20)  NULL,
  PRIMARY KEY (person_id),
  UNIQUE KEY uq_person_national_id (national_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- account: login credentials. One person has at most one account
-- (UNIQUE person_id). password_hash holds a salted hash produced by the
-- application (never the password itself). failed_attempts and
-- locked_until support locking after repeated wrong passwords.
-- ---------------------------------------------------------------------
CREATE TABLE account (
  account_id      INT UNSIGNED     NOT NULL AUTO_INCREMENT,
  person_id       INT UNSIGNED     NOT NULL,
  role_id         TINYINT UNSIGNED NOT NULL,
  email           VARCHAR(254)     NOT NULL,
  password_hash   VARCHAR(255)     NOT NULL,
  is_active       BOOLEAN          NOT NULL DEFAULT TRUE,
  failed_attempts TINYINT UNSIGNED NOT NULL DEFAULT 0,
  locked_until    DATETIME         NULL,
  created_at      TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (account_id),
  UNIQUE KEY uq_account_person (person_id),
  UNIQUE KEY uq_account_email (email),
  KEY ix_account_role (role_id),
  CONSTRAINT fk_account_person FOREIGN KEY (person_id)
    REFERENCES person (person_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_account_role FOREIGN KEY (role_id)
    REFERENCES role (role_id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- officer: the police-only profile. officer_rank (not "rank") because
-- RANK is a reserved word in MySQL 8. specialisation drives the pool of
-- investigators offered for serious cases. MySQL cannot check across
-- tables, so "only officer-type accounts get an officer row" is enforced
-- in the application.
-- ---------------------------------------------------------------------
CREATE TABLE officer (
  officer_id     INT UNSIGNED      NOT NULL AUTO_INCREMENT,
  account_id     INT UNSIGNED      NOT NULL,
  station_id     SMALLINT UNSIGNED NOT NULL,
  service_number VARCHAR(30)       NOT NULL,
  officer_rank   VARCHAR(50)       NOT NULL,
  specialisation VARCHAR(50)       NOT NULL DEFAULT 'GENERAL',
  duty_status    ENUM('ON_DUTY','OFF_DUTY','ON_LEAVE') NOT NULL DEFAULT 'ON_DUTY',
  PRIMARY KEY (officer_id),
  UNIQUE KEY uq_officer_account (account_id),
  UNIQUE KEY uq_officer_service_number (service_number),
  KEY ix_officer_station (station_id),
  CONSTRAINT fk_officer_account FOREIGN KEY (account_id)
    REFERENCES account (account_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_officer_station FOREIGN KEY (station_id)
    REFERENCES station (station_id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- audit_log: append-only record of who did what and when.
--  * actor_id is NULL for events with no known account (e.g. a failed
--    login for an unknown email).
--  * entity_type + entity_id name whatever was touched. There is no
--    foreign key on purpose: one log covers persons now and cases,
--    evidence and so on later. entity_id is text so it can hold both
--    numeric ids and codes such as CASE-2026-00142.
--  * Two layers keep it append-only: (1) the triggers below, and
--    (2) the application's database user gets no UPDATE or DELETE
--    privilege on this table (see 002_app_user_permissions.sql).
-- ---------------------------------------------------------------------
CREATE TABLE audit_log (
  audit_id    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  occurred_at DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  actor_id    INT UNSIGNED    NULL,
  action      VARCHAR(50)     NOT NULL,
  entity_type VARCHAR(50)     NULL,
  entity_id   VARCHAR(64)     NULL,
  ip_address  VARCHAR(45)     NULL,
  details     JSON            NULL,
  PRIMARY KEY (audit_id),
  KEY ix_audit_time (occurred_at),
  KEY ix_audit_actor_time (actor_id, occurred_at),
  KEY ix_audit_entity (entity_type, entity_id),
  CONSTRAINT fk_audit_actor FOREIGN KEY (actor_id)
    REFERENCES account (account_id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

DELIMITER $$

CREATE TRIGGER audit_log_block_update
BEFORE UPDATE ON audit_log
FOR EACH ROW
BEGIN
  SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'audit_log is append-only: updates are not allowed';
END$$

CREATE TRIGGER audit_log_block_delete
BEFORE DELETE ON audit_log
FOR EACH ROW
BEGIN
  SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'audit_log is append-only: deletes are not allowed';
END$$

DELIMITER ;

-- ---------------------------------------------------------------------
-- Seed data: the four roles. Stations and test users are added later by
-- a separate seed script (synthetic data only).
-- ---------------------------------------------------------------------
INSERT INTO role (name, description) VALUES
  ('CITIZEN',       'Member of the public using the citizen portal'),
  ('OFFICER',       'Police officer handling reports, cases and evidence'),
  ('SUPERVISOR',    'Senior officer: reviews work, assigns investigators and performs records tasks'),
  ('ADMINISTRATOR', 'System administrator: manages accounts and settings and performs records tasks');
