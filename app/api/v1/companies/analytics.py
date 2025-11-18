# Аналитика
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter
import httpx
import os
import logging
import json
from dotenv import load_dotenv
from django.conf import settings
from redis.exceptions import RedisError

from app.api.core import get_company, create_application, get_tokens, refresh_tokens, proceed_request_params
from app.api.v1.companies.serializers import (
    AnalyticsWrapperSerializer, AnalyticsListResponseSerializer, AnalyticSubscribeSerializer,
    AnalyticConsultationSerializer, AnalyticsListResponseParamsSerializer
)

# Подключаем redis
from app.redis_client import redis_client

logger = logging.getLogger(__name__)

load_dotenv(encoding="utf-8")
ALAN_REPORT_URL = os.getenv("ALAN_REPORT_URL")


def get_company_analytics(bitrix_id):
    try:
        access_token = redis_client.get("thirdparty:access_token")
    except RedisError as e:
        raise RuntimeError(f"Ошибка при взятии ключа access_token: {str(e)}")

    # Проверка access_token
    if not access_token:
        try:
            access_token, _ = refresh_tokens()
        except RuntimeError:
            access_token, _ = get_tokens()

    url = ALAN_REPORT_URL + f"?bitrix_id={bitrix_id}"
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code == 404:
                return []

            if resp.status_code == 401:
                raise httpx.HTTPStatusError(
                    "Ошибка авторизации в Alan (401)",
                    request=resp.request,
                    response=resp
                )
            resp.raise_for_status()
            raw_data = resp.json()

            serializer = AnalyticsWrapperSerializer(raw_data, many=True)
            analytics = serializer.data
            return analytics

    except httpx.TimeoutException as e:
        raise RuntimeError("Таймаут при запросе отсчетов из Alan") from e
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"HTTP {e.response.status_code}: {e.response.text}") from e
    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка сети при запросе к Alan: {e}") from e


def get_analytic_by_id(company_id: int, analytic_id: str):
    redis_key = f"analytics:company:{company_id}"
    raw_report = redis_client.hget(redis_key, analytic_id)
    if raw_report:
        try:
            report = json.loads(raw_report)
            return report
        except json.JSONDecodeError:
            return None
    else:
        return None


@extend_schema(
    tags=["Analytics"],
    parameters=[AnalyticsListResponseParamsSerializer],
    responses=AnalyticsListResponseSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_analytics_list_for_company(request):
    """
    Получить список отсчетов для компании
    """
    # Получаем bitrix_id
    request_serializer = AnalyticsListResponseParamsSerializer(data=request.query_params)
    request_serializer.is_valid(raise_exception=True)
    request_params = request_serializer.validated_data

    company, bitrix_id, refresh_cache = proceed_request_params(request_params)

    redis_key = f"analytics:company:{company.id}"
    # Сброс кеша по флагу
    if refresh_cache not in ["false", "False", "0", 0, False]:
        try:
            redis_client.delete(redis_key)
        except Exception as e:
            logger.warning("Не удалось удалить redis-ключ analytics: %s ", e)
            pass

    # Получаем данные из кеша
    cached_data = redis_client.hgetall(redis_key)

    if cached_data:
        analytics = [json.loads(v) for v in cached_data.values()]
        logger.info("Получен список отсчетов компании из redis")
    # Иначе запрашиваем данные из alan
    else:
        try:
            analytics = get_company_analytics(bitrix_id)

            if not analytics:
                return Response(
                    {"total": 0, "analytics": []},
                    status=status.HTTP_200_OK
                )

            # Кешируем для поиска
            for report in analytics:
                redis_client.hset(redis_key, str(report["file_uuid"]), json.dumps(report))
            redis_client.expire(redis_key, settings.SMART_PROCESSES_CACHE_TTL)  # 20 минут

            logger.info("Получен список доставок компании из alan")

        except RuntimeError as e:
            message = str(e)
            if "HTTP 401" in message:
                return Response(
                    {"error": "Ошибка авторизации при запросе к Alan"},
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
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

    response_serializer = AnalyticsListResponseSerializer({
        "total": len(analytics),
        "analytics": analytics
    })

    return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Analytics"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int
        ),
    ],
    request=AnalyticSubscribeSerializer,
    responses=AnalyticSubscribeSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def subscribe(request):
    """Форма подписки на расширенный отсчет"""
    try:
        company = get_company(request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    serializer = AnalyticSubscribeSerializer(data=request.data)
    if serializer.is_valid():
        data = {
            "company_id": bitrix_id,
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "duration": serializer.validated_data.get("month_count"),
            "comment": serializer.validated_data.get("comment"),
        }
        try:
            create_application(4, data)
            return Response(
                {"data": "Запрос на расширенную подписку успешно отправлен"},
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=["Analytics"],
    parameters=[
        OpenApiParameter(
            name="company",
            description="id компании",
            required=True,
            type=int
        ),
    ],
    request=AnalyticConsultationSerializer,
    responses=AnalyticConsultationSerializer,
)
@permission_classes([IsAuthenticated])
@api_view(["POST"])
def consultation(request):
    """Форма консультации по отсчету"""
    try:
        company = get_company(request)
        bitrix_id = company.bitrix_id
    except RuntimeError as e:
        return Response({"error": str(e)}, status=404)

    serializer = AnalyticConsultationSerializer(data=request.data)
    if serializer.is_valid():
        data = {
            "company_id": bitrix_id,
            "company_name": serializer.validated_data.get("company_name"),
            "user_fullname": serializer.validated_data.get("user_fullname"),
            "comment": serializer.validated_data.get("comment"),
        }
        try:
            create_application(5, data)
            return Response(
                {"data": "Запрос на консультацию успешно отправлен"},
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
