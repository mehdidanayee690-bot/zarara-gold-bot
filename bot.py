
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

WIDTH = 1080
HEIGHT = 1350

GOLD = (255, 220, 150)
WHITE = (255, 250, 240)


def rtl(text):
    return get_display(
        arabic_reshaper.reshape(str(text)),
        base_dir="R"
    )


def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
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


def draw_persian_center(draw, text, y, size, color):
    font = get_font(size)
    shaped = rtl(text)

    draw.text(
        (WIDTH // 2, y),
        shaped,
        font=font,
        fill=color,
        anchor="mm",
        stroke_width=1,
        stroke_fill=color
    )


def draw_number_center(draw, text, x, y, size, color):
    font = get_font(size)

    # اعداد بدون تغییر ترتیب و بدون پردازش راست‌به‌چپ
    draw.text(
        (x, y),
        text,
        font=font,
        fill=color,
        anchor="mm",
        stroke_width=1,
        stroke_fill=color
    )


def create_poster(price):
    if not os.path.exists("poster_background.png"):
        raise FileNotFoundError("poster_background.png not found")

    img = Image.open("poster_background.png").convert("RGB")
    img = img.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.LANCZOS
    )

    draw = ImageDraw.Draw(img)

    # عنوان داخل پلاک بالای پوستر
    draw_persian_center(
        draw,
        "گالری طلای آنلاین زرآرا",
        320,
        46,
        GOLD
    )

    # شعار
    draw_persian_center(
        draw,
        "زیبایی، درخشش و اصالت",
        550,
        39,
        WHITE
    )

    # عنوان قیمت داخل قاب اصلی
    draw_persian_center(
        draw,
        "قیمت روز طلا",
        710,
        47,
        GOLD
    )

    draw_persian_center(
        draw,
        "طلای ۱۸ عیار",
        780,
        43,
        WHITE
    )

    # قیمت؛ فقط متن روی تصویر قرار می‌گیرد
    price_text = persian_digits(f"{price:,}")

    draw_number_center(
        draw,
        price_text,
        540,
        865,
        76,
        GOLD
    )

    draw_persian_center(
        draw,
        "تومان",
        935,
        42,
        GOLD
    )

    # تاریخ شمسی
    now = datetime.now(ZoneInfo("Asia/Tehran"))

    jalali = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    day = persian_digits(f"{jalali.day:02d}")
    month = persian_digits(f"{jalali.month:02d}")
    year = persian_digits(str(jalali.year))

    # تاریخ به سه قسمت مستقل رسم می‌شود:
    # روز / ماه / سال
    # از راست به چپ؛ بدون پردازش حروف فارسی

    date_y = 1115

    draw_number_center(draw, day, 650, date_y, 39, GOLD)
    draw_number_center(draw, "/", 595, date_y, 35, GOLD)
    draw_number_center(draw, month, 540, date_y, 39, GOLD)
    draw_number_center(draw, "/", 485, date_y, 35, GOLD)
    draw_number_center(draw, year, 420, date_y, 39, GOLD)

    img.save(
        "zarara_poster.jpg",
        quality=95,
        optimize=True
    )

    print("GOLD PRICE:", price_text)
    print("JALALI DATE:", f"{year}/{month}/{day}")

    return year, month, day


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
    print("STEP 1: GET GOLD PRICE")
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
