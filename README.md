# LabSpace — quản lý phòng thí nghiệm

Ứng dụng quản lý thiết bị nghiên cứu và yêu cầu mượn thiết bị.

## Công nghệ

- Frontend: React 19, TypeScript, Vite, Ant Design, TanStack Query.
- Backend: Django REST Framework, JWT, django-filter.
- Database: MySQL 8 mặc định cho local và Docker; SQLite tùy chọn khi phát triển.

## Chạy local

1. Cài và khởi động MySQL 8, tạo database `lab_management` và user `lab_app` có quyền truy cập database đó.
2. Sao chép `backend/.env.example` thành `backend/.env`, điền mật khẩu vào `DB_PASSWORD`.
3. Trong `backend`, chạy `pip install -r requirements.txt`, `python manage.py migrate --run-syncdb`, `python manage.py createsuperuser`, rồi `python manage.py runserver 127.0.0.1:8000`.
4. Trong terminal khác, vào `frontend`, chạy `npm install` rồi `npm run dev`.
5. Mở `http://localhost:5173`. API mặc định ở `http://127.0.0.1:8000/api/v1`.

Đăng nhập bằng tài khoản Django. Tạo phòng Lab, danh mục và thiết bị trong `/admin/` trước khi gửi yêu cầu mượn. Đặt `DB_ENGINE=sqlite` trong `backend/.env` nếu cần chạy SQLite.

## Chạy Docker

Sao chép `.env.example` thành `.env`, thay mật khẩu và `DJANGO_SECRET_KEY`, sau đó chạy `docker compose -f infrastructure/compose.yaml up --build`. Mở `http://localhost:8080`.

## API

- `POST /api/v1/auth/token/`, `POST /api/v1/auth/token/refresh/`, `GET /api/v1/auth/me/`
- `GET /api/v1/dashboard/`
- `GET /api/v1/equipment/`
- `GET|POST /api/v1/borrowings/`, `GET /api/v1/borrowings/{id}/`
- `POST /api/v1/borrowings/{id}/approve/` và `/cancel/`
- Swagger UI: `/api/docs/`
