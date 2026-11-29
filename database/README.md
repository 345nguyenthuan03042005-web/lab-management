# Database

`schema/lab_management.sql` là script T-SQL cho mô hình dữ liệu nghiệp vụ tham chiếu. Mở file trong SQL Server Management Studio, kết nối `LAPTOP-Q037SE6V\SQLEXPRESS` và chạy toàn bộ script. Script tạo database `lab_management` nếu cần, tạo bảng và nạp dữ liệu mẫu khi các bảng tham chiếu đều trống.

Django tạo bảng theo migration của ứng dụng. Để chạy backend trên SQL Server, xem [hướng dẫn backend](../backend/README.md).

Docker Compose dùng MySQL 8.4 và volume `mysql_data`. Đặt thông tin kết nối trong file `.env` ở thư mục gốc trước khi triển khai. Không commit dữ liệu hoặc mật khẩu thật.
