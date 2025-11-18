# Информация - площадки
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter
import httpx
import os
from dotenv import load_dotenv

from app.api.v1.companies.serializers import (
    CompanyPlatformsListSerializer, FullPlatformDataSerializer, PlatformsWithIdsSerializer,
    CompanySystemsSerializer, ChangeCompanyPlatformInfoSerializer,
)
from app.api.core import (
    get_company, get_contact_ids_for_company, get_platform_data, get_contacts_by_ids, fetch_contact_by_id,
    clean_phone_number, remove_after_pipe, create_application
)
from app.models import Company

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


# Вся информация о полях компании
def get_company_platforms(bitrix_id: int):
    """
    Получить данные платформ компании (по bitrix_id)
    """
    url = WEBHOOK_URL + "crm.item.list"
    payload = {
        "entityTypeId": 247,
        "filter": {
            "companyId": bitrix_id
        },
        "select": [
            "id",
            "title",
            "ufCrmAdres",
            "ufCrmWorkhours",
            "contactId",
            "ufCrmCountCow",
            "ufCrmCountHeifer",
            "lastActivityTime",
            "ufCrmLivestock",
            "ufCrmMainBreed",
        ]
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)

            if resp.status_code == 404:
                return []

            if resp.status_code == 401:
                raise httpx.HTTPStatusError(
                    "Ошибка авторизации в bitrix (401)",
                    request=resp.request,
                    response=resp
                )

            resp.raise_for_status()
            result = resp.json().get("result", {})
            return result.get("items", [])

    except httpx.HTTPError:
        return []


# Вспомогательная функция
def get_platform_contacts(contact_id: int):
    """
    Получить контакты для площадки
    """
    raw_data = fetch_contact_by_id(contact_id=contact_id)
    if raw_data is None:
        return {"phone": [], "email": []}

    phones = [clean_phone_number(p.get("VALUE")) for p in raw_data.get("PHONE", []) if p.get("VALUE")]
    emails = [e.get("VALUE") for e in raw_data.get("EMAIL", []) if e.get("VALUE")]
    return {
        "phone": phones,
        "email": emails
    }


