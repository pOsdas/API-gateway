from redis import RedisError
from django.conf import settings
from app.redis_client import redis_client
import os
import json
from dotenv import load_dotenv
import httpx

load_dotenv(encoding="utf-8")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


def get_tanais_catalog():
    """
    Получить каталог для соотношения
    время ответа ~10 сек.
    """
    url = WEBHOOK_EXTENDED_URL + "tanais.alta.crm.catalog.getproductlist"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url)
            resp.raise_for_status()
            data = resp.json()
            result = data.get("result") or []
            return result

    except httpx.TimeoutException as e:
        raise RuntimeError("Таймаут при запросе внутреннего каталога из bitrix24") from e
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"HTTP {e.response.status_code}: {e.response.text}") from e
    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка сети при запросе к bitrix24: {e}") from e


def save_tanais_catalog_to_redis(catalog):
    """Записываем в Redis на 60 минут"""
    vendor_redis_key = settings.TANAIS_VENDOR_REDIS_KEY
    offer_redis_key = settings.TANAIS_OFFER_REDIS_KEY
    try:
        for product in catalog:
            # Кеш по vendorCode
            redis_client.hset(vendor_redis_key, str(product["vendorCode"]), json.dumps(product))
            # Кеш по offerId
            redis_client.hset(offer_redis_key, str(product["offerId"]), json.dumps(product))

        redis_client.expire(vendor_redis_key, settings.CATALOG_CACHE_TTL)  # 60 минут для vendor
        redis_client.expire(offer_redis_key, settings.CATALOG_CACHE_TTL)  # 60 минут для offer
    except RedisError as e:
        raise RuntimeError(f"Ошибка записи каталога tanais в Redis: {e}") from e
