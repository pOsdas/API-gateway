from django.core.exceptions import BadRequest
from rest_framework.request import Request

from app.models import Company


# --- Работа с внутренним и внешним id компании ---
def get_company_bitrix_id(company_id: int) -> int:
    """
    id -> bitrix_id
    """
    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        raise RuntimeError(f"Компания с id={company_id} не найдена")
    return company.bitrix_id


def get_company_id(bitrix_id: int) -> int:
    """
    bitrix_id -> id
    """
    try:
        company = Company.objects.get(bitrix_id=bitrix_id)
    except Company.DoesNotExist:
        raise RuntimeError(f"Компания с bitrix_id={bitrix_id} не найдена")
    return company.id


def get_company(request: Request) -> Company:
    """
    request -> company
    """
    company_id = request.query_params.get("company")
    if not company_id:
        raise RuntimeError("Не передан id компании")
    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        raise RuntimeError(f"Компания с id={company_id} не найдена")
    else:
        return company
