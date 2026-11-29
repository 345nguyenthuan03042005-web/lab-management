# LabSpace — Quản lý phòng thí nghiệm

Ứng dụng hỗ trợ quản lý người dùng, thiết bị nghiên cứu, mượn–trả thiết bị, lịch bảo trì/hiệu chuẩn và đăng ký sử dụng phòng Lab.

## Công nghệ

- Frontend: React, TypeScript, Vite, Ant Design, TanStack Query.
- Backend: Django REST Framework, JWT, django-filter.
- Database: MySQL 8.4 (mặc định), SQL Server hoặc SQLite.

## Chạy local

1. Sao chép `backend/.env.example` thành `backend/.env`, rồi chọn database và chạy backend theo [hướng dẫn backend](backend/README.md).
2. Trong terminal khác, vào `frontend`, chạy `npm install` và `npm run dev`.
3. Mở `http://localhost:5173`. Dùng `/admin/` để khai báo phòng Lab, danh mục và thiết bị.

## Nghiệp vụ hiện có

- Tài khoản: đăng ký xác minh OTP, đăng nhập, đặt lại mật khẩu và cập nhật hồ sơ.
- Thiết bị: tra cứu, lọc trạng thái và quét/in mã QR.
- Excel: quản lý tải mẫu, nhập danh sách thiết bị theo mẫu và xuất toàn bộ danh mục; tài khoản quản lý mới được dùng.
- Mượn–trả: gửi yêu cầu, duyệt, bàn giao, nhận trả và ghi nhận thiết bị hỏng.
- Bảo trì/hiệu chuẩn: quản lý tạo lịch; nhân viên cập nhật bắt đầu/kết quả. Bắt đầu công việc chuyển thiết bị sang `MAINTENANCE`; hoàn tất chuyển về `AVAILABLE`.
- Đặt phòng: thành viên gửi hoặc hủy yêu cầu đang chờ; quản lý duyệt/từ chối. API kiểm tra sức chứa và xung đột thời gian.

## API chính

- `POST /api/v1/auth/token/`, `/api/v1/auth/token/refresh/`, `GET|PATCH /api/v1/auth/me/`
- `GET /api/v1/dashboard/`, `GET /api/v1/equipment/`
- `GET|POST /api/v1/equipment/maintenance/`; thao tác `start/` và `complete/` theo ID
- `GET /api/v1/labs/`, `GET|POST /api/v1/labs/bookings/`; thao tác `approve/` và `reject/` theo ID
- `/api/v1/borrowings/` cùng các thao tác `approve/`, `checkout/`, `return/`, `cancel/`
- Swagger UI: `/api/docs/`

## Kiểm tra

Trong `backend`, chạy `python manage.py check`. Trong `frontend`, chạy `npm run lint` và `npm run build`.
