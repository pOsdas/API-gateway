# Каталог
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
from urllib.parse import urljoin
import logging

from app.api.v1.companies.serializers import (
    PinApplicationFromCatalogSerializer, CartSerializer, ProductCatalogParamsSerializer,
    BullDetailedDataSerializer,
)
from app.api.core import (
    get_seed_basic_data, get_seed_detailed_data, parse_float, get_goods_detailed_data,
    create_application,
)
# Подключаем redis
from app.redis_client import redis_client

logger = logging.getLogger(__name__)

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")
CATALOG_BASE_URL = os.getenv("CATALOG_BASE_URL")
CATALOG_TOKEN = os.getenv("CATALOG_TOKEN")
REDIS_KEY = "catalog"


def get_bull_by_id(bull_id: str):
    """
    Получить подробную информацию по быку из altagenetics
    """
    url = CATALOG_BASE_URL + f".../.../?bull_id={bull_id}&token=" + CATALOG_TOKEN
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            fields = resp.json()

    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка HTTP {e.response.status_code} для bull_id={bull_id}: {e.response.text}")
        return None

    except (httpx.RequestError, ValueError) as e:
        logger.error(f"Ошибка при запросе данных для bull_id={bull_id}: {e}")
        return None

    if "Error" in fields:
        logger.warning(f"Бык не найден bull_id={bull_id}: {fields}")
        return None

    return fields


