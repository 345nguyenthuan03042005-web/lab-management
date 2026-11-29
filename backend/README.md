# Backend API

Django REST Framework API cho LabSpace. Thực hiện các lệnh bên dưới trong thư mục `backend`. Nếu chưa có `.env`, sao chép từ `.env.example` rồi chọn một trong các cấu hình sau.

## SQLite

Đặt `DB_ENGINE=sqlite` trong `.env` và cài dependencies bằng `python -m pip install -r requirements.txt`. Lệnh `migrate` tự tạo `backend/db.sqlite3`. Có thể đặt `SQLITE_PATH` thành đường dẫn tuyệt đối hoặc đường dẫn tương đối tính từ `backend`.

## SQL Server Express

Tạo database `lab_management` trên `LAPTOP-Q037SE6V\SQLEXPRESS` và cấp quyền chạy migration cho tài khoản kết nối. Với Windows Authentication, dùng cấu hình sau trong `.env`.

```dotenv
DB_ENGINE=mssql
MSSQL_HOST=LAPTOP-Q037SE6V\SQLEXPRESS
MSSQL_DATABASE=lab_management
MSSQL_USER=
MSSQL_PASSWORD=
MSSQL_DRIVER=ODBC Driver 17 for SQL Server
```

Cài Microsoft ODBC Driver khớp với `MSSQL_DRIVER`, rồi chạy `python -m pip install -r requirements/sqlserver.txt`. Nếu dùng SQL Server Authentication, điền `MSSQL_USER` và `MSSQL_PASSWORD`.

## MySQL

Đặt `DB_ENGINE=mysql` và cấu hình các biến `DB_*` trong `.env`. Dùng MySQL 8.4 với InnoDB, tạo database và tài khoản trước khi chạy migration. Cài dependencies bằng `python -m pip install -r requirements.txt`.

## Khởi tạo và chạy backend

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

`migrate` tạo hoặc cập nhật bảng trong database đang chọn. Việc chuyển dữ liệu giữa các hệ quản trị cần thực hiện riêng.

Với SQL Server, `database/schema/lab_management.sql` là lược đồ tham chiếu cho báo cáo. Bảng `dbo.TAI_KHOAN` thuộc lược đồ này. Trang web xác thực bằng `dbo.auth_user` và tra quyền từ hồ sơ Django. Dùng `createsuperuser` để Django băm mật khẩu và lưu tài khoản vào đúng bảng.

Để xem tài khoản đăng nhập web trong SSMS, mở database đã đặt ở `MSSQL_DATABASE` rồi chạy truy vấn sau.

```sql
SELECT id, username, email, is_active, is_staff, is_superuser
FROM dbo.auth_user
ORDER BY id;
```

Đăng nhập quản trị tại `/admin/`; API JWT ở `/api/v1/auth/token/`; Swagger UI ở `/api/docs/`.

Để tài khoản quản trị vừa tạo đăng nhập vào giao diện LabSpace, dùng tên tài khoản thật thay cho `ten_admin` và chạy với cùng cấu hình database.

```powershell
python manage.py bootstrap_labspace_admin ten_admin
```

Lệnh tạo hồ sơ và gán vai trò LabSpace cho tài khoản Django superuser đang hoạt động. Thao tác được ghi vào nhật ký.

## Dữ liệu mẫu

Để tạo database SQLite riêng với dữ liệu mẫu, chạy các lệnh sau trong `backend`.

```powershell
New-Item -ItemType Directory -Path demo -Force | Out-Null
$env:DB_ENGINE = "sqlite"
$env:SQLITE_PATH = "demo/db.sqlite3"
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver 127.0.0.1:8000
```

Lệnh tạo phòng lab, thiết bị, phiếu mượn, lịch đặt phòng, lịch hiệu chuẩn và tài khoản thành viên `nguyen.minh.an`. Mật khẩu được sinh ngẫu nhiên và in khi tạo tài khoản. Để đặt lại mật khẩu, chạy `python manage.py changepassword nguyen.minh.an` với cùng cấu hình database.
