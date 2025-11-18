import httpx
import os
from dotenv import load_dotenv
from urllib.parse import urljoin, urlparse, parse_qs

load_dotenv(encoding="utf-8")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_EXTENDED_URL = os.getenv("WEBHOOK_EXTENDED_URL")
CATALOG_BASE_URL = os.getenv("CATALOG_BASE_URL")
CATALOG_TOKEN = os.getenv("CATALOG_TOKEN")


def get_smart_process_products(
        smart_process_short_code: str,
        owner_id: int,
):
    """
    Получить товары прикрепленные к смарт-процессу
    """
    url = WEBHOOK_EXTENDED_URL + "crm.item.productrow.list"
    payload = {
        "filter": {
            "=ownerType": f"{smart_process_short_code}",
            "=ownerId": owner_id
        }
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            products = resp.json().get("result", {})
            total = resp.json().get("total", 0)
            return products, total

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе списка товаров: {str(e)}")


def get_product_details(product_id: int):
    """
    Получить все данные продукта
    """
    url = WEBHOOK_EXTENDED_URL + "crm.product.get.json"
    payload = {
        "id": product_id
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            info = resp.json().get("result", {})
            return info

    except httpx.HTTPError as e:
        # print(f"Ошибка во время получения товара: {e}, {resp.text}")
        raise RuntimeError(f"Ошибка во время получения товара: {e}, {resp.text}")


def format_product_property(product_property: int) -> str:
    """
    Обработать вид номенклатуры
    """
    property_map = {
        1: "Доставка",
        2: "Материалы",
        3: "Продукция",
        31: "Продукция",
        32: "Продукция",
        4: "Семя",
        51: "Сосуд",
        52: "Сосуд",
        53: "Сосуд",
        61: "Товар",
        62: "Товар",
        71: "Семя",
        72: "Семя",
        73: "Семя",
        81: "Услуга",
        82: "Услуга",
        83: "Услуга",
        9: "Эмбрион",
        10: "Молозиво",
    }
    return property_map.get(product_property, "")


def format_product_section(category_id: int) -> str:
    category_map = {
        # Семя
        71: "seed", 72: "seed", 73: "seed", 74: "seed", 75: "seed",
        76: "seed",
        # Услуги
        392: "services", 118: "services", 121: "services", 1734: "services",
        12: "services", 1072: "services", 6432: "services",
        # Товары
        522: "goods", 159: "goods", 6: "goods", 1064: "goods", 1307: "goods",
        1427: "goods", 61: "goods", 15: "goods", 1726: "goods",
        # Обучение
        127: "education"
        # IT-решения
        # ...
    }
    return category_map.get(category_id, "Неизвестная категория")


# Вспомогательная функция
def build_catalog_url(path: str | None) -> str | None:
    """
    >>> build_catalog_url("/api/.../.../?bull_id=bull_id") -> '.../api/.../.../?bull_id=<id>&token=<token>'
    """
    if not path:
        return None
    clean = path.replace(r"\/", "/").replace("/api", "/")
    clean = clean.lstrip("/")
    base = CATALOG_BASE_URL + "/"
    url = urljoin(base, clean)
    if "token" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}token={CATALOG_TOKEN}"
    return url


def get_seed_basic_data(seed_url: str | None) -> dict:
    """
    Получить базовые данные о быке
    """
    if seed_url is None:
        return {}

    url = build_catalog_url(seed_url)
    if not url:
        return {}

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.json() or {}

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе basic data: {e}") from e


def get_seed_detailed_data(proofs: dict | None) -> dict:
    """
    Получить подробные данные о быке
    """
    if proofs is None:
        return {}

    proof_url = None
    for p in proofs.values():
        current = p.get("Current")
        if current in (True, "True", "true", "1", 1):
            proof_url = p.get("APIProofURL")
            break

    if not proof_url:
        return {}

    url = build_catalog_url(proof_url)
    if not url:
        return {}

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.json() or {}

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе detailed data: {e}") from e


def get_goods_detailed_data(product_id) -> dict:
    url = urljoin(CATALOG_BASE_URL, f"equipment/.../?item_id={product_id}&token={CATALOG_TOKEN}")

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.json() or {}

    except httpx.HTTPError as e:
        raise RuntimeError(f"Ошибка при запросе goods detailed data: {e}") from e
