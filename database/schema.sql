-- M-PhishX database schema (Section 6).
--
-- Written in MySQL-compatible DDL as specified. The shipped application
-- runs on SQLite by default (see backend/app/config.py docstring for why
-- and how to switch), where SQLAlchemy auto-creates the equivalent
-- schema from backend/app/database/models.py. This file is the canonical
-- MySQL reference schema for deploying against a real MySQL instance.

CREATE TABLE IF NOT EXISTS analyses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    model_version VARCHAR(64),
    final_risk FLOAT,
    classification VARCHAR(32),
    is_demo BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS profile_analysis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    analysis_id INT NOT NULL,
    profile_risk FLOAT,
    prediction VARCHAR(32),
    raw_features_json TEXT,
    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS message_analysis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    analysis_id INT NOT NULL,
    message_risk FLOAT,
    prediction VARCHAR(32),
    raw_features_json TEXT,
    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS url_analysis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    analysis_id INT NOT NULL,
    url_risk FLOAT,
    prediction VARCHAR(32),
    raw_features_json TEXT,
    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS explanations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    analysis_id INT NOT NULL,
    modality VARCHAR(32),
    feature VARCHAR(128),
    contribution FLOAT,
    explanation_text TEXT,
    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS model_versions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(64),
    version VARCHAR(32),
    trained_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dataset_name VARCHAR(128),
    metrics_json TEXT,
    is_demo BOOLEAN DEFAULT FALSE
);
