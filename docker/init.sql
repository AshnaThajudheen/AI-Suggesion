CREATE DATABASE IF NOT EXISTS suggestion_engine;
USE suggestion_engine;

-- Existing MySQL (Client Data — Read Only)
CREATE TABLE IF NOT EXISTS complaints (
    id INT PRIMARY KEY AUTO_INCREMENT,
    description TEXT NOT NULL,
    category VARCHAR(100),
    created_date DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- New: suggestion_data (Learning Table)
CREATE TABLE IF NOT EXISTS suggestion_data (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    text TEXT NOT NULL,
    type ENUM('WORD', 'SENTENCE') NOT NULL,
    source VARCHAR(100) DEFAULT 'manual',
    usage_count INT DEFAULT 0,
    last_used_at DATETIME,
    embedding_status ENUM('PENDING', 'PROCESSED', 'FAILED') DEFAULT 'PENDING',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_type_status (type, embedding_status),
    INDEX idx_created_at (created_at)
);

-- New: api_keys (Multi-tenant Auth)
CREATE TABLE IF NOT EXISTS api_keys (
    id INT PRIMARY KEY AUTO_INCREMENT,
    app_name VARCHAR(100) NOT NULL,
    api_key VARCHAR(64) NOT NULL UNIQUE,
    is_active BOOLEAN DEFAULT TRUE,
    rate_limit INT DEFAULT 1000, -- requests per minute
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_api_key (api_key)
);

-- Seed api_keys for development
-- API Key: test_api_key_123
-- SHA-256 Hash: 3738a9db044b02c2849ff7eb06aa66659462b920e2368335229f25b144343fcf
INSERT INTO api_keys (app_name, api_key, is_active, rate_limit)
VALUES ('Test Application', '3738a9db044b02c2849ff7eb06aa66659462b920e2368335229f25b144343fcf', 1, 100)
ON DUPLICATE KEY UPDATE app_name = app_name;
