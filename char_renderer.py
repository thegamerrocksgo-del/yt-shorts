import os
from PIL import ImageDraw, ImageFont

W, H = 1080, 1920

def get_font(size: int, bold: bool = True):
    paths = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    )
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def text_width(draw: ImageDraw.ImageDraw, text: str, font) -> float:
    x0, _, x1, _ = draw.textbbox((0, 0), text, font=font)
    return float(x1 - x0)

def detect_emotion(prompt: str) -> str:
    p = prompt.lower()
    if any(w in p for w in ("cry", "crying", "tear", "sobbing", "weep", "heartbroken")):
        return "crying"
    if any(w in p for w in ("angry", "mad", "furious", "frustrated", "annoyed", "upset", "glare")):
        return "angry"
    if any(w in p for w in ("worried", "sad", "pain", "hurt", "anxious", "dread", "miss", "tired", "exhausted", "scared")):
        return "worried"
    if any(w in p for w in ("happy", "smile", "warm", "better", "relief", "celebrate", "cheer", "friend", "laugh")):
        return "happy"
    if any(w in p for w in ("shock", "surprised", "gasp", "wide eyes", "96", "high", "whoa")):
        return "surprised"
    return "neutral"

def draw_character(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    role: str = "mum",
    emotion: str = "neutral",
    mouth_open: bool = False,
):
    if role == "gp":
        shirt, hair, skin = (245, 248, 252), (42, 34, 30), (172, 122, 96)
    elif role == "friend":
        shirt, hair, skin = (52, 118, 126), (38, 30, 28), (156, 108, 84)
    else:
        shirt, hair, skin = (146, 104, 174), (94, 58, 42), (222, 172, 142)

    draw.rounded_rectangle((cx - 210, cy + 140, cx + 210, cy + 600), radius=95, fill=shirt)
    if role == "gp":
        draw.polygon([(cx - 70, cy + 140), (cx, cy + 280), (cx + 70, cy + 140)], fill=(95, 165, 175))
        draw.arc((cx - 110, cy + 130, cx + 110, cy + 350), start=10, end=170, fill=(65, 75, 85), width=12)
    elif role == "friend":
        draw.polygon([(cx - 65, cy + 140), (cx, cy + 240), (cx + 65, cy + 140)], fill=(235, 238, 242))
        draw.rectangle((cx - 18, cy + 200, cx + 18, cy + 340), fill=(218, 168, 72))

    draw.ellipse((cx - 145, cy - 165, cx + 145, cy + 145), fill=hair)
    draw.rounded_rectangle((cx - 105, cy - 105, cx + 105, cy + 135), radius=95, fill=skin)
    draw.pieslice((cx - 120, cy - 155, cx + 120, cy + 10), start=180, end=360, fill=hair)

    brow = (50, 35, 30)
    if emotion in ("worried", "crying"):
        draw.line(((cx - 72, cy - 22), (cx - 28, cy - 36)), fill=brow, width=6)
        draw.line(((cx + 28, cy - 36), (cx + 72, cy - 22)), fill=brow, width=6)
    elif emotion == "angry":
        draw.line(((cx - 72, cy - 38), (cx - 26, cy - 18)), fill=brow, width=7)
        draw.line(((cx + 26, cy - 18), (cx + 72, cy - 38)), fill=brow, width=7)
    elif emotion == "surprised":
        draw.arc((cx - 72, cy - 46), (cx - 26, cy - 20), start=180, end=360, fill=brow, width=6)
        draw.arc((cx + 26, cy - 46), (cx + 72, cy - 20), start=180, end=360, fill=brow, width=6)
    elif emotion == "happy":
        draw.arc((cx - 70, cy - 40), (cx - 28, cy - 18), start=180, end=360, fill=brow, width=6)
        draw.arc((cx + 28, cy - 40), (cx + 70, cy - 18), start=180, end=360, fill=brow, width=6)
    else:
        draw.line(((cx - 68, cy - 28), (cx - 30, cy - 28)), fill=brow, width=6)
        draw.line(((cx + 30, cy - 28), (cx + 68, cy - 28)), fill=brow, width=6)

    eye_r = 13 if emotion == "surprised" else 11
    draw.ellipse((cx - 47 - eye_r, cy + 6 - eye_r, cx - 47 + eye_r, cy + 6 + eye_r), fill=(30, 25, 25))
    draw.ellipse((cx + 47 - eye_r, cy + 6 - eye_r, cx + 47 + eye_r, cy + 6 + eye_r), fill=(30, 25, 25))

    cheek = (225, 95, 95) if emotion == "angry" else (232, 142, 148)
    draw.ellipse((cx - 85, cy + 25, cx - 48, cy + 48), fill=cheek)
    draw.ellipse((cx + 48, cy + 25, cx + 85, cy + 48), fill=cheek)

    if emotion == "crying":
        tear = (118, 198, 245)
        draw.ellipse((cx - 56, cy + 24, cx - 40, cy + 52), fill=tear)
        draw.ellipse((cx + 40, cy + 28, cx + 56, cy + 58), fill=tear)
        draw.ellipse((cx - 54, cy + 64, cx - 42, cy + 82), fill=tear)

    if mouth_open:
        if emotion in ("worried", "crying", "angry"):
            draw.rounded_rectangle((cx - 24, cy + 48, cx + 24, cy + 78), radius=14, fill=(115, 42, 48))
        elif emotion == "surprised":
            draw.ellipse((cx - 20, cy + 45, cx + 20, cy + 88), fill=(115, 42, 48))
        else:
            draw.chord((cx - 28, cy + 42, cx + 28, cy + 86), start=0, end=180, fill=(125, 45, 52))
            draw.chord((cx - 16, cy + 62, cx + 16, cy + 84), start=0, end=180, fill=(225, 115, 125))
    else:
        if emotion in ("worried", "crying"):
            draw.arc((cx - 24, cy + 56, cx + 24, cy + 82), start=190, end=350, fill=(115, 62, 62), width=6)
        elif emotion == "angry":
            draw.line(((cx - 24, cy + 64), (cx + 24, cy + 60)), fill=(115, 45, 45), width=7)
        elif emotion == "surprised":
            draw.ellipse((cx - 12, cy + 52, cx + 12, cy + 74), fill=(115, 62, 62))
        else:
            draw.arc((cx - 26, cy + 46, cx + 26, cy + 76), start=10, end=170, fill=(115, 62, 62), width=6)

