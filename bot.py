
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
GOLD = (255, 215, 150)
WHITE = (255, 250, 240)


def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    ]

    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(
                path,
                size,
                layout_engine=ImageFont.Layout.RAQM
            )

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


def draw_persian_center(draw, text, y, size, color=GOLD):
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


def draw_date(draw, date_text):
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    if not os.path.exists(font_path):
        raise FileNotFoundError("Date font not found")

    font = ImageFont.truetype(font_path, 38)

    draw.text(
        (WIDTH // 2, 1120),
        date_text,
        font=font,
        fill=GOLD,
        anchor="mm"
    )


def create_poster(price):
    if not features.check("raqm"):
        raise RuntimeError(
            "Pillow RAQM support is missing; Persian text cannot be rendered safely."
        )

    if not os.path.exists("poster_background.png"):
        raise FileNotFoundError("poster_background.png not found")

    img = Image.open("poster_background.png").convert("RGB")
    img = img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)

    draw = ImageDraw.Draw(img)

    # نام گالری
    draw_persian_center(
        draw, "گالری طلای آنلاین زرآرا", 320, 43
    )

    # شعار
    draw_persian_center(
        draw, "زیبایی، درخشش و اصالت", 550, 38, WHITE
    )

    # عنوان قیمت
    draw_persian_center(
        draw, "قیمت روز طلا", 710, 47
    )

    draw_persian_center(
        draw, "طلای ۱۸ عیار", 785, 40, WHITE
    )

    # قیمت روز
    price_text = persian_digits(f"{price:,}")
    draw_persian_center(
        draw, price_text, 880, 76
    )

    # واحد پول؛ کمی بالاتر تا با تزئین پایین کادر تداخل نداشته باشد
    draw_persian_center(
        draw, "تومان", 925, 36
    )

    # تاریخ شمسی با اعداد انگلیسی؛ روش موفق قبلی حفظ شده است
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

    draw_date(draw, date_text)

    img.save("zarara_poster.jpg", quality=95)

    return date_text


def send_photo(date_text):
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
    print("DATE:", date_text)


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
