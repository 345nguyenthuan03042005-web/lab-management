
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.borrowings.models import Borrowing
from apps.equipment.models import Equipment, EquipmentCategory
from apps.laboratories.models import Lab

User = get_user_model()


class BorrowingAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="student_test",
            password="TestPassword_2026!",
        )
        cls.staff = User.objects.create_user(
            username="staff_test",
            password="TestPassword_2026!",
            is_staff=True,
        )
        cls.lab = Lab.objects.create(
            code="LAB-TEST",
            name="Phòng Lab kiểm thử",
            capacity=10,
        )
        cls.category = EquipmentCategory.objects.create(
            code="CAT-TEST",
            name="Thiết bị kiểm thử",
        )
        cls.equipment = Equipment.objects.create(
            code="EQ-TEST-001",
            name="Máy đo kiểm thử",
            category=cls.category,
            lab=cls.lab,
            status="AVAILABLE",
        )

    def setUp(self):
        self.client = APIClient()

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.get("/api/v1/borrowings/")
        self.assertEqual(response.status_code, 401)

    def test_user_can_create_borrowing(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/api/v1/borrowings/",
            {
                "equipment_id": self.equipment.pk,
                "borrow_date": "2026-10-10",
                "due_date": "2026-10-12",
                "purpose": "Thực hành môn học",
                "notes": "Kiểm thử API",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            Borrowing.objects.get().status,
            Borrowing.Status.PENDING,
        )

    def test_user_cannot_view_another_users_borrowing(self):
        borrowing = Borrowing.objects.create(
            code="BM-TEST-0001",
            borrower=self.user,
            equipment=self.equipment,
            borrow_date=date(2026, 10, 10),
            due_date=date(2026, 10, 12),
            purpose="Kiểm thử quyền truy cập",
            status=Borrowing.Status.PENDING,
        )

        another_user = User.objects.create_user(
            username="another_test",
            password="TestPassword_2026!",
        )
        self.client.force_authenticate(user=another_user)

        response = self.client.get(
            f"/api/v1/borrowings/{borrowing.pk}/"
        )
        self.assertEqual(response.status_code, 403)

    def test_staff_can_approve_pending_borrowing(self):
        borrowing = Borrowing.objects.create(
            code="BM-TEST-0002",
            borrower=self.user,
            equipment=self.equipment,
            borrow_date=date(2026, 10, 10),
            due_date=date(2026, 10, 12),
            purpose="Kiểm thử duyệt phiếu",
            status=Borrowing.Status.PENDING,
        )

        self.client.force_authenticate(user=self.staff)
        response = self.client.post(
            f"/api/v1/borrowings/{borrowing.pk}/approve/"
        )

        self.assertEqual(response.status_code, 200)
        borrowing.refresh_from_db()
        self.assertEqual(borrowing.status, Borrowing.Status.APPROVED)
        self.assertEqual(borrowing.approved_by, self.staff)

    def test_user_can_cancel_own_pending_borrowing(self):
        borrowing = Borrowing.objects.create(
            code="BM-TEST-0003",
            borrower=self.user,
            equipment=self.equipment,
            borrow_date=date(2026, 10, 10),
            due_date=date(2026, 10, 12),
            purpose="Kiểm thử hủy phiếu",
            status=Borrowing.Status.PENDING,
        )

        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            f"/api/v1/borrowings/{borrowing.pk}/cancel/"
        )

        self.assertEqual(response.status_code, 200)
        borrowing.refresh_from_db()
        self.assertEqual(borrowing.status, Borrowing.Status.CANCELLED)
