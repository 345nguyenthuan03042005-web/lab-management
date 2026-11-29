
from rest_framework import generics, status
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.borrowings.application.dto import CreateBorrowingDTO, CreateBorrowingItemDTO
from apps.borrowings.application.commands import (
    create_borrowing,
    approve_borrowing,
    cancel_borrowing,
    checkout_borrowing,
    return_borrowing,
)
from apps.borrowings.application.queries import (
    get_borrowing,
)
from apps.borrowings.api.v1.serializers import (
    BorrowingSerializer,
    CreateBorrowingSerializer,
    ReturnBorrowingSerializer,
    ReturnItemsSerializer,
)
from apps.borrowings.api.v1.filters import BorrowingFilter
from apps.borrowings.domain.exceptions import (
    BorrowingDomainError,
    BorrowingNotFoundError,
    EquipmentUnavailableError,
    InvalidBorrowingDateError,
    InvalidBorrowingStateError,
    LostEquipmentNotReturnableError,
    PermissionDeniedError,
)
from apps.identity.rbac import HasLabPermission, has_lab_permission
from apps.borrowings.infrastructure.repositories import BorrowingRepository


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
            LostEquipmentNotReturnableError,
        ),
    ):
        raise ValidationError({"detail": str(exc)})

    raise APIException(str(exc))


class BorrowingListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, HasLabPermission]
    permission_map = {"GET": ("borrowings.view_own", "borrowings.view_all"), "POST": "borrowings.create"}
    serializer_class = BorrowingSerializer
    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]
    filterset_class = BorrowingFilter
    search_fields = [
        "code",
        "borrower__lab_profile__full_name",
        "borrower__first_name",
        "borrower__last_name",
        "equipment__name",
        "equipment__code",
        "items__equipment__name",
        "items__equipment__code",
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
        queryset = BorrowingRepository.get_queryset()
        if not has_lab_permission(self.request.user, "borrowings.view_all"):
            queryset = queryset.filter(borrower=self.request.user)
        return queryset.distinct()

    def create(self, request, *args, **kwargs):
        input_serializer = CreateBorrowingSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        dto = CreateBorrowingDTO(
            borrower_id=request.user.pk,
            items=tuple(
                CreateBorrowingItemDTO(
                    equipment_id=item["equipment_id"],
                    notes=item.get("notes", ""),
                )
                for item in data["items"]
            ),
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
    permission_classes = [IsAuthenticated, HasLabPermission]
    permission_codes = ("borrowings.view_own", "borrowings.view_all")

    def get(self, request, pk):
        try:
            borrowing = get_borrowing.execute(pk, request.user)
        except BorrowingDomainError as exc:
            raise_api_error(exc)

        return Response(
            BorrowingSerializer(borrowing, context={"request": request}).data
        )


class BorrowingApproveView(APIView):
    permission_classes = [IsAuthenticated, HasLabPermission]
    permission_codes = "borrowings.approve"

    def post(self, request, pk):
        try:
            borrowing = approve_borrowing.execute(
                borrowing_id=pk,
                approver_id=request.user.pk,
            )
        except BorrowingDomainError as exc:
            raise_api_error(exc)

        return Response(BorrowingSerializer(borrowing).data)


class BorrowingCancelView(APIView):
    permission_classes = [IsAuthenticated, HasLabPermission]
    permission_codes = ("borrowings.cancel_own", "borrowings.cancel_any")

    def post(self, request, pk):
        try:
            borrowing = cancel_borrowing.execute(
                borrowing_id=pk,
                current_user_id=request.user.pk,
                is_staff=has_lab_permission(request.user, "borrowings.cancel_any"),
            )
        except BorrowingDomainError as exc:
            raise_api_error(exc)

        return Response(BorrowingSerializer(borrowing).data)


class BorrowingCheckoutView(APIView):
    permission_classes = [IsAuthenticated, HasLabPermission]
    permission_codes = "borrowings.checkout"

    def post(self, request, pk):
        try:
            borrowing = checkout_borrowing.execute(pk, request.user.pk)
        except BorrowingDomainError as exc:
            raise_api_error(exc)
        return Response(BorrowingSerializer(borrowing).data)


class BorrowingReturnView(APIView):
    permission_classes = [IsAuthenticated, HasLabPermission]
    permission_codes = "borrowings.receive_return"

    def post(self, request, pk):
        input_serializer = ReturnBorrowingSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        try:
            borrowing = return_borrowing.execute(
                pk, request.user.pk,
                input_serializer.validated_data["condition"],
                input_serializer.validated_data["notes"],
            )
        except BorrowingDomainError as exc:
            raise_api_error(exc)
        return Response(BorrowingSerializer(borrowing).data)


class BorrowingReturnsView(APIView):
    permission_classes = [IsAuthenticated, HasLabPermission]
    permission_codes = "borrowings.receive_return"

    def post(self, request, pk):
        input_serializer = ReturnItemsSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            borrowing = return_borrowing.execute_items(
                borrowing_id=pk,
                staff_id=request.user.pk,
                items=data["items"],
                receipt_notes=data.get("notes", ""),
            )
        except BorrowingDomainError as exc:
            raise_api_error(exc)
        return Response(BorrowingSerializer(borrowing).data)
