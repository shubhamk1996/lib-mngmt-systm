-- For a NEW, empty database only. Inferred from the queries in the old app.py.
CREATE DATABASE IF NOT EXISTS smart_library_db CHARACTER SET utf8mb4;
USE smart_library_db;

CREATE TABLE book (
  Book_ID VARCHAR(50) PRIMARY KEY,
  created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6),
  Book_Title VARCHAR(255),
  Author VARCHAR(255),
  Branch_Code VARCHAR(10),
  Branch_Name VARCHAR(100),
  Available_Copies INT NOT NULL DEFAULT 0,
  Total_Copies INT NOT NULL DEFAULT 0
);

CREATE TABLE student (
  Student_ID VARCHAR(50) PRIMARY KEY,
  created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6),
  Enrollment_PRN VARCHAR(50),
  Student_Name VARCHAR(150),
  Branch_Code VARCHAR(10),
  Branch_Name VARCHAR(100),
  Year VARCHAR(10),
  Division VARCHAR(10),
  Contact_No VARCHAR(20)
);

CREATE TABLE librarian (
  Librarian_ID VARCHAR(50) PRIMARY KEY,
  created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6),
  Librarian_Name VARCHAR(150),
  Email VARCHAR(150),
  Shift VARCHAR(30),
  Status VARCHAR(30),
  Password VARCHAR(255)
);

CREATE TABLE `transaction` (
  Transaction_ID VARCHAR(50) PRIMARY KEY,
  created_at DATETIME(6) NULL DEFAULT CURRENT_TIMESTAMP(6),
  Student_ID VARCHAR(50),
  Enrollment_PRN VARCHAR(50),
  Student_Name VARCHAR(150),
  Branch VARCHAR(100),
  Year VARCHAR(10),
  Division VARCHAR(10),
  Book_ID VARCHAR(50),
  Book_Title VARCHAR(255),
  Issue_Date DATE,
  Due_Date DATE,
  Return_Date DATE,
  Status VARCHAR(20),
  Fine_Amount_INR DECIMAL(10,2) DEFAULT 0,
  INDEX (Student_ID),
  INDEX (Book_ID)
);

CREATE TABLE login_log (
  Log_ID INT AUTO_INCREMENT PRIMARY KEY,
  Librarian_ID VARCHAR(50),
  Librarian_Name VARCHAR(150),
  Login_Time DATETIME,
  Logout_Time DATETIME
);
