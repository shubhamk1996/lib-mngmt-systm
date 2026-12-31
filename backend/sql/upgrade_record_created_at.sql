-- EXISTING databases only; run once before deploying the updated backend.
-- Select the target database in the MySQL client first. This script does not
-- drop tables, update existing rows, or change any IDs or business dates.
-- Two ALTERs are intentional: existing rows must stay NULL, while future
-- inserts (including SQL imports with explicit column names) get a timestamp.
-- MySQL DDL commits independently. If interrupted, inspect SHOW COLUMNS and
-- finish only the missing steps before deploying. Do not run on a fresh schema.

ALTER TABLE book ADD COLUMN created_at DATETIME(6) NULL DEFAULT NULL;
ALTER TABLE book MODIFY COLUMN created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6);

ALTER TABLE student ADD COLUMN created_at DATETIME(6) NULL DEFAULT NULL;
ALTER TABLE student MODIFY COLUMN created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6);

ALTER TABLE librarian ADD COLUMN created_at DATETIME(6) NULL DEFAULT NULL;
ALTER TABLE librarian MODIFY COLUMN created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6);

ALTER TABLE `transaction` ADD COLUMN created_at DATETIME(6) NULL DEFAULT NULL;
ALTER TABLE `transaction` MODIFY COLUMN created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6);
