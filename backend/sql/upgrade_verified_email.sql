-- Additive verified-email tracking. Legacy records remain unverified until OTP is completed.
-- Safe to rerun; account email is not changed until the OTP is accepted.
CREATE TABLE IF NOT EXISTS verified_email (
    kind VARCHAR(20) NOT NULL,
    account_id VARCHAR(50) NOT NULL,
    email VARCHAR(150) NOT NULL,
    PRIMARY KEY (kind, account_id)
) ENGINE=InnoDB;
