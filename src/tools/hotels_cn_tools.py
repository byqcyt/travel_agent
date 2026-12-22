"""Chinese hotel search tools (Tavily-backed, CNY by default).

Note: web search returns reference snippets, not live OTA inventory.
Every response carries a price credibility note so the agent never presents
them as real-time booking quotes.
"""
import os
import re
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_tavily import TavilySearch

load_dotenv()

PRICE_NOTE = (
    "价格说明：以上价格来自中文网络攻略/评测摘要，不是实时房态或实时报价。"
    "金额以摘要原文币种为准（默认按 CNY 人民币解读，若原文为 USD/美元/HKD 等请如实标注，"
    "不要自行换算成人民币）；最终房价请以携程/去哪儿/美团/酒店官网预订页面为准。"
)

_PRICE_RE = re.compile(r"(?:¥|￥|人民币|RMB)?\s?\d{2,5}\s?(?:元|/晚|块)")


def _tavily_cn(query: str, max_results: int = 6):
    if not os.getenv("TAVILY_API_KEY", "").strip():
        return []
    try:
        result = TavilySearch(max_results=max_results, topic="general").invoke(query)
    except Exception:
        return []
    if isinstance(result, dict):
        return result.get("results") or []
    return result if isinstance(result, list) else []


def _format_rows(rows, limit: int) -> str:
    # Prefer results that actually contain price figures over "login to see price" pages.
    rows = sorted(
        rows,
        key=lambda r: bool(_PRICE_RE.search((r.get("content") or "") + (r.get("title") or ""))),
        reverse=True,
    )
    lines = []
    for i, r in enumerate(rows[:limit], 1):
        title = (r.get("title") or "未命名结果").strip()
        url = r.get("url") or ""
        content = (r.get("content") or "").strip()[:550]
        lines.append(f"参考资料 {i}：{title}\n来源：{url}\n摘要：{content}")
    return "\n\n".join(lines)


@tool
def search_hotels_cn(
    city: str,
    check_in_date: str = "",
    check_out_date: str = "",
    currency: str = "CNY",
) -> str:
    """搜索中国城市或中文语境下的酒店推荐与参考价格（网络搜索，默认 CNY）。

    Args:
        city: 城市、区域或机场名，例如「杭州萧山机场」「上海外滩」。
        check_in_date: 入住日期 YYYY-MM-DD，可留空。
        check_out_date: 退房日期 YYYY-MM-DD，可留空。
        currency: 用户要求的币种，默认 CNY（人民币）；仅当用户输入明确提到
            美元/USD 等其他币种时才传对应值。

    Returns:
        中文网页搜索摘要 + 价格来源说明（非实时房价）。
    """
    dates = f"，{check_in_date} 入住至 {check_out_date} 退房" if check_in_date and check_out_date else ""
    currency_word = "元 人民币" if currency == "CNY" else currency
    q = f"{city} 酒店 价格 多少钱一晚 {currency_word} 推荐 评分 位置{dates}"
    rows = _tavily_cn(q, 8)
    if not rows:
        return f"未搜索到「{city}」的酒店信息，请尝试更具体的城市或区域名称。"
    return f"搜索词：{q}\n\n{_format_rows(rows, 6)}\n\n{PRICE_NOTE}"


@tool
def get_hotel_offers_cn(
    hotel_name: str,
    check_in_date: str = "",
    check_out_date: str = "",
    currency: str = "CNY",
    price_range: str = "",
) -> str:
    """查询指定酒店的中文网络参考报价（默认 CNY，非实时房态）。

    Args:
        hotel_name: 酒店名称，例如「杭州萧山机场亚朵酒店」。
        check_in_date: 入住日期 YYYY-MM-DD，可留空。
        check_out_date: 退房日期 YYYY-MM-DD，可留空。
        currency: 币种，默认 CNY；按用户输入中的币种要求填写。
        price_range: 可选价格区间，例如「300-500」。
    """
    dates = f"，{check_in_date} 入住至 {check_out_date} 退房" if check_in_date and check_out_date else ""
    budget = f"，预算 {price_range} {currency}" if price_range else ""
    currency_word = "元 人民币" if currency == "CNY" else currency
    q = f'"{hotel_name}" 房价 多少钱一晚 {currency_word}{budget}{dates}'
    rows = _tavily_cn(q, 6)
    if not rows:
        return f"未搜索到「{hotel_name}」的报价信息，请核对酒店名称。"
    return f"搜索词：{q}\n\n{_format_rows(rows, 5)}\n\n{PRICE_NOTE}"


@tool
def tavily_search_cn(query: str) -> str:
    """中文网络补充搜索，用于查询酒店设施、位置、口碑等细节。"""
    if not query or not query.strip():
        return "请提供搜索内容。"
    rows = _tavily_cn(query.strip(), 5)
    if not rows:
        return "未搜索到相关信息。"
    return _format_rows(rows, 5)
