from rest_framework import serializers
from rest_framework.utils.serializer_helpers import ReturnDict, ReturnList
import re

from app.models import Company
from app.api.core import (
    get_platform_data, format_delivery_stage, get_delivery_pin_data, get_company_bitrix_id
)


class DeliveriesWrapperSerializer(serializers.Serializer):
    """
    Обрабатываем информацию доставок для списка доставок
    """
    # Шапка
    id = serializers.IntegerField()
    name = serializers.SerializerMethodField()
    delivery_name = serializers.CharField(source="title")
    stage = serializers.SerializerMethodField()
    # Тело
    delivery_date = serializers.DateTimeField(source="ufCrmDeliveryDate", allow_null=True)
    platform_id = serializers.IntegerField(source="ufCrmUnit", allow_null=True)
    platform = serializers.SerializerMethodField()
    pin_id = serializers.SerializerMethodField()
    pin = serializers.SerializerMethodField()

    def to_representation(self, obj):
        if isinstance(obj, (ReturnDict, ReturnList)):
            return obj
        if isinstance(obj, dict) and ("delivery_name" in obj or "name" in obj) and "title" not in obj:
            return obj

        return super().to_representation(obj)

    # noinspection PyMethodMayBeStatic
    def get_stage(self, obj):
        raw_stage = obj.get("stageId")
        return format_delivery_stage(raw_stage) if raw_stage else None

    # noinspection PyMethodMayBeStatic
    def get_platform(self, obj):
        platform_id = obj.get("ufCrmUnit")
        if platform_id:
            try:
                platform_id = int(platform_id)
                raw_platform = get_platform_data(platform_id=platform_id)
                return raw_platform.get("title", "") if raw_platform else None
            except Exception:
                return None
        return None

    def get_name(self, obj):
        return self.context.get("company_name")

    # noinspection PyMethodMayBeStatic
    def get_pin_id(self, obj):
        try:
            delivery_id_str = obj.get("parentId2")
            pin_id, _, _ = get_delivery_pin_data(delivery_id_str)
            return pin_id
        except RuntimeError:
            return None

    # noinspection PyMethodMayBeStatic
    def get_pin(self, obj):
        try:
            delivery_id_str = obj.get("parentId2")
            _, pin, _ = get_delivery_pin_data(delivery_id_str)
            return pin
        except RuntimeError:
            return None


class GetDeliveriesListForCompanyParamsSerializer(serializers.Serializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=True)
    refresh = serializers.BooleanField(default=False, required=False)


class DeliveriesListResponseSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    deliveries = DeliveriesWrapperSerializer(many=True)


class ChangeDeliveryRecipientSerializer(serializers.Serializer):
    company_id = serializers.IntegerField(write_only=True, required=True)
    bitrix_id = serializers.SerializerMethodField(read_only=True)
    company_name = serializers.CharField(required=True)
    user_fullname = serializers.CharField(required=True)
    recipient = serializers.CharField(required=True)
    phone_number = serializers.CharField(required=True)

    def get_bitrix_id(self, obj):
        return get_company_bitrix_id(obj.get("company_id"))

    def validate_recipient(self, value):
        if len(value.strip().split()) < 2:
            raise serializers.ValidationError("Неверный формат ФИО, введите хотя бы фамилию и имя")
        return value

    def validate_phone_number(self, value):
        pattern = r'^\+?\d{10,15}$'
        if not re.match(pattern, value):
            raise serializers.ValidationError("Неверный формат номера телефона")
        return value
