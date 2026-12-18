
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

GOLD = (255, 215, 130)
WHITE = (255, 250, 235)
DARK = (22, 13, 7)


def rtl(text):
    return get_display(
        arabic_reshaper.reshape(str(text)),
        base_dir="R"
    )


def get_font(size, bold=True):
    paths = []

    if bold:
        paths.extend([
            "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        ])

    paths.extend([
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ])

    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)

    raise FileNotFoundError("Persian font not found")


def persian_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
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


def draw_center(draw, text, y, size, color):
    font = get_font(size)
    shaped = rtl(text)

    box = draw.textbbox((0, 0), shaped, font=font)
    x = (WIDTH - (box[2] - box[0])) // 2

    draw.text(
        (x, y),
        shaped,
        font=font,
        fill=color,
        stroke_width=1,
        stroke_fill=color
    )


def draw_date_part(draw, text, x, y, size, color, is_rtl=False):
    font = get_font(size)

    # اعداد را بدون تغییر ترتیب رسم می‌کنیم.
    # فقط نام ماه به شکل راست‌به‌چپ پردازش می‌شود.
    rendered = rtl(text) if is_rtl else text

    draw.text(
        (x, y),
        rendered,
        font=font,
        fill=color,
        anchor="mm",
        stroke_width=1,
        stroke_fill=color
    )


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

    # قیمت روز
    draw.rounded_rectangle(
        (112, 858, 968, 1055),
        radius=28,
        fill=(24, 15, 8)
    )

    price_text = persian_digits(f"{price:,}")

    draw_center(
        draw,
        price_text,
        895,
        78,
        GOLD
    )

    draw_center(
        draw,
        "تومان",
        990,
        43,
        GOLD
    )

    # محاسبه تاریخ شمسی
    now = datetime.now(ZoneInfo("Asia/Tehran"))

    jalali = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    day_text = persian_digits(jalali.day)
    month_text = jalali.strftime("%B")
    year_text = persian_digits(jalali.year)

    # پاک کردن نوشته قدیمی داخل کادر تاریخ،
    # بدون پوشاندن قاب طلایی آن
    draw.rounded_rectangle(
        (330, 1080, 750, 1150),
        radius=25,
        fill=DARK
    )

    # رسم جداگانه سه بخش تاریخ:
    # روز سمت راست، ماه وسط، سال سمت چپ
    draw_date_part(
        draw,
        day_text,
        650,
        1115,
        38,
        GOLD
    )

    draw_date_part(
        draw,
        month_text,
        540,
        1115,
        35,
        GOLD,
        is_rtl=True
    )

    draw_date_part(
        draw,
        year_text,
        430,
        1115,
        38,
        GOLD
    )

    img.save(
        "zarara_poster.jpg",
        quality=95,
        optimize=True
    )

    print("PRICE:", price_text)
    print("JALALI DATE:", day_text, month_text, year_text)

    return day_text, month_text, year_text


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
