
import os
import re
import sys
import traceback
import requests

from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display

BOT_TOKEN = os.environ.get("BALE_BOT_TOKEN")
CHANNEL = "@ZarAraOnlineGoldGallery"
SOURCE_URL = "https://babazar.ir/"
BACKGROUND = "poster_background.png"

GOLD = (255, 195, 65)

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

def create_poster(price):
    if not os.path.exists(BACKGROUND):
        raise FileNotFoundError(
            "poster_background.png not found"
        )

    img = Image.open(BACKGROUND).convert("RGB")
    draw = ImageDraw.Draw(img)

    # نمایش قیمت با ارقام فارسی
    price_text = f"{price:,}".translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )
    text = rtl(price_text)

    # تنظیم خودکار اندازه فونت
    max_width = int(img.width * 0.78)
    size = int(img.width * 0.105)

    while size > 20:
        font = get_font(size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width:
            break
        size -= 2

    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    x = (img.width - text_width) // 2

    # مرکز کادر قیمت در پوستر
    y = int(img.height * 0.70) - text_height // 2

    draw.text(
        (x, y),
        text,
        font=font,
        fill=GOLD,
        stroke_width=1,
        stroke_fill=(90, 45, 0)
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
        raise RuntimeError(
            result.get("description", "Photo sending failed")
        )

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
