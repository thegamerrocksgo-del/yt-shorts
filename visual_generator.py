from PIL import Image, ImageDraw
from char_renderer import (
    W,
    H,
    get_font,
    text_width,
    detect_emotion,
    draw_character,
    draw_player_hands,
)

def _draw_bedside_alarm_scene(draw: ImageDraw.ImageDraw):
    draw.rectangle((220, 240, 860, 820), fill=(252, 232, 168), outline=(245, 242, 235), width=14)
    draw.line(((540, 240), (540, 820)), fill=(245, 242, 235), width=12)
    draw.line(((220, 530), (860, 530)), fill=(245, 242, 235), width=12)
    draw.ellipse((630, 310, 740, 420), fill=(255, 246, 205))

    draw.rectangle((0, 1180, W, H), fill=(86, 128, 168))
    for sy in range(1220, H, 85):
        draw.rectangle((0, sy, W, sy + 38), fill=(195, 218, 236))

    draw.rectangle((560, 960, 1020, 1480), fill=(168, 116, 74), outline=(132, 88, 54), width=8)
    draw.rectangle((760, 840, 820, 960), fill=(218, 178, 92))
    draw.polygon([(680, 840), (900, 840), (855, 650), (725, 650)], fill=(245, 214, 138))

    draw.rounded_rectangle((595, 860, 845, 975), radius=22, fill=(34, 42, 56), outline=(65, 76, 94), width=6)
    font_clk = get_font(54, bold=True)
    draw.text((635, 888), "07:30", fill=(115, 245, 215), font=font_clk)

    sleeve, skin = (64, 92, 138), (224, 176, 146)
    draw.polygon([(140, H), (530, 1010), (630, 1065), (380, H)], fill=sleeve)
    draw.rounded_rectangle((525, 955, 655, 1075), radius=42, fill=skin)

def generate_scene_image(
    prompt: str,
    out_path: str,
    seed: int = 0,
    mouth_open: bool = False,
    emotion: str = "",
) -> str:
    p_low = prompt.lower()
    active_emotion = emotion.strip().lower() if emotion else detect_emotion(prompt)

    is_alarm = any(w in p_low for w in ("alarm", "bedside", "wake", "waking", "morning clock", "7:30"))
    is_clinic = any(w in p_low for w in ("gp", "clinic", "doctor", "blood", "pathology", "results", "hospital"))
    is_night = any(w in p_low for w in ("night", "moon", "dinner", "bed", "sleep", "evening"))
    is_phone = any(w in p_low for w in ("phone", "smartphone", "tracker", "app", "screen"))
    is_clipboard = any(w in p_low for w in ("clipboard", "checklist", "plan", "form", "notes"))
    is_photo = any(w in p_low for w in ("photo", "picture", "card", "letter", "note"))
    is_dining = any(w in p_low for w in ("chopsticks", "dinner", "plate", "table", "eat", "food", "breakfast"))
    is_friend = any(w in p_low for w in ("friend", "school", "classmate", "locker"))

    wall_color = (182, 212, 214) if is_clinic else (175, 195, 218)
    img = Image.new("RGB", (W, H), wall_color)
    draw = ImageDraw.Draw(img)

    if is_alarm:
        _draw_bedside_alarm_scene(draw)
        img.save(out_path, "PNG")
        return out_path

    trim_color = (145, 178, 182) if is_clinic else (138, 158, 185)
    draw.rectangle((0, 960, W, 1320), fill=trim_color)

    if is_clinic:
        draw.rectangle((140, 260, 940, 860), fill=(225, 238, 240), outline=(120, 145, 150), width=10)
        for by in range(280, 850, 36):
            draw.line(((150, by), (930, by)), fill=(195, 212, 216), width=6)
    else:
        sky = (24, 34, 68) if is_night else (145, 205, 245)
        draw.rectangle((220, 260, 860, 840), fill=sky, outline=(245, 242, 235), width=14)
        draw.line(((540, 260), (540, 840)), fill=(245, 242, 235), width=12)
        draw.line(((220, 550), (860, 550)), fill=(245, 242, 235), width=12)
        if is_night:
            draw.ellipse((640, 330, 740, 430), fill=(255, 232, 145))
            draw.ellipse((668, 320, 765, 415), fill=sky)
        draw.rectangle((150, 240, 250, 920), fill=(176, 82, 98))
        draw.rectangle((830, 240, 930, 920), fill=(176, 82, 98))

    if not is_phone:
        role = "gp" if is_clinic else ("friend" if is_friend else "mum")
        draw_character(draw, W // 2, 700, role=role, emotion=active_emotion, mouth_open=mouth_open)

    desk_color = (195, 222, 224) if is_clinic else (196, 152, 108)
    desk_shadow = (165, 194, 198) if is_clinic else (166, 124, 84)
    draw.rectangle((0, 1240, W, H), fill=desk_color)
    draw.rectangle((0, 1240, W, 1270), fill=desk_shadow)

    hand_mode = (
        "phone" if is_phone
        else "clipboard" if is_clipboard
        else "photo" if is_photo
        else "dining" if is_dining
        else "desk"
    )
    draw_player_hands(draw, mode=hand_mode)

    img.save(out_path, "PNG")
    return out_path

def generate_time_card(main_time: str, sub_label: str, out_path: str) -> str:
    img = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    font_main = get_font(76, bold=True)
    font_sub = get_font(34, bold=True)

    mw = text_width(draw, main_time, font_main)
    draw.text(((W - mw) / 2, H * 0.44), main_time, fill=(255, 255, 255), font=font_main)

    line_y = int(H * 0.505)
    draw.line(((W * 0.28, line_y), (W * 0.72, line_y)), fill=(130, 130, 130), width=3)

    sub_upper = sub_label.upper()
    sw = text_width(draw, sub_upper, font_sub)
    draw.text(((W - sw) / 2, H * 0.525), sub_upper, fill=(255, 94, 108), font=font_sub)

    img.save(out_path, "PNG")
    return out_path
