# پاک کردن نوشته قدیمی داخل کادر تاریخ
draw.rounded_rectangle(
    (325, 1072, 755, 1135),
    radius=25,
    fill=(18, 10, 5)
)

# تاریخ را به سه بخش مستقل تقسیم کن
now = datetime.now(ZoneInfo("Asia/Tehran"))
jalali = jdatetime.date.fromgregorian(
    year=now.year,
    month=now.month,
    day=now.day
)

day = fa_digits(jalali.day)
month = MONTHS[jalali.month - 1]
year = fa_digits(jalali.year)

font = get_font(43, bold=True)

# روز در سمت راست
draw.text(
    (650, 1105), day,
    font=font, fill=LIGHT_GOLD,
    anchor="mm", direction="ltr"
)

# ماه در وسط
draw.text(
    (540, 1105), month,
    font=font, fill=LIGHT_GOLD,
    anchor="mm", direction="rtl",
    language="fa"
)

# سال در سمت چپ
draw.text(
    (420, 1105), year,
    font=font, fill=LIGHT_GOLD,
    anchor="mm", direction="ltr"
)
