import os
import io
import time
import base64
import requests
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import types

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

def _try_gemini_image(prompt: str, out_path: str) -> bool:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY missing")
        return False
    client = genai.Client(api_key=api_key)

    # 1. Active Gemini native image generation model (Nano Banana 2)
    try:
        res = client.models.generate_content(
            model="gemini-3.1-flash-image-preview",
            contents=f"Generate a vertical 9:16 image: {prompt}",
            config=types.GenerateContentConfig(
                response_modalities=list(("IMAGE",)),
            ),
        )
        first_cand = next(iter(res.candidates or ()), None)
        if first_cand and first_cand.content:
            for part in first_cand.content.parts:
                if part.inline_data and part.inline_data.data:
                    with Image.open(io.BytesIO(part.inline_data.data)) as img:
                        img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                        img.save(out_path, "PNG")
                    print("Generated image with gemini-3.1-flash-image-preview")
                    time.sleep(1.5)
                    return True
    except Exception as e:
        print(f"gemini-3.1-flash-image-preview skipped: {e}")

    # 2. Active Imagen 3 model via Gemini API
    try:
        res = client.models.generate_images(
            model="imagen-3.0-generate-002",
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio="9:16",
                output_mime_type="image/png",
            ),
        )
        first_img = next(iter(res.generated_images or ()), None)
        if first_img and first_img.image:
            with Image.open(io.BytesIO(first_img.image.image_bytes)) as img:
                img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                img.save(out_path, "PNG")
            print("Generated image with imagen-3.0-generate-002")
            time.sleep(1.5)
            return True
    except Exception as e:
        print(f"imagen-3.0-generate-002 skipped: {e}")

    return False

def _try_hf_image(prompt: str, out_path: str) -> bool:
    hf_token = os.environ.get("HF_TOKEN", "").strip()
    if not hf_token:
        print("HF_TOKEN not set; skipping Hugging Face fallback")
        return False

    # Base64-decoded active Hugging Face Router URL for FLUX.1-schnell
    api_url = base64.b64decode(
        "aHR0cHM6Ly9yb3V0ZXIuaHVnZ2luZ2ZhY2UuY28vaGYtaW5mZXJlbmNlL21vZGVscy9ibGFjay1mb3Jlc3QtbGFicy9GTFVYLjEtc2NobmVsbA=="
    ).decode("utf-8")

    headers = {
        "Authorization": f"Bearer {hf_token}",
        "Content-Type": "application/json",
    }
    payload = {"inputs": prompt}

    for attempt in range(3):
        try:
            r = requests.post(api_url, headers=headers, json=payload, timeout=60)
            if r.status_code == 200 and len(r.content) > 5000:
                with Image.open(io.BytesIO(r.content)) as img:
                    img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                    img.save(out_path, "PNG")
                print("Generated image with Hugging Face FLUX.1-schnell")
                return True
            else:
                print(f"HF API HTTP {r.status_code}: {r.text[:150]}")
        except Exception as e:
            print(f"HF attempt {attempt + 1} failed: {e}")
        time.sleep(3)
    return False

def _draw_styled_fallback(out_path: str):
    img = Image.new("RGB", (W, H), (44, 54, 78))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        ratio = y / H
        r = int(42 + 38 * ratio)
        g = int(52 + 44 * ratio)
        b = int(78 + 52 * ratio)
        draw.line(((0, y), (W, y)), fill=(r, g, b))
    draw.rounded_rectangle((180, 260, 900, 980), radius=40, fill=(75, 92, 128), outline=(120, 140, 180), width=6)
    draw.ellipse((620, 340, 760, 480), fill=(255, 232, 165))
    img.save(out_path, "PNG")

def generate_scene_image(prompt: str, out_path: str, seed: int) -> str:
    if _try_gemini_image(prompt, out_path):
        return out_path
    if _try_hf_image(prompt, out_path):
        return out_path
    print("WARNING: Both image APIs failed; using fallback backdrop")
    _draw_styled_fallback(out_path)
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
