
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

W, H = 1080, 1350

BLACK = (8, 8, 8)
DARK = (19, 16, 11)
GOLD = (224, 177, 83)
LIGHT_GOLD = (255, 224, 155)
WHITE = (255, 248, 230)

FONT_PATHS = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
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

def check_persian_support():
    if not features.check("raqm"):
        raise RuntimeError(
            "Pillow RAQM is unavailable. "
            "Persian text rendering cannot continue."
        )

def fa_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )

def centered(draw, text, y, size, color):
    f = get_font(size)

    draw.text(
        (W // 2, y),
        str(text),
        font=f,
        fill=color,
        anchor="mm",
        direction="rtl",
        language="fa",
        align="center"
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

def create_poster(price):
    check_persian_support()

    img = Image.new("RGB", (W, H), BLACK)
    draw = ImageDraw.Draw(img)

    # Background gradient
    for y in range(H):
        shade = int(8 + 8 * y / H)
        draw.line(
            (0, y, W, y),
            fill=(shade, shade - 1, shade - 3)
        )

    # Double gold frame
    draw.rounded_rectangle(
        (35, 35, W - 35, H - 35),
        radius=35,
        outline=GOLD,
        width=4
    )

    draw.rounded_rectangle(
        (52, 52, W - 52, H - 52),
        radius=28,
        outline=(105, 78, 35),
        width=2
    )

    # Decorative corners
    for x, y in [
        (90, 95),
        (990, 95),
        (90, 1250),
        (990, 1250)
    ]:
        draw.ellipse(
            (x - 9, y - 9, x + 9, y + 9),
            fill=GOLD
        )

    # Brand
    centered(
        draw,
        "گالری طلای آنلاین زرآرا",
        175,
        58,
        LIGHT_GOLD
    )

    centered(
        draw,
        "زیبایی، درخشش و اصالت",
        255,
        34,
        WHITE
    )

    draw.line(
        (250, 315, 830, 315),
        fill=GOLD,
        width=3
    )

    # Heading
    centered(
        draw,
        "قیمت روز طلا",
        430,
        58,
        LIGHT_GOLD
    )

    centered(
        draw,
        "طلای ۱۸ عیار",
        520,
        43,
        WHITE
    )

    # Price frame
    draw.rounded_rectangle(
        (115, 625, 965, 950),
        radius=35,
        fill=DARK,
        outline=GOLD,
        width=4
    )

    # Price
    price_text = fa_digits(f"{price:,}")

    centered(
        draw,
        price_text,
        755,
        82,
        LIGHT_GOLD
    )

    centered(
        draw,
        "تومان",
        870,
        46,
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
        f"{fa_digits(jalali.year)}/"
        f"{fa_digits(f'{jalali.month:02d}')}/"
        f"{fa_digits(f'{jalali.day:02d}')}"
    )

    draw.rounded_rectangle(
        (310, 1050, 770, 1145),
        radius=30,
        outline=GOLD,
        width=3
    )

    centered(
        draw,
        date_text,
        1098,
        38,
        LIGHT_GOLD
    )

    # Footer
    centered(
        draw,
        "زرآرا | انتخابی از جنس درخشش",
        1230,
        32,
        WHITE
    )

    img.save(
        "zarara_poster.jpg",
        "JPEG",
        quality=96
    )

    print("POSTER CREATED")
    return date_text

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
    print("STEP 1: CHECK PERSIAN FONT")
    check_persian_support()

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
