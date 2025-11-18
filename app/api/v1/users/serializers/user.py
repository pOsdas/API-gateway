from rest_framework import serializers

from app.api.v1.companies.serializers import CompanySerializer
from app.models import User, Company
from app.api.core import validate_password_ru


class UserSerializer(serializers.ModelSerializer):
    companies = CompanySerializer(many=True, read_only=True)
    full_name = serializers.SerializerMethodField()
    photo = serializers.ImageField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "role",
            "created_at",
            "full_name",
            "username",
            "password",
            "companies",
            "phone",
            "email",
            "photo",
        ]
        extra_kwargs = {
            "role": {"required": False, "default": "viewer"},
            "password": {"write_only": True},
        }

    # noinspection PyMethodMayBeStatic
    def get_full_name(self, obj: User) -> str:
        parts = [obj.last_name, obj.first_name, obj.middle_name]
        return " ".join(filter(None, parts)).strip()

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = super().create(validated_data)
        if password:
            user.set_password(password)
            user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save()
        return user


class UserCreateUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True
    )
    full_name = serializers.CharField(
        required=True,
        write_only=True,
    )
    companies = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(),
        many=True,
        required=True,
    )
    photo = serializers.ImageField(required=False)

    class Meta:
        model = User
        fields = [
            "role",
            "full_name",
            "username",
            "password",
            "companies",
            "phone",
            "email",
            "photo",
        ]
        extra_kwargs = {
            "role": {"required": False, "default": "viewer"},
            "username": {"required": False, "allow_blank": True, "allow_null": True},
        }

    def to_representation(self, instance):
        data = super().to_representation(instance)
        parts = [instance.last_name, instance.first_name, instance.middle_name]
        data["full_name"] = " ".join(filter(None, parts))
        data["companies"] = CompanySerializer(instance.companies.all(), many=True).data
        return data

    def validate_username(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Username не может быть пустым.")
        return value

    def validate_password(self, value):
        errors = validate_password_ru(value, user=self.instance)
        if errors:
            raise serializers.ValidationError(errors)
        return value

    def _split_full_name(self, full_name: str, instance: User):
        parts = full_name.strip().split()
        if len(parts) == 3:
            instance.last_name, instance.first_name, instance.middle_name = parts
        elif len(parts) == 2:
            instance.last_name, instance.first_name = parts
            instance.middle_name = ""
        elif len(parts) == 1:
            instance.last_name = parts[0]
            instance.first_name = ""
            instance.middle_name = ""
        else:
            raise serializers.ValidationError({
                "full_name": "Ожидается формат: 'Фамилия Имя Отчество'."
            })

    def validate(self, attrs):
        companies = attrs.get("companies", None)
        if not self.instance and (companies is None or len(companies) == 0):
            raise serializers.ValidationError({
                "companies": "Должна быть выбрана минимум 1 компания."
            })
        if self.instance and companies is not None and len(companies) == 0:
            raise serializers.ValidationError({
                "companies": "Должна быть выбрана минимум 1 компания."
            })

        return attrs

    def update(self, instance: User, validated_data):
        password = validated_data.pop("password", None)
        full_name = validated_data.pop("full_name", None)
        companies = validated_data.pop("companies", None)
        if full_name:
            self._split_full_name(full_name, instance)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if companies is not None:
            instance.companies.set(companies)

        if password:
            instance.set_password(password)
        instance.save()
        return instance

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        full_name = validated_data.pop("full_name", None)
        companies = validated_data.pop("companies", [])

        user = super().create(validated_data)
        self._split_full_name(full_name, user)
        user.save()
        if password:
            user.set_password(password)
            user.save()
        if companies:
            user.companies.set(companies)
        return user


class GetUserInfoWithRoleSerializer(serializers.Serializer):
    role = serializers.CharField()
    fullname = serializers.SerializerMethodField()
    companies = CompanySerializer(many=True)

    def get_fullname(self, obj):
        parts = [obj.get('second_name'), obj.get('first_name'), obj.get('middle_name')]
        return " ".join(filter(None, parts))