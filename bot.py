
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
BLACK = (7, 6, 5)
GOLD = (244, 190, 65)
WHITE = (255, 245, 220)

def rtl(text):
    return get_display(
        arabic_reshaper.reshape(str(text)),
        base_dir="R"
    )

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

def persian_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )

def draw_center(draw, text, y, size, color):
    font = get_font(size)
    shaped = rtl(text)
    box = draw.textbbox((0, 0), shaped, font=font)
    x = (WIDTH - (box[2] - box[0])) // 2
    draw.text((x, y), shaped, font=font, fill=color)

def get_price():
    response = requests.get(
        SOURCE_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    card = re.search(
        r'href="/markets/GOLD18".*?</a>',
        response.text,
        re.I | re.S
    )
    if not card:
        raise ValueError("GOLD18 not found on Babazar")

    match = re.search(
        r'<span[^>]*>\s*([\d,]+)\s*</span>',
        card.group(0),
        re.I | re.S
    )
    if not match:
        raise ValueError("Gold price not found")

    price = int(match.group(1).replace(",", ""))

    if not 1_000_000 <= price <= 1_000_000_000:
        raise ValueError("Invalid gold price")

    return price

def create_poster(price):
    if not os.path.exists("poster_background.png"):
        raise FileNotFoundError(
            "poster_background.png not found"
        )

    img = Image.open("poster_background.png").convert("RGB")
    img = img.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.LANCZOS
    )

    draw = ImageDraw.Draw(img)

    # Brand and tagline
    draw_center(
        draw,
        "گالری طلای آنلاین زرآرا",
        105,
         fifty := 50,
        GOLD
    )
    draw_center(
        draw,
        "زیبایی، درخشش و اصالت",
        180,
         thirty := 30,
        WHITE
    )

    # Gold price headings
    draw_center(
        draw,
        "قیمت روز طلا",
        510,
        45,
        GOLD
    )
    draw_center(
        draw,
        "طلای ۱۸ عیار",
        590,
        38,
        WHITE
    )

    # Live price
    price_text = persian_digits(f"{price:,}")
    draw_center(
        draw,
        price_text,
        760,
        82,
        GOLD
    )
    draw_center(
        draw,
        "تومان",
        880,
        42,
        GOLD
    )

    # Persian date
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    jalali = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    date_text = (
        f"{persian_digits(jalali.year)}/"
        f"{persian_digits(f'{jalali.month:02d}')}/"
        f"{persian_digits(f'{jalali.day:02d}')}"
    )

    draw_center(
        draw,
        date_text,
        1165,
        36,
        GOLD
    )

    # Footer
    draw_center(
        draw,
        "زرآرا | انتخابی از جنس درخشش",
        1260,
        27,
        WHITE
    )

    img.save("zarara_poster.jpg", quality=95)
    return date_text

def send_photo(date_text):
    if not BOT_TOKEN:
        raise ValueError("BALE_BOT_TOKEN is missing")

    url = f"https://tapi.bale.ai/bot{BOT_TOKEN}/sendPhoto"

    with open("zarara_poster.jpg", "rb") as photo:
        response = requests.post(
            url,
            data={
                "chat_id": CHANNEL,
                "caption": f"قیمت روز طلای ۱۸ عیار | {date_text}"
            },
            files={
                "photo": (
                    "zarara_poster.jpg",
                    photo,
                    "image/jpeg"
                )
            },
            timeout=60
        )

    print("Bale HTTP:", response.status_code)
    print("Bale response:", response.text[:1500])

    response.raise_for_status()

    result = response.json()
    if result.get("ok") is False:
        raise RuntimeError(
            result.get("description", "Photo sending failed")
        )

    print("PHOTO SENT SUCCESSFULLY")

def main():
    print("STEP 1: GET PRICE")
    price = get_price()
    print("GOLD18:", f"{price:,}")

    print("STEP 2: CREATE POSTER")
    date_text = create_poster(price)

    print("STEP 3: SEND PHOTO")
    send_photo(date_text)

    print("ALL STEPS COMPLETED")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
