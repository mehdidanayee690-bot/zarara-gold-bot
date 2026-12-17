
import re
import requests
import traceback
from html.parser import HTMLParser

try:
    response = requests.get(
        "https://babazar.ir/",
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    page = response.text

    print("Page length:", len(page))

    # Show the exact text around GOLD18
    match = re.search(r"GOLD18", page, re.I)

    if not match:
        raise ValueError("GOLD18 not found in HTML")

    start = max(0, match.start() - 300)
    end = min(len(page), match.end() + 500)

    print("TEXT AROUND GOLD18:")
    print(page[start:end])

except Exception:
    traceback.print_exc()
    raise
