import httpx
import os
import re
from dotenv import load_dotenv


load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


# --- Контакты bitrix ---
# Получить id контактов у компании
def get_contact_ids_for_company(bitrix_id: int) -> list[int]:
    """
    Возвращает список ID контактов, привязанных к компании
    """
    url = WEBHOOK_URL + "crm.company.contact.items.get"
    payload = {"id": bitrix_id}

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json().get("result", [])

            # Извлекаем только CONTACT_ID
            return [item["CONTACT_ID"] for item in data if "CONTACT_ID" in item]

    except httpx.HTTPError as e:
        print(f"Ошибка запроса к Bitrix24: {e}")
        return []


def clean_phone_number(value: str) -> str:
    if not value:
        return ""
    # Убираем всё кроме цифр
    digits = re.sub(r"\D+", "", str(value))
    return digits or ""


# Проверить роль
def is_director_related(post: str) -> bool:
    """
    Проверка, содержит ли поле POST ключевые слова: директор, зам, председатель
    """
    if not post:
        return False

    post_lower = post.lower()

    return (
        "директор" in post_lower
        or "председат" in post_lower
        or "зам" in post_lower
    )


# Пройти по всем id контактов компании и посмотреть их роли
def get_contacts_by_ids(contact_ids: list[int]) -> list[dict] | None:
    if not contact_ids:
        return None

    url = WEBHOOK_URL + "crm.contact.list.json"
    payload = {
        "filter": {
            "ID": contact_ids
        },
        "select": [
            "POST",  # Роль
            "LAST_NAME", "NAME", "SECOND_NAME",  # ФИО
            "PHONE",  # Телефон(ы)
            "EMAIL",  # Почта
        ]
    }
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        contacts = resp.json().get("result", [])

        # Фильтрация по ролям
        filtered = [c for c in contacts if is_director_related(c.get("POST", ""))]

        return filtered or None


# Получить поля контакта (для компании)
def fetch_contact_by_id(contact_id):
    url = WEBHOOK_EXTENDED_URL + "crm.contact.get"
    payload = {"id": contact_id}
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json().get("result")

            if isinstance(data, dict):
                return data
            return None

    except httpx.HTTPError:
        return None