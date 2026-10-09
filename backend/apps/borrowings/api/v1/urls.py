
from django.urls import path

from apps.borrowings.api.v1.views import (
    BorrowingListCreateView,
    BorrowingDetailView,
    BorrowingApproveView,
    BorrowingCancelView,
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
]
