-- For your EXISTING database. Take a backup first.
USE smart_library_db;

-- Password hashes are longer than plain-text passwords.
ALTER TABLE librarian MODIFY Password VARCHAR(255) NULL;

-- Run the next line only if `DESCRIBE student;` shows no Division column.
-- ALTER TABLE student ADD COLUMN Division VARCHAR(10) NULL;
