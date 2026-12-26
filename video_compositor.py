import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import (
    ImageClip,
    AudioClip,
    AudioFileClip,
    CompositeVideoClip,
    CompositeAudioClip,
    concatenate_videoclips,
)
from sound_engine import build_sfx_track

W, H = 1080, 1920
CORAL = (255, 94, 108, 255)
WHITE = (255, 255, 255, 255)
SHADOW = (0, 0, 0, 210)

def get_font(size: int, bold: bool = True):
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )
    return ImageFont.truetype(path, size) if os.path.exists(path) else ImageFont.load_default()

def text_width(draw: ImageDraw.ImageDraw, text: str, font) -> float:
    x0, _, x1, _ = draw.textbbox((0, 0), text, font=font)
    return float(x1 - x0)

def draw_centered_shadow_text(draw, y, text, font, fill=WHITE):
    tw = text_width(draw, text, font)
    x = (W - tw) / 2
    draw.text((x + 3, y + 3), text, font=font, fill=SHADOW)
    draw.text((x, y), text, font=font, fill=fill)

def render_overlay_png(
    date_header: str,
    topic_tag: str,
    speaker: str,
    dialogue: str,
    highlight_words: list,
    is_opening: bool,
    pov_subtitle: str,
    out_path: str,
) -> str:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_date = get_font(26, bold=True)
    f_tag = get_font(24, bold=True)
    draw_centered_shadow_text(draw, 115, date_header.upper(), f_date, (235, 235, 235, 240))
    if not is_opening:
        draw_centered_shadow_text(draw, 152, topic_tag.upper(), f_tag, (255, 220, 220, 230))

    if is_opening:
        f_pov = get_font(54, bold=True)
        f_sub = get_font(34, bold=True)
        f_disc = get_font(24, bold=False)

        prefix = "POV: you have "
        keyword = topic_tag
        w1 = text_width(draw, prefix, f_pov)
        w2 = text_width(draw, keyword, f_pov)
        start_x = (W - (w1 + w2)) / 2
        draw.text((start_x + 3, 188), prefix, font=f_pov, fill=SHADOW)
        draw.text((start_x, 185), prefix, font=f_pov, fill=WHITE)
        draw.text((start_x + w1 + 3, 188), keyword, font=f_pov, fill=SHADOW)
        draw.text((start_x + w1, 185), keyword, font=f_pov, fill=CORAL)

        draw_centered_shadow_text(draw, 255, pov_subtitle, f_sub, WHITE)
        draw_centered_shadow_text(draw, 305, "Fictional story. Symptoms vary.", f_disc, (220, 220, 220, 230))

    if speaker:
        f_spk = get_font(28, bold=True)
        draw_centered_shadow_text(draw, 1435, speaker.upper(), f_spk, (230, 230, 230, 240))

    f_cap = get_font(48, bold=True)
    words = dialogue.split()
    hl_joined = " ".join(highlight_words).lower()

    lines = list()
    curr = list()
    for w in words:
        candidate = list(curr)
        candidate.append(w)
        test = " ".join(candidate)
        if text_width(draw, test, f_cap) > 920 and curr:
            lines.append(curr)
            curr = list((w,))
        else:
            curr.append(w)
    if curr:
        lines.append(curr)

    y_pos = 1480
    for line_words in lines:
        line_str = " ".join(line_words)
        total_w = text_width(draw, line_str, f_cap)
        cx = (W - total_w) / 2
        for w in line_words:
            clean = w.strip(".,!?\"'").lower()
            is_hl = bool(clean) and (clean in hl_joined)
            color = CORAL if is_hl else WHITE
            token = w + " "
            draw.text((cx + 3, y_pos + 3), token, font=f_cap, fill=SHADOW)
            draw.text((cx, y_pos), token, font=f_cap, fill=color)
            cx += text_width(draw, token, f_cap)
        y_pos += 62

    overlay.save(out_path, "PNG")
    return out_path

def apply_pov_motion_and_iris(img_path: str, duration: float, transition: str):
    with Image.open(img_path) as base_img:
        base_rgb = base_img.convert("RGB")
        big_w, big_h = int(W * 1.12), int(H * 1.12)
        big_img = np.array(base_rgb.resize((big_w, big_h), Image.Resampling.LANCZOS))

    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W / 2.0, H / 2.0
    dist_norm = np.sqrt(((xx - cx) / (W * 0.48)) ** 2 + ((yy - cy) / (H * 0.36)) ** 2)

    def make_frame(t):
        prog = t / max(duration, 0.01)
        zoom = 1.0 + 0.04 * prog + 0.008 * math.sin(t * 2.5)
        dx = int(14 * math.sin(t * 1.8))
        dy = int(10 * math.cos(t * 2.2))

        crop_w = int(W / zoom)
        crop_h = int(H / zoom)
        x1 = max(0, min(big_w - crop_w, (big_w - crop_w) // 2 + dx))
        y1 = max(0, min(big_h - crop_h, (big_h - crop_h) // 2 + dy))

        cropped = Image.fromarray(big_img[y1 : y1 + crop_h, x1 : x1 + crop_w]).resize(
            (W, H), Image.Resampling.BILINEAR
        )
        frame = np.array(cropped, dtype=np.float32)

        if transition == "iris":
            iris_dur = 0.35
            if t < iris_dur:
                radius = max(0.05, t / iris_dur)
                mask = np.clip((radius - dist_norm) * 5.0 + 0.5, 0.0, 1.0)[..., None]
                frame *= mask
            elif t > duration - iris_dur:
                radius = max(0.05, (duration - t) / iris_dur)
                mask = np.clip((radius - dist_norm) * 5.0 + 0.5, 0.0, 1.0)[..., None]
                frame *= mask

        return frame.astype(np.uint8)

    return ImageClip(big_img).set_make_frame(make_frame).set_duration(duration).set_fps(30)

def make_silence(duration: float):
    def silence_frame(t):
        if isinstance(t, np.ndarray):
            return np.zeros((len(t), 2))
        return np.zeros((2,))

    return AudioClip(silence_frame, duration=duration, fps=44100)

def build_full_video(assets: list, out_mp4: str):
    clips = list()
    audio_refs = list()

    for item in assets:
        if item["type"] == "time_card":
            dur = float(item["duration"])
            sil = make_silence(dur)
            audio_refs.append(sil)
            tc_clip = ImageClip(item["img_path"]).set_duration(dur).set_fps(30).set_audio(sil)
            clips.append(tc_clip)
            continue

        dur = float(item["duration"]) + 0.25
        bg_clip = apply_pov_motion_and_iris(item["img_path"], dur, item["transition"])
        ov_clip = ImageClip(item["overlay_path"]).set_duration(dur).set_fps(30)
        audio_clip = AudioFileClip(item["audio_path"])
        audio_refs.append(audio_clip)

        comp = (
            CompositeVideoClip(list((bg_clip, ov_clip)), size=(W, H))
            .set_duration(dur)
            .set_fps(30)
            .set_audio(audio_clip)
        )
        clips.append(comp)

    final = concatenate_videoclips(clips, method="compose")
    sfx_bed, sfx_refs = build_sfx_track(assets, final.duration)
    audio_refs.extend(sfx_refs)

    if final.audio is not None:
        mixed_audio = CompositeAudioClip(list((final.audio, sfx_bed)))
    else:
        mixed_audio = sfx_bed

    final = final.set_audio(mixed_audio)
    final.write_videofile(
        out_mp4,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        audio_fps=44100,
        preset="medium",
        threads=4,
    )

    final.close()
    for c in clips:
        c.close()
    for a in audio_refs:
        a.close()
