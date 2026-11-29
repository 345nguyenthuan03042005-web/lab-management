
from django.urls import path

from apps.borrowings.api.v1.views import (
    BorrowingListCreateView,
    BorrowingDetailView,
    BorrowingApproveView,
    BorrowingCancelView,
    BorrowingCheckoutView,
    BorrowingReturnView,
    BorrowingReturnsView,
)

app_name = "borrowings-v1"

urlpatterns = [
    path("", BorrowingListCreateView.as_view(), name="list-create"),
    path("<int:pk>/", BorrowingDetailView.as_view(), name="detail"),
    path(
        "<int:pk>/approve/",
        BorrowingApproveView.as_view(),
        name="approve",
    ),
    path(
        "<int:pk>/cancel/",
        BorrowingCancelView.as_view(),
        name="cancel",
    ),
    path("<int:pk>/checkout/", BorrowingCheckoutView.as_view(), name="checkout"),
    path("<int:pk>/return/", BorrowingReturnView.as_view(), name="return"),
    path("<int:pk>/returns/", BorrowingReturnsView.as_view(), name="returns"),
]
