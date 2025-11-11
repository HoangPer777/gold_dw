CREATE DATABASE IF NOT EXISTS control;
USE control;

CREATE TABLE IF NOT EXISTS config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    crawl_name VARCHAR(100) NOT NULL,
    base_url TEXT NOT NULL,
    status ENUM('READY', 'RUNNING', 'FAILED', 'SUCCESS') DEFAULT 'READY',
    start_time DATETIME NULL,
    end_time DATETIME NULL,
    notes TEXT
);




