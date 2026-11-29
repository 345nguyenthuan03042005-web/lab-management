from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from apps.identity.rbac import HasLabPermission
from .models import Equipment
from .serializers import EquipmentSerializer


class EquipmentListView(ListAPIView):
    serializer_class = EquipmentSerializer
    permission_classes = (IsAuthenticated, HasLabPermission)
    permission_codes = "equipment.view"
    queryset = Equipment.objects.select_related("category", "lab").order_by("name")
    search_fields = ("code", "name", "category__name", "lab__name")
    filterset_fields = ("status", "category", "lab")
