# Закрепления
from typing import Optional
import base64
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter
import httpx
import re
import os
import json
from dotenv import load_dotenv
from django.conf import settings
from typing import List, Dict
import logging

from app.api.core import (
    get_smart_process_products, get_deal_by_id, fetch_pin, get_pin_id,
    format_pin_stage, send_service_request, create_application, proceed_request_params
)
from app.api.v1.companies.serializers import (
    PinsWrapperSerializer, PinsListResponseSerializer, PinsProductsSerializer, DeliveriesSerializer,
    PinDeliveryQuestionSerializer, SubmitDeliveryRequestSerializer, PinsListResponseParamsSerializer
)
# Подключаем redis
from app.redis_client import redis_client

logger = logging.getLogger(__name__)

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


@extend_schema(tags=["Debug (pins)"])
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_pins_metadata(request):
    """
    Получить все поля закреплений
    """
    url = WEBHOOK_URL + "crm.item.fields"
    payload = {
        "entityTypeId": 284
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


@extend_schema(
    tags=["Debug (pins)"],
    parameters=[
        OpenApiParameter(
            name="pin_id",
            description="id закрепления",
            required=True,
            type=int,
        ),
    ],
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_pin_by_id(request):
    """
    Получить все поля закрепления
    """
    pin_id = get_pin_id(request)
    try:
        data = fetch_pin(pin_id=pin_id)
        return Response(data, status=status.HTTP_200_OK)

    except RuntimeError as e:
        return Response(
            {"error": f"Ошибка при получении полей: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


# Вспомогательная функция
def fetch_pins_by_bitrix_id(bitrix_id):
    """
    Получить закрепления для компании
    """
    url = WEBHOOK_URL + "crm.item.list"
    payload = {
        "entityTypeId": 284,
        "filter": {
            "companyId": bitrix_id
        },
        "order": {
            "closedate": "DESC"
        },
        "select": [
            # Шапка
            "id",
            "title",
            "stageId",
            # Тело
            "ufCrmRegularity",
            "begindate",
            "closedate",
            "ufCrmTotalDoses",
            "ufCrmShippedDoses",
            "ufCrmShipmentRequired",
            "ufCrmShippedDeals",
        ]
    }

    return send_service_request(url, payload, "закреплений")


@extend_schema(
    tags=["Pins"],
    parameters=[PinsListResponseParamsSerializer],
    responses=PinsListResponseSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_pins_list_for_company(request):
    """
    Получить все закрепления для компании (для списка)
    """
    request_serializer = PinsListResponseParamsSerializer(data=request.query_params)
    request_serializer.is_valid(raise_exception=True)
    request_params = request_serializer.validated_data

    company, bitrix_id, refresh_cache = proceed_request_params(request_params)

    redis_key = f"pins:company:{company.id}"
    if refresh_cache not in ["false", "False", "0", 0, False]:
        try:
            redis_client.delete(redis_key)
        except Exception as e:
            logger.warning("Не удалось удалить redis-ключ pins: %s ", e)
            pass

    # Получаем данные из кеша
    cached_data: Optional[bytes] = redis_client.get(redis_key)
    if cached_data is not None:
        pins = json.loads(cached_data)
        logger.info("Получен список закреплений компании из redis")
    # Иначе запрашиваем данные из bitrix
    else:
        try:
            raw_pins = fetch_pins_by_bitrix_id(bitrix_id=bitrix_id)

            if not raw_pins:
                return Response(
                    {"total": 0, "deliveries": []},
                    status=status.HTTP_200_OK
                )

            serializer = PinsWrapperSerializer(
                raw_pins,
                many=True,
            )
            pins = serializer.data

            # Кешируем их даже если мало
            redis_client.set(redis_key, json.dumps(pins), ex=settings.SMART_PROCESSES_CACHE_TTL)  # 20 минут

            logger.info("Получен список закреплений компании из bitrix")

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

    response_serializer = PinsListResponseSerializer({
        "total": len(pins),
        "pins": pins
    })

    return Response(response_serializer.data, status=status.HTTP_200_OK)


# Для страницы товаров у закрепления
@extend_schema(
    tags=['Pins'],
    parameters=[
        OpenApiParameter(
            name="pin_id",
            description="id закрепления",
            required=True,
            type=int
        ),
    ],
    responses=PinsProductsSerializer
)
@permission_classes([IsAuthenticated])
@api_view(['GET'])
def get_tab_products(request):
    """
    Вывести товары на раздел товаров закрепления
    """
    pin_id = get_pin_id(request)
    if int(pin_id) > 0:
        try:
            pin_products = get_smart_process_products("short_code", pin_id)
        except RuntimeError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        serializer = PinsProductsSerializer(
            pin_products[0]['productRows'],
            many=True,
        )
        return Response(
            {
                "products": serializer.data,
            },
            status=status.HTTP_200_OK
        )

    return Response(
        {"error": "Pin_id должен быть больше 0"},
        status=status.HTTP_400_BAD_REQUEST
    )


# Для 'детального плана отгрузки' у закрепления
def get_pin_shipment_plan(pin_id):
    """
    Получить план отгрузки закрепления
    """
    url = WEBHOOK_EXTENDED_URL + "crm.item.list.json"
    payload = {
        "entityTypeId": 254,
        "filter": {
            "ufCrm8Pin": str(pin_id)
        }
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            shipment = resp.json().get("result", {}).get("items", [])
            total = resp.json().get("total", 0)
            return shipment, total

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе планов доставки: {e}")


# Для 'детального плана отгрузки' у закрепления
def clean_string(raw_string: str) -> list:
    """
    Получает строку вида \nKLEMZ: 60 доз\nNEW TWIST: 90 доз ...
    Выдает -> [['KLEMZ', 60], ['NEW TWIST', 90], ...]
    """
    pattern = r'(\n|^)([^:\n]+):\s*(\d+)\s*доз'
    matches = re.findall(pattern, raw_string)
    result = [{"name": match[1].strip(), "quantity": int(match[2])} for match in matches]
    return result


# Для 'детального плана отгрузки' у закрепления
def serialize_shipment_plan(shipment, total_months):
    """
    Обработать план отгрузки и выдать его по нужным месяцам
    """
    if isinstance(shipment, dict):
        shipment = [shipment]

    result = []
    current_month = 0

    while current_month < total_months and current_month < len(shipment):
        item = shipment[current_month]
        # Извлекаем товары
        total_quantity = 0
        raw_string: str | None = item.get("ufCrm8Plancontent", None)
        if raw_string is not None:
            products = clean_string(raw_string)
            total_quantity = sum(p["quantity"] for p in products)
        else:
            products = []

        result.append({
            "products": products,  # Товары и кол-во
            "month": item.get("ufCrm8Month", ""),  # Название месяца
            "total_quantity": total_quantity,  # Общее количество доз
        })
        current_month += 1

    return result


@extend_schema(
    tags=["Pins"],
    parameters=[
        OpenApiParameter(
            name="pin_id",
            description="id закрепления",
            required=True,
            type=int
        ),
        OpenApiParameter(
            name="months",
            description="Количество месяцев (12, 6 или 3) (по умолчанию = 3)",
            required=False,
            type=int
        ),
    ],
    responses={200: {
        "type": "object",
        "properties": {
            "shipment_plan": {
                "type": "array",
                "items": {
                    "type": "object",
                    "products": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "quantity": {"type": "integer"}
                            },
                            "required": ["name", "quantity"]
                        }
                    },
                    "month": {"type": "string"},
                    "total_quantity": {"type": "integer"}
                },
                "required": ["products", "month", "total_quantity"]
            }
        }
    }}
)
@permission_classes([IsAuthenticated])
@api_view(['GET'])
def get_tab_shipment_plan(request):
    """
    Вывести план отгрузок на раздел 'детальный план отгрузок' закрепления
    """
    pin_id = get_pin_id(request)
    # Валидируем months
    allowed = [12, 6, 3]
    try:
        months = int(request.GET.get("months", 3))
    except ValueError:
        return Response(
            {"error": "Параметр 'months' должен быть числом (3, 6 или 12)"},
            status=status.HTTP_400_BAD_REQUEST
        )
    if months not in allowed:
        return Response(
            {"error": "Указано неверное количество месяцев"},
            status=status.HTTP_400_BAD_REQUEST
        )
    # Получаем план доставок
    if int(pin_id) > 0:
        try:
            pin_plan, total = get_pin_shipment_plan(pin_id)
            if total > 0:
                monthly_pin_plan = serialize_shipment_plan(pin_plan, months)
            else:
                monthly_pin_plan = []
        except RuntimeError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        return Response(
            {
                "shipment_plan": monthly_pin_plan,
            },
            status=status.HTTP_200_OK
        )

    return Response(
        {"error": "Pin_id должен быть больше 0"},
        status=status.HTTP_400_BAD_REQUEST
    )


def build_simple_execution(flag, products_data):
    rows = products_data.get("productRows", [])
    out = []
    for p in rows:
        raw_qty = p.get("quantity")
        try:
            qty = int(raw_qty)
        except (TypeError, ValueError):
            qty = 0
        rec = {
            "id": p.get("productId"),
            "name": p.get("productName"),
            "pinned": qty,
        }
        if flag == "zeros":
            rec.update({"delivered": 0, "required": qty, "completion_percentage": 0})
        else:  # завершен
            rec.update({"delivered": qty, "required": 0, "completion_percentage": 100})
        out.append(rec)
    return out


def calculate_pin_execution(pin_id) -> List[Dict]:
    """
    Считает execution_by_quantity для закрепления pin_id
    """
    zeros = ["", "Отменено", "Черновик", "На согласовании"]  # Список статусов для закрепления
    allowed = [  # Список статусов 'ожидание оплаты' и 'завершено'
        "4", "C5:PAYWAITING", "C10:PAYWAITING", "C2:PAYWAITING",
        "C11:PREPAYMENT_INVOIC", "C4:WON", "C1:WON", "C3:WON",
        "C7:WON", "C11:WON", "C12:WON", "C15:WON", "WON",
        "C5:WON", "C10:WON", "C8:WON", "C2:WON", "C17:WON",
        "C1:FINAL_INVOICE", "C19:PREPAYMENT_INVOIC",
        "C12:UC_3YBPR4", "C4:EXECUTING", "DT1082_64:UC_XCJAOY",
        "C17:UC_9TE03X", "C19:WON", "C8:FINAL_INVOICE",
    ]
    # Получаем товары закрепления
    products_data, total = get_smart_process_products("Tb8", pin_id)
    if total == 0:
        return []

    # Определяем статус закрепления
    pin_data = fetch_pin(pin_id=pin_id)
    raw_stage = pin_data.get("item", {}).get("stageId", "")
    stage = format_pin_stage(raw_stage)

    # Обрабатываем 'нулевые' и 'готовые' стадии
    if stage in zeros:
        execution = build_simple_execution("zeros", products_data)
        return execution

    if stage == "Выполнено":
        execution = build_simple_execution("ready", products_data)
        return execution

    # Исполняется - агрегируем через сделки
    agg: Dict[str, Dict] = {}
    for p in products_data.get("productRows", []) or []:
        pid = p.get("productId")
        pinned_raw = p.get("quantity")
        try:
            pinned = int(pinned_raw)
        except (ValueError, TypeError):
            pinned = 0
        agg[pid] = {
            "id": pid,
            "name": p.get("productName"),
            "pinned": pinned,
            "delivered": 0,
        }

    # Для каждой исполняющейся сделки складываем delivered
    deals = filter_deals(pin_id)
    for d in deals:
        sid = d.get("STAGE_ID")
        if sid not in allowed:
            continue
        deal_id = d.get("ID")
        if not deal_id:
            continue

        # Получаем продукты сделки
        deal_data, _ = get_smart_process_products("D", deal_id)
        for item in deal_data.get("productRows", []) or []:
            pid = item.get("productId")
            raw_qty = item.get("quantity")
            try:
                qty = int(raw_qty)
            except (ValueError, TypeError):
                qty = 0
            if pid in agg:
                agg[pid]["delivered"] += qty

    # Собираем финальный список с расчетом required и %
    execution = []
    for rec in agg.values():
        pinned = rec["pinned"]
        delivered = rec["delivered"]
        required = max(0, pinned - delivered)
        pct = min(100, int((delivered / pinned) * 100)) if pinned > 0 else 0
        rec.update({"required": required, "completion_percentage": pct})
        execution.append(rec)

    return execution


@extend_schema(
    tags=['Pins'],
    parameters=[
        OpenApiParameter(
            name="pin_id",
            description="id закрепления",
            required=True,
            type=int,
        ),
    ],
)
@permission_classes([IsAuthenticated])
@api_view(['GET'])
def get_tab_execution_by_quantity(request):
    pin_id = get_pin_id(request)
    if int(pin_id) <= 0:
        return Response({"error": "pin_id должен быть > 0"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        execution = calculate_pin_execution(pin_id)
    except RuntimeError as e:
        return Response({"error": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    return Response({"execution": execution}, status=status.HTTP_200_OK)


def filter_deals(pin_id) -> list:
    """
    Отфильтровать сделки по id закрепления
    """
    url = WEBHOOK_EXTENDED_URL + "crm.deal.list"
    payload = {
        "filter": {
            "UF_CRM_PIN": int(pin_id)
        }
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            deals = resp.json().get("result", [])
            return deals

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при фильтре сделок: {str(e)}")


def filter_deliveries(deal_id) -> list:
    """
    Отфильтровать доставки по id сделки
    """
    url = WEBHOOK_EXTENDED_URL + "crm.item.list"
    payload = {
        "entityTypeId": 3124,
        "filter": {
            "PARENT_ID_2": int(deal_id)
        },
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            deliveries = resp.json().get("result", {}).get("items", [])
            return deliveries

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при фильтре доставок по сделке: {e}")


@extend_schema(
    tags=['Pins'],
    parameters=[
        OpenApiParameter(
            name="pin_id",
            description="id закрепления",
            required=True,
            type=int
        ),
    ],
)
@permission_classes([IsAuthenticated])
@api_view(['GET'])
def get_tab_deliveries(request):
    """
    Закрепление -> Сделка/и -> Доставка/и
    """
    pin_id = get_pin_id(request)
    if int(pin_id) > 0:

        # Получил сделки данного закрепления
        deals = filter_deals(pin_id)
        deliveries = []
        if deals:
            for deal in deals:
                # Получим доставки для каждой сделки
                deal_id = deal.get("ID")
                raw_deliveries = filter_deliveries(deal_id)
                if raw_deliveries:
                    deal_data = get_deal_by_id(deal_id)
                    doses_total = int(deal_data.get("UF_CRM_QUANTITY_DOSE") or 0)  # Спросить
                    doses_delivered = int(deal_data.get("UF_CRM_DEAL_3841864007254") or 0)
                    doses_left = doses_total - doses_delivered
                    if doses_left < 0:
                        doses_left = 0
                    serializer = DeliveriesSerializer(
                        raw_deliveries,
                        many=True,
                        context={"doses_delivered": doses_delivered, "doses_left": doses_left})
                    deliveries.extend(serializer.data)

            # Сортируем доставки и выдаем
            deliveries.sort(key=lambda d: d.get("delivery_date") or "", reverse=True)
            return Response(
                {"deliveries": deliveries},
                status=status.HTTP_200_OK,
            )
        else:
            # Доставок нет
            return Response(data=deliveries, status=status.HTTP_200_OK)

    return Response(
        {"error": "Pin_id должен быть больше 0"},
        status=status.HTTP_400_BAD_REQUEST
    )


@extend_schema(
    tags=["Pins"],
    parameters=[
        OpenApiParameter(
            name="pin_id",
            description="id закрепления",
            required=True,
            type=int,
        ),
    ],
    request=SubmitDeliveryRequestSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def submit_delivery_request(request):
    """
    Форма на оформление заявки на доставку
    """
    pin_id = request.query_params.get("pin_id")
    try:
        pin_id = int(pin_id)
    except (TypeError, ValueError):
        return Response({"error": "pin_id должен быть числом"}, status=status.HTTP_400_BAD_REQUEST)

    # Проверка закрепления
    try:
        fetch_pin(pin_id)
    except RuntimeError as e:
        return Response(
            {"error": f"Ошибка при запросе закрепления: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )

    serializer = SubmitDeliveryRequestSerializer(data=request.data)
    if serializer.is_valid():
        bitrix_id = serializer.data["bitrix_id"]
        data = {
            "company_id": bitrix_id,
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "platform_id": serializer.validated_data.get("platform_id"),
            "pin_id": pin_id,
            "pin_purpose": "",
            "comment": serializer.validated_data.get("comment"),
            "delivery_date": serializer.validated_data.get("delivery_date"),
        }
        try:
            create_application(3, data)
            return Response(
                {"data": "Заявка на доставку успешно оформлена"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=["Pins"],
    parameters=[
        OpenApiParameter(
            name="pin_id",
            description="id закрепления",
            required=True,
            type=int,
        ),
    ],
    request=PinDeliveryQuestionSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def pin_delivery_question(request):
    """
    Форма на вопрос по доставке из закрепления
    """
    pin_id = request.query_params.get("pin_id")
    try:
        pin_id = int(pin_id)
    except (TypeError, ValueError):
        return Response({"error": "pin_id должен быть числом"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        fetch_pin(pin_id)
    except RuntimeError as e:
        return Response(
            {"error": f"Ошибка при запросе закрепления: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )
    serializer = PinDeliveryQuestionSerializer(data=request.data)
    if serializer.is_valid():
        bitrix_id = serializer.data["bitrix_id"]
        data = {
            "company_id": bitrix_id,
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "comment": serializer.validated_data.get("comment"),
        }

        file = serializer.validated_data.get("file")
        file_names = []
        file_contents = []
        if file:
            content = file.read()
            encoded_content = base64.b64encode(content).decode("utf-8")

            file_names.append(file.name)
            file_contents.append(encoded_content)

        data["file_names"] = file_names
        data["file_contents"] = file_contents

        try:
            create_application(7, data, additional_data="(Вопрос по доставке)")
            return Response(
                {"data": "Вопрос успешно отправлен"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
