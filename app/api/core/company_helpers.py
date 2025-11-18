import re
import httpx
import os
from dotenv import load_dotenv

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")


# --- Компании ---
def remove_after_pipe(data: tuple) -> str:
    """
    Удаляет всё после символа '|' в строке (включая сам символ)
    """
    raw_text = data[0]
    return raw_text.split('|')[0].strip()


def get_companies(next_cursor: int | None = None):
    """
    Получить компании из bitrix
    """
    url = WEBHOOK_URL + "crm.company.list.json"
    payload = {
        "select": [
            # Базовые
            "ID",
            "TITLE",  # Название
            # Задолженность
            "UF_OVERDUE_DEBT_SERVICE",  # Просроченная задолженность
            # Обороты
            "REVENUE",  # Годовой оборот
            "CURRENCY_ID",  # Валюта (RUB)
            "UF_CRM_1705467549",  # Годовой оборот детально
            # Поголовье
            "UF_CRM_LIVESTOCK_TOTAL",  # Поголовье общее
            "UF_CRM_LIVESTOCK_MILKCOW",  # Молочные коровы
            "UF_CRM_LIVESTOCK_HEIFER",  # Телки
            "UF_CRM_LIVESTOCK_UPDATE_DATE",  # Дата обновления поголовья
            # Контакты предприятия
            "PHONE",  # Телефон
            "EMAIL",  # E‑mail
            # Реквизиты
            "ADDRESS",  # Фактический адрес
            "UF_ADDRESS_TRIBAL_REGISTER",  # Юридический адрес
            "INDUSTRY",  # Бизнес регион (используется под регион)
            # Сервис‑менеджеры
            "UF_CRM_1705989706",  # Сервисный менеджер (ID пользователя)
        ],
        "filter": {},
    }

    # курсор
    if next_cursor is not None:
        payload["start"] = next_cursor

    with httpx.Client(timeout=10.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return {
            "result": data.get("result", []),
            "next": data.get("next", None),
            "total": data.get("total", 0)
        }


def extract_bitrix_companies():
    """
    Получить все компании из bitrix
    """
    total = None
    next_cursor = 0
    companies = []

    while True:
        try:
            page = get_companies(next_cursor=next_cursor)

            raw_companies = page["result"]
            next_cursor = page.get("next")
            if total is None:
                total = page.get("total", 0)

            # Форматируем каждую компанию
            from app.api.v1.companies.serializers import CompanyDataSerializer
            serializer = CompanyDataSerializer(
                raw_companies,
                many=True,
                context={"directors": []}
            )
            companies.extend(serializer.data)

            if not next_cursor:
                break

            if next_cursor >= total:
                break
            next_cursor += 50

        except Exception as e:
            raise

    return {
        "companies": companies,
        "total": total
    }


# Получить информацию о менеджере
def get_user_info(user_id: str):
    url = WEBHOOK_EXTENDED_URL + "user.get"
    payload = {
        "filter": {"ID": user_id}
    }
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        result = resp.json().get("result", [])

        if not result:
            return None

        user = result[0]

        full_name = " ".join(filter(None, [
            user.get("LAST_NAME", ""),  # Фамилия
            user.get("NAME", ""),  # Имя
            user.get("SECOND_NAME", "")  # Отчество
        ]))

        # Телефон
        phone = (
            user.get("WORK_PHONE") or
            user.get("PERSONAL_PHONE") or
            user.get("PERSONAL_MOBILE")
        )
        # Фотография
        photo = (
            user.get("PERSONAL_PHOTO")
        )

        return {
            "full_name": full_name.strip(),
            "phone": phone,
            "email": user.get("EMAIL"),
            "photo": photo
        }


# Получить из детального годового оборота только суммы
def format_revenue_details(raw_text: str) -> list[list]:
    """
    Суммы в формате [int, str]
    """
    lines = raw_text.splitlines()
    result = []

    for line in lines:
        line = line.strip()
        if '₽' not in line:
            continue

        # Разбиваем на сумму и остальное
        match = re.match(r"([\d\s]+)₽\s*(.+)", line)
        if match:
            amount_str, label = match.groups()
            amount = int(amount_str.replace(" ", ""))
            result.append([amount, label])

    return result


def fetch_company(bitrix_id: int):
    """
    fetch company по bitrix_id
    """
    url = WEBHOOK_URL + "crm.company.get"
    payload = {
        "id": int(bitrix_id)
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json().get("result")
            return data

    except httpx.TimeoutException:
        raise RuntimeError("Таймаут при запросе компании в Bitrix")
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"Bitrix вернул ошибку {e.response.status_code}: {e.response.text}") from e
    except httpx.RequestError as e:
        raise RuntimeError(f"Сетевая ошибка при обращении к Bitrix: {e}") from e
    except Exception as e:
        raise RuntimeError(f"Непредвиденная ошибка при запросе компании: {e}") from e
