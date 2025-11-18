# Заказы (доставки)
from typing import Optional
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter
import httpx
import os
import json
from dotenv import load_dotenv
from django.conf import settings
import logging

from app.api.v1.companies.serializers import (
    DeliveriesWrapperSerializer, DeliveriesListResponseSerializer,
    ChangeDeliveryRecipientSerializer, GetDeliveriesListForCompanyParamsSerializer
)
from app.api.core import (
    format_delivery_stage, get_smart_process_products, fetch_contact_by_id,
    get_platform_data, get_delivery_pin_data, get_product_details, serialize_recipient_info,
    format_product_section, fetch_company, send_service_request, create_application, proceed_request_params
)

# Подключаем redis
from app.redis_client import redis_client

logger = logging.getLogger(__name__)

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


@extend_schema(tags=["Debug (deliveries)"])
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_deliveries_metadata(request):
    """
    Получить все поля доставок
    """
    url = WEBHOOK_URL + "crm.item.fields"
    payload = {
        "entityTypeId": 3416
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            fields = resp.json().get("result", {})
            return Response(fields, status=resp.status_code)

    except httpx.HTTPError as e:
        return Response(
            {"error": f"Ошибка при получении полей: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


def fetch_delivery(delivery_id: int):
    url = WEBHOOK_URL + "crm.item.get"
    payload = {
        "entityTypeId": 3416,
        "id": delivery_id
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            fields = resp.json().get("result")
            return fields

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе доставки: {e}")


@extend_schema(
    tags=["Debug (deliveries)"],
    parameters=[
        OpenApiParameter(
            name="delivery_id",
            description="id доставки",
            required=True,
            type=int,
        ),
    ],
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_delivery_by_id_debug(request):
    """
    Получить все поля доставки (debug).
    Без последующей обработки
    """
    delivery_id = request.query_params.get("delivery_id")
    try:
        data = fetch_delivery(delivery_id=delivery_id)
        return Response(data, status=status.HTTP_200_OK)

    except RuntimeError as e:
        return Response(
            {"error": f"Ошибка при получении полей: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


def fetch_deliveries_by_bitrix_id(bitrix_id):
    """
    Получить доставки для компании
    """
    url = WEBHOOK_URL + "crm.item.list"
    payload = {
        "entityTypeId": 3416,
        "filter": {
            "companyId": bitrix_id
        },
        "order": {
            "ufCrm22DeliveryDate": "DESC"
        },
        "select": [
            # Шапка
            "id",
            "title",
            "stageId",
            # Тело
            "ufCrmDeliveryDate",  # Дата доставки
            "ufCrmUnit",  # id площадки
            "parentId2",  # Закрепление
        ]
    }

    return send_service_request(url, payload, "доставок")


@extend_schema(
    tags=["Deliveries"],
    parameters=[GetDeliveriesListForCompanyParamsSerializer],
    responses=DeliveriesListResponseSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_deliveries_list_for_company(request):
    """
    Получить все доставки для компании (для списка)
    """
    request_serializer = GetDeliveriesListForCompanyParamsSerializer(data=request.query_params)
    request_serializer.is_valid(raise_exception=True)
    request_params = request_serializer.validated_data

    company, bitrix_id, refresh_cache = proceed_request_params(request_params)

    redis_key = f"deliveries:company:{company.id}"
    # Сброс кеша по флагу
    if refresh_cache not in ["false", "False", 0, False]:
        try:
            redis_client.delete(redis_key)
        except Exception as e:
            logger.warning("Не удалось удалить redis-ключ deliveries: %s ", e)
            pass

    # Получаем данные из кеша
    cached_data: Optional[bytes] = redis_client.get(redis_key)

    if cached_data is not None:
        deliveries = json.loads(cached_data)
        logger.info("Получен список доставок компании из redis")
    # Иначе запрашиваем данные из bitrix
    else:
        try:
            raw_data = fetch_deliveries_by_bitrix_id(bitrix_id=bitrix_id)
            if not raw_data:
                return Response(
                    {"total": 0, "deliveries": []},
                    status=status.HTTP_200_OK
                )
            # Возьмем название компании
            raw_company = fetch_company(bitrix_id=bitrix_id)
            company_name: str = raw_company.get("TITLE")

            serializer = DeliveriesWrapperSerializer(
                raw_data,
                many=True,
                context={"company_name": company_name}
            )
            deliveries = serializer.data
            logger.info("Получен список доставок компании из bitrix")

            # Кешируем их даже если мало
            redis_client.set(redis_key, json.dumps(deliveries), ex=settings.SMART_PROCESSES_CACHE_TTL)  # 20 минут

        except RuntimeError as e:
            message = str(e)
            if "401" in message:
                return Response(
                    {"error": "Ошибка авторизации в bitrix24"},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            elif "Таймаут" in message:
                return Response(
                    {"error": message},
                    status=status.HTTP_504_GATEWAY_TIMEOUT
                )
            else:
                return Response(
                    {"error": message},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE
                )

    response_serializer = DeliveriesListResponseSerializer({
        "total": len(deliveries),
        "deliveries": deliveries
    })

    return Response(response_serializer.data, status=status.HTTP_200_OK)


def serialize_delivery_products(raw):
    result = []
    if isinstance(raw, list):
        for product in raw:
            # Обрабатываем вид номенклатуры
            product_id = product.get("productId")
            section = None
            if product_id:
                try:
                    raw_data = get_product_details(int(product_id))
                    raw_section_id = raw_data.get("SECTION_ID")
                    section_id = int(raw_section_id) if raw_section_id else 0
                    section = format_product_section(section_id)
                except (ValueError, TypeError, RuntimeError) as e:
                    # Не получилось достать вид номенклатуры, отдадим так
                    logger.warning("Не удалось получить вид номенклатуры: %s ", e)
                    pass
            result.append({
                "product_id": product_id,
                "name": product.get("productName"),
                "quantity": product.get("quantity", 0),
                "section": section,
            })
    return result


# Обработчик для одной доставки
def serialize_delivery_data(raw: dict, company_name: str) -> list:
    """
    Обрабатываем информацию для доставки по id
    """
    if isinstance(raw, dict):
        raw = [raw]

    result = []

    for delivery in raw:
        # Обрабатываем стадию
        raw_stage = delivery.get("stageId")
        if raw_stage:
            stage = format_delivery_stage(raw_stage)
        else:
            stage = None

        # Обрабатываем площадку и получателя
        platform_id = delivery.get("ufCrmUnit")
        recipient_fullname = None
        recipient_phone = None
        platform_name = None
        platform_address = None
        if platform_id:
            platform_id = int(platform_id)
            raw_platform = get_platform_data(platform_id=platform_id)
            platform_name = raw_platform.get("title", "") if raw_platform else None
            raw_platform_address = raw_platform.get("ufCrmAdres", "") if raw_platform else None
            platform_address = raw_platform_address.split("|")[0].strip()
            recipient_id = raw_platform.get("contactId")
            if recipient_id:
                recipient_data = fetch_contact_by_id(int(recipient_id))
                recipient_fullname, recipient_phone = serialize_recipient_info(recipient_data)

        # Получаем прикрепленные товары
        delivery_id = delivery.get("id")
        products = []
        try:
            raw_products, _ = get_smart_process_products("short_code", delivery_id)
            product_rows = raw_products.get("productRows", None)
            if product_rows:
                products = serialize_delivery_products(product_rows)
        except RuntimeError as e:
            logger.warning("Не удалось получить товары прикрепленные к доставке: %s ", e)
            pass

        # Обрабатываем pin_id и pin
        try:
            delivery_id_str = delivery.get("parentId2")
            pin_id, pin, shipped_doses = get_delivery_pin_data(delivery_id_str)
        except RuntimeError:
            pin_id, pin, shipped_doses = None, None, None

        result.append({
            # Шапка
            "id": delivery_id,
            "name": company_name,
            "delivery_name": delivery.get("title"),
            "stage": stage,
            # Доставка
            "platform_id": platform_id,
            "platform_name": platform_name,
            "platform_address": platform_address,
            # Получатель
            "recipient_name": recipient_fullname,
            "recipient_phone": recipient_phone,
            # Остальное
            "created_time": delivery.get("createdTime"),
            "delivery_date": delivery.get("ufCrm22DeliveryDate"),
            "pin_id": pin_id,
            "pin": pin,
            "doses_shipped": shipped_doses,
            "comment": delivery.get("ufCrm22Comment"),
            "products": products,
        })

    return result


@extend_schema(
    tags=["Deliveries"],
    parameters=[
        OpenApiParameter(
            name="delivery_id",
            description="id доставки",
            required=True,
            type=int,
        ),
    ],
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_delivery_by_id_prod(request):
    """
    Получить все поля доставки (prod).
    С последующей обработкой
    """
    delivery_id = request.query_params.get("delivery_id")
    try:
        raw_data = fetch_delivery(delivery_id=delivery_id).get("item", {})
        bitrix_id = raw_data.get("companyId", None)

        # Возьмем название компании
        if bitrix_id is None:
            return Response(
                {"error": f"Ошибка: доставка не привязана к компании"},
                status=status.HTTP_400_BAD_REQUEST
            )

        raw_company = fetch_company(bitrix_id=bitrix_id)
        company_name: str = raw_company.get("TITLE")

        data = serialize_delivery_data(raw_data, company_name)
        return Response(data, status=status.HTTP_200_OK)

    except RuntimeError as e:
        return Response(
            {"error": f"Ошибка при получении полей: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


@extend_schema(
    tags=["Deliveries"],
    parameters=[
        OpenApiParameter(
            name="delivery_id",
            description="id доставки",
            required=True,
            type=int,
        ),
    ],
    request=ChangeDeliveryRecipientSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def change_delivery_recipient(request):
    """
    Форма на изменение получателя доставки
    """
    delivery_id = request.query_params.get("delivery_id")
    try:
        delivery_id = int(delivery_id)
    except (TypeError, ValueError):
        return Response({"error": "delivery_id должен быть числом"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        fetch_delivery(delivery_id)
    except RuntimeError as e:
        return Response(
            {"error": f"Ошибка при изменении получателя доставки: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )
    serializer = ChangeDeliveryRecipientSerializer(data=request.data)
    if serializer.is_valid():
        bitrix_id = serializer.data["bitrix_id"]
        data = {
            "company_id": bitrix_id,
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "recipient_fullname": serializer.validated_data.get("recipient"),
            "recipient_phone": serializer.validated_data.get("phone_number"),
            "platform_name": "",
            "platform_id": "",
            "pin_purpose": "",
            "comment": "",
        }
        try:
            create_application(6, data, additional_data="(Изменение получателя доставки)")
            return Response(
                {"data": "Получатель доставки успешно изменен"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
