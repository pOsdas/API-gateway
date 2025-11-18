from rest_framework.permissions import BasePermission
import re
from django.core.exceptions import ValidationError
from django.utils import translation
from django.contrib.auth.password_validation import validate_password


# --- Безопасность ---
class IsAdministrator(BasePermission):
    """
    Доступ только для пользователей с ролью administrator
    """
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "role", None) == "administrator"
        )


class CustomPasswordValidator:
    def validate(self, password: str, user: None):
        if len(password) < 8:
            raise ValidationError({
                password: "Пароль должен содержать минимум 8 символов.",
            })
        if not re.search(r"[A-Za-z]", password):
            raise ValidationError({
                "password": "Пароль должен содержать хотя бы одну букву."
            })
        if not re.search(r"\d", password):
            raise ValidationError({
                "password": "Пароль должен содержать хотя бы одну цифру."
            })
        if not re.search(r"[@$!%*?&#]", password):
            raise ValidationError({
                "password": "Пароль должен содержать хотя бы один спецсимвол (@$!%*?&#)."
            })

    def get_help_text(self):
        return (
            "Пароль должен содержать минимум одну букву, одну цифру и один спецсимвол (@$!%*?&#)."
        )


def validate_password_ru(password, user=None):
    with translation.override('ru'):
        try:
            validate_password(password, user=user)
        except ValidationError as e:
            return e.messages
    return []
