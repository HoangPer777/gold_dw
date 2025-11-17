-- ==========================================-- MySQL dump 10.13  Distrib 8.0.42, for Win64 (x86_64)
-- Clean star schema DDL for Gold Data Warehouse
-- This file creates minimal required tables (dimensions, fact, control)
-- Simplified for programmatic execution (no DELIMITER / stored procedures)

SET NAMES utf8mb4;

-- dim_source
CREATE TABLE IF NOT EXISTS dim_source (
    source_id INT PRIMARY KEY AUTO_INCREMENT,
    source_name VARCHAR(100) NOT NULL UNIQUE,
    source_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- dim_date
CREATE TABLE IF NOT EXISTS dim_date (
    date_id INT PRIMARY KEY, -- yyyymmdd
    date_value DATE NOT NULL UNIQUE,
    year INT NOT NULL,
    month INT NOT NULL,
    day INT NOT NULL,
    quarter TINYINT NOT NULL,
    day_of_week TINYINT NOT NULL,
    is_weekend TINYINT(1) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- dim_location
CREATE TABLE IF NOT EXISTS dim_location (
    location_id INT PRIMARY KEY AUTO_INCREMENT,
    location_name VARCHAR(255) NOT NULL UNIQUE,
    region VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- dim_product
CREATE TABLE IF NOT EXISTS dim_product (
    product_id INT PRIMARY KEY AUTO_INCREMENT,
    product_name VARCHAR(255) NOT NULL UNIQUE,
    product_type VARCHAR(100),
    unit_standard VARCHAR(50) DEFAULT 'VND/lượng',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- fact_gold_prices
CREATE TABLE IF NOT EXISTS fact_gold_prices (
    price_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    date_id INT NOT NULL,
    source_id INT NOT NULL,
    location_id INT NOT NULL,
    product_id INT NOT NULL,
    buy_price DECIMAL(15,2) NOT NULL,
    sell_price DECIMAL(15,2) NOT NULL,
    price_spread DECIMAL(15,2) GENERATED ALWAYS AS (sell_price - buy_price) STORED,
    unit VARCHAR(50) DEFAULT 'VND/lượng',
    updated_at_source VARCHAR(100),
    scraped_at TIMESTAMP NULL,
    run_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_current TINYINT(1) DEFAULT 1,
    FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
    FOREIGN KEY (source_id) REFERENCES dim_source(source_id),
    FOREIGN KEY (location_id) REFERENCES dim_location(location_id),
    FOREIGN KEY (product_id) REFERENCES dim_product(product_id),
    INDEX idx_date (date_id),
    INDEX idx_source (source_id),
    INDEX idx_location (location_id),
    INDEX idx_product (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- tbl_transform_log
CREATE TABLE IF NOT EXISTS tbl_transform_log (
    transform_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    run_id VARCHAR(100) NOT NULL,
    source_name VARCHAR(100),
    raw_record_count INT DEFAULT 0,
    transformed_record_count INT DEFAULT 0,
    duplicate_removed INT DEFAULT 0,
    validation_failed INT DEFAULT 0,
    status VARCHAR(20) DEFAULT 'RUNNING',
    error_message TEXT,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP NULL,
    created_by VARCHAR(100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed some common sources (ignore if exist)
INSERT IGNORE INTO dim_source (source_name, source_url) VALUES
('PNJ', 'https://www.giavang.pnj.com.vn/'),
('SJC', 'https://sjc.com.vn/gia-vang-online');

COMMIT;
COMMIT;
