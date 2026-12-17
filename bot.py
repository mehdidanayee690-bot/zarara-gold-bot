
import re
import requests
from html.parser import HTMLParser

URL = "https://babazar.ir/"

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)
response.raise_for_status()

page = response.text

# Find GOLD18 price near its market symbol
pattern = (
    r'طلای\s*۱۸\s*عیار\s*GOLD18'
    r'.{0,100}?([\d,]+)'
)

match = re.search(pattern, page, re.S)

if not match:
    raise ValueError("قیمت طلای ۱۸ عیار پیدا نشد")

price = int(match.group(1).replace(",", ""))

if not 1_000_000 <= price <= 1_000_000_000:
    raise ValueError("قیمت دریافت‌شده معتبر نیست")

print("SOURCE: Babazar")
print("GOLD18 PRICE:", f"{price:,}", "Toman")
print("PRICE EXTRACTION: SUCCESS")
