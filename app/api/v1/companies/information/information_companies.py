# Информация - компания
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter
import httpx
import os
from dotenv import load_dotenv

from app.api.v1.companies.serializers import (
    BitrixUserDebugSerializer, CompanyContactSerializer, BitrixCompanyDebugSerializer, CompanyDataSerializer,
    ChangeCompanyInfoSerializer,
)
from app.api.core import (
    get_company, get_contact_ids_for_company, fetch_contact_by_id, get_contacts_by_ids,
    extract_bitrix_companies, fetch_company, create_application
)

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


# Получить все поля у модели company (debug)
@extend_schema(tags=["Debug (companies)"])
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_company_field_metadata(request):
    """
    Получить все поля компании
    """
    url = WEBHOOK_URL + "crm.company.fields"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json().get("result", {})
            return Response(data, status=status.HTTP_200_OK)

    except httpx.HTTPError as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


# Получить все поля у модели user (debug)
@extend_schema(
    tags=["Debug (companies)"],
    parameters=[
            OpenApiParameter(
                name="user_id",
                description="id пользователя из bitrix",
                required=True,
                type=int
            ),
        ],
    responses=BitrixUserDebugSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_user_fields(request):
    """
    Получить все поля пользователя
    """
    user_id = request.query_params.get("user_id")
    url = WEBHOOK_EXTENDED_URL + "user.get"
    payload = {
        "filter": {
            "ID": user_id
        }
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json().get("result", [])
            if not result or not isinstance(result[0], dict):
                return Response(
                    {"detail": "Пользователь не найден или ответ неправильно сформирован"},
                    status=status.HTTP_404_NOT_FOUND
                )

            return Response(result[0], status=status.HTTP_200_OK)
    except httpx.HTTPError as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


@extend_schema(
    tags=["Debug (companies)"],
    parameters=[
            OpenApiParameter(
                name="contact_id",
                description="id контакта компании из bitrix",
                required=True,
                type=int
            ),
        ],
    responses=CompanyContactSerializer,
)
@extend_schema(tags=["Debug (companies)"])
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_contact_fields_metadata(request):
    """
    Получить все поля пользователя компании (контакт по ID)
    """
    contact_id = request.query_params.get("contact_id")
    contact = fetch_contact_by_id(contact_id)

    if contact is None:
        return Response(
            {"error": "Контакт не найден или ошибка запроса к Bitrix24"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(contact, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Debug (companies)"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int
        ),
    ],
    responses=BitrixCompanyDebugSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_full_company(request):
    """
    Получить поля компании по ID
    """
    try:
        company = get_company(request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)
    try:
        company = fetch_company(bitrix_id)
    except httpx.HTTPError as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    if company is None:
        return Response(
            {"error": "Компания не найдена"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(company, status=status.HTTP_200_OK)


# Распечатать данные для frontend
@extend_schema(
    tags=["Companies"],
    responses={200: {
        "type": "object",
        "properties": {
            "companies": {"type": "array"},
        }
    }}
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def extract_companies(request):
    """
    Запрашивает ВСЕ компании из bitrix. Использовать осторожно!
    """
    # Получаем данные от Bitrix
    try:
        data = extract_bitrix_companies()
        return Response(data, status=status.HTTP_200_OK)

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# Получить компанию по id
@extend_schema(
    tags=["Companies"],
    parameters=[
            OpenApiParameter(
                name="company",
                description="id компании",
                required=True,
                type=int
            ),
        ],
    responses=CompanyDataSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_company_by_id(request):
    """
    Получить компанию по ID
    """
    try:
        company = get_company(request=request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    url = WEBHOOK_URL + "crm.company.list"
    payload = {
        "filter": {
            "ID": bitrix_id
        },
        "select": [
            # Базовые
            "ID",
            "TITLE",  # Название
            # Задолженность
            "UF_OVERDUE_DEBT_SERVICE",  # Просроченная задолженность
            # Обороты
            "REVENUE",  # Годовой оборот
            "CURRENCY_ID",  # Валюта (RUB)
            "UF_CRM_17325667549",  # Годовой оборот детально
            # Поголовье
            "UF_CRM_LIVESTOCK_TOTAL",  # Поголовье общее
            "UF_CRM_LIVESTOCK_MILKCOW",  # Молочные коровы
            "UF_CRM_LIVESTOCK_HEIFER",  # Телки
            "UF_CRM_LIVESTOCK_UPDATE_DATE",  # Дата обновления поголовья
            # Контакты предприятия
            "PHONE",  # Телефон
            "EMAIL",  # E‑mail
            # Реквизиты
            "ADDRESS",  # Фактический адрес
            "UF_ADDRESS_TRIBAL_REGISTER",  # Юридический адрес
            "INDUSTRY",  # Бизнес регион (используется под регион)
            # Сервис‑менеджеры
            "ASSIGNED_BY_ID",  # Менеджер (ID пользователя)
            "UF_CRM_171104989706",  # Сервисный менеджер (ID пользователя)
        ],
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url + ".json", json=payload)
            resp.raise_for_status()
            raw_company = resp.json().get("result", [])
            if not raw_company:
                return Response(
                    {"error": "Компания не найдена"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Получаем директора/зама/председателя
            contact_ids = get_contact_ids_for_company(bitrix_id)
            directors_data = get_contacts_by_ids(contact_ids)

            # Форматируем компанию
            serializer = CompanyDataSerializer(
                raw_company[0],
                context={"directors": directors_data[0]}
            )

            return Response(serializer.data, status=status.HTTP_200_OK)

    except httpx.HTTPError as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


@extend_schema(
    tags=["Companies"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int
        ),
    ],
    request=ChangeCompanyInfoSerializer,
    responses=ChangeCompanyInfoSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def change_company_info(request):
    """Форма изменения данных о компании"""
    try:
        company = get_company(request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    serializer = ChangeCompanyInfoSerializer(data=request.data)
    if serializer.is_valid():
        data = {
            "company_id": bitrix_id,
            "comment": serializer.validated_data.get("comment"),
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "recipient_fullname": "",
            "recipient_phone": "",
            "platform_id": "",
            "pin_purpose": "",
            "platform_name": "",
        }
        try:
            create_application(6, data, additional_data="(Изменение данных о компании)")
            return Response(
                {"data": "Запрос на изменение данных компании успешно отправлен"},
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
