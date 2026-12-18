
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

W, H = 1080, 1350

BLACK = (8, 8, 8)
DARK = (19, 16, 11)
GOLD = (224, 177, 83)
LIGHT_GOLD = (255, 224, 155)
WHITE = (255, 248, 230)

def font(size):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise FileNotFoundError("Persian font not found")

def fa(text):
    return get_display(
        arabic_reshaper.reshape(str(text)),
        base_dir="R"
    )

def digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )

def centered(draw, text, y, size, color):
    f = font(size)
    shaped = fa(text)
    box = draw.textbbox((0, 0), shaped, font=f)
    x = (W - (box[2] - box[0])) // 2
    draw.text((x, y), shaped, font=f, fill=color)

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
        raise ValueError("Invalid price")

    return price

def create_poster(price):
    img = Image.new("RGB", (W, H), BLACK)
    draw = ImageDraw.Draw(img)

    # Background
    for y in range(H):
        shade = int(8 + 8 * y / H)
        draw.line((0, y, W, y), fill=(shade, shade - 1, shade - 3))

    # Decorative gold frame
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

    # Decorative ornaments
    for x, y in [(90, 95), (990, 95), (90, 1250), (990, 1250)]:
        draw.ellipse(
            (x - 9, y - 9, x + 9, y + 9),
            fill=GOLD
        )

    # Brand
    centered(
        draw,
        "گالری طلای آنلاین زرآرا",
        135,
        58,
        LIGHT_GOLD
    )
    centered(
        draw,
        "زیبایی، درخشش و اصالت",
        220,
        34,
        WHITE
    )

    draw.line(
        (250, 310, 830, 310),
        fill=GOLD,
        width=3
    )

    # Gold title
    centered(draw, "قیمت روز طلا", 390, 58, LIGHT_GOLD)
    centered(draw, "طلای ۱۸ عیار", 485, 43, WHITE)

    # Price panel
    draw.rounded_rectangle(
        (115, 620, 965, 950),
        radius=35,
        fill=DARK,
        outline=GOLD,
        width=4
    )

    centered(draw, digits(f"{price:,}"), 700, 82, LIGHT_GOLD)
    centered(draw, "تومان", 825, 46, GOLD)

    # Persian date
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    jd = jdatetime.date.fromgregorian(
        year=now.year,
        month=now.month,
        day=now.day
    )

    date_text = (
        f"{digits(jd.year)}/"
        f"{digits(f'{jd.month:02d}')}/"
        f"{digits(f'{jd.day:02d}')}"
    )

    draw.rounded_rectangle(
        (310, 1050, 770, 1145),
        radius=30,
        outline=GOLD,
        width=3
    )
    centered(draw, date_text, 1070, 38, LIGHT_GOLD)

    centered(
        draw,
        "زرآرا | انتخابی از جنس درخشش",
        1200,
        32,
        WHITE
    )

    img.save("zarara_poster.jpg", quality=96)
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
        raise RuntimeError(result.get("description", "Send failed"))

    print("PHOTO SENT SUCCESSFULLY")

def main():
    print("GETTING GOLD PRICE")
    price = get_price()
    print("PRICE:", price)

    print("CREATING POSTER")
    create_poster(price)

    print("SENDING TO BALE")
    send_photo()

    print("DONE")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
