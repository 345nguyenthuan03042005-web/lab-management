from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from apps.identity.rbac import HasLabPermission
from rest_framework import serializers

from .booking_api import LabBookingViewSet
from .models import Lab


class LabSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lab
        fields = ("id", "code", "name", "capacity")


class LabListView(ListAPIView):
    serializer_class = LabSerializer
    permission_classes = (IsAuthenticated, HasLabPermission)
    permission_codes = "labs.view"
    queryset = Lab.objects.exclude(status__in=Lab.BOOKING_BLOCKED_STATUSES).order_by("name")


router = DefaultRouter()
router.register("bookings", LabBookingViewSet, basename="lab-booking")
urlpatterns = [path("", LabListView.as_view(), name="lab-list"), *router.urls]
