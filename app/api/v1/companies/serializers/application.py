from rest_framework import serializers

from app.api.core import (
    format_application_stage, format_application_category, get_smart_process_products,
    fetch_pin, serialize_from_pin_products, get_application_category, format_another_applications_stage,
    remove_after_pipe,
)
from app.api.v1.companies.information.information_platforms import get_platform_data
from app.models import Company


class BaseApplicationSerializer(serializers.Serializer):
    """
    Базовые поля всех заявок
    """
    id = serializers.IntegerField()
    name = serializers.CharField(source="title")
    created_time = serializers.DateTimeField(source="createdTime", allow_null=True)
    stage = serializers.SerializerMethodField()

    def to_representation(self, instance):
        # print(">>> BaseApplicationSerializer получил instance:", instance, type(instance))

        if isinstance(instance, dict) and "name" in instance and "title" not in instance:
            return instance

        return super().to_representation(instance)

    # noinspection PyMethodMayBeStatic
    def get_stage(self, obj):
        raw_stage = obj.get("stageId")
        return format_application_stage(raw_stage) if raw_stage else None


# "Из корзины"
class BasketApplicationSerializer(BaseApplicationSerializer):
    category = serializers.SerializerMethodField()
    count = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_category(self, obj):
        raw_category = str(obj.get("categoryId"))
        return format_application_category(raw_category) if raw_category else None

    # noinspection PyMethodMayBeStatic
    def get_count(self, obj):
        _, count = get_smart_process_products("short_code", obj.get("id"))
        return count


# "На закрепление"
class PinApplicationSerializer(BaseApplicationSerializer):
    category = serializers.SerializerMethodField()
    pin_goal = serializers.CharField(source='ufCrmComment', allow_null=True)

    # noinspection PyMethodMayBeStatic
    def get_category(self, obj):
        raw_category = str(obj.get("categoryId"))
        return format_application_category(raw_category) if raw_category else None


# "Из закрепления"
class FixedApplicationSerializer(BaseApplicationSerializer):
    category = serializers.SerializerMethodField()
    total_doses = serializers.SerializerMethodField()
    platform_name = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_category(self, obj):
        raw_category = str(obj.get("categoryId"))
        return format_application_category(raw_category) if raw_category else None

    # noinspection PyMethodMayBeStatic
    def get_total_doses(self, obj):
        pin_id = obj.get("ufCrmPin")
        if not pin_id:
            return None
        try:
            raw_data = fetch_pin(pin_id=pin_id)
            return raw_data.get("item", {}).get("ufCrmTotalDoses", 0)
        except RuntimeError:
            return None

    # noinspection PyMethodMayBeStatic
    def get_platform_name(self, obj):
        platform_id = obj.get("ufCrmUnit")
        if not platform_id:
            return None
        platform_data = get_platform_data(platform_id=platform_id)
        return platform_data.get("title")


# "На расширенный отсчет" или "На консультацию"
class CommentApplicationSerializer(BaseApplicationSerializer):
    category = serializers.SerializerMethodField()
    comment = serializers.CharField(source='ufCrmComment', allow_null=True)

    # noinspection PyMethodMayBeStatic
    def get_category(self, obj):
        raw_category = str(obj.get("categoryId"))
        return format_application_category(raw_category) if raw_category else None


class ChangeInfoApplicationSerializer(BaseApplicationSerializer):
    comment = serializers.CharField(source="ufCrmComment", allow_null=True)
    recipient_phone = serializers.CharField(source="ufCrmPhone", allow_null=True, allow_blank=True)
    recipient_fullname = serializers.CharField(source="ufCrmRecipientFullName", allow_null=True, allow_blank=True)
    pin_purpose = serializers.CharField(source="ufCrmPinPurpose", allow_null=True, allow_blank=True)
    delivery_date = serializers.CharField(source="ufCrmDeliveryDate", allow_null=True)
    platform_id = serializers.CharField(source="ufCrmUnit", allow_null=True, allow_blank=True)
    category = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_category(self, obj):
        raw_category = str(obj.get("categoryId"))
        return format_application_category(raw_category) if raw_category else None


class QuestionApplicationSerializer(BaseApplicationSerializer):
    comment = serializers.CharField(source="ufCrmComment", allow_null=True)
    category = serializers.SerializerMethodField()
    file_names = serializers.SerializerMethodField()

    # noinspection PyMethodMayBeStatic
    def get_category(self, obj):
        raw_category = str(obj.get("categoryId"))
        return format_application_category(raw_category) if raw_category else None

    def get_file_names(self, obj):
        if isinstance(obj, dict):
            value = obj.get("ufCrmAttachedFilesName")
            if isinstance(value, list):
                return value
        return []


