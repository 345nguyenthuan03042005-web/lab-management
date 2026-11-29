from datetime import timedelta
from secrets import token_urlsafe
from uuid import NAMESPACE_URL, uuid5

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.borrowings.models import Borrowing, BorrowingItem, ReturnItem, ReturnReceipt
from apps.equipment.models import Equipment, EquipmentCategory, EquipmentCondition, MaintenanceRecord
from apps.identity.models import Permission, Role, RolePermission, UserProfile
from apps.identity.permission_catalog import MEMBER_PERMISSION_CODES, PERMISSION_BY_CODE
from apps.laboratories.models import Lab, LabBooking


SAMPLE_USERNAME = "nguyen.minh.an"
SAMPLE_EMAIL = "nguyen.minh.an@labspace.example"
SAMPLE_ROLE = "Thành viên thực hành"
SAMPLE_MEMBER_NAME = "Nguyễn Minh An"
SAMPLE_BORROWERS = (
    ("tran.ngoc.mai", "Trần Ngọc Mai"),
    ("le.hoang.nam", "Lê Hoàng Nam"),
    ("pham.thu.ha", "Phạm Thu Hà"),
)


def rename_sample_row(queryset, field, legacy_value, value):
    row = queryset.select_for_update().filter(**{field: legacy_value}).first()
    if row is not None:
        if queryset.filter(**{field: value}).exclude(pk=row.pk).exists():
            raise CommandError(f"Cannot rename sample {field}: {value} already exists.")
        setattr(row, field, value)
        row.save(update_fields=[field])
    return row


def get_sample_reference(model, code, **defaults):
    legacy_code = "DEMO-" + code.split("-", 1)[1]
    row = rename_sample_row(model.objects.all(), "code", legacy_code, code)
    if row is not None:
        return row
    return model.objects.get_or_create(code=code, defaults=defaults)[0]


def get_sample_user():
    users = get_user_model().objects
    legacy_user = users.select_for_update().filter(username="demo_labspace").first()
    if legacy_user is not None:
        if legacy_user.email != "demo@labspace.example" or not UserProfile.objects.filter(
            user=legacy_user, role__name="Thành viên demo LabSpace"
        ).exists():
            raise CommandError("The previous sample username belongs to an existing account.")
        if users.filter(username=SAMPLE_USERNAME).exists() or users.filter(email=SAMPLE_EMAIL).exists():
            raise CommandError(f"Username or email for {SAMPLE_USERNAME} is already in use.")
        role = legacy_user.lab_profile.role
        rename_sample_row(Role.objects.all(), "name", role.name, SAMPLE_ROLE)
        legacy_user.username = SAMPLE_USERNAME
        legacy_user.email = SAMPLE_EMAIL
        legacy_user.save(update_fields=["username", "email"])
        return legacy_user, None

    user = users.select_for_update().filter(username=SAMPLE_USERNAME).first()
    if user is not None:
        if user.email != SAMPLE_EMAIL or not UserProfile.objects.filter(
            user=user, role__name=SAMPLE_ROLE
        ).exists():
            raise CommandError(f"Username {SAMPLE_USERNAME} is already in use.")
        return user, None

    role, created = Role.objects.get_or_create(name=SAMPLE_ROLE)
    if not created:
        raise CommandError("The sample member role is already in use.")
    password = token_urlsafe(18)
    user = users.create_user(
        username=SAMPLE_USERNAME, email=SAMPLE_EMAIL, password=password, first_name=SAMPLE_MEMBER_NAME
    )
    UserProfile.objects.create(
        user=user, role=role, full_name=SAMPLE_MEMBER_NAME, user_type=UserProfile.UserType.STUDENT
    )
    for code in sorted(MEMBER_PERMISSION_CODES):
        definition = PERMISSION_BY_CODE[code]
        permission, _ = Permission.objects.get_or_create(
            code=code,
            defaults={
                "name": definition.name, "description": definition.description, "module": definition.module,
            },
        )
        RolePermission.objects.create(role=role, permission=permission)
    return user, password


def get_sample_borrowers(demo_user):
    profile = demo_user.lab_profile
    if profile.full_name == "Thành viên demo":
        profile.full_name = SAMPLE_MEMBER_NAME
        profile.save(update_fields=["full_name", "updated_at"])
    if demo_user.first_name == "Thành viên demo" and not demo_user.last_name:
        demo_user.first_name = SAMPLE_MEMBER_NAME
        demo_user.save(update_fields=["first_name"])

    borrowers = [demo_user]
    for username, full_name in SAMPLE_BORROWERS:
        email = f"{username}@labspace.example"
        borrower, created = get_user_model().objects.get_or_create(
            username=username,
            defaults={"email": email, "first_name": full_name, "is_active": False},
        )
        if created:
            borrower.set_unusable_password()
            borrower.save(update_fields=["password"])
        elif borrower.email != email or borrower.is_active or borrower.has_usable_password():
            raise CommandError(f"Username {username} is already in use.")
        UserProfile.objects.get_or_create(
            user=borrower,
            defaults={"role": profile.role, "full_name": full_name, "user_type": UserProfile.UserType.STUDENT},
        )
        borrowers.append(borrower)
    return borrowers


