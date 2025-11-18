import httpx
import os
from dotenv import load_dotenv

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


# --- Сделки ---
def get_deal_by_id(deal_id: int) -> dict:
    """
    Получить сделку по id
    """
    url = WEBHOOK_EXTENDED_URL + "crm.deal.get"
    payload = {
        "id": deal_id
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            deal = resp.json().get("result", {})
            return deal

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе сделки: {e}")


# --- Площадки ---
def get_platform_data(platform_id: int) -> dict | None:
    url = WEBHOOK_URL + "crm.item.get"
    payload = {
        "entityTypeId": 'someEntityTypeId',
        "id": platform_id
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json().get("result").get("item", {})
            return result

    except httpx.HTTPError as e:
        print(f"[Bitrix ошибка] {e}")
        return None


# --- Прочее ---
def parse_float(value, default=0.0):
    if value is None:
        return float(default)
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value) if value != "" else float(default)
    except (ValueError, TypeError):
        return float(default)


def send_service_request(url, payload, smart_name):
    """
    Функция для отправки запроса в bitrix с обработкой всех ошибок,
    smart_name - смарт процесс из которого запрашиваем данные
    """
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
            raw_data = resp.json().get("result", {}).get("items", [])
            return raw_data

    except httpx.TimeoutException as e:
        raise RuntimeError(f"Таймаут при запросе {smart_name} из Bitrix24") from e
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"bitrix24 вернул ошибку {e.response.status_code}: {e.response.text}") from e
    except httpx.RequestError as e:
        raise RuntimeError(f"Сетевая ошибка при обращении к bitrix24: {e}") from e
    except Exception as e:
        raise RuntimeError(f"Непредвиденная ошибка при запросе {smart_name}: {e}") from e


def proceed_request_params(request_params):
    company = request_params["company"]
    bitrix_id = company.bitrix_id
    refresh_cache = request_params.get("refresh", False)
    return company, bitrix_id, refresh_cache
