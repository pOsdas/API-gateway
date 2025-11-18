from django.core.exceptions import BadRequest
from rest_framework.request import Request
import os
from dotenv import load_dotenv
import httpx
import json
from app.redis_client import redis_client
from django.conf import settings

load_dotenv(encoding="utf-8")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


# --- Заявки лк ---
def get_application_id(request: Request):
    application_id = request.query_params.get("application_id")
    if not application_id:
        raise BadRequest("Не передан id заявки")
    return application_id


# Отформатировать стадию для заявки лк
def format_application_stage(raw_stage):
    """
    NEW - создано, IN_PROGRESS - в работе, SUCCESS - завершено, FAIL - отменено
    """
    stage_map = {
        "NEW": "Создано",
        "IN_PROGRESS": "В работе",
        "SUCCESS": "Исполнена",
        "FAIL": "Отменено"
    }
    for key, value in stage_map.items():
        if key in raw_stage:
            return value
    return ""


# Отформатировать стадию для заявки лк (2 отдельные категории)
def format_another_applications_stage(raw_stage):
    """
    NEW - вопрос, IN_PROGRESS - в работе, SUCCESS - завершено, FAIL - отменено
    """
    stage_map = {
        "NEW": "Создано",
        "IN_PROGRESS": "В работе",
        "SUCCESS": "Исполнена",
        "FAIL": "Отменено"
    }
    for key, value in stage_map.items():
        if key in raw_stage:
            return value
    return ""


# Отформатировать воронку(категорию) для заявки лк
def format_application_category(raw_category: str):
    """
    1 - Из корзины, 2 - На закрепление, 3 - Из закрепления
    4 - На расширенный отсчет, 5 - На консультацию
    """
    stage_map = {
        "90": "Из корзины",
        "91": "На закрепление",
        "92": "Из закрепления",
        "93": "На расширенный отсчет",
        "94": "На консультацию",
        "101": "На изменение данных",
        "102": "Вопрос",
    }
    for key, value in stage_map.items():
        if key in raw_category:
            return value
    return ""


# Для заявки 'из закрепления'
def serialize_from_pin_products(raw):
    if isinstance(raw, dict):
        raw = [raw]

    result = []
    total_quantity = 0

    for product in raw:
        quantity = product.get("quantity", 0)
        total_quantity += quantity

        result.append({
            "product_id": product.get("productId"),
            "name": product.get("productName"),
            "quantity": product.get("quantity", 0),
        })

    return result, total_quantity


# Для заявки 'из корзины'
def serialize_from_cart_products(raw):
    if isinstance(raw, dict):
        raw = [raw]

    result = []

    for product in raw:
        result.append({
            "product_id": product.get("productId"),
            "name": product.get("productName"),
            "quantity": product.get("quantity", 0),
            "price": product.get("price", 0),
        })

    return result


def get_application_category(category):
    category_map = {
        1: "Из корзины",
        2: "На закрепление",
        3: "Из закрепления",
        4: "На расширенный отчет",
        5: "На консультацию",
        6: "На изменение данных",
        7: "Вопрос",
    }
    return category_map.get(category, "Неизвестная категория")


def validate_category(category_id) -> int | None:
    allowed = [1, 2, 3, 4, 5, 6, 7, 8]
    return category_id if category_id in allowed else None


def send_to_bitrix(payload: dict) -> dict:
    url = WEBHOOK_EXTENDED_URL + "crm.item.add"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при создании заявки в Bitrix: {e}") from e


def add_products_to_bitrix(rows_payload: dict) -> dict:
    url = WEBHOOK_EXTENDED_URL + "crm.item.productrow.set"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=rows_payload)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при прикреплении товаров к заявке: {e}") from e


def _read_product_from_redis(article: str) -> dict | None:
    """Получить товар по vendorCode"""
    vendor_redis_key = settings.TANAIS_VENDOR_REDIS_KEY
    product_json = redis_client.hget(vendor_redis_key, str(article))
    if not product_json:
        print(f"Продукт {article} ещё не загружен в кэш")
        return None
    try:
        return json.loads(product_json)
    except json.JSONDecodeError:
        print(f"Не удалось распарсить JSON для {article}")
        return None


