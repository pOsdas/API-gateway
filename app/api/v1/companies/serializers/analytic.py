from rest_framework import serializers
from rest_framework.relations import PrimaryKeyRelatedField

from app.models import Company


class AnalyticsWrapperSerializer(serializers.Serializer):
    file_uuid = serializers.CharField()
    name = serializers.CharField(allow_blank=True, allow_null=True, default="")  # Временно
    description = serializers.CharField(allow_blank=True, allow_null=True, default="")  # Временно
    creation_date = serializers.DateTimeField(allow_null=True)
    variant = serializers.CharField(default="lite")
    file_name = serializers.CharField(allow_blank=True, allow_null=True)
    url = serializers.CharField()


class AnalyticsListResponseParamsSerializer(serializers.Serializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects.all(), required=True)
    refresh = serializers.BooleanField(default=False, required=False)


class AnalyticsListResponseSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    analytics = AnalyticsWrapperSerializer(many=True)


class AnalyticSubscribeSerializer(serializers.Serializer):
    company_name = serializers.CharField(required=True)
    user_fullname = serializers.CharField(required=True)
    month_count = serializers.IntegerField()
    comment = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate_month_count(self, value):
        if value < 1:
            raise serializers.ValidationError("Кол-во месяцев должно быть больше 0")
        return value


class AnalyticConsultationSerializer(serializers.Serializer):
    company_name = serializers.CharField(required=True)
    user_fullname = serializers.CharField(required=True)
    comment = serializers.CharField(required=True)
