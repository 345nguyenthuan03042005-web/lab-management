from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.borrowings.api.v1.serializers import BorrowingSerializer
from apps.borrowings.models import Borrowing
from apps.equipment.models import Equipment


class DashboardView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        records = Borrowing.objects.all()
        if not (request.user.is_staff or request.user.is_superuser):
            records = records.filter(borrower=request.user)

        counts = {row["status"]: row["total"] for row in records.values("status").annotate(total=Count("id"))}
        now = timezone.now()
        month_start = (now.replace(day=1) - timedelta(days=155)).replace(day=1)
        monthly = list(
            records.filter(requested_at__gte=month_start)
            .annotate(month=TruncMonth("requested_at"))
            .values("month")
            .annotate(total=Count("id"))
            .order_by("month")
        )
        recent = records.select_related("borrower", "equipment", "approved_by").order_by("-requested_at")[:6]
        equipment = Equipment.objects.all()
        return Response({
            "stats": {
                "requests": sum(counts.values()),
                "pending": counts.get(Borrowing.Status.PENDING, 0),
                "active": counts.get(Borrowing.Status.APPROVED, 0) + counts.get(Borrowing.Status.BORROWED, 0),
                "overdue": counts.get(Borrowing.Status.OVERDUE, 0),
                "equipment": equipment.count(),
                "available_equipment": equipment.filter(status=Equipment.Status.AVAILABLE).count(),
            },
            "status_distribution": [{"status": status, "total": total} for status, total in counts.items()],
            "monthly_requests": [{"month": row["month"].date().isoformat(), "total": row["total"]} for row in monthly],
            "recent_borrowings": BorrowingSerializer(recent, many=True, context={"request": request}).data,
        })