@extend_schema(tags=["Debug (catalog)"])
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_catalog_metadata(request):
    """
    Получить все поля товара из каталога
    """
    try:
        bull_data = get_bull_by_id(bull_id="243")  # 243 просто для примера
        return Response(bull_data, status=status.HTTP_200_OK)

    except httpx.HTTPError as e:
        return Response(
            {"error": f"Ошибка при получении полей: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    except Exception as e:
        return Response(
            {"error": f"Непредвиденная ошибка: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def serialize_name_description(raw_data: dict | None = None):
    """
    Обработать title и intro что-бы убрать лишние символы
    """
    if raw_data:
        name: str = raw_data.get("title", "")
        description: str = raw_data.get("intro", "")
        name: str = name.replace("КРС\r\n", "").replace("&nbsp;", "").rstrip()
        description: str = description.replace("КРС\r\n", "").replace("&nbsp;", "").rstrip()
    else:
        name = ""
        description = ""

    return name, description


def serialize_seed(product_first: dict | None, product_second: dict | None):
    """
    Обработка товара из секции 'семя'
    """
    product_first = product_first or {}
    product_second = product_second or {}

    fat = parse_float(product_second.get("PTAF"))
    protein = parse_float(product_second.get("PTAP"))
    milk = parse_float(product_second.get("PTAM"))
    tpi = parse_float(product_second.get("IDX"))
    nms = parse_float(product_second.get("NM"))
    sce = parse_float(product_second.get("SCE"))

    image_path = product_first.get("ImageURL") or ""
    photo = urljoin(CATALOG_BASE_URL.replace("/api/", ""), image_path.lstrip("/"))

    return {
        "id": product_first.get("bull_id"),
        "naab": product_first.get("NAABCode", None),
        "name": product_first.get("Name", None),
        "photo": photo,
        "quantity": None,
        "fat_percentage": fat,
        "protein_percentage": protein,
        "milk_yield": milk,
        "tpi": tpi,
        "nms": nms,
        "calving": sce,
        "section": "seed",
    }


def serialize_products_data(raw_data: dict):
    """
    Обработка товара из секции 'товары'
    """
    images = []
    images_path = raw_data.get("images") or raw_data.get("image") or []
    if isinstance(images_path, str):
        images_path = [images_path]

    for image in images_path:
        photo = urljoin(CATALOG_BASE_URL.replace("/api/", ""), image.lstrip("/"))
        images.append(photo)

    return {
        "id": raw_data.get("item_id"),
        "name": raw_data.get("title"),
        "description": raw_data.get("intro"),
        "photos": images,
        "section": "goods",
    }


def serialize_service_data(raw_data: dict | None = None):
    """
    Обработка товара из секции 'услуги'
    """
    raw_data = raw_data or {}

    name, description = serialize_name_description(raw_data)

    return {
        "id": raw_data.get("item_id"),
        "name": name,
        "description": description,
        "content": raw_data.get("content", ""),
        "section": "services",
    }


def serialize_solutions_data(raw_data: dict | None = None):
    """
    Обработка товара из секции 'it-решения'
    """
    raw_data = raw_data or {}

    name, description = serialize_name_description(raw_data)

    images = []
    images_path = raw_data.get("images") or raw_data.get("image") or []
    if isinstance(images_path, str):
        images_path = [images_path]

    for image in images_path:
        photo = urljoin(CATALOG_BASE_URL.replace("/api/", "/"), image.lstrip("/"))
        images.append(photo)

    return {
        "id": raw_data.get("item_id"),
        "name": name,
        "description": description,
        "content": raw_data.get("content", ""),
        "photos": images,
        "section": "it-solutions",
    }


def serialize_education_data(raw_data: dict | None = None):
    """
    Обработка товара из секции 'обучение'
    """
    raw_data = raw_data or {}

    name, description = serialize_name_description(raw_data)

    images = []
    images_path = raw_data.get("images") or raw_data.get("image") or []
    if isinstance(images_path, str):
        images_path = [images_path]

    for image in images_path:
        photo = urljoin(CATALOG_BASE_URL.replace("/api/", "/"), image.lstrip("/"))
        images.append(photo)

    schedule_data = []
    schedule = raw_data.get("schedule") or []
    for item in schedule:
        schedule_data.append({
            "start": item.get("start"),
            "end": item.get("end"),
            "place_form": item.get("place_form")
        })

    return {
        "id": raw_data.get("item_id"),
        "name": name,
        "description": description,
        "content": raw_data.get("content", ""),
        "schedules": schedule_data,
        "photos": images,
        "section": "education",
    }


def serialize_catalog(raw_data: dict, key: str) -> list:
    """
    Выдать данные для каталога в удобном формате
    """
    result = []
    if not isinstance(raw_data, dict):
        return result

    for source_key, product in raw_data.items():
        if not isinstance(product, dict):
            continue
        if key == "seed":
            try:
                raw_seed_data_first: dict = get_seed_basic_data(product.get("APIBullURL"))
            except Exception:
                raw_seed_data_first = {}
            try:
                raw_seed_data_second: dict = get_seed_detailed_data(raw_seed_data_first.get("Proofs"))
            except Exception:
                raw_seed_data_second = {}
            data = serialize_seed(raw_seed_data_first, raw_seed_data_second)
            result.append({
                **data
            })
        if key == "goods":
            item_id = product.get("item_id")
            if not item_id:
                continue
            try:
                raw_data: dict = get_goods_detailed_data(item_id)
            except Exception:
                raw_data = {}
            data = serialize_products_data(raw_data)
            result.append({
                **data,
            })
        if key == "services":
            raw_api_item_url = product.get("APIItemURL")
            if not raw_api_item_url:
                continue
            try:
                raw_service_data: dict = get_seed_basic_data(raw_api_item_url)
            except Exception:
                raw_service_data = {}
            data = serialize_service_data(raw_service_data)
            result.append({
                **data
            })
        if key == "it-solutions":
            raw_api_item_url = product.get("APIItemURL")
            if not raw_api_item_url:
                continue
            try:
                raw_solutions_data: dict = get_seed_basic_data(raw_api_item_url)
            except Exception:
                raw_solutions_data = {}
            data = serialize_solutions_data(raw_solutions_data)
            result.append({
                **data
            })
        if key == "education":
            raw_api_item_url = product.get("APIItemURL")
            if not raw_api_item_url:
                continue
            try:
                raw_education_data: dict = get_seed_basic_data(raw_api_item_url)
            except Exception:
                raw_education_data = {}
            data = serialize_education_data(raw_education_data)
            result.append({
                **data
            })

    return result


# Обновление каталога
def reload_full_catalog():
    """
    Загружает весь каталог,
    вызывать раз в час через celery
    """
    urls = {
        "seed": CATALOG_BASE_URL + ".../?token=" + CATALOG_TOKEN,
        "goods": CATALOG_BASE_URL + ".../?token=" + CATALOG_TOKEN,
        "services": CATALOG_BASE_URL + ".../?token=" + CATALOG_TOKEN,
        "it-solutions": CATALOG_BASE_URL + ".../?token=" + CATALOG_TOKEN,
        "education": CATALOG_BASE_URL + ".../?token=" + CATALOG_TOKEN,
    }

    all_products = []

    for key, url in urls.items():
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.get(url)
                resp.raise_for_status()
                raw_data = resp.json()
        except httpx.HTTPError as e:
            print(f"Ошибка при запросе данных: {e}")
            continue
        except Exception as e:
            print(f"Неожиданная ошибка: {e}")
            continue

        # Обработка
        chunk = serialize_catalog(raw_data, key)
        all_products.extend(chunk)

    # Сохраняем в redis
    try:
        redis_client.set(REDIS_KEY, json.dumps(all_products), ex=settings.CATALOG_CACHE_TTL)  # redis на 1 час
        print(f"Каталог сохранен в Redis под ключом '{REDIS_KEY}'")
    except Exception as e:
        logger.error("Ошибка при сохранении каталога в redis: %s ", e)
        raise RuntimeError(f"Ошибка при сохранении данных в кэш: {e}") from e


@extend_schema(
    tags=["Catalog"],
    parameters=[ProductCatalogParamsSerializer],
    responses={
            200: {
                "type": "object",
                "properties": {
                    "count": {"type": "integer"},
                    "result": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "name": {"type": "string"},
                                "section": {"type": "string"},
                                "photo": {"type": "object"},
                                "article": {"type": "string"},
                                "quantity": {"type": "integer"},
                                "tpi": {"type": "number"},
                                "nms": {"type": "number"},
                            },
                            "required": ["id", "name", "section"]
                        }
                    }
                },
                "required": ["count", "result"]
            }
    }
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def product_catalog(request):
    """
    Вывести товары из раздела нужного раздела \n
    """
    section_filter = request.GET.get("section")
    if not section_filter:
        return Response(
            {"error": "Вы не указали раздел товаров (section)"},
            status=status.HTTP_400_BAD_REQUEST
        )
    # Сброс кеша по флагу
    try:
        refresh = request.query_params.get("refresh", False)
    except ValueError:
        refresh = False

    if refresh not in ["false", "False", 0, False]:
        try:
            redis_client.delete(REDIS_KEY)
            reload_full_catalog()
        except Exception as e:
            return Response(
                {"error": f"Не удалось обновить каталог: {e}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

    # Забираем весь список из Redis
    try:
        raw = redis_client.get(REDIS_KEY)
    except Exception as e:
        return Response(
            {"error": f"Ошибка доступа к Redis: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    if not raw:
        # первый заход – заливаем и пробуем ещё раз
        logger.info("Каталог не найден в redis, пробую еще раз")
        try:
            reload_full_catalog()
            raw = redis_client.get(REDIS_KEY)
        except Exception as e:
            return Response({"error": f"Каталог недоступен: {e}"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    try:
        products: list[dict] = json.loads(raw)
    except json.JSONDecodeError:
        return Response({"error": "Повреждён кеш каталога"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    if section_filter:
        products = [p for p in products if p.get("section") == section_filter]

    return Response({
        "count": len(products),
        "result": products
    }, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Catalog"],
    request=PinApplicationFromCatalogSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def create_pin_application_from_catalog(request):
    """
    Форма на оформление заявки на закрепление из каталога
    """
    serializer = PinApplicationFromCatalogSerializer(data=request.data)
    if serializer.is_valid():
        bitrix_id = serializer.data["bitrix_id"]
        data = {
            "company_id": bitrix_id,
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "pin_purpose": serializer.validated_data.get("pin_goal"),
            "comment": serializer.validated_data.get("comment"),
        }
        try:
            create_application(2, data)
            return Response(
                {"data": "Заявка на закрепление успешно создана"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=["Catalog"],
    request=CartSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def cart_registration(request):
    """
    Форма на оформление корзины
    """
    serializer = CartSerializer(data=request.data)
    if serializer.is_valid():
        bitrix_id = serializer.data["bitrix_id"]
        data = {
            "company_id": bitrix_id,
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "seeds": serializer.validated_data.get("seeds"),
            "comment": serializer.data["combined_comment"],
        }
        try:
            create_application(1, data)
            return Response(
                {"data": "Корзина успешно оформлена"},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=["Catalog"],
    parameters=[
        OpenApiParameter(
            name="bull_id",
            description="id быка",
            required=True,
            type=int,
        ),
    ],
    responses=BullDetailedDataSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_detailed_bull_info(request):
    """
    Подробная информация по быку
    """
    bull_id = request.query_params.get("bull_id")
    if not bull_id:
        return Response({"error": "Не передан bull_id"}, status=400)

    # Основная информация
    bull_data = get_bull_by_id(bull_id)
    if not bull_data:
        return Response(
            {"error": f"Бык с id={bull_id} не найден"},
            status=status.HTTP_404_NOT_FOUND
        )
    # Показатели
    try:
        proofs_data: dict = get_seed_detailed_data(bull_data.get("Proofs"))

    except Exception:
        proofs_data = {}

    # Склейка
    merged = bull_data.copy()
    for key, value in proofs_data.items():
        if value is not None:  # только не-None значения
            merged[key] = value

    serializer = BullDetailedDataSerializer(merged)
    return Response(serializer.data, status=status.HTTP_200_OK)

