
from rest_framework import generics, status
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.borrowings.application.dto import CreateBorrowingDTO
from apps.borrowings.application.commands import (
    create_borrowing,
    approve_borrowing,
    cancel_borrowing,
)
from apps.borrowings.application.queries import (
    get_borrowing,
    list_borrowings,
)
from apps.borrowings.api.v1.serializers import (
    BorrowingSerializer,
    CreateBorrowingSerializer,
)
from apps.borrowings.api.v1.filters import BorrowingFilter
from apps.borrowings.domain.exceptions import (
    BorrowingDomainError,
    BorrowingNotFoundError,
    EquipmentUnavailableError,
    InvalidBorrowingDateError,
    InvalidBorrowingStateError,
    PermissionDeniedError,
)


def raise_api_error(exc):
    if isinstance(exc, (BorrowingNotFoundError,)):
        from rest_framework.exceptions import NotFound
        raise NotFound(str(exc))

    if isinstance(exc, PermissionDeniedError):
        raise PermissionDenied(str(exc))

    if isinstance(
        exc,
        (
            EquipmentUnavailableError,
            InvalidBorrowingDateError,
            InvalidBorrowingStateError,
        ),
    ):
        raise ValidationError({"detail": str(exc)})

    raise APIException(str(exc))


class BorrowingListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BorrowingSerializer
    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]
    filterset_class = BorrowingFilter
    search_fields = [
        "code",
        "equipment__name",
        "equipment__code",
        "purpose",
    ]
    ordering_fields = [
        "requested_at",
        "borrow_date",
        "due_date",
        "status",
    ]
    ordering = ["-requested_at"]

    def get_queryset(self):
        return list_borrowings.execute(self.request.user)

    def create(self, request, *args, **kwargs):
        input_serializer = CreateBorrowingSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        dto = CreateBorrowingDTO(
            borrower_id=request.user.pk,
            equipment_id=data["equipment_id"],
            borrow_date=data["borrow_date"],
            due_date=data["due_date"],
            purpose=data["purpose"],
            notes=data.get("notes", ""),
        )

        try:
            borrowing = create_borrowing.execute(dto)
        except BorrowingDomainError as exc:
            raise_api_error(exc)

        output = BorrowingSerializer(
            borrowing,
            context={"request": request},
        )
        return Response(output.data, status=status.HTTP_201_CREATED)


class BorrowingDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            borrowing = get_borrowing.execute(pk, request.user)
        except BorrowingDomainError as exc:
            raise_api_error(exc)

        return Response(
            BorrowingSerializer(borrowing, context={"request": request}).data
        )


class BorrowingApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not (request.user.is_staff or request.user.is_superuser):
            raise PermissionDenied("Chỉ nhân viên quản lý mới được duyệt phiếu.")

        try:
            borrowing = approve_borrowing.execute(
                borrowing_id=pk,
                approver_id=request.user.pk,
            )
        except BorrowingDomainError as exc:
            raise_api_error(exc)

        return Response(BorrowingSerializer(borrowing).data)


class BorrowingCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            borrowing = cancel_borrowing.execute(
                borrowing_id=pk,
                current_user_id=request.user.pk,
                is_staff=request.user.is_staff or request.user.is_superuser,
            )
        except BorrowingDomainError as exc:
            raise_api_error(exc)

        return Response(BorrowingSerializer(borrowing).data)
