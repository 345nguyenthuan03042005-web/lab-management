
from django.urls import include, path

app_name = "borrowings"

urlpatterns = [
    path("", include("apps.borrowings.api.v1.urls")),
]
