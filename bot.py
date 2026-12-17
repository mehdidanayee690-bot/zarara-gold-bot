
import os
import re
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

PRICE_URL = "https://www.tgju.org/profile/geram18"

def get_gold_price():
    response = requests.get(
        PRICE_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=20
    )
    response.raise_for_status()

    html = response.text

    match = re.search(
        r'<span[^>]*data-col="info.last_price"[^>]*>(.*?)</span>',
        html,
        re.S
    )

    if not match:
        raise ValueError("قیمت در صفحه پیدا نشد")

    digits = re.sub(r"\D", "", match.group(1))

    if not digits:
        raise ValueError("قیمت معتبر نیست")

    return int(digits)

def main():
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    price = get_gold_price()

    print("ZarAra - Gold Price Test")
    print("Date:", now.strftime("%Y-%m-%d %H:%M"))
    print("18K Gold Price:", price)
    print("Unit must be verified before publication.")
    print("TEST ONLY - No channel message sent.")

if __name__ == "__main__":
    main()
