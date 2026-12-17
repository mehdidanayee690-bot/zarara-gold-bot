import re
import requests
from html.parser import HTMLParser

URL = "https://babazar.ir/"

class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.skip = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)
print("HTTP status:", response.status_code)
response.raise_for_status()

parser = PageText()
parser.feed(response.text)
page = " ".join(parser.parts)
page = re.sub(r"\s+", " ", page)

print("Page received:", len(response.text), "characters")
print("Page title:", re.search(
    r"<title[^>]*>(.*?)</title>",
    response.text,
    re.I | re.S
).group(1).strip() if re.search(
    r"<title[^>]*>(.*?)</title>",
    response.text,
    re.I | re.S
) else "Not found")

matches = list(re.finditer(
    r"(طلای?\s*)?(۱۸|18)\s*عیار|قیمت\s*طلا",
    page,
    re.I
))

print("Relevant sections found:", len(matches))

for match in matches[:8]:
    start = max(0, match.start() - 150)
    end = min(len(page), match.end() + 250)
    print("SECTION:", page[start:end])
