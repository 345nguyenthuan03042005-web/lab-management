# LabSpace — Quản lý phòng thí nghiệm

Ứng dụng hỗ trợ quản lý người dùng, thiết bị nghiên cứu, mượn–trả thiết bị, lịch bảo trì/hiệu chuẩn và đăng ký sử dụng phòng Lab.

## Công nghệ

- Frontend: React, TypeScript, Vite, Ant Design, TanStack Query.
- Backend: Django REST Framework, JWT, django-filter.
- Database: MySQL 8.4 (mặc định), SQL Server hoặc SQLite khi chạy local. Bản triển khai Render dùng PostgreSQL.

## Chạy local

1. Sao chép `backend/.env.example` thành `backend/.env`, rồi chọn database và chạy backend theo [hướng dẫn backend](backend/README.md).
2. Trong terminal khác, vào `frontend`, chạy `npm install` và `npm run dev`.
3. Mở `http://localhost:5173`. Dùng `/admin/` để khai báo phòng Lab, danh mục và thiết bị.

## Triển khai trên Render

1. Chuẩn bị URL PostgreSQL cho LabSpace. Nếu PostgreSQL trên Render đang phục vụ ứng dụng khác, dùng **PSQL Command** trong Dashboard để kết nối rồi chạy `CREATE DATABASE labspace;`. Lấy **Internal Database URL** và đổi tên database ở phần cuối URL thành `labspace` sau khi tạo. URL nội bộ yêu cầu API và PostgreSQL cùng vùng. API trong [render.yaml](render.yaml) mặc định ở Singapore. Chỉnh `region` trước khi tạo API nếu PostgreSQL ở vùng khác. [Kết nối và tạo thêm database trong Render Postgres](https://render.com/docs/postgresql-creating-connecting)
2. Trong Render Dashboard, chọn **New → Blueprint**, chọn kho `lab-management` và nhánh `main`. Blueprint tạo web tĩnh React và API Django. Điền URL PostgreSQL vào `DATABASE_URL` trên Render. Nếu cập nhật Blueprint đã có, thêm biến tại **labspace-345nt-api → Environment** vì Render chỉ hiện biểu mẫu nhập biến bí mật khi tạo Blueprint lần đầu. Django tự chạy migration khi khởi động. [Hướng dẫn Render Blueprints](https://render.com/docs/blueprint-spec#prompting-for-secret-values)
3. Điền `LABSPACE_ADMIN_USERNAME`, `LABSPACE_ADMIN_EMAIL` và `LABSPACE_ADMIN_PASSWORD` trong môi trường Render để tạo admin đầu tiên. Sau khi đăng nhập thành công, có thể xóa cả ba biến này khỏi môi trường backend. Nếu triển khai lại với cùng tên tài khoản, lệnh giữ nguyên mật khẩu đã lưu trong database.
4. Để gửi OTP, điền `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` và `DEFAULT_FROM_EMAIL` bằng thông tin SMTP từ Brevo và địa chỉ gửi đã xác minh. Blueprint dùng cổng `2525` vì web service Render gói Free chặn các cổng SMTP `25`, `465` và `587`. [Giới hạn gói Free](https://render.com/docs/free) · [Cổng SMTP Brevo](https://help.brevo.com/hc/en-us/articles/10905415650322-Which-SMTP-port-should-I-use-Port-587-465-or-2525)
5. Sau khi triển khai, mở URL frontend trong Dashboard. Nếu URL frontend khác giá trị `FRONTEND_URL` trong Blueprint, cập nhật giá trị này cho backend để cấu hình CORS đúng địa chỉ. Django Admin nằm ở `/admin/` trên URL backend.

PostgreSQL gói Free hết hạn sau 30 ngày. Dữ liệu từ SQL Server trên máy cần được chuyển riêng nếu muốn dùng trên Render. [Giới hạn PostgreSQL Free](https://render.com/docs/free#free-postgres)

## Nghiệp vụ hiện có

- Tài khoản: đăng ký xác minh OTP, đăng nhập, đặt lại mật khẩu và cập nhật hồ sơ.
- Quản lý tài khoản: xem hồ sơ, lọc theo trạng thái và gán vai trò có sẵn theo quyền quản trị.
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
