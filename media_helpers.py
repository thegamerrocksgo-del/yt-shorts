import math
import wave
import struct
import asyncio
import numpy as np
from PIL import Image, ImageDraw
import edge_tts
from moviepy.editor import AudioFileClip
from visual_generator import W, H, get_font, text_width

def synth_wav(path: str, kind: str = "whoosh", duration: float = 0.6):
    sr = 44100
    n = int(sr * duration)
    samples = []
    for i in range(n):
        t = i / sr
        env = math.sin(math.pi * min(1.0, t / duration))
        if kind == "alarm":
            beep = 1.0 if (int(t * 8) % 2 == 0) else 0.0
            val = beep * 0.25 * math.sin(2 * math.pi * 880 * t)
        elif kind == "pop":
            freq = 520 + 680 * (t / duration)
            val = env * 0.22 * math.sin(2 * math.pi * freq * t)
        elif kind == "bg_pad":
            val = 0.04 * (
                math.sin(2 * math.pi * 220 * t)
                + 0.5 * math.sin(2 * math.pi * 277.18 * t)
                + 0.5 * math.sin(2 * math.pi * 329.63 * t)
            )
        else:
            freq = 180 + 420 * math.sin(math.pi * (t / duration))
            val = env * 0.16 * math.sin(2 * math.pi * freq * t)
        samples.append(int(max(-32767, min(32767, val * 32767))))

    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack("<" + "h" * len(samples), *samples))

async def _tts_async(text: str, voice: str, out_mp3: str):
    comm = edge_tts.Communicate(text, voice)
    await comm.save(out_mp3)

def make_tts(text: str, role: str, out_mp3: str) -> float:
    voice_map = {
        "protagonist": "en-GB-SoniaNeural",
        "mum": "en-GB-LibbyNeural",
        "gp": "en-GB-RyanNeural",
        "doctor": "en-GB-RyanNeural",
        "friend": "en-GB-MaisieNeural",
        "narrator": "en-GB-ThomasNeural",
    }
    voice = voice_map.get(role.lower(), "en-GB-SoniaNeural")
    clean = text.strip() or "..."
    asyncio.run(_tts_async(clean, voice, out_mp3))
    clip = AudioFileClip(out_mp3)
    dur = max(1.4, float(clip.duration) + 0.35)
    clip.close()
    return dur

def draw_wrapped_captions(draw: ImageDraw.ImageDraw, speaker: str, dialogue: str, highlight_words: list):
    if speaker:
        sp_font = get_font(28, bold=True)
        sp_up = speaker.upper()
        sw = text_width(draw, sp_up, sp_font)
        draw.text(((W - sw) / 2, H * 0.72), sp_up, fill=(235, 240, 248), font=sp_font)

    if not dialogue:
        return

    font = get_font(46, bold=True)
    lines, cur = [], []
    for w in dialogue.split():
        test = " ".join(cur + [w])
        if text_width(draw, test, font) <= W - 140:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))

    hl_set = {h.lower().strip(".,!?") for h in (highlight_words or []) for h in h.split()}
    y = H * 0.755
    for line in lines:
        lw = text_width(draw, line, font)
        x = (W - lw) / 2
        for token in line.split():
            clean_tok = token.lower().strip(".,!?")
            color = (255, 92, 104) if clean_tok in hl_set else (255, 255, 255)
            draw.text((x + 3, y + 3), token, fill=(20, 20, 28), font=font)
            draw.text((x, y), token, fill=color, font=font)
            x += text_width(draw, token + " ", font)
        y += 58

def overlay_ui(
    img_path: str,
    date_header: str,
    topic_tag: str,
    speaker: str,
    dialogue: str,
    highlight_words: list,
    is_hook: bool = False,
    hook_title: str = "",
    hook_sub: str = "",
) -> np.ndarray:
    im = Image.open(img_path).convert("RGB")
    draw = ImageDraw.Draw(im)

    f_date = get_font(24, bold=True)
    dw = text_width(draw, date_header.upper(), f_date)
    draw.text(((W - dw) / 2, 70), date_header.upper(), fill=(240, 244, 250), font=f_date)

    if is_hook and hook_title:
        size = 58
        while size > 28:
            f_hook = get_font(size, bold=True)
            if text_width(draw, hook_title, f_hook) <= W - 100:
                break
            size -= 4
        f_hook = get_font(size, bold=True)
        hw = text_width(draw, hook_title, f_hook)
        draw.text(((W - hw) / 2 + 3, 123), hook_title, fill=(20, 20, 28), font=f_hook)
        draw.text(((W - hw) / 2, 120), hook_title, fill=(255, 255, 255), font=f_hook)

        if hook_sub:
            f_sub = get_font(30, bold=True)
            sw = text_width(draw, hook_sub, f_sub)
            draw.text(((W - sw) / 2, 195), hook_sub, fill=(245, 245, 245), font=f_sub)
    elif topic_tag:
        f_tag = get_font(22, bold=True)
        tw = text_width(draw, topic_tag.upper(), f_tag)
        draw.text(((W - tw) / 2, 105), topic_tag.upper(), fill=(225, 232, 242), font=f_tag)

    draw_wrapped_captions(draw, speaker, dialogue, highlight_words)
    return np.array(im)

def apply_iris_mask(frame: np.ndarray, t: float, dur: float) -> np.ndarray:
    prog = min(1.0, t / 0.45)
    if prog >= 1.0:
        return frame
    max_r = math.hypot(W / 2, H / 2)
    r = max(1, int(max_r * prog))
    mask = Image.new("L", (W, H), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.ellipse((W // 2 - r, H // 2 - r, W // 2 + r, H // 2 + r), fill=255)
    arr_m = (np.array(mask, dtype=np.float32) / 255.0)[:, :, None]
    return (frame.astype(np.float32) * arr_m).astype(np.uint8)
