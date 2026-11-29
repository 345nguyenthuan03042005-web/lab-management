"""Source of truth for permission codes and conservative assignment sensitivity."""
from dataclasses import dataclass
from enum import StrEnum


class Sensitivity(StrEnum):
    STANDARD = "STANDARD"
    PRIVILEGED = "PRIVILEGED"
    ADMIN = "ADMIN"
    UNCLASSIFIED = "UNCLASSIFIED"


@dataclass(frozen=True)
class PermissionDefinition:
    code: str
    name: str
    description: str
    module: str
    sensitivity: Sensitivity
    api: str


PERMISSION_CATALOG = (
    PermissionDefinition("borrowings.view_own", "Xem phiếu mượn của mình", "Xem các phiếu mượn thuộc người dùng hiện tại.", "Mượn thiết bị", Sensitivity.STANDARD, "GET /borrowings/, GET /borrowings/{id}/"),
    PermissionDefinition("borrowings.view_all", "Xem mọi phiếu mượn", "Xem phiếu mượn của mọi người dùng.", "Mượn thiết bị", Sensitivity.PRIVILEGED, "GET /borrowings/, GET /borrowings/{id}/, dashboard scope"),
    PermissionDefinition("borrowings.create", "Tạo phiếu mượn", "Gửi yêu cầu mượn thiết bị.", "Mượn thiết bị", Sensitivity.STANDARD, "POST /borrowings/"),
    PermissionDefinition("borrowings.approve", "Duyệt phiếu mượn", "Duyệt yêu cầu mượn.", "Mượn thiết bị", Sensitivity.PRIVILEGED, "POST /borrowings/{id}/approve/"),
    PermissionDefinition("borrowings.checkout", "Bàn giao thiết bị", "Xác nhận bàn giao thiết bị theo phiếu.", "Mượn thiết bị", Sensitivity.PRIVILEGED, "POST /borrowings/{id}/checkout/"),
    PermissionDefinition("borrowings.receive_return", "Nhận thiết bị trả", "Ghi nhận việc trả thiết bị.", "Mượn thiết bị", Sensitivity.PRIVILEGED, "POST /borrowings/{id}/return/, POST /borrowings/{id}/returns/"),
    PermissionDefinition("borrowings.cancel_own", "Hủy phiếu của mình", "Hủy phiếu mượn thuộc người dùng hiện tại.", "Mượn thiết bị", Sensitivity.STANDARD, "POST /borrowings/{id}/cancel/"),
    PermissionDefinition("borrowings.cancel_any", "Hủy phiếu bất kỳ", "Hủy phiếu mượn theo phạm vi quản lý.", "Mượn thiết bị", Sensitivity.PRIVILEGED, "POST /borrowings/{id}/cancel/"),
    PermissionDefinition("equipment.view", "Xem thiết bị", "Tra cứu danh mục thiết bị.", "Thiết bị", Sensitivity.STANDARD, "GET /equipment/"),
    PermissionDefinition("equipment.manage", "Quản lý thiết bị", "Tải biểu mẫu và thao tác quản lý danh mục.", "Thiết bị", Sensitivity.PRIVILEGED, "GET /equipment/import/template/"),
    PermissionDefinition("equipment.import", "Nhập thiết bị", "Nhập thiết bị từ bảng tính.", "Thiết bị", Sensitivity.PRIVILEGED, "POST /equipment/import/"),
    PermissionDefinition("equipment.export", "Xuất thiết bị", "Xuất danh mục thiết bị.", "Thiết bị", Sensitivity.PRIVILEGED, "GET /equipment/export/"),
    PermissionDefinition("maintenance.view", "Xem bảo trì", "Xem hồ sơ bảo trì.", "Bảo trì", Sensitivity.PRIVILEGED, "GET /equipment/maintenance/"),
    PermissionDefinition("maintenance.manage", "Quản lý bảo trì", "Tạo, sửa và xóa hồ sơ bảo trì theo API hiện tại.", "Bảo trì", Sensitivity.PRIVILEGED, "POST/PATCH/DELETE /equipment/maintenance/"),
    PermissionDefinition("maintenance.start", "Bắt đầu bảo trì", "Chuyển lịch bảo trì sang đang thực hiện.", "Bảo trì", Sensitivity.PRIVILEGED, "POST /equipment/maintenance/{id}/start/"),
    PermissionDefinition("maintenance.complete", "Hoàn tất bảo trì", "Hoàn tất lịch bảo trì.", "Bảo trì", Sensitivity.PRIVILEGED, "POST /equipment/maintenance/{id}/complete/"),
    PermissionDefinition("labs.view", "Xem phòng Lab", "Tra cứu danh sách phòng Lab.", "Phòng Lab", Sensitivity.STANDARD, "GET /labs/"),
    PermissionDefinition("lab_bookings.create", "Đăng ký phòng Lab", "Tạo lịch đăng ký phòng Lab.", "Đăng ký phòng", Sensitivity.STANDARD, "POST /labs/bookings/"),
    PermissionDefinition("lab_bookings.update_own", "Sửa đăng ký của mình", "Sửa đăng ký đang chờ duyệt thuộc người dùng hiện tại.", "Đăng ký phòng", Sensitivity.STANDARD, "PATCH /labs/bookings/{id}/"),
    PermissionDefinition("lab_bookings.view_own", "Xem đăng ký của mình", "Xem lịch đăng ký thuộc người dùng hiện tại.", "Đăng ký phòng", Sensitivity.STANDARD, "GET /labs/bookings/"),
    PermissionDefinition("lab_bookings.view_all", "Xem mọi đăng ký phòng", "Xem lịch đăng ký của mọi người dùng.", "Đăng ký phòng", Sensitivity.PRIVILEGED, "GET /labs/bookings/"),
    PermissionDefinition("lab_bookings.review", "Duyệt đăng ký phòng", "Duyệt hoặc từ chối lịch đăng ký.", "Đăng ký phòng", Sensitivity.PRIVILEGED, "POST /labs/bookings/{id}/approve|reject/"),
    PermissionDefinition("lab_bookings.cancel_own", "Hủy đăng ký của mình", "Hủy đăng ký thuộc người dùng hiện tại.", "Đăng ký phòng", Sensitivity.STANDARD, "DELETE /labs/bookings/{id}/"),
    PermissionDefinition("lab_bookings.cancel_any", "Hủy đăng ký bất kỳ", "Hủy đăng ký theo phạm vi quản lý.", "Đăng ký phòng", Sensitivity.PRIVILEGED, "DELETE /labs/bookings/{id}/"),
    PermissionDefinition("dashboard.view_own", "Xem tổng quan cá nhân", "Xem tổng quan theo phạm vi cá nhân.", "Tổng quan", Sensitivity.STANDARD, "GET /dashboard/"),
    PermissionDefinition("dashboard.view_all", "Xem tổng quan toàn hệ thống", "Xem số liệu tổng hợp toàn hệ thống.", "Tổng quan", Sensitivity.PRIVILEGED, "GET /dashboard/"),
    PermissionDefinition("profile.view_own", "Xem hồ sơ của mình", "Xem thông tin tài khoản và danh sách quyền của mình.", "Tài khoản", Sensitivity.STANDARD, "GET /auth/me/"),
    PermissionDefinition("profile.update_own", "Cập nhật hồ sơ của mình", "Cập nhật tên và email của mình.", "Tài khoản", Sensitivity.STANDARD, "PATCH /auth/me/"),
    PermissionDefinition("identity.users.view", "Xem tài khoản", "Xem danh sách và chi tiết tài khoản.", "Quản trị tài khoản", Sensitivity.PRIVILEGED, "GET /identity/users/, GET /identity/users/{id}/"),
    PermissionDefinition("identity.users.assign_role", "Gán vai trò", "Gán hoặc thay đổi Role theo policy; quyền quản trị nhạy cảm.", "Quản trị tài khoản", Sensitivity.ADMIN, "GET /identity/roles/, POST /identity/users/{id}/assign-role/"),
)

