import httpx
import os
from dotenv import load_dotenv
from django.conf import settings
from redis.exceptions import RedisError

from app.models import Token
# Подключаем redis
from app.redis_client import redis_client

load_dotenv(encoding="utf-8")
ALAN_TOKENS_URL = os.getenv("ALAN_TOKENS_URL")
ALAN_REFRESH_URL = os.getenv("ALAN_REFRESH_URL")


def get_tokens():
    """Получить access и refresh токены"""
    payload = {
        "username": "username",
        "password": "password"
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(ALAN_TOKENS_URL, json=payload)
            resp.raise_for_status()

            data = resp.json()
            access_token = data.get("access")
            refresh_token = data.get("refresh")
            # Сохраним access в redis
            redis_client.set("thirdparty:access_token", access_token, ex=settings.ALAN_ACCESS_TTL)

            # Сохраним refresh в бд
            Token.objects.update_or_create(
                id=1,
                defaults={"refresh_token": refresh_token}
            )

            return access_token, refresh_token

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе токенов с alan: {e}")


def refresh_tokens():
    """
    Получить новый access через refresh
    (приходит и новый refresh)
    """
    try:
        # Достаем текущий refresh из базы
        token = Token.objects.get(id=1)
        refresh_token: str = token.refresh_token

        payload = {
            "refresh_token": refresh_token
        }

        with httpx.Client(timeout=10.0) as client:
            resp = client.post(ALAN_REFRESH_URL, json=payload)
            resp.raise_for_status()

            data = resp.json()
            access_token = data.get("access")
            new_refresh_token = data.get("refresh")

            # Обновляем refresh в базе
            token.refresh_token = new_refresh_token
            token.save(update_fields=["_refresh_token", "updated_at"])

            # Заменяем access в redis
            try:
                redis_client.delete("thirdparty:access_token")
            except RedisError as e:
                print(f"Ошибка при удалении ключа thirdparty:access_token: {e}")

            redis_client.set("thirdparty:access_token", access_token, ex=settings.ALAN_ACCESS_TTL)

            return access_token, refresh_token

    except Token.DoesNotExist:
        raise RuntimeError("Нет сохранённого refresh токена в базе")
    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при обновлении токенов с alan: {e}")

