
from rest_framework import serializers

from apps.borrowings.models import Borrowing


class BorrowingSerializer(serializers.ModelSerializer):
    borrower_username = serializers.CharField(
        source="borrower.get_username",
        read_only=True,
    )
    equipment_name = serializers.CharField(
        source="equipment.name",
        read_only=True,
    )
    equipment_code = serializers.CharField(
        source="equipment.code",
        read_only=True,
    )
    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )
    approved_by_username = serializers.SerializerMethodField()

    class Meta:
        model = Borrowing
        fields = [
            "id",
            "code",
            "borrower",
            "borrower_username",
            "equipment",
            "equipment_name",
            "equipment_code",
            "borrow_date",
            "due_date",
            "returned_at",
            "status",
            "status_display",
            "purpose",
            "notes",
            "approved_by",
            "approved_by_username",
            "requested_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "code",
            "borrower",
            "borrower_username",
            "equipment_name",
            "equipment_code",
            "status",
            "status_display",
            "approved_by",
            "approved_by_username",
            "returned_at",
            "requested_at",
            "created_at",
            "updated_at",
        ]

    def get_approved_by_username(self, obj):
        if obj.approved_by_id is None:
            return None
        return obj.approved_by.get_username()


class CreateBorrowingSerializer(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    borrow_date = serializers.DateField()
    due_date = serializers.DateField()
    purpose = serializers.CharField(max_length=255)
    notes = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):
        if attrs["due_date"] < attrs["borrow_date"]:
            raise serializers.ValidationError({
                "due_date": "Ngày trả không được trước ngày mượn."
            })

        if not attrs["purpose"].strip():
            raise serializers.ValidationError({
                "purpose": "Vui lòng nhập mục đích sử dụng."
            })

        return attrs
