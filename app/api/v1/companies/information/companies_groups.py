# Группы компаний
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema

from app.api.v1.companies.serializers import OneCompanySerializer, ReportSerializer
from app.models import User
from app.api.core import fetch_company, get_company_bitrix_id


def get_companies_data(user: User):
    companies_queryset = user.companies.all()
    combined = []

    for company in companies_queryset:
        cid = company.id
        bitrix_id = get_company_bitrix_id(cid)

        try:
            company_info = fetch_company(bitrix_id)
        except RuntimeError as e:
            # Логи
            continue

        if not isinstance(company_info, dict):
            continue

        item = company_info.copy()
        item["id"] = cid
        combined.append(item)
        # Проверка на группу компаний
        # group_company = company_info.get("UF_CRM_COMPANY_AGR_GROUP_COMPANY")

    return combined


class CompaniesGroupListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Companies group'],
        responses=OneCompanySerializer(many=True)
    )
    def get(self, request):
        """
        Получить информацию о списке компаний
        """
        # Проверка пользователя
        user = request.user
        assert isinstance(user, User)

        combined = get_companies_data(user)

        serializer = OneCompanySerializer(combined, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)


class CompaniesGroupInfoView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Companies group'],
        responses=ReportSerializer
    )
    def get(self, request):
        """
        Получить информацию о группе компаний
        """
        # Проверка пользователя
        user = request.user
        assert isinstance(user, User)

        combined = get_companies_data(user)

        serializer = OneCompanySerializer(combined, many=True)
        response_serializer = ReportSerializer(serializer.data)

        return Response(response_serializer.data, status=status.HTTP_200_OK)


