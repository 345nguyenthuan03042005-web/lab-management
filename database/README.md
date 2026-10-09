# Database

`schema/lab_management.sql` là schema SQL mô tả dữ liệu nghiệp vụ ban đầu. Django local mặc định tạo các bảng cho module đã triển khai trong SQLite bằng `python manage.py migrate --run-syncdb`.

Docker Compose dùng MySQL 8 và volume `mysql_data`. Đặt credentials qua file `.env` ở thư mục gốc trước khi triển khai. Không commit dữ liệu hoặc mật khẩu thật.
