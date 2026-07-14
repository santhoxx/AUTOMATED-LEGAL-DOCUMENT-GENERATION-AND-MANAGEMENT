-- Database Setup for Automated Legal Document Generation and Management (MySQL)

CREATE DATABASE IF NOT EXISTS legal_doc_db;
USE legal_doc_db;

-- 1. Create Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(150) NOT NULL UNIQUE,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role VARCHAR(50) DEFAULT 'User',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Create Documents Table
CREATE TABLE IF NOT EXISTS documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    agreement_type VARCHAR(100) NOT NULL,
    party_a VARCHAR(200) DEFAULT NULL,
    party_b VARCHAR(200) DEFAULT NULL,
    duration VARCHAR(100) DEFAULT NULL,
    start_date DATE DEFAULT NULL,
    raw_text LONGTEXT NOT NULL,
    summary TEXT DEFAULT NULL,
    file_path_pdf VARCHAR(300) DEFAULT NULL,
    file_path_docx VARCHAR(300) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_document_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Create Chat Histories Table
CREATE TABLE IF NOT EXISTS chat_histories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    response TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Indexes for Optimization
CREATE INDEX idx_user_email ON users(email);
CREATE INDEX idx_document_user_id ON documents(user_id);
CREATE INDEX idx_chat_user_id ON chat_histories(user_id);

-- Insert Default Seed Administrator Account
-- Default credentials: admin / adminpass123 (In production, passwords must be hashed using pbkdf2:sha256/scrypt)
INSERT INTO users (username, email, password_hash, role)
VALUES ('admin', 'admin@legaldocgen.com', 'scrypt:32768:8:1$uHlhqB7L$186eb9755f137ce74ba9a6b1076b9fa0a4df76263ebbbfe18c897f26c7d248b81180fbce7ca504ea2665be5d309be04d1efc609c1356f6c9fa8f94d0b13cf1a7', 'Admin')
ON DUPLICATE KEY UPDATE id=id;
