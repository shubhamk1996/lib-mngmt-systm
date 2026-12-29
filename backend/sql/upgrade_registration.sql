-- Additive migration. Pending verification never creates an active account.
CREATE TABLE IF NOT EXISTS pending_registration (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    actor VARCHAR(100) NOT NULL,
    kind VARCHAR(20) NOT NULL,
    account_id VARCHAR(50) NOT NULL,
    email VARCHAR(150) NOT NULL,
    payload TEXT NOT NULL,
    otp_digest VARCHAR(64) NOT NULL,
    expires_at BIGINT NOT NULL,
    sent_at BIGINT NOT NULL,
    attempts INT NOT NULL DEFAULT 0,
    INDEX ix_pending_registration_expiry (expires_at)
) ENGINE=InnoDB;
