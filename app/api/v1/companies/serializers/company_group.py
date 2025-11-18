import re
from rest_framework import serializers
from .company import ManagerSerializer


class CompanyDebtSerializer(serializers.Serializer):
    """Вложенный"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    debt = serializers.CharField()


class AnnualTurnoverSerializer(serializers.Serializer):
    """Вложенный"""
    seed_turnover = serializers.IntegerField(allow_null=True)
    sensors_turnover = serializers.IntegerField(allow_null=True)
    dc_turnover = serializers.IntegerField(allow_null=True)


class CompanyGroupSerializer(serializers.Serializer):
    company_info = CompanyDebtSerializer()
    annual_turnover = AnnualTurnoverSerializer()
    manager_fullname = serializers.CharField(allow_blank=True, allow_null=True)
    manager_phone = serializers.CharField(allow_blank=True, allow_null=True)


class OneCompanySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(source="TITLE")
    annual_turnover = serializers.IntegerField(source="REVENUE", allow_null=True)
    seed = serializers.SerializerMethodField()
    sensors = serializers.SerializerMethodField()
    dc = serializers.SerializerMethodField()
    livestock = serializers.IntegerField(source="UF_CRM_LIVESTOCK_TOTAL", allow_null=True)
    dairy_cows = serializers.IntegerField(source="UF_CRM_LIVESTOCK_MILKCOW", allow_null=True)
    heifers = serializers.IntegerField(source="UF_CRM_LIVESTOCK_HEIFER", allow_null=True)
    update_date = serializers.DateTimeField(source="UF_CRM_LIVESTOCK_UPDATE_DATE", allow_null=True)
    debt = serializers.SerializerMethodField(allow_null=True)
    manager_info = ManagerSerializer(source="*", required=False, allow_null=True, include_photo=True)

    def get_debt(self, obj):
        if obj.get("UF_OVERDUE_DEBT_SERVICE") != "":
            return int(obj.get("UF_OVERDUE_DEBT_SERVICE"))
        else:
            return 0

    def _parse_company_data(self, value: str) -> dict:
        seed = None
        sensors = None
        dc = None

        # убираем пробелы в числе и знак ₽
        def extract_num(pattern):
            match = re.search(pattern, value)
            if match:
                return int(match.group(1).replace(" ", ""))
            return None

        seed = extract_num(r"([\d\s]+)₽\s*Семя")
        sensors = extract_num(r"([\d\s]+)₽\s*Датчики")
        dc = extract_num(r"([\d\s]+)₽\s*Сервис")  # допустим DC = сервис ??

        return {
            "seed": seed,
            "sensors": sensors,
            "dc": dc,
        }

    def get_seed(self, obj):
        value = self._parse_company_data(obj.get("UF_CRM_1704667549")).get("seed")
        if value is None:
            return 0
        return value

    def get_sensors(self, obj):
        value = self._parse_company_data(obj.get("UF_CRM_17035667549")).get("sensors")
        if value is None:
            return 0
        return value

    def get_dc(self, obj):
        value = self._parse_company_data(obj.get("UF_CRM_17043667549")).get("dc")
        if value is None:
            return 0
        return value


class ReportSerializer(serializers.Serializer):
    debt_summary = serializers.SerializerMethodField()
    turnover_summary = serializers.SerializerMethodField()

    def get_debt_summary(self, obj):
        companies = obj
        total_debt = sum(c.get("debt", 0) for c in companies)
        company_debts = [
            {"name": c["name"], "debt": c.get("debt", 0)} for c in companies
        ]
        return {
            "total_debt": total_debt,
            "companies": company_debts
        }

    def get_turnover_summary(self, obj):
        companies = obj
        total_annual_turnover = sum(c.get("annual_turnover", 0) for c in companies)
        total_seed = sum(c.get("seed", 0) for c in companies)
        total_sensors = sum(c.get("sensors", 0) for c in companies)
        total_dc = sum(c.get("dc", 0) for c in companies)
        return {
            "total_annual_turnover": total_annual_turnover,
            "seed_turnover": total_seed,
            "sensors_turnover": total_sensors,
            "dc_turnover": total_dc,
        }
