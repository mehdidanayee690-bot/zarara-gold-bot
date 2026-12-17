
import os
import re
import sys
import traceback
import requests
import jdatetime

from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display

BOT_TOKEN = os.environ.get("BALE_BOT_TOKEN")
CHANNEL = "@ZarAraOnlineGoldGallery"
SOURCE_URL = "https://babazar.ir/"

WIDTH, HEIGHT = 1080, 1350
GOLD = (232, 183, 75)
BLACK = (8, 7, 5)

def rtl(text):
    return get_display(arabic_reshaper.reshape(str(text)))

def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise FileNotFoundError("Persian font not found")

def get_price():
    r = requests.get(
        SOURCE_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    r.raise_for_status()

    card = re.search(
        r'href="/markets/GOLD18".*?</a>',
        r.text,
        re.I | re.S
    )
    if not card:
        raise ValueError("GOLD18 not found")

    m = re.search(
        r'<span[^>]*>\s*([\d,]+)\s*</span>',
        card.group(0),
        re.I | re.S
    )
    if not m:
        raise ValueError("Gold price not found")

    price = int(m.group(1).replace(",", ""))

    if not 1_000_000 <= price <= 1_000_000_000:
        raise ValueError("Invalid gold price")

    return price

def create_poster(price):
    img = Image.new("RGB", (WIDTH, HEIGHT), BLACK)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle(
        (35, 35, 1045, 1315),
        radius=35,
        outline=GOLD,
        width=5
    )

    def center(y, text, size, color):
        f = get_font(size)
        t = rtl(text)
        box = draw.textbbox((0, 0), t, font=f)
        x = (WIDTH - (box[2] - box[0])) // 2
        draw.text((x, y), t, font=f, fill=color)

    center(140, "✦", 100, GOLD)
    center(290, "گالری طلای آنلاین زرآرا", 58, GOLD)

    draw.line((130, 390, 950, 390), fill=GOLD, width=3)

    center(460, "قیمت روز طلا", 88, GOLD)
    center(610, "طلای ۱۸ عیار", 58, GOLD)
    center(700, "قیمت هر گرم به تومان", 42, GOLD)

    draw.rounded_rectangle(
        (100, 800, 980, 1030),
        radius=30,
        outline=GOLD,
        width=5
    )

    center(850, f"{price:,}", 95, GOLD)
    center(1060, "تومان", 45, GOLD)

    now = datetime.now(ZoneInfo("Asia/Tehran"))
    d = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )
    date_text = f"{d.year:04d}/{d.month:02d}/{d.day:02d}"

    center(1180, f"تاریخ: {date_text}", 38, GOLD)

    img.save("zarara_poster.jpg", quality=95)
    return date_text

def test_text_message(price, date_text):
    if not BOT_TOKEN:
        raise ValueError("BALE_BOT_TOKEN is missing")

    url = f"https://tapi.bale.ai/bot{BOT_TOKEN}/sendMessage"

    response = requests.post(
        url,
        json={
            "chat_id": CHANNEL,
            "text": (
                "آزمایش ربات زرآرا\n"
                f"قیمت طلای ۱۸ عیار: {price:,} تومان\n"
                f"تاریخ: {date_text}"
            )
        },
        timeout=30
    )

    print("Bale HTTP:", response.status_code)
    print("Bale response:", response.text[:1500])

    response.raise_for_status()

    result = response.json()
    if result.get("ok") is False:
        raise RuntimeError(result.get("description", "Bale send failed"))

    print("TEXT MESSAGE: SUCCESS")

def main():
    print("STEP 1: GET PRICE")
    price = get_price()
    print("GOLD18:", f"{price:,}")

    print("STEP 2: CREATE POSTER")
    date_text = create_poster(price)
    print("POSTER CREATED: zarara_poster.jpg")

    print("STEP 3: TEST TEXT MESSAGE")
    test_text_message(price, date_text)

    print("ALL TESTS COMPLETED")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
