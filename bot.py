
import re
import requests
import traceback

try:
    response = requests.get(
        "https://babazar.ir/",
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    page = response.text

    pattern = (
        r'href="/markets/GOLD18".*?'
        r'طلای ۱۸ عیار.*?'
        r'<span[^>]*>\s*([\d,]+)\s*</span>'
    )

    match = re.search(pattern, page, re.S)

    if not match:
        raise ValueError("قیمت GOLD18 پیدا نشد")

    price = int(match.group(1).replace(",", ""))

    if not 1_000_000 <= price <= 1_000_000_000:
        raise ValueError("قیمت دریافت‌شده معتبر نیست")

    print("SOURCE: Babazar")
    print("GOLD18 PRICE:", f"{price:,}", "Toman")
    print("PRICE EXTRACTION: SUCCESS")

except Exception:
    traceback.print_exc()
    raise
