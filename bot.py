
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
DATE_BACKGROUND = (19, 11, 7)

MONTHS = [
    "فروردین", "اردیبهشت", "خرداد",
    "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر",
    "دی", "بهمن", "اسفند"
]

FONT_BOLD = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
]

FONT_REGULAR = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
]


def get_font(size, bold=True):
    paths = FONT_BOLD if bold else FONT_REGULAR

    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(
                path,
                size,
                layout_engine=ImageFont.Layout.RAQM
            )

    for path in FONT_REGULAR:
        if os.path.exists(path):
            return ImageFont.truetype(
                path,
                size,
                layout_engine=ImageFont.Layout.RAQM
            )

    raise FileNotFoundError("Persian font not found")


def fa_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )


def draw_center(draw, text, y, size, color):
    font = get_font(size)

    draw.text(
        (WIDTH // 2, y),
        str(text),
        font=font,
        fill=color,
        anchor="mm",
        direction="rtl",
        language="fa",
        stroke_width=1,
        stroke_fill=color
    )


def get_tehran_date():
    # دریافت تاریخ واقعی با منطقه زمانی تهران
    now = datetime.now(ZoneInfo("Asia/Tehran"))

    jalali = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    day = fa_digits(jalali.day)
    month = MONTHS[jalali.month - 1]
    year = fa_digits(jalali.year)

    print("TEHRAN GREGORIAN DATE:", now.strftime("%Y-%m-%d %H:%M:%S"))
    print("TEHRAN JALALI DATE:", day, month, year)

    return day, month, year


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


def draw_date(draw):
    day, month, year = get_tehran_date()

    # پاک کردن تاریخ ثابت موجود در تصویر پس‌زمینه
    # بدون پوشاندن قاب طلایی
    draw.rounded_rectangle(
        (335, 1080, 745, 1150),
        radius=24,
        fill=DATE_BACKGROUND
    )

    font = get_font(38, bold=True)

    # سال در سمت چپ
    draw.text(
        (420, 1115),
        year,
        font=font,
        fill=LIGHT_GOLD,
        anchor="mm",
        direction="ltr",
        stroke_width=1,
        stroke_fill=LIGHT_GOLD
    )

    # نام ماه در مرکز
    draw.text(
        (540, 1115),
        month,
        font=font,
        fill=LIGHT_GOLD,
        anchor="mm",
        direction="rtl",
        language="fa",
        stroke_width=1,
        stroke_fill=LIGHT_GOLD
    )

    # روز در سمت راست
    draw.text(
        (660, 1115),
        day,
        font=font,
        fill=LIGHT_GOLD,
        anchor="mm",
        direction="ltr",
        stroke_width=1,
        stroke_fill=LIGHT_GOLD
    )


def create_poster(price):
    if not features.check("raqm"):
        raise RuntimeError("Persian text rendering support unavailable")

    if not os.path.exists("poster_background.png"):
        raise FileNotFoundError("poster_background.png not found")

    img = Image.open("poster_background.png").convert("RGB")
    img = img.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.LANCZOS
    )

    draw = ImageDraw.Draw(img)

    # عنوان برند
    draw_center(
        draw,
        "گالری طلای آنلاین زرآرا",
        315,
        46,
        LIGHT_GOLD
    )

    # شعار
    draw_center(
        draw,
        "زیبایی، درخشش و اصالت",
        535,
        37,
        WHITE
    )

    # عنوان قیمت
    draw_center(
        draw,
        "قیمت روز طلا",
        710,
        48,
        LIGHT_GOLD
    )

    draw_center(
        draw,
        "طلای ۱۸ عیار",
        770,
        39,
        WHITE
    )

    # قیمت
    price_text = fa_digits(f"{price:,}")

    draw_center(
        draw,
        price_text,
        860,
        82,
        LIGHT_GOLD
    )

    draw_center(
        draw,
        "تومان",
        925,
        39,
        GOLD
    )

    # تاریخ پویا و مستقل از نوشته‌های پس‌زمینه
    draw_date(draw)

    img.save(
        "zarara_poster.jpg",
        "JPEG",
        quality=96
    )

    print("POSTER CREATED SUCCESSFULLY")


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

    print("BALE HTTP:", response.status_code)
    print("BALE RESPONSE:", response.text[:1000])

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
