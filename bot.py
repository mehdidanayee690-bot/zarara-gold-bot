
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

WIDTH, HEIGHT = 1080, 1350

GOLD = (244, 190, 85)
LIGHT_GOLD = (255, 225, 160)
WHITE = (255, 248, 230)

BOLD_FONTS = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
]

REGULAR_FONTS = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
]

def get_font(size, bold=True):
    paths = BOLD_FONTS if bold else REGULAR_FONTS

    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(
                path,
                size,
                layout_engine=ImageFont.Layout.RAQM
            )

    # Fallback to regular font with thicker stroke
    for path in REGULAR_FONTS:
        if os.path.exists(path):
            return ImageFont.truetype(
                path,
                size,
                layout_engine=ImageFont.Layout.RAQM
            )

    raise FileNotFoundError("Persian font not found")

def check_font_support():
    if not features.check("raqm"):
        raise RuntimeError("Persian text rendering support unavailable")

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
        font = get_font(size, bold=True)

        box = draw.textbbox(
            (0, 0),
            str(text),
            font=font,
            direction=direction,
            language="fa"
        )

        if box[2] - box[0] <= max_width:
            break

        size -= 2

    draw.text(
        (center_x, center_y),
        str(text),
        font=get_font(size, bold=True),
        fill=color,
        anchor="mm",
        direction=direction,
        language="fa",
        stroke_width=1,
        stroke_fill=color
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
        fa_digits(jalali.year),
        fa_digits(f"{jalali.month:02d}"),
        fa_digits(f"{jalali.day:02d}")
    )

def draw_date(draw):
    year, month, day = get_persian_date()

    # Three separate date parts avoid unsupported separators
    for value, x in [
        (year, 445),
        (month, 540),
        (day, 635)
    ]:
        draw_center_fit(
            draw,
            value,
            x,
            1115,
            85,
            38,
            LIGHT_GOLD,
            direction="ltr"
        )

    # Gold dot separators
    draw.ellipse((493, 1111, 501, 1119), fill=GOLD)
    draw.ellipse((587, 1111, 595, 1119), fill=GOLD)

def create_poster(price):
    check_font_support()

    if not os.path.exists("poster_background.png"):
        raise FileNotFoundError("poster_background.png not found")

    img = Image.open("poster_background.png").convert("RGB")
    img = img.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.LANCZOS
    )

    draw = ImageDraw.Draw(img)

    # Brand plaque
    draw_center_fit(
        draw,
        "گالری طلای آنلاین زرآرا",
        540, 315, 650, 46, LIGHT_GOLD
    )

    # Tagline
    draw_center_fit(
        draw,
        "زیبایی، درخشش و اصالت",
        540, 535, 700, 37, WHITE
    )

    # Main price panel
    draw_center_fit(
        draw,
        "قیمت روز طلا",
        540, 710, 760, 48, LIGHT_GOLD
    )

    draw_center_fit(
        draw,
        "طلای ۱۸ عیار",
        540, 770, 700, 39, WHITE
    )

    # Price
    price_text = fa_digits(f"{price:,}")

    draw_center_fit(
        draw,
        price_text,
        540, 860, 760, 82, LIGHT_GOLD,
        direction="ltr"
    )

    draw_center_fit(
        draw,
        "تومان",
        540, 925, 500, 39, GOLD
    )

    # Date
    draw_date(draw)

    img.save(
        "zarara_poster.jpg",
        "JPEG",
        quality=96
    )

    print("POSTER CREATED")
    print("PRICE:", price)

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
        raise RuntimeError(result.get("description", "Send failed"))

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
