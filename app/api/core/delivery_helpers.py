import re

from .helpers import get_deal_by_id
from .pin_helpers import fetch_pin


# --- Доставки ---
def format_delivery_stage(raw_stage):
    """
    Обработать стадию доставки и выдать ее читаемый вариант
    """
    stage_map = {
        "DT276_66:NEW": "Обработка",
        "DT276_66:PREPARATION": "Обработка",
        "DT276_66:DELIVERY": "В пути",
        "DT276_66:SUCCESS": "Завершено",
        "DT276_66:FAIL": "Отменено",
    }
    return stage_map.get(raw_stage, "")


def get_delivery_pin_data(deal_id_str: str | int):
    """
    Выдает pin_id, pin и shipped_doses
    """
    pin_id = None
    pin = None
    shipped_doses = None
    if not deal_id_str:
        pass
    else:
        try:
            deal_id = int(deal_id_str)
            deal_data = get_deal_by_id(deal_id)
            pin_id = deal_data.get("UF_CRM_PIN")
            if pin_id is not None:
                pin_id = int(pin_id)
                pin_data = fetch_pin(pin_id=pin_id)
                pin = pin_data.get("item", {}).get("title", "")
                shipped_doses = pin_data.get("item", {}).get("ufCrmShippedDoses", 0)
        except (ValueError, TypeError, RuntimeError) as e:
            raise RuntimeError(f"Ошибка во время получения pin, pin_id, shipped_doses для доставки: {str(e)}") from e

    return pin_id, pin, shipped_doses


# Обработчик для получателя доставки
def serialize_recipient_info(contact_info):
    if isinstance(contact_info, dict):
        last_name = contact_info.get("LAST_NAME", "") or ""
        name = contact_info.get("NAME", "") or ""
        second_name = contact_info.get("SECOND_NAME", "") or ""
        full_name_parts = [part.strip() for part in [last_name, name, second_name] if part.strip()]
        full_name = " ".join(full_name_parts)
        if not full_name:
            full_name = None

        phone_number = None
        phones = contact_info.get("PHONE", [])
        if isinstance(phones, list) and phones:
            # Берем первый номер из списка
            first_phone_entry = phones[0]
            if isinstance(first_phone_entry, dict):
                raw_phone = first_phone_entry.get("VALUE", "")
                if raw_phone:
                    phone_number = re.sub(r'\D', '', raw_phone)

        return full_name, phone_number