def get_product_id(article: str) -> int | None:
    product = _read_product_from_redis(article)
    if product:
        pid = product.get("productId")
        try:
            return int(pid) if pid is not None else None
        except (TypeError, ValueError):
            return None
    return None


def _build_payload(fields: dict) -> dict:
    return {
        "entityTypeId": 'someEntityTypeId',
        "fields": fields
    }


def create_cart_application(data: dict):
    # Создаем заявку
    fields = {
        "title": f"Заявка из корзины {data["company_name"]}",
        "companyId": data["company_id"],
        "ufCrm38LkUser": data["user_fullname"],
        "ufCrm38Comment": data["comment"],
        "categoryId": 1,
    }
    payload = _build_payload(fields)
    try:
        response = send_to_bitrix(payload)
        item_id = response["result"]["item"]["id"]

        # Добавляем товары
        if data.get("seeds"):
            product_rows = []
            for seed in data["seeds"]:
                article = seed["article"]
                if not article:
                    continue
                product_id = get_product_id(article)
                if not product_id:
                    continue
                product_rows.append({
                    "productId": product_id,
                    "productName": seed["name"],
                    "quantity": float(seed["count"])
                })

            rows_payload = {
                "ownerType": "ownerType",
                "ownerId": item_id,
                "productRows": product_rows
            }

            return add_products_to_bitrix(rows_payload)

    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки из корзины: {e}") from e


def create_in_pin_application(data: dict):
    fields = {
        "title": f'Заявка на закрепление {data["company_name"]}',
        "companyId": data["company_id"],
        "ufCrm38LkUser": data["user_fullname"],
        "ufCrm38PinPurpose": data["pin_purpose"],
        "ufCrm38Comment": data["comment"],
        "categoryId": 2,
    }
    payload = _build_payload(fields)
    try:
        return send_to_bitrix(payload)
    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки на закрепление: {e}") from e


def create_from_pin_application(data: dict):
    fields = {
        "title": f'Заявка из закрепления {data["company_name"]}',
        "companyId": data["company_id"],
        "ufCrm38LkUser": data["user_fullname"],
        "ufCrm38Unit": data["platform_id"],
        "ufCrm38Pin": data["pin_id"],
        "ufCrm38DeliveryDate": data["delivery_date"],
        "ufCrm38Comment": data["comment"],
        "categoryId": 3,
    }
    payload = _build_payload(fields)
    try:
        return send_to_bitrix(payload)
    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки из закрепления {e}") from e


def create_extended_report_application(data: dict):
    fields = {
        "title": f'Заявка на расширенный отсчет {data["company_name"]}',
        "companyId": data["company_id"],
        "ufCrm38LkUser": data["user_fullname"],
        "ufCrm38Comment": data["comment"],
        "ufCrm38Duration": data["duration"],
        "categoryId": 4,
    }
    payload = _build_payload(fields)
    try:
        return send_to_bitrix(payload)
    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки на расширенный отсчет {e}") from e


def create_consultation_application(data: dict):
    fields = {
        "title": f'Заявка на консультацию по отсчету {data["company_name"]}',
        "companyId": data["company_id"],
        "ufCrm38LkUser": data["user_fullname"],
        "ufCrm38Comment": data["comment"],
        "categoryId": 5,
    }
    payload = _build_payload(fields)
    try:
        return send_to_bitrix(payload)
    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки на консультацию по отсчету {e}") from e


def create_change_info_application(data: dict, additional_data: str | None = None):
    if additional_data:
        title = f'Заявка на изменение данных {data["company_name"]}, {additional_data}'
    else:
        title = f'Заявка на изменение данных {data["company_name"]}'
    fields = {
        "title": title,
        "companyId": data["company_id"],
        "ufCrm38LkUser": data["user_fullname"],
        "ufCrm38RecipientFullName": data["recipient_fullname"],
        "ufCrm38Phone": data["recipient_phone"],
        "ufCrm38UnitName": data["platform_name"],
        "ufCrm38Unit": data["platform_id"],
        "ufCrm38PinPurpose": data["pin_purpose"],
        "ufCrm38Comment": data["comment"],
        "categoryId": 6,
    }
    payload = _build_payload(fields)
    try:
        return send_to_bitrix(payload)
    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки на изменение данных: {e}") from e


