-- Run this script in MariaDB as an administrator (for example, root).
CREATE DATABASE IF NOT EXISTS django_ecommerce
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'ecommerce_user'@'localhost'
    IDENTIFIED BY 'change-this-password';

GRANT ALL PRIVILEGES ON django_ecommerce.*
    TO 'ecommerce_user'@'localhost';

FLUSH PRIVILEGES;

CREATE USER IF NOT EXISTS 'ecommerce_user'@'127.0.0.1'
    IDENTIFIED BY 'change-this-password';
GRANT ALL PRIVILEGES ON django_ecommerce.*
    TO 'ecommerce_user'@'127.0.0.1';
