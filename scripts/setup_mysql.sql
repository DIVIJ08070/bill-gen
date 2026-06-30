-- Provision the local MySQL database + application user for the billing backend.
--
-- Run this once as a privileged user (you will be prompted for the root password):
--     mysql -u root -p < scripts/setup_mysql.sql
--
-- It is idempotent — safe to run more than once.
-- For production, change the username/password and grant only what you need.

CREATE DATABASE IF NOT EXISTS billing
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- MySQL 8.4+/9.x default auth plugin is caching_sha2_password (supported by asyncmy).
-- Host '%' covers TCP connections from 127.0.0.1/localhost used by the app.
CREATE USER IF NOT EXISTS 'billing_user'@'%' IDENTIFIED BY 'billing_dev_pw';

GRANT ALL PRIVILEGES ON billing.* TO 'billing_user'@'%';

FLUSH PRIVILEGES;

SELECT 'billing database and billing_user created' AS status;
