# -*- coding: utf-8 -*-
"""منصة شهادات مدارس الثغر النموذجية الأهلية
شهادة تقدير + شهادة حضور دورة تدريبية، كل واحدة بإطار أو بدون إطار.
"""
import io
import os
import zipfile

import streamlit as st
from PIL import Image, ImageDraw, ImageFont, features

BASE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(BASE, "assets", "logo.jpg")
FONT_DIR = os.path.join(BASE, "assets", "fonts")
KUFI_BOLD = os.path.join(FONT_DIR, "NotoNaskhArabic-Bold.ttf")
NASKH = os.path.join(FONT_DIR, "NotoNaskhArabic-Regular.ttf")
NASKH_BOLD = os.path.join(FONT_DIR, "NotoNaskhArabic-Bold.ttf")

W, H = 3508, 2480  # A4 landscape @300dpi
NAVY = (13, 42, 92)
GOLD = (201, 154, 39)
DARK_GOLD = (176, 128, 26)
GREY = (90, 90, 90)
BG = (250, 248, 243)
HAS_RAQM = features.check("raqm")


def shape(text):
    if HAS_RAQM:
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def font(path, size):
    return ImageFont.truetype(path, size)


def fit_font(draw, text, path, start, max_width):
    size = start
    while size > 30:
        f = font(path, size)
        if draw.textlength(shape(text), font=f) <= max_width:
            return f
        size -= 8
    return font(path, size)


