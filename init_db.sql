CREATE DATABASE IF NOT EXISTS data_platform DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE data_platform;

-- 爬虫任务表
CREATE TABLE IF NOT EXISTS crawl_task (
    id INT AUTO_INCREMENT PRIMARY KEY,
    keyword VARCHAR(100) NOT NULL,
    platform VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    last_run_time DATETIME NULL
);

-- 原始数据表
CREATE TABLE IF NOT EXISTS raw_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    platform VARCHAR(50) NOT NULL,
    title TEXT NULL,
    content TEXT NULL,
    like_count INT DEFAULT 0,
    comment_count INT DEFAULT 0,
    share_count INT DEFAULT 0,
    publish_time DATETIME NULL,
    keyword VARCHAR(100) NULL,
    data_origin VARCHAR(20) NOT NULL DEFAULT 'live',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 清洗数据表
CREATE TABLE IF NOT EXISTS cleaned_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    raw_id INT NOT NULL,
    is_valid BOOLEAN DEFAULT TRUE,
    invalid_reason VARCHAR(100) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (raw_id) REFERENCES raw_data(id)
);

-- 标签数据表
CREATE TABLE IF NOT EXISTS tag_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    data_id INT NOT NULL,
    sentiment VARCHAR(20) NULL,
    category VARCHAR(50) NULL,
    hot_keywords JSON NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (data_id) REFERENCES raw_data(id)
);

-- 竞品数据表
CREATE TABLE IF NOT EXISTS competitor_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    brand VARCHAR(100) NOT NULL,
    keyword VARCHAR(100) NULL,
    price FLOAT NULL,
    promotion BOOLEAN DEFAULT FALSE,
    data_origin VARCHAR(20) NOT NULL DEFAULT 'live',
    platform VARCHAR(50) NOT NULL,
    time DATETIME NULL
);

-- 数据血缘表
CREATE TABLE IF NOT EXISTS data_lineage (
    id INT AUTO_INCREMENT PRIMARY KEY,
    keyword VARCHAR(100) NOT NULL DEFAULT '酱油',
    stage VARCHAR(50) NOT NULL,
    record_count INT DEFAULT 0,
    quality_score FLOAT DEFAULT 0,
    updated_at DATETIME NULL,
    status VARCHAR(20) DEFAULT 'ready'
);

-- 仪表板快照表
CREATE TABLE IF NOT EXISTS dashboard_snapshots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    keyword VARCHAR(100) NOT NULL DEFAULT '酱油',
    data_origin VARCHAR(20) NOT NULL DEFAULT 'live',
    raw_detail JSON NOT NULL,
    dashboard_data JSON NOT NULL,
    processing_data JSON NOT NULL,
    meta_data JSON NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 爬虫配置表
CREATE TABLE IF NOT EXISTS crawler_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    platform VARCHAR(50) NOT NULL DEFAULT 'xiaohongshu',
    keyword VARCHAR(100) NOT NULL DEFAULT '酱油',
    competitor_keywords JSON NOT NULL,
    sentiment_keywords JSON NOT NULL,
    frequency VARCHAR(20) NOT NULL DEFAULT '30min',
    last_run_time DATETIME NULL,
    total_count INT DEFAULT 0
);

-- AI报告表
CREATE TABLE IF NOT EXISTS ai_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    report_type VARCHAR(20) NOT NULL,
    summary_data JSON NULL,
    html_content TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
