from celery import shared_task
from celery.signals import worker_ready
import json
from django.conf import settings
from django.core.mail import send_mail
import logging

from time import sleep
# from .applications import fetch_applications_by_bitrix_id
from app.redis_client import redis_client

logger = logging.getLogger(__name__)


@shared_task
def update_all_company_deliveries():
    """
    Берем все компании, получаем их доставки с Bitrix и кладем в Redis
    """
    from app.models import Company
    companies = Company.objects.exclude(bitrix_id__isnull=True)
    for company in companies:
        bitrix_id = company.bitrix_id
        redis_key = f"deliveries:company:{company.id}"
        try:
            from app.api.v1.companies.deliveries import fetch_deliveries_by_bitrix_id
            raw_deliveries = fetch_deliveries_by_bitrix_id(bitrix_id)
            # Возьмем название компании
            from app.api.core import fetch_company
            raw_company = fetch_company(bitrix_id=bitrix_id)
            company_name: str = raw_company.get("TITLE")
            # сериализация
            from app.api.v1.companies.serializers import DeliveriesWrapperSerializer
            serializer = DeliveriesWrapperSerializer(
                raw_deliveries,
                many=True,
                context={"company_name": company_name}
            )
            deliveries = serializer.data
            # записываем в Redis на 20 минут
            redis_client.set(redis_key, json.dumps(deliveries), ex=settings.SMART_PROCESSES_CACHE_TTL)

            logger.info("Celery worker DONE, update_all_company_deliveries")

        except Exception as e:
            logger.error("Ошибка при обновлении доставок компании: %s: %s", company.id, e, exc_info=True)


@shared_task
def update_all_company_pins():
    """
    Берем все компании, получаем их закрепления с Bitrix и кладем в Redis
    """
    from app.models import Company
    companies = Company.objects.exclude(bitrix_id__isnull=True)
    for company in companies:
        bitrix_id = company.bitrix_id
        redis_key = f"pins:company:{company.id}"
        try:
            from app.api.v1.companies.pins import fetch_pins_by_bitrix_id
            raw_pins = fetch_pins_by_bitrix_id(bitrix_id=bitrix_id)
            # сериализация
            from app.api.v1.companies.serializers import PinsWrapperSerializer
            serializer = PinsWrapperSerializer(
                raw_pins,
                many=True,
            )
            pins = serializer.data
            # записываем в Redis на 20 минут
            redis_client.set(redis_key, json.dumps(pins), ex=settings.SMART_PROCESSES_CACHE_TTL)

            logger.info("Celery worker DONE, update_all_company_pins")

        except Exception as e:
            logger.error("Ошибка при обновлении закреплений компании: %s: %s", company.id, e, exc_info=True)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def update_catalog(self):
    """
    Обновляем каталог и кладем в Redis
    """
    try:
        from app.api.v1.companies.catalog import reload_full_catalog
        reload_full_catalog()
        logger.info("Celery worker DONE, update_catalog")

    except Exception as e:
        logger.error("Ошибка при обновлении каталога: %s: %s", e, exc_info=True)


@shared_task
def update_all_company_analytics():
    """
    Берем все компании, получаем их отсчеты с Alan и кладем в Redis
    """
    from app.models import Company
    companies = Company.objects.exclude(bitrix_id__isnull=True)
    for company in companies:
        bitrix_id = company.bitrix_id
        redis_key = f"analytics:company:{company.id}"
        try:
            # поиск и сериализация
            from app.api.v1.companies.analytics import get_company_analytics
            analytics = get_company_analytics(bitrix_id)

            # # записываем в Redis на 20 минут
            for report in analytics:
                redis_client.hset(redis_key, str(report["file_uuid"]), json.dumps(report))
            redis_client.expire(redis_key, settings.SMART_PROCESSES_CACHE_TTL)  # 20 минут

            logger.info("Celery worker DONE, update_all_company_analytics")

        except Exception as e:
            logger.error("Ошибка при обновлении отсчетов компании %s: %s", company.id, e, exc_info=True)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def update_tanais_catalog(self):
    """
    Обновляет и кеширует каталог tanais в redis из bitrix24
    """
    from app.api.core import save_tanais_catalog_to_redis, get_tanais_catalog
    catalog = get_tanais_catalog()
    save_tanais_catalog_to_redis(catalog)
    logger.info("Celery worker DONE: update_tanais_catalog")


@shared_task(bind=True, max_retries=3)
def send_email_task(self, email_type, subject, username, recipient, user_id, raw_password_link):
    """
    Отправляет письмо пользователю и сохраняет пароль
    """
    from app.models import User
    raw_password = redis_client.get(raw_password_link)

    logger.debug(f"Task started: user_id={user_id}, email_type={email_type}")
    logger.debug(f"Raw password fetched from Redis: {raw_password}")

    try:
        if email_type == "creation":
            message = (
                f"Мы рады сообщить, что для вас был создан личный кабинет.\n"
                f"Ваши данные для входа:\n"
                f"📧 Логин: {username}\n🔑 Пароль: {raw_password}\n"
                f"👉 Перейти в личный кабинет: your.link"
            )
        else:  # email_type == "editing"
            message = (
                f"Ваш пароль в личном кабинете на сайт был изменён.\n"
                f"Ваш новый пароль для входа в личный кабинет: \n"
                f"🔑 {raw_password}\n"
                f"👉 Перейти в личный кабинет: your.link"
            )
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        # Если успех
        user = User.objects.get(id=user_id)
        user.set_password(raw_password)
        user.email_sent = True
        user.save(update_fields=["password", "email_sent"])
        logger.info("Celery worker DONE: send_email_task to %s", recipient)
        return True
    except Exception as e:
        raise self.retry(exc=e, countdown=60)


@worker_ready.connect
def at_start(sender=None, **kwargs):
    if settings.DEBUG:
        logger.info("Celery worker READY, ничего не запускаю")
    else:
        logger.info("Celery worker READY, запускаю все такси при запуске сервера")
        sleep(5)
        update_all_company_analytics.apply_async()
        logger.info("Задача update_all_company_analytics поставлена в очередь")
        update_all_company_deliveries.apply_async()
        logger.info("Задача update_all_company_deliveries поставлена в очередь")
        # update_all_company_pins.apply_async()
        logger.info("Задача update_all_company_pins поставлена в очередь")

        # Тяжелые таски
        update_tanais_catalog.apply_async()
        logger.info("Задача update_tanais_catalog поставлена в очередь")
        update_catalog.apply_async()
        logger.info("Задача update_catalog поставлена в очередь")
