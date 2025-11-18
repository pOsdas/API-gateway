# Авторизация / Регистрация
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny

from app.api.v1.users.serializers import CreateLkRequestSerializer
from app.api.core import create_application


@extend_schema(
    tags=["Authentication"],
    request=CreateLkRequestSerializer,
)
@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
def create_lk_request(request):
    """
    Отравить заявку на создание лк
    """
    serializer = CreateLkRequestSerializer(data=request.data)
    if serializer.is_valid():
        data = {
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "email": serializer.validated_data.get("email"),
            "phone": serializer.validated_data.get("phone"),
            "legal_name": serializer.validated_data.get("legal_name"),
            "inn": serializer.validated_data.get("inn"),
            "comment": serializer.validated_data.get("comment"),
        }
        try:
            create_application(8, data)
            return Response(
                {"data": "Заявка на создание личного кабинета успешно отправлена"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
