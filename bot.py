
import os
import re
import sys
import traceback
import requests
import jdatetime

from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont, ImageOps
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

def persian_digits(value):
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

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

def draw_center(draw, y, text, size, color):
    font = get_font(size)
    shaped = rtl(text)
    box = draw.textbbox((0, 0), shaped, font=font)
    x = (WIDTH - (box[2] - box[0])) // 2
    draw.text((x, y), shaped, font=font, fill=color)

def create_poster(price):
    if not os.path.exists("poster_background.png"):
        raise FileNotFoundError("poster_background.png not found")

    img = Image.open("poster_background.png").convert("RGB")
    img = ImageOps.fit(img, (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)

    # بخش قیمت
    draw.rounded_rectangle(
        (105, 850, 975, 1060),
        radius=28,
        fill=BLACK,
        outline=GOLD,
        width=4
    )
    draw_center(
        draw, 895,
        persian_digits(f"{price:,}"),
        82, GOLD
    )

    # بخش تاریخ
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    d = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )
    date_text = f"{d.year:04d}/{d.month:02d}/{d.day:02d}"

    draw.rounded_rectangle(
        (365, 1140, 715, 1210),
        radius=18,
        fill=BLACK,
        outline=GOLD,
        width=2
    )
    draw_center(
        draw, 1153,
        "تاریخ: " + persian_digits(date_text),
        30, GOLD
    )

    img.save("zarara_poster.jpg", quality=95)
    return date_text

def send_photo(price, date_text):
    if not BOT_TOKEN:
        raise ValueError("BALE_BOT_TOKEN is missing")

    url = f"https://tapi.bale.ai/bot{BOT_TOKEN}/sendPhoto"
    caption = (
        "گالری طلای آنلاین زرآرا\n"
        f"قیمت هر گرم طلای ۱۸ عیار: {price:,} تومان\n"
        f"تاریخ: {date_text}"
    )

    with open("zarara_poster.jpg", "rb") as photo:
        response = requests.post(
            url,
            data={"chat_id": CHANNEL, "caption": caption},
            files={"photo": ("zarara_poster.jpg", photo, "image/jpeg")},
            timeout=60
        )

    print("Bale HTTP:", response.status_code)
    print("Bale response:", response.text[:1500])
    response.raise_for_status()

    result = response.json()
    if result.get("ok") is False:
        raise RuntimeError(result.get("description", "Photo sending failed"))

    print("PHOTO SENT SUCCESSFULLY")

def main():
    print("STEP 1: GET PRICE")
    price = get_price()
    print("GOLD18:", f"{price:,}")

    print("STEP 2: CREATE POSTER")
    date_text = create_poster(price)

    print("STEP 3: SEND PHOTO")
    send_photo(price, date_text)

    print("ALL STEPS COMPLETED")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
