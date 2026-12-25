-- Run ONCE, after schema.sql (new database) or upgrade_existing.sql (existing one).
-- Take a backup first.
USE smart_library_db;

ALTER TABLE student
  ADD COLUMN User_Type VARCHAR(10) NOT NULL DEFAULT 'Student',
  ADD COLUMN Course VARCHAR(100) NULL,
  ADD COLUMN Email VARCHAR(150) NULL,
  ADD COLUMN Password VARCHAR(255) NULL;

ALTER TABLE librarian ADD COLUMN Photo VARCHAR(100) NULL;

ALTER TABLE `transaction` ADD COLUMN Fine_Paid BOOLEAN NOT NULL DEFAULT FALSE;
-- Fines on books already returned were collected at the desk.
UPDATE `transaction` SET Fine_Paid = TRUE WHERE Status = 'Returned';

CREATE TABLE reminder_log (
  loan_id VARCHAR(50), days_left INT, sent_at DATETIME,
  PRIMARY KEY (loan_id, days_left)
);
CREATE TABLE book_request (
  id INT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(255) NOT NULL, author VARCHAR(255),
  branch_code VARCHAR(10), copies INT NOT NULL, librarian_id VARCHAR(50),
  librarian_name VARCHAR(150), librarian_remark VARCHAR(500), admin_remark VARCHAR(500),
  status VARCHAR(20) NOT NULL, created_at DATETIME
);
CREATE TABLE newspaper (
  id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(150) NOT NULL, language VARCHAR(50),
  published_on DATE, headline VARCHAR(500), link VARCHAR(500)
);
CREATE TABLE fine_payment (
  id INT AUTO_INCREMENT PRIMARY KEY, loan_id VARCHAR(50), user_id VARCHAR(50),
  user_name VARCHAR(150), amount DECIMAL(10,2), method VARCHAR(10), reference VARCHAR(50),
  status VARCHAR(20), created_at DATETIME, INDEX (loan_id)
);
CREATE TABLE contest (
  id INT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(200), description VARCHAR(1000),
  prize VARCHAR(200), starts_at DATETIME, ends_at DATETIME, questions JSON
);
CREATE TABLE contest_entry (
  contest_id INT, user_id VARCHAR(50), user_name VARCHAR(150), started_at DATETIME,
  submitted_at DATETIME NULL, score INT NOT NULL DEFAULT 0, seconds INT NOT NULL DEFAULT 0,
  PRIMARY KEY (contest_id, user_id)
);
CREATE TABLE post (
  id INT AUTO_INCREMENT PRIMARY KEY, author_id VARCHAR(50), author_name VARCHAR(150),
  kind VARCHAR(20), title VARCHAR(200), body TEXT, file VARCHAR(100) NULL,
  status VARCHAR(20), remark VARCHAR(500), created_at DATETIME
);
CREATE TABLE post_comment (
  id INT AUTO_INCREMENT PRIMARY KEY, post_id INT, author_key VARCHAR(70),
  author_name VARCHAR(150), body VARCHAR(1000), created_at DATETIME, INDEX (post_id)
);
CREATE TABLE post_like (
  post_id INT, author_key VARCHAR(70), PRIMARY KEY (post_id, author_key)
);
