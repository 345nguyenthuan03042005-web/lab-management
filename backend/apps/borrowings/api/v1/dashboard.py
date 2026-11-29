from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.identity.rbac import HasLabPermission, has_lab_permission

from apps.borrowings.api.v1.filters import overdue_borrowings
from apps.borrowings.api.v1.serializers import BorrowingSerializer
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing
from apps.equipment.models import Equipment


class DashboardView(APIView):
    permission_classes = (HasLabPermission,)
    permission_codes = ("dashboard.view_own", "dashboard.view_all")

    def get(self, request):
        records = Borrowing.objects.all()
        if not has_lab_permission(request.user, "dashboard.view_all"):
            records = records.filter(borrower=request.user)

        counts = {row["status"]: row["total"] for row in records.values("status").annotate(total=Count("id"))}
        today = timezone.localdate()
        overdue_borrowed = records.filter(
            status=Borrowing.Status.BORROWED,
            due_date__lt=today,
        ).count()
        if overdue_borrowed:
            counts[Borrowing.Status.BORROWED] -= overdue_borrowed
            counts[Borrowing.Status.OVERDUE] = counts.get(Borrowing.Status.OVERDUE, 0) + overdue_borrowed
        overdue_total = records.filter(overdue_borrowings(today)).count()
        now = timezone.now()
        month_start = (now.replace(day=1) - timedelta(days=155)).replace(day=1)
        monthly = list(
            records.filter(requested_at__gte=month_start)
            .annotate(month=TruncMonth("requested_at"))
            .values("month")
            .annotate(total=Count("id"))
            .order_by("month")
        )
        recent = BorrowingRepository.get_queryset().order_by("-requested_at")
        if not has_lab_permission(request.user, "borrowings.view_all"):
            recent = recent.filter(borrower=request.user)
        recent = recent[:6]
        equipment = Equipment.objects.all()
        return Response({
            "stats": {
                "requests": sum(counts.values()),
                "pending": counts.get(Borrowing.Status.PENDING, 0),
                "active": (
                    counts.get(Borrowing.Status.APPROVED, 0)
                    + counts.get(Borrowing.Status.BORROWED, 0)
                    + counts.get(Borrowing.Status.OVERDUE, 0)
                    + counts.get(Borrowing.Status.PARTIALLY_RETURNED, 0)
                ),
                "overdue": overdue_total,
                "equipment": equipment.count(),
                "available_equipment": equipment.filter(status=Equipment.Status.AVAILABLE).count(),
            },
            "status_distribution": [{"status": status, "total": total} for status, total in counts.items()],
            "monthly_requests": [{"month": row["month"].date().isoformat(), "total": row["total"]} for row in monthly],
            "recent_borrowings": BorrowingSerializer(recent, many=True, context={"request": request}).data,
        })
