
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

def persian_digits(value):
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

def draw_center(draw, text, y, font, color, width):
    shaped = rtl(text)
    box = draw.textbbox((0, 0), shaped, font=font)
    text_width = box[2] - box[0]
    x = (width - text_width) // 2 - box[0]
    draw.text((x, y), shaped, font=font, fill=color)

def create_poster(price):
    if not os.path.exists(BACKGROUND):
        raise FileNotFoundError(BACKGROUND)

    img = Image.open(BACKGROUND).convert("RGB")
    width, height = img.size
    draw = ImageDraw.Draw(img)

    sx = width / 1229
    sy = height / 1536

    def coords(x1, y1, x2, y2):
        return (
            int(x1 * sx),
            int(y1 * sy),
            int(x2 * sx),
            int(y2 * sy)
        )

    # پاک کردن نوشته و قیمت قبلی، بدون پوشاندن قاب طلایی
    draw.rounded_rectangle(
        coords(125, 965, 1100, 1195),
        radius=int(28 * sx),
        fill=BLACK
    )

    # قیمت جدید
    price_text = persian_digits(f"{price:,}")
    price_text = rtl(price_text)

    max_width = int(width * 0.78)
    size = int(width * 0.105)

    while size > 25:
        font = get_font(size)
        box = draw.textbbox((0, 0), price_text, font=font)
        if box[2] - box[0] <= max_width:
            break
        size -= 2

    box = draw.textbbox((0, 0), price_text, font=font)
    text_height = box[3] - box[1]
    y = int(1000 * sy)

    draw_center(
        draw, price_text, y,
        font, GOLD, width
    )

    # عبارت تومان زیر قیمت
    toman_font = get_font(int(48 * sy))
    draw_center(
        draw, "تومان", int(1135 * sy),
        toman_font, GOLD, width
    )

    # تاریخ شمسی روز
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    jalali = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )
    date_text = (
        f"{jalali.year:04d}/"
        f"{jalali.month:02d}/"
        f"{jalali.day:02d}"
    )
    date_text = persian_digits(date_text)

    # جایگزینی تاریخ قبلی درون کادر تاریخ
    draw.rounded_rectangle(
        coords(205, 1315, 875, 1385),
        radius=int(25 * sx),
        fill=(235, 177, 55),
        outline=(255, 215, 115),
        width=max(2, int(3 * sx))
    )

    date_font = get_font(int(38 * sy))
    draw_center(
        draw,
        f"تاریخ: {date_text}",
        int(1328 * sy),
        date_font,
        (25, 13, 3),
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