MINIMUM_SENSITIVITY = {
    "identity.users.assign_role": Sensitivity.ADMIN,
    "identity.users.view": Sensitivity.PRIVILEGED,
    "borrowings.view_all": Sensitivity.PRIVILEGED,
    "borrowings.approve": Sensitivity.PRIVILEGED,
    "borrowings.checkout": Sensitivity.PRIVILEGED,
    "borrowings.receive_return": Sensitivity.PRIVILEGED,
    "borrowings.cancel_any": Sensitivity.PRIVILEGED,
    "equipment.manage": Sensitivity.PRIVILEGED,
    "equipment.import": Sensitivity.PRIVILEGED,
    "equipment.export": Sensitivity.PRIVILEGED,
    "maintenance.view": Sensitivity.PRIVILEGED,
    "maintenance.manage": Sensitivity.PRIVILEGED,
    "maintenance.start": Sensitivity.PRIVILEGED,
    "maintenance.complete": Sensitivity.PRIVILEGED,
    "lab_bookings.view_all": Sensitivity.PRIVILEGED,
    "lab_bookings.review": Sensitivity.PRIVILEGED,
    "lab_bookings.cancel_any": Sensitivity.PRIVILEGED,
    "dashboard.view_all": Sensitivity.PRIVILEGED,
}


def find_catalog_issues(definitions=PERMISSION_CATALOG, referenced_codes=()):
    """Return deterministic source-level issues without importing Django or opening a DB."""
    codes = [item.code for item in definitions]
    duplicates = sorted({code for code in codes if codes.count(code) > 1})
    catalog = set(codes)
    references = set(referenced_codes)
    issues = []
    if duplicates:
        issues.append(("duplicate", tuple(duplicates)))
    missing = tuple(sorted(references - catalog))
    if missing:
        issues.append(("missing", missing))
    unused = tuple(sorted(catalog - references))
    if unused:
        issues.append(("unused", unused))
    unclassified = tuple(sorted(
        item.code for item in definitions
        if not isinstance(item.sensitivity, Sensitivity) or item.sensitivity == Sensitivity.UNCLASSIFIED
    ))
    if unclassified:
        issues.append(("unclassified", unclassified))
    misclassified = tuple(sorted(
        item.code for item in definitions
        if item.code in MINIMUM_SENSITIVITY and isinstance(item.sensitivity, Sensitivity)
        and list(Sensitivity).index(item.sensitivity) < list(Sensitivity).index(MINIMUM_SENSITIVITY[item.code])
    ))
    if misclassified:
        issues.append(("misclassified", misclassified))
    return tuple(issues)


PERMISSION_BY_CODE = {item.code: item for item in PERMISSION_CATALOG}

MEMBER_PERMISSION_CODES = frozenset({
    "profile.view_own", "profile.update_own", "dashboard.view_own",
    "equipment.view", "labs.view", "borrowings.view_own", "borrowings.create",
    "borrowings.cancel_own", "lab_bookings.view_own", "lab_bookings.create",
    "lab_bookings.update_own", "lab_bookings.cancel_own",
})


def sensitivity_for(code: str) -> Sensitivity:
    definition = PERMISSION_BY_CODE.get(code)
    return (
        definition.sensitivity
        if definition and isinstance(definition.sensitivity, Sensitivity)
        else Sensitivity.UNCLASSIFIED
    )
