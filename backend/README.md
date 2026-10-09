# Backend API

Django REST Framework API cho LabSpace. Khi chạy local, backend mặc định kết nối MySQL tại `127.0.0.1:3306` với database `lab_management` và user `lab_app`.

## Cấu hình MySQL local

Sao chép `backend/.env.example` thành `backend/.env`, rồi điền mật khẩu user MySQL vào `DB_PASSWORD`. Đảm bảo database và user đã tồn tại, sau đó chạy:

```powershell
python -m pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Nếu cần chạy SQLite tạm thời, đặt `DB_ENGINE=sqlite` trong `backend/.env`.

Đăng nhập quản trị tại `/admin/`; API JWT ở `/api/v1/auth/token/`; Swagger UI ở `/api/docs/`.
