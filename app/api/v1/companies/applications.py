# Заявки
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter
import httpx
from typing import Optional
import json
import logging
import ssl
import os
from dotenv import load_dotenv

from app.api.core import get_application_id, send_service_request, proceed_request_params
from app.api.v1.companies.serializers import (
    ApplicationWrapperSerializer, ApplicationListResponseSerializer, ApplicationSerializer,
    ApplicationListResponseParamsSerializer,
)

# Подключаем redis
from app.redis_client import redis_client

logger = logging.getLogger(__name__)

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


@extend_schema(tags=['Debug (applications)'])
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_applications_fields_metadata(request):
    """
    Получить все поля заявок лк
    """
    url = WEBHOOK_URL + "crm.item.fields"
    payload = {
        "entityTypeId": 4124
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
    tags=["Debug (applications)"],
    parameters=[
        OpenApiParameter(
            name="application_id",
            description="id заявки",
            required=True,
            type=int,
        ),
    ],
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_application_by_id(request):
    """
    Получить одну заявку по ID
    (debug, не определяет категорию заявки)
    """
    url = WEBHOOK_URL + "crm.item.get"
    payload = {
        "entityTypeId": 4124,
        "id": get_application_id(request),
        "select": [
            "id",
            "title",
            "createdTime",
            "stageId",
            "ufCrmPin",
            "ufCrmComment",
            "categoryId",
        ]
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json().get("result", {}).get("item", {})
            return Response(data, status=status.HTTP_200_OK)

    except httpx.HTTPError as e:
        return Response(
            {"error": f"Ошибка при получении заявки: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


def fetch_applications_by_bitrix_id(bitrix_id):
    url = WEBHOOK_URL + "crm.item.list"
    payload = {
        "entityTypeId": 4124,
        "filter": {
            "companyId": bitrix_id
        },
        "order": {
            "createdTime": "DESC"
        },
        "select": [
            "id",
            "title",
            "createdTime",
            "stageId",
            "categoryId",
            "ufCrmPin",
            "ufCrmComment" 
            "ufCrmRecipientFullName",
            "ufCrmPhone",
            "ufCrmPinPurpose",
            "ufCrmAttachedFilesName",
            "ufCrmUnitName",
            "ufCrmDeliveryDate",
            "ufCrmUnit",
        ]
    }

    return send_service_request(url, payload, "заявок")


@extend_schema(
    tags=['Applications'],
    parameters=[ApplicationListResponseParamsSerializer],
    responses=ApplicationListResponseSerializer
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_list_of_company_applications(request):
    """
    Получить заявки_лк компании (для списка)
    """
    request_serializer = ApplicationListResponseParamsSerializer(data=request.query_params)
    request_serializer.is_valid(raise_exception=True)
    request_params = request_serializer.validated_data

    company, bitrix_id, _ = proceed_request_params(request_params)

    # Берем заявки из bitrix
    try:
        raw_applications = fetch_applications_by_bitrix_id(bitrix_id=bitrix_id)

        if not raw_applications:
            return Response(
                {"total": 0, "applications": []},
                status=status.HTTP_200_OK
            )

        serializer = ApplicationWrapperSerializer(raw_applications, many=True)
        applications = serializer.data

    except RuntimeError as e:
        message = str(e)
        if "HTTP 401" in message:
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
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    response_serializer = ApplicationListResponseSerializer({
        "total": len(applications),
        "applications": applications
    })

    return Response(response_serializer.data, status=status.HTTP_200_OK)


# Получить все нужные поля
def get_all_application_fields(application_id):
    """
    Получаем поля всех видов заявок и выдаем нужные
    """
    # Получаем все поля
    url = WEBHOOK_URL + "crm.item.get"
    payload = {
        "entityTypeId": 4124,
        "id": application_id,
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code >= 500:
                raise RuntimeError("Bitrix CRM недоступен")

            item = resp.json().get("result", {}).get("item")
            if not item:
                return None

            return item

    except ssl.SSLError as e:
        raise RuntimeError(f"Ошибка SSL при подключении к Bitrix: {e}")
    except httpx.HTTPError as e:
        raise RuntimeError(f"HTTP-ошибка при подключении к Bitrix: {e}")


@extend_schema(
    tags=['Applications'],
    parameters=[
            OpenApiParameter(
                name="application_id",
                description="id заявки",
                required=True,
                type=int,
            ),
        ],
    responses=ApplicationSerializer(many=True)
)
@permission_classes([IsAuthenticated])
@api_view(["GET"])
def get_company_application(request):
    """
    Получить заявку по id
    (prod, определяет категорию заявки и выдает только нужные поля)
    """
    application_id = request.query_params.get("application_id")
    try:
        data = get_all_application_fields(application_id=application_id)
        serializer = ApplicationSerializer(data)
        return Response(serializer.data, status=status.HTTP_200_OK)

    except RuntimeError as e:
        return Response(
            {"error": f"Ошибка при получении заявки: {str(e)}"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
