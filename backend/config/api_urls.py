from django.urls import include, path
from apps.borrowings.api.v1.dashboard import DashboardView
from apps.identity.views import AdminUserDetailView, AdminUserListView, AssignRoleView, CurrentUserView, EmailChangeConfirmView, EmailChangeView, PasswordResetConfirmView, PasswordResetRequestView, RegistrationVerifyView, RegistrationView, RoleListView

urlpatterns = [
    path("borrowings/", include("apps.borrowings.urls")),
    path("equipment/", include("apps.equipment.urls")),
    path("labs/", include("apps.laboratories.urls")),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("auth/me/", CurrentUserView.as_view(), name="current-user"),
    path("auth/me/email/", EmailChangeView.as_view(), name="email-change"),
    path("auth/me/email/confirm/", EmailChangeConfirmView.as_view(), name="email-change-confirm"),
    path("auth/register/", RegistrationView.as_view(), name="register"),
    path("auth/register/verify/", RegistrationVerifyView.as_view(), name="register-verify"),
    path("auth/password-reset/", PasswordResetRequestView.as_view(), name="password-reset"),
    path("auth/password-reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    path("identity/users/", AdminUserListView.as_view(), name="identity-users"),
    path("identity/roles/", RoleListView.as_view(), name="identity-roles"),
    path("identity/users/<int:user_id>/", AdminUserDetailView.as_view(), name="identity-user-detail"),
    path("identity/users/<int:user_id>/assign-role/", AssignRoleView.as_view(), name="identity-user-assign-role"),
]
