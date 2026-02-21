import re


def normalize_phone(phone: str) -> str | None:
    """Нормализует номер телефона в формат +996XXXXXXXXX.
    Принимает: +996555123456, 0555123456, 555123456
    Возвращает: +996555123456 или None если невалидный.
    """
    digits = re.sub(r'\D', '', phone)  # убираем всё кроме цифр

    if digits.startswith('996') and len(digits) == 12:
        return f'+{digits}'
    elif digits.startswith('0') and len(digits) == 10:
        return f'+996{digits[1:]}'
    elif len(digits) == 9:
        return f'+996{digits}'
    return None


def format_phone(phone: str) -> str:
    """Форматирует номер для отображения.
    +996555123456 -> 0555 123 456
    """
    if phone and phone.startswith('+996'):
        digits = phone[4:]
        if len(digits) == 9:
            return f"0{digits[:3]} {digits[3:6]} {digits[6:]}"
    return phone or ""
