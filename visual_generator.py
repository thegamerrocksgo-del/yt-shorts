import os
import io
import time
import base64
import urllib.parse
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
        return False
    client = genai.Client(api_key=api_key)

    for model_name in ("gemini-3.1-flash-image-preview", "imagen-3.0-generate-002"):
        try:
            if model_name.startswith("imagen"):
                res = client.models.generate_images(
                    model=model_name,
                    prompt=prompt,
                    config=types.GenerateImagesConfig(
                        number_of_images=1,
                        aspect_ratio="9:16",
                        output_mime_type="image/png",
                    ),
                )
                first_img = next(iter(res.generated_images or ()), None)
                if first_img and first_img.image:
                    img_bytes = first_img.image.image_bytes
                    with Image.open(io.BytesIO(img_bytes)) as img:
                        img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                        img.save(out_path, "PNG")
                    print(f"Generated image with {model_name}")
                    return True
            else:
                res = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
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
                            print(f"Generated image with {model_name}")
                            return True
        except Exception as e:
            print(f"Gemini image {model_name} skipped: {e}")
    return False

def _try_pollinations_image(prompt: str, out_path: str, seed: int) -> bool:
    short_prompt = prompt[:280]
    encoded = urllib.parse.quote(short_prompt, safe="")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    # Base64-encoded host/path so markdown formatters can never alter the URL
    host = base64.b64decode("aW1hZ2UucG9sbGluYXRpb25zLmFp").decode("utf-8")
    path = base64.b64decode("L3Byb21wdC8=").decode("utf-8")

    for model_name in ("turbo", "flux"):
        url = f"https://{host}{path}{encoded}?width=768&height=1344&seed={seed}&nologo=true&model={model_name}"
        for attempt in range(3):
            try:
                r = requests.get(url, headers=headers, timeout=60)
                if r.status_code == 200 and len(r.content) > 5000:
                    with Image.open(io.BytesIO(r.content)) as img:
                        img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                        img.save(out_path, "PNG")
                    print(f"Generated image with {model_name}")
                    time.sleep(2.5)
                    return True
                else:
                    print(f"Image API ({model_name}) HTTP {r.status_code}")
            except Exception as e:
                print(f"Image API ({model_name}) attempt {attempt + 1} failed: {e}")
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
    if _try_pollinations_image(prompt, out_path, seed):
        return out_path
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