def center(draw, text, y, f, fill):
    kw = dict(font=f, fill=fill, anchor="ma")
    if HAS_RAQM:
        kw.update(direction="rtl", language="ar")
    draw.text((W // 2, y), shape(text), **kw)


def diamond(draw, cx, cy, r, fill=GOLD):
    draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill)


def draw_frame(draw, framed):
    if framed:
        m = 70
        draw.rectangle([m, m, W - m, H - m], outline=NAVY, width=14)
        draw.rectangle([m + 55, m + 55, W - m - 55, H - m - 55], outline=GOLD, width=5)
        for cx, cy in [(m, m), (W - m, m), (m, H - m), (W - m, H - m)]:
            diamond(draw, cx, cy, 52, NAVY)
            diamond(draw, cx, cy, 26, GOLD)
    else:
        draw.rectangle([0, 0, W, 26], fill=NAVY)
        draw.rectangle([0, 40, W, 48], fill=GOLD)
        draw.rectangle([0, H - 48, W, H - 40], fill=GOLD)
        draw.rectangle([0, H - 26, W, H], fill=NAVY)


def render(cert_type, framed, name, line1, line2, supervisor, principal):
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_frame(draw, framed)

    # الشعار (أيقونة + اسم المدرسة كما في الشعار الرسمي)
    try:
        logo = Image.open(LOGO).convert("RGB")
        lw = 840
        lh = int(logo.height * lw / logo.width)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        img.paste(logo, ((W - lw) // 2, 150))
        y = 150 + lh + 40
    except Exception:
        y = 260
        center(draw, "مدارس الثغر النموذجية الأهلية", y, font(KUFI_BOLD, 92), NAVY)
        y += 190

    title = "شهادة تقدير" if cert_type == "appreciation" else "شهادة حضور دورة تدريبية"
    tf = fit_font(draw, title, KUFI_BOLD, 190, W - 700)
    center(draw, title, y, tf, NAVY)
    tw = draw.textlength(shape(title), font=tf)
    ly = y + 285
    draw.line([(W // 2 - tw / 2, ly), (W // 2 - 70, ly)], fill=GOLD, width=6)
    draw.line([(W // 2 + 70, ly), (W // 2 + tw / 2, ly)], fill=GOLD, width=6)
    diamond(draw, W // 2, ly, 30)

    intro = ("تتقدم إدارة مدارس الثغر النموذجية الأهلية بخالص الشكر والتقدير إلى"
             if cert_type == "appreciation"
             else "تشهد إدارة مدارس الثغر النموذجية الأهلية بأن")
    center(draw, intro, ly + 80, fit_font(draw, intro, NASKH, 84, W - 800), GREY)

    display_name = name.strip() or "الأستاذ اسم المعلم"
    nf = fit_font(draw, display_name, KUFI_BOLD, 170, W - 900)
    center(draw, display_name, ly + 260, nf, DARK_GOLD)

    yy = ly + 520
    for line in [line1, line2]:
        if line and line.strip():
            center(draw, line.strip(), yy, fit_font(draw, line.strip(), NASKH, 86, W - 800), GREY)
            yy += 140

    # التوقيعات
    sy = H - 350
    for cx, role, person in [(W - 760, "المشرف على التدريب", supervisor),
                             (760, "مدير المدرسة", principal)]:
        if person and person.strip():
            pf = fit_font(draw, person.strip(), NASKH_BOLD, 72, 900)
            kw = dict(font=pf, fill=NAVY, anchor="ma")
            if HAS_RAQM:
                kw.update(direction="rtl", language="ar")
            draw.text((cx, sy - 130), shape(person.strip()), **kw)
        draw.line([(cx - 470, sy), (cx + 470, sy)], fill=NAVY, width=5)
        kw = dict(font=font(KUFI_BOLD, 66), fill=NAVY, anchor="ma")
        if HAS_RAQM:
            kw.update(direction="rtl", language="ar")
        draw.text((cx, sy + 45), shape(role), **kw)
    diamond(draw, W // 2, sy + 40, 42)
    return img


def to_pdf(img):
    buf = io.BytesIO()
    img.save(buf, "PDF", resolution=300.0)
    return buf.getvalue()


def to_png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


st.set_page_config(page_title="منصة شهادات مدارس الثغر", page_icon="🏆", layout="wide")
st.markdown("""
<style>
html,body,[class*="css"]{direction:rtl;text-align:right;font-family:'Segoe UI',Tahoma,sans-serif}
.stRadio>div{flex-direction:row;gap:14px}
.stButton>button,.stDownloadButton>button{border-radius:12px;font-weight:700;width:100%}
</style>""", unsafe_allow_html=True)

st.title("🏆 منصة شهادات مدارس الثغر النموذجية الأهلية")

cert_label = st.radio("نوع الشهادة", ["شهادة تقدير", "شهادة حضور دورة تدريبية"], horizontal=True)
cert_type = "appreciation" if cert_label == "شهادة تقدير" else "training"
frame_label = st.radio("شكل الطباعة", ["بإطار", "بدون إطار"], horizontal=True,
                       help="ينطبق على شهادة التقدير وشهادة التدريب معًا")
framed = frame_label == "بإطار"

col1, col2 = st.columns(2)
with col1:
    name = st.text_input("اسم المعلم", placeholder="الأستاذ / ...")
    supervisor = st.text_input("اسم المشرف على التدريب (اختياري)")
with col2:
    principal = st.text_input("اسم مدير المدرسة (اختياري)")
    if cert_type == "training":
        course = st.text_input("اسم الدورة التدريبية")
        hours = st.text_input("عدد الساعات")
        year = st.text_input("العام", value="1448هـ")
        line1 = f"قد حضر الدورة التدريبية بعنوان: {course}" if course else "قد حضر الدورة التدريبية بعنوان: اسم الدورة التدريبية"
        line2 = f"وذلك في عام {year}، وعدد الساعات: {hours} ساعة" if hours else f"وذلك في عام {year}"
    else:
        reason = st.text_input("سبب التقدير",
                               value="تقديرًا لجهوده المتميزة وعطائه المخلص في خدمة العملية التعليمية")
        line1 = reason
        line2 = st.text_input("عبارة ختامية", value="متمنين له دوام التوفيق والنجاح")

img = render(cert_type, framed, name, line1, line2, supervisor, principal)
st.image(img, caption=f"{cert_label} — {frame_label}", use_container_width=True)

safe = (name.strip() or "شهادة").replace("/", "-")
d1, d2 = st.columns(2)
with d1:
    st.download_button("⬇️ تنزيل PDF للطباعة", to_pdf(img),
                       file_name=f"{cert_label}-{safe}.pdf", mime="application/pdf")
with d2:
    st.download_button("⬇️ تنزيل صورة PNG", to_png(img),
                       file_name=f"{cert_label}-{safe}.png", mime="image/png")

st.divider()
st.subheader("إصدار جماعي — أسماء متعددة")
names_text = st.text_area("اكتب كل اسم في سطر مستقل، وسيتم إصدار الشهادات بنفس النوع والشكل المختارين أعلاه")
if st.button("إصدار الكل وتنزيل ملف مضغوط"):
    names = [n.strip() for n in names_text.splitlines() if n.strip()]
    if not names:
        st.warning("اكتب اسمًا واحدًا على الأقل")
    else:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for n in names:
                im = render(cert_type, framed, n, line1, line2, supervisor, principal)
                z.writestr(f"{cert_label}-{n.replace('/', '-')}.pdf", to_pdf(im))
        st.download_button("⬇️ تنزيل جميع الشهادات ZIP", buf.getvalue(),
                           file_name=f"{cert_label}-جماعي.zip", mime="application/zip")
        st.success(f"تم إصدار {len(names)} شهادة — {cert_label} {frame_label}")
