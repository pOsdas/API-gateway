from rest_framework import serializers


class CreateLkRequestSerializer(serializers.Serializer):
    user_fullname = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    phone = serializers.CharField(required=True)
    legal_name = serializers.CharField(required=True)
    inn = serializers.CharField(required=True)
    comment = serializers.CharField(required=False, default=None, allow_blank=True, allow_null=True)