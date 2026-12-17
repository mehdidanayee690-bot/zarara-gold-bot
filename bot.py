
import os
import re
import sys
import traceback
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import jdatetime
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

# ---------------- SETTINGS ----------------

BOT_TOKEN = os.environ.get("BALE_BOT_TOKEN")
CHANNEL = "@ZarAraOnlineGoldGallery"
SOURCE_URL = "https://babazar.ir/"
BALE_API = "https://tapi.bale.ai/bot"

WIDTH, HEIGHT = 1080, 1350
GOLD = (232, 183, 75)
PALE_GOLD = (255, 225, 150)
BLACK = (8, 7, 5)

# ---------------- PERSIAN TEXT ----------------

def rtl(text):
    return get_display(arabic_reshaper.reshape(str(text)))

def find_font():
    paths = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("Persian font was not installed")

FONT_PATH = find_font()

def font(size):
    return ImageFont.truetype(FONT_PATH, size)

# ---------------- GET GOLD PRICE ----------------

def get_gold_price():
    response = requests.get(
        SOURCE_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    page = response.text

    # Find the GOLD18 market card, then its first numeric price.
    card_match = re.search(
        r'href="/markets/GOLD18".*?</a>',
        page,
        re.I | re.S
    )

    if not card_match:
        raise ValueError("کارت GOLD18 در سایت بابازار پیدا نشد")

    card = card_match.group(0)

    price_match = re.search(
        r'<span[^>]*>\s*([\d,]+)\s*</span>',
        card,
        re.I | re.S
    )

    if not price_match:
        raise ValueError("عدد قیمت در کارت GOLD18 پیدا نشد")

    price = int(price_match.group(1).replace(",", ""))

    if not 1_000_000 <= price <= 1_000_000_000:
        raise ValueError(f"قیمت دریافتی نامعتبر است: {price}")

    return price

# ---------------- CREATE POSTER ----------------

def draw_center(draw, y, text, size, fill, font_obj=None):
    f = font_obj or font(size)
    shaped = rtl(text)
    box = draw.textbbox((0, 0), shaped, font=f)
    x = (WIDTH - (box[2] - box[0])) // 2
    draw.text((x, y), shaped, font=f, fill=fill)

def create_poster(price):
    image = Image.new("RGB", (WIDTH, HEIGHT), BLACK)
    pixels = image.load()

    # Soft black-to-gold background glow
    for y in range(HEIGHT):
        for x in range(WIDTH):
            dx = (x - WIDTH // 2) / WIDTH
            dy = (y - HEIGHT // 2) / HEIGHT
            glow = max(0, 1 - (dx * dx * 2 + dy * dy * 1.5))
            glow *= 0.12
            pixels[x, y] = (
                int(8 + 30 * glow),
                int(7 + 20 * glow),
                int(5 + 5 * glow)
            )

    draw = ImageDraw.Draw(image)

    # Decorative gold frames
    draw.rounded_rectangle(
        (35, 35, WIDTH - 35, HEIGHT - 35),
        radius=38,
        outline=GOLD,
        width=5
    )
    draw.rounded_rectangle(
        (55, 55, WIDTH - 55, HEIGHT - 55),
        radius=32,
        outline=(105, 75, 28),
        width=2
    )

    # Top emblem
    draw.ellipse((475, 85, 605, 215), outline=GOLD, width=5)
    draw_center(draw, 115, "✦", 75, PALE_GOLD)

    # Brand
    draw_center(draw, 255, "گالری طلای آنلاین زرآرا", 58, PALE_GOLD)

    draw.line((130, 350, 950, 350), fill=GOLD, width=4)

    # Main title
    draw_center(draw, 395, "قیمت روز طلا", 88, GOLD)

    draw_center(draw, 555, "طلای ۱۸ عیار", 58, PALE_GOLD)
    draw_center(draw, 655, "قیمت هر گرم به تومان", 42, GOLD)

    # Price panel
    draw.rounded_rectangle(
        (105, 765, 975, 1015),
        radius=35,
        fill=(15, 12, 7),
        outline=GOLD,
        width=5
    )

    price_text = f"{price:,}"
    draw_center(draw, 815, price_text, 100, PALE_GOLD)

    draw_center(draw, 1025, "تومان", 48, GOLD)

    # Persian date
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

    draw.line((180, 1135, 900, 1135), fill=(120, 85, 30), width=2)
    draw_center(draw, 1170, f"تاریخ: {date_text}", 40, PALE_GOLD)

    output = "zarara_poster.jpg"
    image.save(output, "JPEG", quality=95)
    return output, date_text

# ---------------- SEND TO BALE ----------------

def send_to_bale(image_path, price, date_text):
    if not BOT_TOKEN:
        raise ValueError("Secret با نام BALE_BOT_TOKEN تنظیم نشده است")

    url = f"{BALE_API}{BOT_TOKEN}/sendPhoto"

    caption = (
        "گالری طلای آنلاین زرآرا\n"
        "قیمت روز طلا\n"
        f"طلای ۱۸ عیار: {price:,} تومان\n"
        f"تاریخ: {date_text}"
    )

    with open(image_path, "rb") as photo:
        response = requests.post(
            url,
            data={
                "chat_id": CHANNEL,
                "caption": caption
            },
            files={
                "photo": ("zarara.jpg", photo, "image/jpeg")
            },
            timeout=60
        )

    print("Bale HTTP status:", response.status_code)
    print("Bale response:", response.text[:1500])

    response.raise_for_status()

    try:
        result = response.json()
    except ValueError:
        raise RuntimeError("پاسخ بله JSON معتبر نبود")

    if result.get("ok") is False:
        raise RuntimeError("بله ارسال تصویر را نپذیرفت")

    print("BALE SEND: SUCCESS")

# ---------------- MAIN ----------------

def main():
    print("STEP 1: Getting gold price...")
    price = get_gold_price()
    print("GOLD18:", f"{price:,}", "Toman")

    print("STEP 2: Creating poster...")
    image_path, date_text = create_poster(price)
    print("POSTER CREATED:", image_path)

    print("STEP 3: Sending poster to Bale...")
    send_to_bale(image_path, price, date_text)

    print("ALL STEPS COMPLETED")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("BOT FAILED:")
        traceback.print_exc()
        sys.exit(1)
