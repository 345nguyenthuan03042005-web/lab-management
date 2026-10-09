
# Borrowings Module

Module quản lý phiếu mượn thiết bị trong hệ thống quản lý phòng Lab và thiết bị nghiên cứu.

## 1. Chức năng

- Tạo phiếu mượn thiết bị.
- Xem danh sách phiếu mượn theo quyền người dùng.
- Xem chi tiết phiếu mượn.
- Duyệt phiếu mượn.
- Hủy phiếu mượn.
- Tìm kiếm, lọc theo trạng thái, thiết bị, người mượn và thời gian.
- Kiểm tra tình trạng thiết bị và phiếu mượn đang hoạt động.

## 2. Trạng thái phiếu mượn

| Trạng thái | Ý nghĩa    |
| ------------ | ------------ |
| PENDING      | Chờ duyệt  |
| APPROVED     | Đã duyệt  |
| REJECTED     | Từ chối    |
| BORROWED     | Đang mượn |
| RETURNED     | Đã trả    |
| OVERDUE      | Quá hạn    |
| CANCELLED    | Đã hủy    |

## 3. API

| Phương thức | Endpoint                             | Chức năng       |
| -------------- | ------------------------------------ | ----------------- |
| GET            | `/api/v1/borrowings/`              | Danh sách phiếu |
| POST           | `/api/v1/borrowings/`              | Tạo phiếu       |
| GET            | `/api/v1/borrowings/{id}/`         | Chi tiết phiếu  |
| POST           | `/api/v1/borrowings/{id}/approve/` | Duyệt phiếu     |
| POST           | `/api/v1/borrowings/{id}/cancel/`  | Hủy phiếu       |

## 4. Phân quyền

- Người dùng đã đăng nhập chỉ xem được phiếu của mình.
- Nhân viên quản lý có thể xem tất cả phiếu.
- Chỉ nhân viên quản lý mới được duyệt phiếu.
- Người mượn có thể hủy phiếu của mình khi phiếu đang chờ duyệt hoặc đã được duyệt.
- Không cho phép hủy phiếu đã chuyển sang trạng thái đang mượn, đã trả hoặc quá hạn.

## 5. Quy tắc nghiệp vụ

- Ngày trả dự kiến không được trước ngày mượn.
- Thiết bị phải có trạng thái `AVAILABLE`.
- Không tạo phiếu mới nếu thiết bị đã có phiếu ở trạng thái đang hoạt động.
- Chỉ phiếu `PENDING` mới được duyệt.
- Các thao tác thay đổi trạng thái sử dụng transaction để bảo đảm tính nhất quán.

## 6. Giới hạn hiện tại

Module này chưa triển khai các ca sử dụng bàn giao thiết bị, xác nhận trả thiết bị, từ chối phiếu và tự động cập nhật trạng thái quá hạn. Nên bổ sung các chức năng này trước khi đưa vào sử dụng thực tế.
