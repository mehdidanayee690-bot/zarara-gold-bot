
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
BACKGROUND = "poster_background.png"

GOLD = (255, 195, 65)
BLACK = (8, 6, 4)

def rtl(text):
    return get_display(arabic_reshaper.reshape(str(text)))

def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise FileNotFoundError("Persian font not found")

def fa_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )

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

def draw_center(draw, text, center_y, font, color, width):
    shaped = rtl(text)
    box = draw.textbbox((0, 0), shaped, font=font)
    text_width = box[2] - box[0]
    text_height = box[3] - box[1]

    x = (width - text_width) // 2 - box[0]
    y = center_y - text_height // 2 - box[1]

    draw.text((x, y), shaped, font=font, fill=color)

def create_poster(price):
    if not os.path.exists(BACKGROUND):
        raise FileNotFoundError(BACKGROUND)

    img = Image.open(BACKGROUND).convert("RGB")
    width, height = img.size
    draw = ImageDraw.Draw(img)

    sx = width / 1229
    sy = height / 1536

    def area(x1, y1, x2, y2):
        return (
            int(x1 * sx),
            int(y1 * sy),
            int(x2 * sx),
            int(y2 * sy)
        )

    # پاک کردن کامل نوشته‌های قبلی داخل کادر قیمت
    draw.rectangle(
        area(120, 865, 1110, 1110),
        fill=BLACK
    )

    # قیمت جدید
    price_text = fa_digits(f"{price:,}")
    price_font_size = int(width * 0.095)
    max_width = int(width * 0.78)

    while price_font_size > 25:
        price_font = get_font(price_font_size)
        shaped = rtl(price_text)
        box = draw.textbbox((0, 0), shaped, font=price_font)
        if box[2] - box[0] <= max_width:
            break
        price_font_size -= 2

    draw_center(
        draw,
        price_text,
        int(970 * sy),
        price_font,
        GOLD,
        width
    )

    # تومان؛ فقط یک بار و زیر قیمت
    toman_font = get_font(int(49 * sy))
    draw_center(
        draw,
        "تومان",
        int(1070 * sy),
        toman_font,
        GOLD,
        width
    )

    # تاریخ شمسی
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    jalali = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    date_text = fa_digits(
        f"{jalali.year:04d}/{jalali.month:02d}/{jalali.day:02d}"
    )

    # پاک کردن نوشته تاریخ قبلی، بدون پوشاندن قاب بیرونی
    draw.rectangle(
        area(365, 1180, 865, 1235),
        fill=(12, 9, 5)
    )

    date_font = get_font(int(31 * sy))
    draw_center(
        draw,
        f"تاریخ: {date_text}",
        int(1208 * sy),
        date_font,
        GOLD,
        width
    )

    img.save("zarara_poster.jpg", quality=95)
    print("POSTER CREATED")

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
        raise RuntimeError(result.get("description"))

    print("PHOTO SENT SUCCESSFULLY")

def main():
    print("STEP 1: GET PRICE")
    price = get_price()
    print("GOLD18:", f"{price:,}")

    print("STEP 2: CREATE POSTER")
    create_poster(price)

    print("STEP 3: SEND PHOTO")
    send_photo()

    print("ALL STEPS COMPLETED")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
