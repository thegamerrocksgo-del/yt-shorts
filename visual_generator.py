import os
import io
import time
import base64
import urllib.parse
import requests
from PIL import Image, ImageDraw, ImageFont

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

def _enhance_prompt(prompt: str) -> str:
    style = (
        "first-person POV through player eyes, two blocky sleeves and hands in bottom foreground, "
        "2.5D flat shaded vinyl toy 3D game aesthetic like Rec Room, smooth matte pastel colors, "
        "tiny black dot eyes, pink circle cheeks, clean simple shapes, vertical 9:16"
    )
    if "Rec Room" in prompt:
        return prompt
    return f"{prompt}, {style}"

def _try_hf_image(prompt: str, out_path: str, seed: int) -> bool:
    hf_token = os.environ.get("HF_TOKEN", "").strip()
    if not hf_token:
        print("HF_TOKEN is empty or missing in GitHub Secrets!")
        return False

    hf_router_base = base64.b64decode(
        "aHR0cHM6Ly9yb3V0ZXIuaHVnZ2luZ2ZhY2UuY28vaGYtaW5mZXJlbmNlL21vZGVscy8="
    ).decode("utf-8")

    models = [
        "black-forest-labs/FLUX.1-schnell",
        "stabilityai/stable-diffusion-xl-base-1.0",
    ]
    headers = {
        "Authorization": f"Bearer {hf_token}",
        "Content-Type": "application/json",
    }

    for model_id in models:
        api_url = f"{hf_router_base}{model_id}"
        payload = {
            "inputs": prompt,
            "parameters": {"seed": seed},
        }
        for attempt in range(3):
            try:
                r = requests.post(api_url, headers=headers, json=payload, timeout=90)
                if r.status_code == 200 and len(r.content) > 5000:
                    with Image.open(io.BytesIO(r.content)) as img:
                        img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                        img.save(out_path, "PNG")
                    print(f"SUCCESS: Generated 2.5D POV scene with HF {model_id}")
                    return True
                else:
                    print(f"HF {model_id} HTTP {r.status_code}: {r.text[:200]}")
            except Exception as e:
                print(f"HF {model_id} attempt {attempt + 1} error: {e}")
            time.sleep(4)

    return False

def _try_pollinations_image(prompt: str, out_path: str, seed: int) -> bool:
    poll_base = base64.b64decode(
        "aHR0cHM6Ly9pbWFnZS5wb2xsaW5hdGlvbnMuYWkvcHJvbXB0Lw=="
    ).decode("utf-8")
    encoded = urllib.parse.quote(prompt)
    url = f"{poll_base}{encoded}?width=576&height=1024&seed={seed}&nologo=true&model=flux"

    for attempt in range(3):
        try:
            r = requests.get(url, timeout=90)
            if r.status_code == 200 and len(r.content) > 5000:
                with Image.open(io.BytesIO(r.content)) as img:
                    img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                    img.save(out_path, "PNG")
                print("SUCCESS: Generated 2.5D POV scene with Pollinations FLUX")
                return True
            else:
                print(f"Pollinations HTTP {r.status_code}")
        except Exception as e:
            print(f"Pollinations attempt {attempt + 1} error: {e}")
        time.sleep(4)
    return False

def _draw_25d_pov_fallback(prompt: str, out_path: str):
    """Procedural 2.5D flat-shaded first-person POV scene matching the Rec Room reference style."""
    p_low = prompt.lower()
    is_clinic = any(w in p_low for w in ("gp", "clinic", "doctor", "blood", "pathology", "results"))
    is_night = any(w in p_low for w in ("night", "moon", "dinner", "bed", "sleep"))

    wall_color = (182, 212, 214) if is_clinic else (175, 195, 218)
    img = Image.new("RGB", (W, H), wall_color)
    draw = ImageDraw.Draw(img)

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

    shirt_color = (245, 247, 250) if is_clinic else (142, 102, 168)
    hair_color = (42, 32, 28) if is_clinic else (92, 58, 42)
    skin_color = (168, 118, 92) if is_clinic else (218, 168, 138)

    draw.rounded_rectangle((330, 840, 750, 1300), radius=95, fill=shirt_color)
    if is_clinic:
        draw.polygon([(470, 840), (540, 980), (610, 840)], fill=(95, 165, 175))
        draw.arc((430, 830, 650, 1060), start=10, end=170, fill=(65, 75, 85), width=12)

    draw.ellipse((395, 535, 685, 845), fill=hair_color)
    draw.rounded_rectangle((435, 595, 645, 835), radius=95, fill=skin_color)
    draw.pieslice((420, 545, 660, 710), start=180, end=360, fill=hair_color)

    draw.ellipse((482, 695, 504, 717), fill=(30, 25, 25))
    draw.ellipse((576, 695, 598, 717), fill=(30, 25, 25))
    draw.ellipse((455, 725, 492, 748), fill=(228, 138, 145))
    draw.ellipse((588, 725, 625, 748), fill=(228, 138, 145))
    draw.arc((515, 745, 565, 775), start=10, end=170, fill=(110, 60, 60), width=6)

    desk_color = (195, 222, 224) if is_clinic else (196, 152, 108)
    desk_shadow = (165, 194, 198) if is_clinic else (166, 124, 84)
    draw.rectangle((0, 1240, W, H), fill=desk_color)
    draw.rectangle((0, 1240, W, 1270), fill=desk_shadow)

    sleeve_color = (64, 92, 138)
    player_skin = (224, 176, 146)
    draw.polygon([(40, H), (220, 1540), (340, 1590), (240, H)], fill=sleeve_color)
    draw.rounded_rectangle((210, 1490, 355, 1615), radius=45, fill=player_skin)
    draw.polygon([(W - 40, H), (W - 220, 1540), (W - 340, 1590), (W - 240, H)], fill=sleeve_color)
    draw.rounded_rectangle((W - 355, 1490, W - 210, 1615), radius=45, fill=player_skin)

    img.save(out_path, "PNG")

def generate_scene_image(prompt: str, out_path: str, seed: int) -> str:
    styled_prompt = _enhance_prompt(prompt)
    if _try_hf_image(styled_prompt, out_path, seed):
        return out_path
    if _try_pollinations_image(styled_prompt, out_path, seed):
        return out_path
    print("WARNING: External image APIs failed; rendering 2.5D POV scene fallback")
    _draw_25d_pov_fallback(prompt, out_path)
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