@extend_schema(
    tags=["Debug (platforms)"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int
        ),
    ],
    responses=CompanyPlatformsListSerializer(many=True)
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_company_platform_list(request):
    """
    Получить всю информацию о площадках компании (по bitrix_id)
    """
    try:
        company = get_company(request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    data = get_company_platforms(bitrix_id)
    if data:
        serializer = CompanyPlatformsListSerializer(data, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response([], status=status.HTTP_404_NOT_FOUND)


# Вспомогательная функция для получения всех полей площадок
def get_fields_of_entity_type(entity_type_id: int) -> dict:
    """
    Получить все поля у площадок
    """
    url = WEBHOOK_URL + "crm.item.fields"

    payload = {
        "entityTypeId": entity_type_id
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            fields = resp.json().get("result", {})
            return fields

    except httpx.HTTPError as e:
        print(f"Ошибка при получении полей: {e}")
        return {}


# Получить все поля
@extend_schema(tags=["Debug (platforms)"])
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_company_platform_metadata(request):
    """
    Получить вообще все поля площадок
    """
    data = get_fields_of_entity_type(entity_type_id=147)
    if data:
        return Response(data, status=status.HTTP_200_OK)
    return Response([], status=status.HTTP_404_NOT_FOUND)


def serialize_directors_phone(phone_data: list) -> list:
    """
    Убрать все лишние символы из номеров директоров
    """
    for item in phone_data:
        item["VALUE"] = clean_phone_number(item["VALUE"])
    return phone_data


# Обработать данные и выдать в удобном формате
def serialize_platforms_data(raw, directors_data):
    if isinstance(raw, dict):
        raw = [raw]

    result = []

    all_names = [p.get("title") for p in raw if p.get("title")]
    directors = directors_data or []

    for p in raw:
        # Обрабатываем total_livestock
        try:
            total_livestock = int(p.get("ufCrmCountCow") or 0) + int(p.get("ufCrmCountHeifer") or 0)
        except (ValueError, TypeError):
            total_livestock = None

        # Обрабатываем fact_address
        raw_address = p.get("ufCrmAdres"),  # Да, именно ADRES
        if raw_address:
            fact_address = remove_after_pipe(raw_address)
        else:
            fact_address = None

        result.append({
            "platform_details": {
                "name": p.get("title"),
                "fact_address": fact_address,
                "work_hours": p.get("ufCrmWorkhours"),
                "directors": [
                    {
                        "full_name": f'{d.get("LAST_NAME", "")} {d.get("NAME", "")} {d.get("SECOND_NAME", "")}'.strip(),
                        "post": d.get("POST"),
                        "phone": serialize_directors_phone(d.get("PHONE", [])),
                        "email": d.get("EMAIL", []),
                    }
                    for d in directors
                ],
                # Контакты площадки
                "contacts": get_platform_contacts(contact_id=p.get("contactId")),
            },
            # Поголовье
            "livestock": {
                "total": total_livestock,
                "milk_cows": p.get("ufCrmCountCow"),
                "heifers": p.get("ufCrmCountHeifer"),
                "update_date": p.get("lastActivityTime"),
                "cattle_type": p.get("ufCrmLivestock"),
                "main_breed": p.get("ufCrmMainBreed"),
            },
            # Наличие ПО ...
        })

    return {
        "all_names": all_names,
        "platforms": result
    }


@extend_schema(
    tags=["Platforms"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int,
        ),
    ],
    # responses=
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def extract_platforms(request):
    """
    Получить платформы по ID компании
    """
    try:
        company = get_company(request=request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)
    # Валидация id
    try:
        if bitrix_id <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return Response(
            {"error": "company_id должен быть положительным целым числом"},
            status=status.HTTP_400_BAD_REQUEST
        )
    try:
        # Получаем директора/зама/председателя
        contact_ids = get_contact_ids_for_company(bitrix_id)
        directors_data = get_contacts_by_ids(contact_ids)

        raw_platforms = get_company_platforms(bitrix_id=bitrix_id)
        platforms = serialize_platforms_data(raw_platforms, directors_data)

        return Response({
            "all_names": platforms.get("all_names", []),
            "platforms": platforms.get("platforms", [])
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


@extend_schema(
    tags=["Debug (platforms)"],
    parameters=[
        OpenApiParameter(
            name="platform_id",
            description="id платформы",
            required=True,
            type=int,
        ),
    ],
    responses=FullPlatformDataSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_full_platform_data(request):
    """
    Получить все поля конкретной площадки по её ID
    """
    # Валидация platform_id
    platform_id = request.query_params.get("platform_id")
    if int(platform_id) < 0:
        return Response(
            {"error": "Id площадки не может быть отрицательным"},
            status=status.HTTP_400_BAD_REQUEST
        )

    result = get_platform_data(platform_id)
    if result is None:
        return Response(
            {"error": f"Площадка с ID {platform_id} не найдена"},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = FullPlatformDataSerializer(result)
    return Response(serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Platforms"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int,
        ),
    ],
    responses=PlatformsWithIdsSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_platforms_with_ids(request):
    """
    Получить платформы компании с их id
    """
    try:
        company = get_company(request=request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    raw_platforms = get_company_platforms(bitrix_id=bitrix_id)
    serializer = PlatformsWithIdsSerializer(raw_platforms, many=True)

    return Response(serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Platforms"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int,
        ),
    ],
    responses=CompanySystemsSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_platform_software(request):
    """
    Получить ПО компании
    """
    try:
        company = get_company(request=request)
        company_id = company.id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    try:
        looking_for_company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response({"error": f"Компания с id={company_id} не найдена"}, status=404)

    serializer = CompanySystemsSerializer({
        "systems": looking_for_company.systems,
        "selex": looking_for_company.selex
    })

    return Response({
        "current": serializer.data,
        "available_systems": Company.SYSTEMS_CHOICES
    }, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Platforms"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int,
        ),
    ],
    request=CompanySystemsSerializer,
    responses=CompanySystemsSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["PATCH"])
def change_platform_software(request):
    """
    Изменить ПО компании \n
    systems на выбор: `AFI`, `Delpro`, `Dairy Comp`, `DairyPlan`, `Дашуля`,
    `Молоко 2.0`, `ARKA`, `М-комплекс`, `Musoft`, `Другие`
    """
    try:
        company = get_company(request=request)
        company_id = company.id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    try:
        looking_for_company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response({"error": f"Компания с id={company_id} не найдена"}, status=404)

    serializer = CompanySystemsSerializer(data=request.data, partial=True)
    if serializer.is_valid():
        validated_data = serializer.validated_data
        looking_for_company.systems = validated_data.get("systems", looking_for_company.systems)
        looking_for_company.selex = validated_data.get("selex", looking_for_company.selex)
        looking_for_company.save()

        return Response({
            "current": CompanySystemsSerializer({
                "systems": looking_for_company.systems,
                "selex": looking_for_company.selex
            }).data,
            "available_systems": Company.SYSTEMS_CHOICES
        }, status=status.HTTP_200_OK)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=["Platforms"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int
        ),
        OpenApiParameter(
            name="platform_id",
            description="id платформы",
            required=True,
            type=int,
        ),
    ],
    request=ChangeCompanyPlatformInfoSerializer,
    responses=ChangeCompanyPlatformInfoSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def change_platform_info(request):
    """Форма изменения данных о площадке компании"""
    # Проверка компании
    try:
        company = get_company(request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    # Проверка площадки
    platform_id = request.query_params.get("platform_id")
    if int(platform_id) < 0:
        return Response(
            {"error": "Id площадки не может быть отрицательным"},
            status=status.HTTP_400_BAD_REQUEST
        )

    result = get_platform_data(platform_id)
    if result is None:
        return Response(
            {"error": f"Площадка с ID {platform_id} не найдена"},
            status=status.HTTP_404_NOT_FOUND
        )
    platform_name = result.get("title", "")

    serializer = ChangeCompanyPlatformInfoSerializer(data=request.data)
    if serializer.is_valid():
        data = {
            "company_id": bitrix_id,
            "comment": serializer.validated_data.get("comment"),
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "recipient_fullname": "",
            "recipient_phone": "",
            "platform_name": platform_name,
            "platform_id": platform_id,
            "pin_purpose": "",
        }
        try:
            create_application(6, data, additional_data="(Изменение данных о площадке)")
            return Response(
                {"data": "Запрос на изменение данных о площадке компании успешно отправлен"},
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
