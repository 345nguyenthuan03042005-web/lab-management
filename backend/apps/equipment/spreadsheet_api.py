from django.db import IntegrityError, transaction
from django.http import HttpResponse
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.identity.rbac import HasLabPermission

from apps.laboratories.models import Lab
from .excel_io import build_xlsx, read_first_sheet
from .models import Equipment, EquipmentCategory


HEADERS = ["equipment_code", "equipment_name", "category_code", "lab_code", "status"]
MAX_ROWS = 5000


def xlsx_response(data, filename):
    response = HttpResponse(data, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


class EquipmentTemplateView(APIView):
    permission_classes = (HasLabPermission,)
    permission_codes = "equipment.manage"

    def get(self, request):
        rows = [HEADERS]
        instructions = [
            ["Hướng dẫn nhập danh sách thiết bị"],
            ["Điền dữ liệu ở trang 'Thiet bi'; không đổi tên hoặc thứ tự các cột."],
            ["equipment_code: mã duy nhất của thiết bị; bắt buộc."],
            ["equipment_name: tên thiết bị; bắt buộc."],
            ["category_code: mã danh mục đã được khai báo trong hệ thống; bắt buộc."],
            ["lab_code: mã phòng Lab đã được khai báo trong hệ thống; bắt buộc."],
            ["status: AVAILABLE, MAINTENANCE hoặc BROKEN; để trống sẽ mặc định AVAILABLE."],
            ["Không nhập thiết bị đang mượn (BORROWED); hãy tạo bản ghi qua quy trình mượn."],
            ["Tệp tối đa 5 MB và 5.000 dòng dữ liệu. Nếu một dòng lỗi, toàn bộ tệp sẽ không được nhập."],
            ["Mã danh mục hợp lệ: " + ", ".join(EquipmentCategory.objects.order_by("code").values_list("code", flat=True))],
            ["Mã phòng Lab hợp lệ: " + ", ".join(Lab.objects.order_by("code").values_list("code", flat=True))],
        ]
        return xlsx_response(build_xlsx([("Thiet bi", rows), ("Huong dan", instructions)]), "labspace_equipment_template.xlsx")


class EquipmentExportView(APIView):
    permission_classes = (HasLabPermission,)
    permission_codes = "equipment.export"

    def get(self, request):
        rows = [HEADERS]
        equipment = Equipment.objects.select_related("category", "lab").order_by("code")
        rows.extend([[item.code, item.name, item.category.code, item.lab.code, item.status] for item in equipment.iterator()])
        return xlsx_response(build_xlsx([("Thiet bi", rows)]), "labspace_equipment.xlsx")


class EquipmentImportView(APIView):
    permission_classes = (HasLabPermission,)
    permission_codes = "equipment.import"
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response({"error": {"message": "Hãy chọn tệp Excel cần nhập."}}, status=status.HTTP_400_BAD_REQUEST)
        if not upload.name.lower().endswith(".xlsx"):
            return Response({"error": {"message": "Chỉ hỗ trợ tệp .xlsx."}}, status=status.HTTP_400_BAD_REQUEST)
        try:
            rows = read_first_sheet(upload)
        except ValueError as error:
            return Response({"error": {"message": str(error)}}, status=status.HTTP_400_BAD_REQUEST)
        if not rows or [str(cell).strip().lower() for cell in rows[0]] != HEADERS:
            return Response({"error": {"message": "Tiêu đề hoặc thứ tự cột chưa đúng mẫu. Tải lại mẫu Excel để nhập."}}, status=status.HTTP_400_BAD_REQUEST)
        data_rows = rows[1:]
        if len(data_rows) > MAX_ROWS:
            return Response({"error": {"message": f"Tệp chỉ được có tối đa {MAX_ROWS:,} dòng dữ liệu."}}, status=status.HTTP_400_BAD_REQUEST)

        categories = {code.casefold(): pk for pk, code in EquipmentCategory.objects.values_list("id", "code")}
        labs = {code.casefold(): pk for pk, code in Lab.objects.values_list("id", "code")}
        known_codes = {code.casefold() for code in Equipment.objects.values_list("code", flat=True)}
        seen_codes = set()
        equipment_to_create = []
        errors = []
        allowed_status = {"AVAILABLE", "MAINTENANCE", "BROKEN"}

        for row_number, row in enumerate(data_rows, start=2):
            values = [str(value).strip() if value is not None else "" for value in row[:len(HEADERS)]]
            values.extend([""] * (len(HEADERS) - len(values)))
            if not any(values):
                continue
            code, name, category_code, lab_code, equipment_status = values
            equipment_status = equipment_status.upper() or Equipment.Status.AVAILABLE
            row_errors = []
            if any(str(value).strip() for value in row[len(HEADERS):]):
                row_errors.append("có dữ liệu ngoài 5 cột theo mẫu")
            if not code:
                row_errors.append("thiếu equipment_code")
            elif len(code) > 40:
                row_errors.append("equipment_code tối đa 40 ký tự")
            elif code.casefold() in known_codes or code.casefold() in seen_codes:
                row_errors.append(f"mã thiết bị {code} đã tồn tại hoặc bị lặp")
            if not name:
                row_errors.append("thiếu equipment_name")
            elif len(name) > 200:
                row_errors.append("equipment_name tối đa 200 ký tự")
            if category_code.casefold() not in categories:
                row_errors.append(f"category_code '{category_code}' không tồn tại")
            if lab_code.casefold() not in labs:
                row_errors.append(f"lab_code '{lab_code}' không tồn tại")
            if equipment_status not in allowed_status:
                row_errors.append("status chỉ nhận AVAILABLE, MAINTENANCE hoặc BROKEN")
            if row_errors:
                errors.append(f"Dòng {row_number}: " + "; ".join(row_errors))
                continue
            seen_codes.add(code.casefold())
            equipment_to_create.append(Equipment(
                code=code,
                name=name,
                category_id=categories[category_code.casefold()],
                lab_id=labs[lab_code.casefold()],
                status=equipment_status,
            ))

        if errors:
            return Response({"error": {"message": "Tệp có lỗi; chưa có dòng nào được nhập.", "rows": errors[:100], "total_errors": len(errors)}}, status=status.HTTP_400_BAD_REQUEST)
        if not equipment_to_create:
            return Response({"error": {"message": "Không tìm thấy dòng thiết bị nào để nhập."}}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                Equipment.objects.bulk_create(equipment_to_create, batch_size=500)
        except IntegrityError:
            return Response({"error": {"message": "Có mã thiết bị vừa được tạo ở một phiên khác. Tải lại danh sách rồi thử lại."}}, status=status.HTTP_409_CONFLICT)
        return Response({"created": len(equipment_to_create), "message": f"Đã nhập {len(equipment_to_create)} thiết bị."}, status=status.HTTP_201_CREATED)
