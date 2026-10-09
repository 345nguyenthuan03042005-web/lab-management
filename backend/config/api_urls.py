from django.urls import include, path
from apps.borrowings.api.v1.dashboard import DashboardView
from apps.identity.views import CurrentUserView

urlpatterns = [
    path("borrowings/", include("apps.borrowings.urls")),
    path("equipment/", include("apps.equipment.urls")),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("auth/me/", CurrentUserView.as_view(), name="current-user"),
]
