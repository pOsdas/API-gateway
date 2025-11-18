from rest_framework import serializers
from rest_framework.utils.serializer_helpers import ReturnDict, ReturnList
import os

from app.models import Company
from app.api.core import (
    format_pin_stage, format_regularity_of_deliveries, format_delivery_stage,
    get_platform_data, get_company_bitrix_id, read_product_by_offer_from_redis
)


class PinsWrapperSerializer(serializers.Serializer):
    """
    Обрабатываем информацию закреплений для списка закреплений
    """
    # Шапка
    id = serializers.IntegerField()
    name = serializers.SerializerMethodField()
    stage = serializers.SerializerMethodField()
    # Тело
    regularity = serializers.SerializerMethodField()
    begin_date = serializers.DateTimeField(source="begindate")
    close_date = serializers.DateTimeField(source="closedate")
    total_doses = serializers.IntegerField(source="ufCrmTotalDoses")
    shipped_doses = serializers.IntegerField(source="ufCrmShippedDoses")
    shipment_required = serializers.IntegerField(source="ufCrmShipmentRequired")
    shipped_deals = serializers.CharField(source="ufCrmShippedDeals")

    def to_representation(self, obj):
        if isinstance(obj, (dict, ReturnDict, ReturnList)):
            if isinstance(obj, dict):
                for field_name, field in self.fields.items():
                    source = getattr(field, "source", field_name) or field_name
                    if source == "*":
                        continue
                    if field_name in obj and source not in obj:
                        return obj
        return super().to_representation(obj)

    # noinspection PyMethodMayBeStatic
    def get_name(self, obj):
        if isinstance(obj, (ReturnDict, ReturnList)):
            if isinstance(obj, dict):
                return obj.get("title") or obj.get("name") or None
            return None

        if isinstance(obj, dict):
            return obj.get("title") or obj.get("name") or None

        title = getattr(obj, "title", None)
        if title:
            return title
        name = getattr(obj, "name", None)
        return name

    # noinspection PyMethodMayBeStatic
    def get_stage(self, obj):
        raw_stage = obj.get("stageId")
        if raw_stage:
            return format_pin_stage(raw_stage) if raw_stage else None

    # noinspection PyMethodMayBeStatic
    def get_regularity(self, obj):
        raw_regularity = obj.get("ufCrmRegularity")
        if raw_regularity:
            return format_regularity_of_deliveries(raw_regularity) if raw_regularity else None


class PinsListResponseParamsSerializer(serializers.Serializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=True)
    refresh = serializers.BooleanField(default=False, required=False)


class PinsListResponseSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    pins = PinsWrapperSerializer(many=True)


class PinsProductsSerializer(serializers.Serializer):
    product_name = serializers.CharField(source="productName", allow_null=True)
    article = serializers.SerializerMethodField()
    doses_count = serializers.IntegerField(source="quantity", default=0)

    def get_article(self, obj):
        product_id = obj.get("productId")
        product_data = read_product_by_offer_from_redis(product_id)
        return product_data.get("vendorCode") if product_data else None


class DeliveriesSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(source="title", allow_blank=True)
    stage = serializers.SerializerMethodField()
    delivery_date = serializers.DateTimeField(source="ufCrmDeliveryDate", allow_null=True)
    price = serializers.DecimalField(max_digits=12, decimal_places=2, source="opportunity", default=0)
    doses_delivered = serializers.SerializerMethodField()
    doses_left = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_stage(self, obj):
        raw_stage = obj.get("stageId")
        return format_delivery_stage(raw_stage) if raw_stage else ""

    def get_doses_delivered(self, obj):
        return self.context.get("doses_delivered", 0)

    def get_doses_left(self, obj):
        return self.context.get("doses_left", 0)


class PinDeliveryQuestionSerializer(serializers.Serializer):
    company_id = serializers.IntegerField(write_only=True, required=True)
    bitrix_id = serializers.SerializerMethodField(read_only=True)
    company_name = serializers.CharField(required=True)
    user_fullname = serializers.CharField(required=True)
    comment = serializers.CharField(required=False, allow_blank=True)
    file = serializers.FileField(required=False, allow_null=True)

    def validate(self, attrs):
        if not attrs.get("file") and not attrs.get("comment"):
            raise serializers.ValidationError({
                "comment": "Нужно заполнить хотя бы одно из полей",
                "file": "Нужно заполнить хотя бы одно из полей",
            })
        return attrs

    def get_bitrix_id(self, obj):
        return get_company_bitrix_id(obj.get("company_id"))

    def validate_file(self, value):
        # Ограничим размер 50 МБ
        max_size = 50 * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError("Размер файла не должен превышать 50 МБ.")

        # Ограничим допустимые форматы
        valid_extensions = [".jpg", ".jpeg", ".png", ".pdf"]
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in valid_extensions:
            raise serializers.ValidationError(
                f"Недопустимый формат файла. Разрешены только .jpg, .jpeg, .png, .pdf"
            )

        return value


class PinApplicationFromCatalogSerializer(serializers.Serializer):
    company_id = serializers.IntegerField(write_only=True, required=True)
    bitrix_id = serializers.SerializerMethodField(read_only=True)
    company_name = serializers.CharField(required=True)
    user_fullname = serializers.CharField(required=True)
    pin_goal = serializers.CharField(required=False, allow_blank=True)
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs.get("pin_goal") and not attrs.get("comment"):
            raise serializers.ValidationError({
                "pin_goal": "Нужно заполнить хотя бы одно из полей",
                "comment": "Нужно заполнить хотя бы одно из полей",
            })
        return attrs

    def get_bitrix_id(self, obj):
        return get_company_bitrix_id(obj.get("company_id"))


# Вложенный сериализатор
class BullsSerializer(serializers.Serializer):
    bull_id = serializers.IntegerField()
    doses_count = serializers.IntegerField(required=True)

    def validate_doses_count(self, value):
        if value <= 0:
            raise serializers.ValidationError("Количество доз должно быть больше 0")
        return value


class SubmitDeliveryRequestSerializer(serializers.Serializer):
    company_id = serializers.IntegerField(write_only=True, required=True)
    bitrix_id = serializers.SerializerMethodField(read_only=True)
    company_name = serializers.CharField(required=True)
    user_fullname = serializers.CharField(required=True)
    platform_id = serializers.IntegerField(required=True)
    delivery_date = serializers.CharField(required=True)
    # bulls = BullsSerializer(many=True, required=False)
    comment = serializers.CharField(required=False, allow_blank=True)

    def get_bitrix_id(self, obj):
        return get_company_bitrix_id(obj.get("company_id"))

    def validate_platform_id(self, value):
        platform = get_platform_data(value)
        if platform is None:
            raise serializers.ValidationError(f"Площадка с id={value} не найдена")
        return value




