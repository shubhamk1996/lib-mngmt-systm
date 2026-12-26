-- Additive migration. Does not modify existing library tables.
CREATE TABLE IF NOT EXISTS auth_session (
    token_hash VARCHAR(64) NOT NULL PRIMARY KEY,
    expires_at BIGINT NOT NULL,
    INDEX ix_auth_session_expires_at (expires_at)
) ENGINE=InnoDB;
