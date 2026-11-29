-- Thực hiện bằng tài khoản quản trị trên MySQL riêng của bạn.
-- Thay placeholder trước khi chạy; KHÔNG chạy lại nếu account đã tồn tại.
CREATE DATABASE techhub_learning CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'techhub_user'@'127.0.0.1' IDENTIFIED BY 'CHANGE_ME_RANDOM_PASSWORD';
GRANT ALL PRIVILEGES ON techhub_learning.* TO 'techhub_user'@'127.0.0.1';
-- Schema do flask db upgrade quản lý, không dùng db.create_all cho runtime.
