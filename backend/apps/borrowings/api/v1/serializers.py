
from rest_framework import serializers

from apps.borrowings.models import (
    Borrowing,
    BorrowingItem,
    ReturnItem,
    ReturnReceipt,
)


class BorrowingSerializer(serializers.ModelSerializer):
    borrower_username = serializers.CharField(
        source="borrower.get_username",
        read_only=True,
    )
    borrower_full_name = serializers.SerializerMethodField()
    equipment_name = serializers.CharField(
        source="equipment.name",
        read_only=True,
    )
    equipment_code = serializers.CharField(
        source="equipment.code",
        read_only=True,
    )
    status = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    approved_by_username = serializers.SerializerMethodField()
    items = serializers.SerializerMethodField()
    return_receipts = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()

    class Meta:
        model = Borrowing
        fields = [
            "id",
            "code",
            "borrower",
            "borrower_username",
            "borrower_full_name",
            "equipment",
            "equipment_name",
            "equipment_code",
            "borrow_date",
            "due_date",
            "returned_at",
            "checked_out_at",
            "checked_out_by",
            "return_condition",
            "return_notes",
            "received_by",
            "status",
            "status_display",
            "purpose",
            "notes",
            "approved_by",
            "approved_by_username",
            "requested_at",
            "created_at",
            "updated_at",
            "items",
            "return_receipts",
            "is_overdue",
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
            "checked_out_at",
            "checked_out_by",
            "return_condition",
            "return_notes",
            "received_by",
            "requested_at",
            "created_at",
            "updated_at",
        ]

    def get_borrower_full_name(self, obj) -> str:
        borrower = obj.borrower
        profile = getattr(borrower, "lab_profile", None)
        profile_name = profile.full_name.strip() if profile else ""
        return profile_name or borrower.get_full_name().strip() or borrower.get_username()

    def get_approved_by_username(self, obj):
        if obj.approved_by_id is None:
            return None
        return obj.approved_by.get_username()

    @staticmethod
    def _effective_status(obj):
        from django.utils import timezone

        if (
            obj.status == Borrowing.Status.BORROWED
            and obj.due_date < timezone.localdate()
        ):
            return Borrowing.Status.OVERDUE
        return obj.status

    def get_status(self, obj):
        return self._effective_status(obj)

    def get_status_display(self, obj):
        return Borrowing.Status(self._effective_status(obj)).label

    def get_items(self, obj):
        return BorrowingItemSerializer(obj.items.all(), many=True, context=self.context).data

    def get_return_receipts(self, obj):
        return ReturnReceiptSerializer(obj.return_receipts.all(), many=True, context=self.context).data

    def get_is_overdue(self, obj):
        from django.utils import timezone

        return bool(
            obj.due_date < timezone.localdate()
            and obj.status in (
                Borrowing.Status.BORROWED,
                Borrowing.Status.OVERDUE,
                Borrowing.Status.PARTIALLY_RETURNED,
            )
        )


class BorrowingItemSerializer(serializers.ModelSerializer):
    equipment_name = serializers.CharField(source="equipment.name", read_only=True)
    equipment_code = serializers.CharField(source="equipment.code", read_only=True)
    condition_at_checkout_code = serializers.CharField(
        source="condition_at_checkout.code", read_only=True, allow_null=True
    )
    return_item = serializers.SerializerMethodField()

    class Meta:
        model = BorrowingItem
        fields = (
            "id",
            "equipment",
            "equipment_name",
            "equipment_code",
            "condition_at_checkout",
            "condition_at_checkout_code",
            "notes",
            "created_at",
            "return_item",
        )

    def get_return_item(self, obj):
        try:
            item = obj.return_item
        except ReturnItem.DoesNotExist:
            return None
        return ReturnItemSerializer(item, context=self.context).data


class ReturnItemSerializer(serializers.ModelSerializer):
    condition_code = serializers.CharField(source="condition.code", read_only=True)
    equipment_code = serializers.CharField(source="borrowing_item.equipment.code", read_only=True)

    class Meta:
        model = ReturnItem
        fields = ("id", "borrowing_item", "equipment_code", "condition", "condition_code", "notes", "created_at")


class ReturnReceiptSerializer(serializers.ModelSerializer):
    received_by_username = serializers.CharField(source="received_by.username", read_only=True, allow_null=True)
    items = ReturnItemSerializer(many=True, read_only=True)

    class Meta:
        model = ReturnReceipt
        fields = ("id", "received_at", "received_by", "received_by_username", "notes", "created_at", "items")


class BorrowingItemRequestSerializer(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1)
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class CreateBorrowingSerializer(serializers.Serializer):
    equipment_id = serializers.IntegerField(min_value=1, required=False)
    items = serializers.ListField(
        child=BorrowingItemRequestSerializer(),
        required=False,
        min_length=1,
        max_length=50,
    )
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
        legacy_equipment_id = attrs.get("equipment_id")
        has_items_field = "items" in attrs
        items = attrs.get("items")
        if has_items_field and legacy_equipment_id is not None:
            raise serializers.ValidationError("Send either equipment_id or items, not both.")
        if not has_items_field:
            if legacy_equipment_id is None:
                raise serializers.ValidationError({"items": "At least one equipment item is required."})
            items = [{"equipment_id": legacy_equipment_id, "notes": attrs.get("notes", "")}]
        equipment_ids = [item["equipment_id"] for item in items]
        if len(set(equipment_ids)) != len(equipment_ids):
            raise serializers.ValidationError({"items": "An equipment item may appear only once per borrowing."})
        attrs["items"] = items

        if attrs["due_date"] < attrs["borrow_date"]:
            raise serializers.ValidationError({
                "due_date": "Ngày trả không được trước ngày mượn."
            })

        if not attrs["purpose"].strip():
            raise serializers.ValidationError({
                "purpose": "Vui lòng nhập mục đích sử dụng."
            })

        return attrs


class ReturnBorrowingSerializer(serializers.Serializer):
    condition = serializers.ChoiceField(choices=Borrowing.ReturnCondition.choices)
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class ReturnItemRequestSerializer(serializers.Serializer):
    borrowing_item_id = serializers.IntegerField(min_value=1)
    condition_code = serializers.ChoiceField(choices=("GOOD", "DAMAGED", "LOST", "NEEDS_INSPECTION"))
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")

    def to_internal_value(self, data):
        if isinstance(data, dict) and "receipt_id" in data:
            raise serializers.ValidationError("A receipt is created for this borrowing; receipt_id cannot be supplied.")
        return super().to_internal_value(data)


class ReturnItemsSerializer(serializers.Serializer):
    items = serializers.ListField(
        child=ReturnItemRequestSerializer(),
        min_length=1,
        max_length=50,
    )
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if "receipt_id" in self.initial_data:
            raise serializers.ValidationError("A receipt is created for this borrowing; receipt_id cannot be supplied.")
        return attrs

    def validate_items(self, items):
        ids = [item["borrowing_item_id"] for item in items]
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("A borrowing item may appear only once per receipt.")
        return items