def draw_player_hands(draw: ImageDraw.ImageDraw, mode: str = "desk"):
    sleeve, skin = (64, 92, 138), (224, 176, 146)

    if mode == "phone":
        draw.polygon([(80, H), (260, 1320), (410, 1380), (290, H)], fill=sleeve)
        draw.rounded_rectangle((285, 840, 795, 1640), radius=65, fill=(38, 42, 54), outline=(85, 92, 110), width=10)
        draw.rounded_rectangle((315, 895, 765, 1565), radius=42, fill=(52, 48, 72))
        draw.arc((415, 1020, 665, 1270), start=0, end=360, fill=(95, 85, 115), width=22)
        draw.arc((415, 1020, 665, 1270), start=-90, end=210, fill=(238, 118, 136), width=22)
        font_big, font_sm = get_font(68, bold=True), get_font(26, bold=True)
        tw = text_width(draw, "96", font_big)
        draw.text(((W - tw) / 2, 1095), "96", fill=(255, 255, 255), font=font_big)
        sw = text_width(draw, "DAYS TRACKED", font_sm)
        draw.text(((W - sw) / 2, 1185), "DAYS TRACKED", fill=(220, 205, 225), font=font_sm)
        draw.rounded_rectangle((255, 1160, 345, 1255), radius=35, fill=skin)
        draw.rounded_rectangle((735, 1220, 825, 1320), radius=35, fill=skin)
        draw.polygon([(W - 60, H), (750, 1360), (880, 1420), (W - 220, H)], fill=sleeve)

    elif mode == "clipboard":
        draw.rounded_rectangle((240, 1120, 840, 1780), radius=36, fill=(238, 242, 236), outline=(145, 160, 155), width=10)
        draw.rounded_rectangle((430, 1095, 650, 1150), radius=18, fill=(110, 122, 132))
        for idx, row_y in enumerate((1220, 1340, 1460)):
            draw.rounded_rectangle((310, row_y, 365, row_y + 55), radius=10, fill=(108, 178, 145))
            draw.line(((322, row_y + 28), (336, row_y + 42), (356, row_y + 16)), fill=(255, 255, 255), width=7)
            draw.rounded_rectangle((395, row_y + 12, 755 - idx * 35, row_y + 42), radius=12, fill=(165, 178, 182))
        draw.polygon([(40, H), (180, 1460), (300, 1510), (220, H)], fill=sleeve)
        draw.rounded_rectangle((195, 1410, 315, 1530), radius=42, fill=skin)
        draw.polygon([(W - 40, H), (W - 180, 1460), (W - 300, 1510), (W - 220, H)], fill=sleeve)
        draw.rounded_rectangle((W - 315, 1410, W - 195, 1530), radius=42, fill=skin)

    elif mode == "photo":
        draw.rounded_rectangle((250, 1040, 830, 1680), radius=28, fill=(248, 246, 242), outline=(185, 182, 175), width=8)
        draw.rounded_rectangle((295, 1085, 785, 1525), radius=18, fill=(168, 202, 218))
        draw.ellipse((380, 1210, 500, 1330), fill=(222, 172, 142))
        draw.ellipse((575, 1210, 695, 1330), fill=(156, 108, 84))
        draw.rounded_rectangle((355, 1340, 525, 1525), radius=45, fill=(64, 92, 138))
        draw.rounded_rectangle((550, 1340, 720, 1525), radius=45, fill=(52, 118, 126))
        draw.polygon([(40, H), (180, 1420), (305, 1475), (220, H)], fill=sleeve)
        draw.rounded_rectangle((200, 1380, 320, 1500), radius=42, fill=skin)
        draw.polygon([(W - 40, H), (W - 180, 1420), (W - 305, 1475), (W - 220, H)], fill=sleeve)
        draw.rounded_rectangle((W - 320, 1380, W - 200, 1500), radius=42, fill=skin)

    else:
        draw.polygon([(40, H), (220, 1540), (340, 1590), (240, H)], fill=sleeve)
        draw.rounded_rectangle((210, 1490, 355, 1615), radius=45, fill=skin)
        draw.polygon([(W - 40, H), (W - 220, 1540), (W - 340, 1590), (W - 240, H)], fill=sleeve)
        draw.rounded_rectangle((W - 355, 1490, W - 210, 1615), radius=45, fill=skin)
        if mode == "dining":
            draw.ellipse((360, 1330, 720, 1570), fill=(245, 245, 242), outline=(210, 210, 205), width=10)
            draw.ellipse((430, 1385, 510, 1455), fill=(215, 78, 68))
            draw.ellipse((550, 1400, 630, 1470), fill=(215, 78, 68))
            draw.ellipse((485, 1450, 565, 1520), fill=(238, 185, 78))
            draw.line(((560, 1440), (775, 1510)), fill=(235, 228, 215), width=12)
            draw.line(((575, 1415), (790, 1485)), fill=(235, 228, 215), width=12)