def create_question_application(data: dict, additional_data: str | None = None):
    if additional_data:
        title = f'Заявка по вопросу {data["company_name"]}, {additional_data}'
    else:
        title = f'Заявка по вопросу {data["company_name"]}'
    fields = {
        "title": title,
        "companyId": data["company_id"],
        "ufCrm38LkUser": data["user_fullname"],
        # файл
        "ufCrm38AttachedFilesName": data["file_names"],
        "ufCrm_38_ATTACHED_FILES_BASE64": data["file_contents"],
        # ---
        "ufCrm38Comment": f"Обращение: {data["comment"]}",
        "categoryId": 7,
    }
    payload = _build_payload(fields)
    try:
        return send_to_bitrix(payload)
    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки по вопросу: {e}") from e


def create_lk_application(data: dict):
    fields = {
        "title": f"Заявка на создание личного кабинета",
        "ufCrm38RecipientFullName": data["user_fullname"],
        "ufCrm38Phone": data["phone"],
        "ufCrm38Email": data["email"],
        "ufCrm38Company": data["legal_name"],
        "ufCrm38ReqInn": data["inn"],
        "ufCrm38Comment": data["comment"],
        "categoryId": 8,
    }
    payload = _build_payload(fields)
    try:
        return send_to_bitrix(payload)
    except RuntimeError as e:
        raise RuntimeError(f"Ошибка при создании заявки на вступление в лк: {e}") from e


def create_application(application_type: int, data: dict, additional_data: str | None = None):
    category = validate_category(application_type)
    if category:
        # Общие поля
        user_fullname = data["user_fullname"]
        comment = data["comment"]

        if category == 1:
            return create_cart_application(
                data={
                    "company_id": data["company_id"],
                    "company_name": data["company_name"],
                    "user_fullname": user_fullname,
                    "seeds": data["seeds"],
                    "comment": comment,
                }
            )
        if category == 2:
            return create_in_pin_application(
                data={
                    "company_id": data["company_id"],
                    "company_name": data["company_name"],
                    "user_fullname": user_fullname,
                    "pin_purpose": data["pin_purpose"],
                    "comment": comment,
                }
            )
        elif category == 3:
            return create_from_pin_application(
                data={
                    "company_id": data["company_id"],
                    "company_name": data["company_name"],
                    "user_fullname": user_fullname,
                    "platform_id": data["platform_id"],
                    "delivery_date": data["delivery_date"],
                    "pin_id": data["pin_id"],
                    "pin_purpose": data["pin_purpose"],
                    "comment": comment,
                }
            )
        elif category == 4:
            return create_extended_report_application(
                data={
                    "company_id": data["company_id"],
                    "company_name": data["company_name"],
                    "user_fullname": user_fullname,
                    "comment": comment,
                    "duration": data["duration"],
                }
            )
        elif category == 5:
            return create_consultation_application(
                data={
                    "company_id": data["company_id"],
                    "company_name": data["company_name"],
                    "user_fullname": user_fullname,
                    "comment": comment,
                }
            )
        elif category == 6:
            return create_change_info_application(
                data={
                    "company_id": data["company_id"],
                    "company_name": data["company_name"],
                    "user_fullname": user_fullname,
                    "recipient_fullname": data["recipient_fullname"],
                    "recipient_phone": data["recipient_phone"],
                    "platform_name": data["platform_name"],
                    "platform_id": data["platform_id"],
                    "pin_purpose": data["pin_purpose"],
                    "comment": comment,
                },
                additional_data=additional_data
            )
        elif category == 7:
            return create_question_application(
                data={
                    "company_id": data["company_id"],
                    "company_name": data["company_name"],
                    "user_fullname": user_fullname,
                    "file_names": data["file_names"],
                    "file_contents": data["file_contents"],
                    "comment": comment,
                },
                additional_data=additional_data
            )
        elif category == 8:
            return create_lk_application(
                data={
                    "user_fullname": user_fullname,
                    "email": data["email"],
                    "phone": data["phone"],
                    "legal_name": data["legal_name"],
                    "inn": data["inn"],
                    "comment": comment,
                }
            )

    raise RuntimeError("Заявка не создана, проверьте правильность данных и категории")