class ApplicationWrapperSerializer(serializers.Serializer):

    def to_representation(self, obj):
        raw_category = str(obj.get("categoryId"))
        category = format_application_category(raw_category) if raw_category else None

        if category == "Из корзины":
            return BasketApplicationSerializer().to_representation(obj)
        elif category == "На закрепление":
            return PinApplicationSerializer().to_representation(obj)
        elif category == "Из закрепления":
            return FixedApplicationSerializer().to_representation(obj)
        elif category in ["На расширенный отсчет", "На консультацию"]:
            return CommentApplicationSerializer().to_representation(obj)
        elif category == "На изменение данных":
            return ChangeInfoApplicationSerializer().to_representation(obj)
        elif category == "Вопрос":
            return QuestionApplicationSerializer().to_representation(obj)

        return BaseApplicationSerializer().to_representation(obj)


class ApplicationListResponseParamsSerializer(serializers.Serializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=True)


class ApplicationListResponseSerializer(serializers.Serializer):
    """
    Для финального ответа
    """
    total = serializers.IntegerField()
    applications = serializers.ListSerializer(child=ApplicationWrapperSerializer())


class ApplicationSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()
    user = serializers.CharField(source="ufCrmLkUser")
    created_time = serializers.CharField(source="createdTime")
    comment = serializers.CharField(source="ufCrmComment", allow_null=True)
    category = serializers.SerializerMethodField()
    stage = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    platform_id = serializers.CharField(source="ufCrmUnit", allow_null=True)
    platform_name = serializers.SerializerMethodField()
    platform_address = serializers.SerializerMethodField()
    delivery_date = serializers.CharField(source="ufCrmDeliveryDate", allow_null=True)
    recipient_phone = serializers.CharField(source="ufCrmPhone", allow_null=True, allow_blank=True)
    recipient_fullname = serializers.CharField(source="ufCrmRecipientFullName", allow_null=True, allow_blank=True)
    pin_purpose = serializers.CharField(source="ufCrmPinPurpose", allow_null=True, allow_blank=True)
    file_names = serializers.ListField(
        child=serializers.CharField(allow_null=True, allow_blank=True),
        source="ufCrmAttachedFilesName"
    )
    pin = serializers.CharField(source="ufCrmPin", allow_null=True)
    total = serializers.SerializerMethodField()
    duration = serializers.CharField(source="ufCrmDuration", allow_null=True)

    # noinspection PyMethodMayBeStatic
    def _get_category_value(self, obj):
        return get_application_category(int(obj.get("categoryId", 0)))

    def get_category(self, obj):
        return self._get_category_value(obj)

    # noinspection PyMethodMayBeStatic
    def get_stage(self, obj):
        raw_stage = obj.get("stageId")
        category = self._get_category_value(obj)
        if category in ["На изменение данных", "Вопрос"]:
            return format_another_applications_stage(raw_stage) if raw_stage else None
        return format_application_stage(raw_stage) if raw_stage else None

    # noinspection PyMethodMayBeStatic
    def get_products(self, obj):
        category = int(obj.get("categoryId", 0))
        application_id = obj.get("id")

        if category == 3:
            raw_products, _ = get_smart_process_products("short_code", application_id)
            products, _ = serialize_from_pin_products(raw_products["productRows"])
            return products

        return None

    # noinspection PyMethodMayBeStatic
    def get_platform_name(self, obj):
        if int(obj.get("categoryId", 0)) != 3:
            return None
        platform_id = obj.get("ufCrmUnit")
        if not platform_id:
            return None
        return get_platform_data(platform_id).get("title")

    # noinspection PyMethodMayBeStatic
    def get_platform_address(self, obj):
        if int(obj.get("categoryId", 0)) != 3:
            return None
        platform_id = obj.get("ufCrmUnit")
        if not platform_id:
            return None
        raw_address = get_platform_data(platform_id).get("ufCrmAdres")
        address = remove_after_pipe((raw_address, ))
        return address

    # noinspection PyMethodMayBeStatic
    def get_total(self, obj):
        if int(obj.get("categoryId", 0)) != 92:
            return None
        raw_products, _ = get_smart_process_products("short_code", obj.get("id"))
        _, total_quantity = serialize_from_pin_products(raw_products["productRows"])
        return total_quantity