class Command(BaseCommand):
    help = "Nạp dữ liệu mẫu LabSpace vào database đang cấu hình."
    requires_migrations_checks = True

    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate(now)
        with transaction.atomic():
            user, password = get_sample_user()
            borrowers = get_sample_borrowers(user)
            computing = get_sample_reference(
                Lab, "LAB-A101", name="Phòng thực hành lập trình", capacity=30, status=Lab.Status.ACTIVE,
            )
            electronics = get_sample_reference(
                Lab, "LAB-B105", name="Phòng thực hành điện tử", capacity=20, status=Lab.Status.ACTIVE,
            )
            network = get_sample_reference(
                Lab, "LAB-C202", name="Phòng thực hành mạng", capacity=24, status=Lab.Status.ACTIVE,
            )
            environment = get_sample_reference(
                Lab, "LAB-D103", name="Phòng phân tích môi trường", capacity=16, status=Lab.Status.ACTIVE,
            )
            multimedia = get_sample_reference(
                Lab, "LAB-E301", name="Phòng thực hành đa phương tiện", capacity=18, status=Lab.Status.ACTIVE,
            )
            computers = get_sample_reference(EquipmentCategory, "LT-MT", name="Máy tính và phụ kiện")
            instruments = get_sample_reference(EquipmentCategory, "LT-DO", name="Thiết bị đo điện tử")
            network_devices = get_sample_reference(EquipmentCategory, "LT-MANG", name="Thiết bị mạng")
            multimedia_devices = get_sample_reference(EquipmentCategory, "LT-AV", name="Thiết bị nghe nhìn")
            good = EquipmentCondition.objects.get(code=EquipmentCondition.Code.GOOD)
            damaged = EquipmentCondition.objects.get(code=EquipmentCondition.Code.DAMAGED)
            catalog = (
                ("TB-PC-01", "Máy tính thực hành số 01", computing, computers, Equipment.Status.AVAILABLE),
                ("TB-PC-02", "Máy tính thực hành số 02", computing, computers, Equipment.Status.AVAILABLE),
                ("TB-KB-01", "Bộ bàn phím và chuột USB", computing, computers, Equipment.Status.AVAILABLE),
                ("TB-DMM-01", "Đồng hồ vạn năng", electronics, instruments, Equipment.Status.BORROWED),
                ("TB-OSC-01", "Máy hiện sóng", electronics, instruments, Equipment.Status.AVAILABLE),
                ("TB-PC-03", "Máy tính thực hành số 03", computing, computers, Equipment.Status.AVAILABLE),
                ("TB-PSU-01", "Nguồn DC để bàn", electronics, instruments, Equipment.Status.AVAILABLE),
                ("TB-SW-01", "Switch 24 cổng", network, network_devices, Equipment.Status.AVAILABLE),
                ("TB-RT-01", "Router thực hành", network, network_devices, Equipment.Status.BORROWED),
                ("TB-AP-01", "Điểm truy cập Wi-Fi", network, network_devices, Equipment.Status.AVAILABLE),
                ("TB-PH-01", "Máy đo pH cầm tay", environment, instruments, Equipment.Status.AVAILABLE),
                ("TB-EC-01", "Máy đo độ dẫn điện", environment, instruments, Equipment.Status.MAINTENANCE),
                ("TB-TEMP-01", "Bộ ghi nhiệt độ", environment, instruments, Equipment.Status.BROKEN),
                ("TB-PJ-01", "Máy chiếu", multimedia, multimedia_devices, Equipment.Status.AVAILABLE),
                ("TB-CAM-01", "Máy quay thực hành", multimedia, multimedia_devices, Equipment.Status.AVAILABLE),
            )
            equipment = {}
            for code, name, lab, category, status in catalog:
                equipment[code] = get_sample_reference(
                    Equipment, code, name=name, lab=lab, category=category, status=status,
                    physical_condition=damaged if status == Equipment.Status.BROKEN else good,
                )

            for sample_index, (legacy_code, device_code, status, start_offset, due_offset, purpose) in enumerate((
                ("DEMO-MUON-01", "TB-PC-01", Borrowing.Status.PENDING, 0, 3, "Thực hành theo nhóm"),
                ("DEMO-MUON-02", "TB-DMM-01", Borrowing.Status.BORROWED, 0, 3, "Thực hành theo nhóm"),
                ("DEMO-MUON-03", "TB-SW-01", Borrowing.Status.PENDING, 2, 5, "Thực hành chia VLAN"),
                ("DEMO-MUON-04", "TB-PH-01", Borrowing.Status.APPROVED, 1, 4, "Đo pH mẫu nước"),
                ("DEMO-MUON-05", "TB-RT-01", Borrowing.Status.OVERDUE, -8, -2, "Thực hành định tuyến"),
                ("DEMO-MUON-06", "TB-TEMP-01", Borrowing.Status.RETURNED, -12, -8, "Theo dõi nhiệt độ mẫu"),
                ("DEMO-MUON-07", "TB-PSU-01", Borrowing.Status.RETURNED, -45, -41, "Đo đặc tính mạch điện"),
                ("DEMO-MUON-08", "TB-PJ-01", Borrowing.Status.CANCELLED, -3, 0, "Báo cáo đồ án"),
            )):
                device = equipment[device_code]
                borrower = borrowers[sample_index % len(borrowers)]
                code = f"BM-{uuid5(NAMESPACE_URL, f'labspace:{legacy_code}').hex[:12].upper()}"
                legacy_borrowing = Borrowing.objects.filter(
                    code=legacy_code, borrower=user, equipment=device,
                ).first()
                if legacy_borrowing:
                    legacy_borrowing.code = code
                    legacy_borrowing.borrower = borrower
                    legacy_borrowing.save(update_fields=["code", "borrower"])
                    continue
                checked_out = status in {Borrowing.Status.BORROWED, Borrowing.Status.OVERDUE, Borrowing.Status.RETURNED}
                checked_out_at = now + timedelta(days=start_offset) if checked_out else None
                received_at = now + timedelta(days=due_offset) if status == Borrowing.Status.RETURNED else None
                return_condition = Borrowing.ReturnCondition.DAMAGED if device_code == "TB-TEMP-01" else Borrowing.ReturnCondition.GOOD
                borrowing, created = Borrowing.objects.get_or_create(
                    code=code,
                    defaults={
                        "borrower": borrower, "equipment": device, "status": status,
                        "requested_at": now + timedelta(days=min(start_offset, 0)),
                        "borrow_date": today + timedelta(days=start_offset),
                        "due_date": today + timedelta(days=due_offset),
                        "purpose": purpose, "checked_out_at": checked_out_at,
                        "returned_at": timezone.localdate(received_at) if received_at else None,
                        "return_condition": return_condition if received_at else "",
                    },
                )
                if created:
                    item = BorrowingItem.objects.create(
                        borrowing=borrowing, equipment=device,
                        condition_at_checkout=good if checked_out_at else None,
                    )
                    if received_at:
                        receipt = ReturnReceipt.objects.create(borrowing=borrowing, received_at=received_at)
                        ReturnItem.objects.create(
                            borrowing=borrowing, receipt=receipt, borrowing_item=item,
                            condition=damaged if return_condition == Borrowing.ReturnCondition.DAMAGED else good,
                        )

            for lab, title, purpose, offset, attendees, status in (
                (computing, "Thực hành lập trình", "Thực hành Python theo nhóm", 2, 12, LabBooking.Status.PENDING),
                (network, "Thực hành mạng", "Cấu hình VLAN và định tuyến", 3, 16, LabBooking.Status.PENDING),
                (environment, "Phân tích mẫu nước", "Đo pH và độ dẫn điện", 4, 10, LabBooking.Status.PENDING),
                (multimedia, "Quay báo cáo đồ án", "Ghi hình phần trình bày", 5, 8, LabBooking.Status.APPROVED),
                (electronics, "Kiểm tra mạch số", "Đo tín hiệu bằng máy hiện sóng", 6, 14, LabBooking.Status.PENDING),
            ):
                bookings = LabBooking.objects.filter(requester=user)
                if rename_sample_row(bookings, "title", f"[DEMO] {title}", title) is None:
                    start = now + timedelta(days=offset)
                    bookings.get_or_create(
                        requester=user, title=title,
                        defaults={
                            "lab": lab, "purpose": purpose, "start_at": start, "status": status,
                            "end_at": start + timedelta(hours=2), "attendees": attendees,
                        },
                    )
            for device_code, kind, description, offset, status in (
                ("TB-OSC-01", MaintenanceRecord.Kind.CALIBRATION, "Hiệu chuẩn định kỳ máy hiện sóng", 7, MaintenanceRecord.Status.SCHEDULED),
                ("TB-EC-01", MaintenanceRecord.Kind.CALIBRATION, "Hiệu chuẩn máy đo độ dẫn điện", 0, MaintenanceRecord.Status.IN_PROGRESS),
                ("TB-PJ-01", MaintenanceRecord.Kind.MAINTENANCE, "Vệ sinh bộ lọc máy chiếu", 5, MaintenanceRecord.Status.SCHEDULED),
                ("TB-TEMP-01", MaintenanceRecord.Kind.MAINTENANCE, "Kiểm tra đầu dò nhiệt độ hỏng", 3, MaintenanceRecord.Status.SCHEDULED),
            ):
                device = equipment[device_code]
                records = MaintenanceRecord.objects.filter(equipment=device, kind=kind, created_by=user)
                if rename_sample_row(records, "description", f"[DEMO] {description}", description) is None:
                    records.get_or_create(
                        equipment=device, kind=kind, description=description, created_by=user,
                        defaults={"scheduled_for": today + timedelta(days=offset), "status": status},
                    )

        self.stdout.write(self.style.SUCCESS("LabSpace sample data is ready."))
        if password:
            self.stdout.write(f"Sample username: {SAMPLE_USERNAME}\nSample password: {password}")
        else:
            self.stdout.write(f"Sample username: {SAMPLE_USERNAME}")
