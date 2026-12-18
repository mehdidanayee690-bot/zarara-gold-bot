
import os
import re
import sys
import traceback
import requests
import jdatetime

from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont, features

BOT_TOKEN = os.environ.get("BALE_BOT_TOKEN")
CHANNEL = "@ZarAraOnlineGoldGallery"
SOURCE_URL = "https://babazar.ir/"

WIDTH = 1080
HEIGHT = 1350

GOLD = (244, 190, 85)
LIGHT_GOLD = (255, 225, 160)
WHITE = (255, 248, 230)

FONT_PATHS = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Regular.ttf",
]

def get_font(size):
    for path in FONT_PATHS:
        if os.path.exists(path):
            return ImageFont.truetype(
                path,
                size,
                layout_engine=ImageFont.Layout.RAQM
            )
    raise FileNotFoundError("Persian font not found")

def check_font_support():
    if not features.check("raqm"):
        raise RuntimeError(
            "Persian text rendering support is unavailable"
        )

def fa_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )

def draw_center_fit(
    draw,
    text,
    center_x,
    center_y,
    max_width,
    initial_size,
    color,
    direction="rtl"
):
    size = initial_size

    while size >= 18:
        font = get_font(size)

        box = draw.textbbox(
            (0, 0),
            str(text),
            font=font,
            direction=direction,
            language="fa"
        )

        text_width = box[2] - box[0]

        if text_width <= max_width:
            break

        size -= 2

    draw.text(
        (center_x, center_y),
        str(text),
        font=get_font(size),
        fill=color,
        anchor="mm",
        direction=direction,
        language="fa"
    )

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

def get_persian_date():
    now = datetime.now(ZoneInfo("Asia/Tehran"))

    jalali = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    return (
        f"{fa_digits(jalali.year)}-"
        f"{fa_digits(f'{jalali.month:02d}')}-"
        f"{fa_digits(f'{jalali.day:02d}')}"
    )

def create_poster(price):
    check_font_support()

    if not os.path.exists("poster_background.png"):
        raise FileNotFoundError(
            "poster_background.png is missing from repository"
        )

    img = Image.open("poster_background.png").convert("RGB")
    img = img.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.LANCZOS
    )

    draw = ImageDraw.Draw(img)

    # Top plaque: brand name
    draw_center_fit(
        draw,
        "گالری طلای آنلاین زرآرا",
        540,
        315,
        650,
        43,
        LIGHT_GOLD
    )

    # Tagline in the empty area
    draw_center_fit(
        draw,
        "زیبایی، درخشش و اصالت",
        540,
        535,
        700,
        34,
        WHITE
    )

    # Main price panel
    draw_center_fit(
        draw,
        "قیمت روز طلا",
        540,
        710,
        760,
        43,
        LIGHT_GOLD
    )

    draw_center_fit(
        draw,
        "طلای ۱۸ عیار",
        540,
        770,
        700,
        34,
        WHITE
    )

    price_text = fa_digits(f"{price:,}")

    draw_center_fit(
        draw,
        price_text,
        540,
        860,
        760,
        76,
        LIGHT_GOLD,
        direction="ltr"
    )

    draw_center_fit(
        draw,
        "تومان",
        540,
        925,
        500,
        34,
        GOLD
    )

    # Date in the lower capsule
    date_text = get_persian_date()

    draw_center_fit(
        draw,
        date_text,
        540,
        1115,
        420,
        34,
        LIGHT_GOLD,
        direction="ltr"
    )

    img.save(
        "zarara_poster.jpg",
        "JPEG",
        quality=96
    )

    print("POSTER CREATED")
    print("PRICE:", price)
    print("DATE:", date_text)

def send_photo():
    if not BOT_TOKEN:
        raise ValueError("BALE_BOT_TOKEN is missing")

    url = f"https://tapi.bale.ai/bot{BOT_TOKEN}/sendPhoto"

    with open("zarara_poster.jpg", "rb") as photo:
        response = requests.post(
            url,
            data={"chat_id": CHANNEL},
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
    print("Bale response:", response.text[:1000])

    response.raise_for_status()

    result = response.json()

    if result.get("ok") is False:
        raise RuntimeError(
            result.get("description", "Photo sending failed")
        )

    print("PHOTO SENT SUCCESSFULLY")

def main():
    print("STEP 1: CHECK FONTS")
    check_font_support()

    print("STEP 2: GET GOLD PRICE")
    price = get_price()
    print("GOLD18:", f"{price:,}")

    print("STEP 3: CREATE POSTER")
    create_poster(price)

    print("STEP 4: SEND PHOTO")
    send_photo()

    print("ALL STEPS COMPLETED")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
