# LabSpace — Quản lý phòng thí nghiệm

Ứng dụng hỗ trợ quản lý người dùng, thiết bị nghiên cứu, mượn–trả thiết bị, lịch bảo trì/hiệu chuẩn và đăng ký sử dụng phòng Lab.

## Công nghệ

- Frontend: React, TypeScript, Vite, Ant Design, TanStack Query.
- Backend: Django REST Framework, JWT, django-filter.
- Database: MySQL 8.4 (mặc định), SQL Server hoặc SQLite khi chạy local. Bản triển khai Render dùng SQL Server.

## Chạy local

1. Sao chép `backend/.env.example` thành `backend/.env`, rồi chọn database và chạy backend theo [hướng dẫn backend](backend/README.md).
2. Trong terminal khác, vào `frontend`, chạy `npm install` và `npm run dev`.
3. Mở `http://localhost:5173`. Dùng `/admin/` để khai báo phòng Lab, danh mục và thiết bị.

## Triển khai trên Render

1. Chuẩn bị một database SQL Server mà Render có thể kết nối qua mạng, có chứng chỉ TLS hợp lệ và tài khoản SQL Server được phép chạy migration. API trên Render cần địa chỉ máy chủ và cổng TCP. Tên máy cục bộ `LAPTOP-Q037SE6V\SQLEXPRESS` và Windows Authentication được dùng cho bản chạy trên laptop. [Mạng outbound của Render](https://render.com/docs/outbound-ip-addresses) · [Microsoft ODBC Driver](https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server)
2. Chọn **New → Blueprint** và nhánh `main`, hoặc bấm **Manual sync** nếu Blueprint đã có. [render.yaml](render.yaml) cấu hình web tĩnh React và API Django chạy Docker với Microsoft ODBC Driver 18. Trong **labspace-345nt-api → Environment**, điền `MSSQL_HOST`, `MSSQL_USER` và `MSSQL_PASSWORD`. Mặc định dùng cổng `1433` và database `lab_management`. Đặt `MSSQL_PORT` hoặc `MSSQL_DATABASE` nếu máy chủ dùng giá trị khác. Django tự chạy migration khi khởi động. [Hướng dẫn Render Blueprints](https://render.com/docs/blueprint-spec#prompting-for-secret-values)
3. Điền `LABSPACE_ADMIN_USERNAME`, `LABSPACE_ADMIN_EMAIL` và `LABSPACE_ADMIN_PASSWORD` trong môi trường Render để tạo admin đầu tiên. Sau khi đăng nhập thành công, có thể xóa cả ba biến này khỏi môi trường backend. Nếu triển khai lại với cùng tên tài khoản, lệnh giữ nguyên mật khẩu đã lưu trong database.
4. Để gửi OTP, điền `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` và `DEFAULT_FROM_EMAIL` bằng thông tin SMTP từ Brevo và địa chỉ gửi đã xác minh. Blueprint dùng cổng `2525` vì web service Render gói Free chặn các cổng SMTP `25`, `465` và `587`. [Giới hạn gói Free](https://render.com/docs/free) · [Cổng SMTP Brevo](https://help.brevo.com/hc/en-us/articles/10905415650322-Which-SMTP-port-should-I-use-Port-587-465-or-2525)
5. Sau khi triển khai, mở URL frontend trong Dashboard. Nếu URL frontend khác giá trị `FRONTEND_URL` trong Blueprint, cập nhật giá trị này cho backend để cấu hình CORS đúng địa chỉ. Django Admin nằm ở `/admin/` trên URL backend.

Dữ liệu của bản trên laptop nằm trong SQL Server Express. Để dùng dữ liệu đó với API trên Render, chuyển dữ liệu sang SQL Server đã cấu hình cho Render.

Nếu log báo `certificate verify failed: subject name does not match host name`, kiểm tra `MSSQL_HOST` với địa chỉ kết nối của nhà cung cấp. Nếu nhà cung cấp dùng một bí danh để kết nối, hãy yêu cầu họ xác nhận tên DNS trên chứng chỉ TLS rồi đặt `MSSQL_EXTRA_PARAMS` trong **Environment** thành `Encrypt=yes;TrustServerCertificate=no;HostNameInCertificate=TEN-DNS-DA-XAC-NHAN`. Thiết lập này giữ mã hóa và xác minh máy chủ. [Tài liệu Microsoft ODBC](https://learn.microsoft.com/en-us/sql/connect/odbc/major-version-differences)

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
