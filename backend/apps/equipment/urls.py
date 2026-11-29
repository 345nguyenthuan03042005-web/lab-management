from django.urls import path
from rest_framework.routers import DefaultRouter
from .maintenance_api import MaintenanceViewSet
from .spreadsheet_api import EquipmentExportView, EquipmentImportView, EquipmentTemplateView
from .views import EquipmentListView

router = DefaultRouter()
router.register("maintenance", MaintenanceViewSet, basename="maintenance")
urlpatterns = [
    path("", EquipmentListView.as_view(), name="equipment-list"),
    path("import/template/", EquipmentTemplateView.as_view(), name="equipment-import-template"),
    path("import/", EquipmentImportView.as_view(), name="equipment-import"),
    path("export/", EquipmentExportView.as_view(), name="equipment-export"),
    *router.urls,
]
