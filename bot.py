
import os
import re
import sys
import glob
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

W, H = 1080, 1350

BLACK = (7, 7, 8)
DARK = (15, 13, 10)
GOLD = (218, 174, 85)
LIGHT_GOLD = (246, 220, 157)
WHITE = (247, 241, 226)
MUTED = (174, 157, 125)


def rtl(text):
    return get_display(arabic_reshaper.reshape(str(text)))


def get_font(size):
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]

    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)

    found = glob.glob(
        "/usr/share/fonts/**/*Arabic*.ttf",
        recursive=True
    )

    if found:
        return ImageFont.truetype(found[0], size)

    raise FileNotFoundError("Persian font not found")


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


def create_poster(price):
    img = Image.new("RGB", (W, H), BLACK)
    draw = ImageDraw.Draw(img)

    # پس زمینه و قاب های طلایی
    draw.rounded_rectangle(
        (24, 24, W - 24, H - 24),
        radius=38,
        fill=DARK,
        outline=GOLD,
        width=4
    )

    draw.rounded_rectangle(
        (43, 43, W - 43, H - 43),
        radius=29,
        outline=(91, 70, 38),
        width=2
    )

    # تزئینات گوشه ها
    for x, y in [(75, 75), (W - 75, 75),
                 (75, H - 75), (W - 75, H - 75)]:
        draw.ellipse(
            (x - 7, y - 7, x + 7, y + 7),
            fill=LIGHT_GOLD
        )

    def centered(y, text, size, color, font_path=None):
        font = get_font(size)
        shaped = rtl(text)
        box = draw.textbbox((0, 0), shaped, font=font)
        x = (W - (box[2] - box[0])) // 2
        draw.text((x, y), shaped, font=font, fill=color)

    # نشان تزئینی بالا
    draw.ellipse((475, 105, 605, 235), outline=GOLD, width=3)
    draw.ellipse((490, 120, 590, 220), outline=(110, 82, 42), width=2)
    centered(128, "ز", 76, LIGHT_GOLD)

    # نام برند
    centered(275, "گالری طلای آنلاین زرآرا",  sixty := 60, LIGHT_GOLD)
    centered(365, "زیبایی درخشش و اصالت", 32, MUTED)

    draw.line((155, 445, 925, 445), fill=GOLD, width=2)
    draw.ellipse((532, 437, 548, 453), fill=LIGHT_GOLD)

    # عنوان
    centered(505, "قیمت روز طلا", 76, WHITE)
    centered(625, "طلای ۱۸ عیار", 55, LIGHT_GOLD)
    centered(705, "قیمت هر گرم", 36, MUTED)

    # قاب قیمت
    draw.rounded_rectangle(
        (105, 795, 975, 1055),
        radius=34,
        fill=(10, 9, 7),
        outline=GOLD,
        width=4
    )

    draw.rounded_rectangle(
        (119, 809, 961, 1041),
        radius=27,
        outline=(100, 77, 42),
        width=2
    )

    centered(855, f"{price:,}", 100, LIGHT_GOLD)
    centered(1080, "تومان", 42, WHITE)

    # تاریخ شمسی
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    d = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    date_text = f"{d.year:04d}/{d.month:02d}/{d.day:02d}"

    draw.line((230, 1170, 850, 1170), fill=(100, 77, 42), width=2)
    centered(1200, f"تاریخ: {date_text}", 34, LIGHT_GOLD)

    centered(1270, "زرآرا | انتخابی از جنس درخشش", 25, MUTED)

    img.save("zarara_poster.jpg", quality=96)
    print("POSTER CREATED: zarara_poster.jpg")

    return date_text


def send_photo(price, date_text):
    if not BOT_TOKEN:
        raise ValueError("BALE_BOT_TOKEN is missing")

    url = f"https://tapi.bale.ai/bot{BOT_TOKEN}/sendPhoto"

    caption = (
        "گالری طلای آنلاین زرآرا\n"
        f"قیمت هر گرم طلای ۱۸ عیار: {price:,} تومان\n"
        f"تاریخ: {date_text}"
    )

    with open("zarara_poster.jpg", "rb") as photo:
        response = requests.post(
            url,
            data={
                "chat_id": CHANNEL,
                "caption": caption
            },
            files={
                "photo": ("zarara_poster.jpg", photo, "image/jpeg")
            },
            timeout=60
        )

    print("Bale HTTP:", response.status_code)
    print("Bale response:", response.text[:1500])

    response.raise_for_status()

    result = response.json()

    if result.get("ok") is False:
        raise RuntimeError(result.get("description", "Photo sending failed"))

    print("PHOTO SENT SUCCESSFULLY")


def main():
    print("STEP 1: GET PRICE")
    price = get_price()
    print("GOLD18:", f"{price:,}")

    print("STEP 2: CREATE NEW POSTER")
    date_text = create_poster(price)

    print("STEP 3: SEND PHOTO")
    send_photo(price, date_text)

    print("ALL STEPS COMPLETED")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
