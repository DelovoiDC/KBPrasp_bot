-- KBPrasp Bot Database Schema
-- Run this to initialise the MySQL database from scratch.

CREATE TABLE IF NOT EXISTS users (
    id              BIGINT          AUTO_INCREMENT PRIMARY KEY,
    chat_id         BIGINT          UNIQUE NOT NULL,
    status          ENUM('user','group','admin') NOT NULL DEFAULT 'user',
    rasp_entity     INT             DEFAULT NULL,
    sub_entity      INT             DEFAULT NULL,
    surname         VARCHAR(100)    DEFAULT NULL,
    ej_group        VARCHAR(50)     DEFAULT NULL,
    ej_sub          TINYINT(1)      NOT NULL DEFAULT 0,
    birth           VARCHAR(10)     DEFAULT NULL,
    show_timestamps TINYINT(1)      NOT NULL DEFAULT 0,
    show_extended_info TINYINT(1)   NOT NULL DEFAULT 0
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rasp_entities (
    id          INT             AUTO_INCREMENT PRIMARY KEY,
    entity_id   INT             NOT NULL,
    type        ENUM('group','teacher','place','subject') NOT NULL,
    name        VARCHAR(200)    NOT NULL,
    UNIQUE KEY uq_entity (entity_id, type),
    FULLTEXT KEY ft_name (name)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS ej_marks (
    id          BIGINT          AUTO_INCREMENT PRIMARY KEY,
    chat_id     BIGINT          NOT NULL,
    mark        VARCHAR(20)     DEFAULT NULL,
    name        VARCHAR(200)    DEFAULT NULL,
    month       VARCHAR(10)     DEFAULT NULL,
    day         VARCHAR(10)     DEFAULT NULL,
    title       VARCHAR(200)    DEFAULT NULL,
    INDEX idx_chat (chat_id)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS ej_average_data (
    id          BIGINT          AUTO_INCREMENT PRIMARY KEY,
    chat_id     BIGINT          NOT NULL,
    mark        VARCHAR(20)     DEFAULT NULL,
    name        VARCHAR(200)    DEFAULT NULL,
    INDEX idx_chat (chat_id)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS user_absences (
    id              BIGINT          AUTO_INCREMENT PRIMARY KEY,
    chat_id         BIGINT          NOT NULL,
    subject         VARCHAR(200)    NOT NULL,
    absence_date    VARCHAR(20)     NOT NULL,
    hours           INT             NOT NULL DEFAULT 1,
    note            VARCHAR(500)    DEFAULT NULL,
    INDEX idx_chat (chat_id)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
