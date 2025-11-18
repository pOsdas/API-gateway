import httpx
from django.core.exceptions import BadRequest
from rest_framework.request import Request
import json
from django.conf import settings

import os
from dotenv import load_dotenv

# Подключаем redis
from app.redis_client import redis_client

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")


# --- Закрепления ---
def get_pin_id(request: Request) -> int:
    """
    request -> pin_id
    """
    pin_id = request.query_params.get("pin_id")
    if not pin_id:
        raise BadRequest("Не передан id закрепления")
    return pin_id


def fetch_pin(pin_id: int):
    url = WEBHOOK_URL + "crm.item.get"
    payload = {
        "entityTypeId": 254,
        "id": pin_id
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            fields = resp.json().get("result")
            return fields

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе закрепления: {e}")


# Обработать стадию и выдать ее читаемый вариант
def format_pin_stage(raw_stage):
    stage_map = {
        "DT254_23:NEW": "Черновик",
        "DT254_23:PREPARATION": "На согласовании",
        "DT254_23:CLIENT": "Исполняется",
        "DT254_23:FAIL": "Отменено",
        "DT254_23:SUCCESS": "Выполнено",
    }
    return stage_map.get(raw_stage, "")


def format_regularity_of_deliveries(raw_code: str):
    raw_code = str(raw_code)
    regularity_map = {
        "1": "Каждый месяц",
        "4": "Каждый 2-й месяц",
        "5": "Каждый 3-й месяц",
        "6": "Каждый 4-й месяц",
        "7": "Каждый 6-й месяц",
        "8": "Разовая отгрузка, Бронь годового объема Крупного клиента",
    }
    return regularity_map.get(raw_code, "")


def read_product_by_offer_from_redis(offer_id: str) -> dict | None:
    """Получить товар по offerId"""
    vendor_redis_key = settings.TANAIS_OFFER_REDIS_KEY
    product_json = redis_client.hget(vendor_redis_key, str(offer_id))
    if not product_json:
        print(f"Продукт {offer_id} ещё не загружен в кэш")
        return None
    try:
        return json.loads(product_json)
    except json.JSONDecodeError:
        print(f"Не удалось распарсить JSON для {offer_id}")
        return None
