"""Routing helpers for Chinese vs non-Chinese travel queries."""
import re

_CJK = re.compile(r"[\u3400-\u9fff]")


def is_chinese_text(text: str | None) -> bool:
    """True when the text contains Chinese characters."""
    return bool(_CJK.search(text or ""))


def detect_currency(text: str | None) -> str:
    """Infer the currency requested in the user's input; default CNY."""
    t = text or ""
    if re.search(r"(?i)(USD|美元|\$)", t):
        return "USD"
    if re.search(r"(?i)(EUR|欧元|€)", t):
        return "EUR"
    if re.search(r"(?i)(GBP|英镑|£)", t):
        return "GBP"
    if re.search(r"(?i)(JPY|日元)", t):
        return "JPY"
    return "CNY"


def pick_hotel_agent(query: str) -> str:
    """Return 'hotels_cn' for Chinese input, otherwise 'hotels'."""
    return "hotels_cn" if is_chinese_text(query) else "hotels"
