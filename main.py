import os
import math
import wave
import struct
import asyncio
import numpy as np
from PIL import Image, ImageDraw
import edge_tts
from moviepy.editor import (
    AudioFileClip,
    CompositeAudioClip,
    ImageClip,
    VideoClip,
    concatenate_videoclips,
)

from story_generator import generate_pov_story
from visual_generator import (
    W,
    H,
    get_font,
    text_width,
    generate_scene_image,
    generate_time_card,
)
from char_renderer import detect_emotion

TMP_DIR = "build_tmp"
os.makedirs(TMP_DIR, exist_ok=True)


def _synth_wav(path: str, kind: str = "whoosh", duration: float = 0.6):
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


def _draw_wrapped_captions(
    draw: ImageDraw.ImageDraw,
    speaker: str,
    dialogue: str,
    highlight_words: list,
):
    if speaker:
        sp_font = get_font(28, bold=True)
        sp_up = speaker.upper()
        sw = text_width(draw, sp_up, sp_font)
        draw.text(((W - sw) / 2, H * 0.72), sp_up, fill=(235, 240, 248), font=sp_font)

    if not dialogue:
        return

    font = get_font(46, bold=True)
    words = dialogue.split()
    lines, cur = [], []
    for w in words:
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


def _overlay_ui(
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

    # Top date & topic tag
    f_date = get_font(24, bold=True)
    dw = text_width(draw, date_header.upper(), f_date)
    draw.text(((W - dw) / 2, 70), date_header.upper(), fill=(240, 244, 250), font=f_date)

    if is_hook and hook_title:
        # Auto-scale hook title so long topics never clip off-screen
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

    _draw_wrapped_captions(draw, speaker, dialogue, highlight_words)
    return np.array(im)


def _apply_iris_mask(frame: np.ndarray, t: float, dur: float, mode: str = "in") -> np.ndarray:
    prog = min(1.0, t / 0.45) if mode == "in" else max(0.0, (dur - t) / 0.45)
    if prog >= 1.0:
        return frame
    max_r = math.hypot(W / 2, H / 2)
    r = max(1, int(max_r * prog))
    mask = Image.new("L", (W, H), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.ellipse((W // 2 - r, H // 2 - r, W // 2 + r, H // 2 + r), fill=255)
    arr_m = (np.array(mask, dtype=np.float32) / 255.0)[:, :, None]
    return (frame.astype(np.float32) * arr_m).astype(np.uint8)


def build_video(topic: str = "PCOS", out_video: str = "final_short.mp4") -> dict:
    story = generate_pov_story(topic)
    scenes = story["scenes"]

    bg_wav = os.path.join(TMP_DIR, "bg_pad.wav")
    whoosh_wav = os.path.join(TMP_DIR, "whoosh.wav")
    alarm_wav = os.path.join(TMP_DIR, "alarm.wav")
    pop_wav = os.path.join(TMP_DIR, "pop.wav")

    _synth_wav(bg_wav, "bg_pad", 75.0)
    _synth_wav(whoosh_wav, "whoosh", 0.45)
    _synth_wav(alarm_wav, "alarm", 1.4)
    _synth_wav(pop_wav, "pop", 0.35)

    video_clips = []
    audio_tracks = []
    cursor = 0.0
    first_scene_done = False

    for idx, sc in enumerate(scenes):
        if sc.get("type") == "time_card":
            dur = float(sc.get("duration", 1.6))
            card_png = os.path.join(TMP_DIR, f"card_{idx}.png")
            generate_time_card(sc.get("main_time", "8:00 AM"), sc.get("sub_label", ""), card_png)
            clip = ImageClip(card_png).set_duration(dur)
            video_clips.append(clip)
            audio_tracks.append(AudioFileClip(whoosh_wav).set_start(cursor))
            cursor += dur
            continue

        speaker = (sc.get("speaker") or "").strip()
        dialogue = (sc.get("dialogue") or "").strip()
        role = (sc.get("voice_role") or speaker or "protagonist").strip().lower()
        prompt = sc.get("image_prompt", "")
        emotion = detect_emotion(f"{prompt} {dialogue}")

        mp3_path = os.path.join(TMP_DIR, f"tts_{idx}.mp3")
        dur = make_tts(dialogue, role, mp3_path)
        tts_clip = AudioFileClip(mp3_path).set_start(cursor + 0.1)
        audio_tracks.append(tts_clip)

        # Trigger bedside alarm or pop SFX
        p_low = prompt.lower()
        if any(w in p_low for w in ("alarm", "bedside", "wake", "7:30")):
            audio_tracks.append(AudioFileClip(alarm_wav).set_start(cursor))
        elif any(w in p_low for w in ("phone", "tracker", "photo")):
            audio_tracks.append(AudioFileClip(pop_wav).set_start(cursor + 0.05))

        closed_png = os.path.join(TMP_DIR, f"sc_{idx}_closed.png")
        open_png = os.path.join(TMP_DIR, f"sc_{idx}_open.png")

        generate_scene_image(prompt, closed_png, seed=idx, mouth_open=False, emotion=emotion)
        generate_scene_image(prompt, open_png, seed=idx, mouth_open=True, emotion=emotion)

        is_hook = not first_scene_done
        first_scene_done = True

        frame_closed = _overlay_ui(
            closed_png,
            sc.get("date_header", ""),
            story.get("topic_tag", topic.upper()),
            speaker,
            dialogue,
            sc.get("highlight_words", []),
            is_hook=is_hook,
            hook_title=story.get("pov_hook_title", f"POV: you have {topic}"),
            hook_sub=story.get("pov_subtitle", ""),
        )
        frame_open = _overlay_ui(
            open_png,
            sc.get("date_header", ""),
            story.get("topic_tag", topic.upper()),
            speaker,
            dialogue,
            sc.get("highlight_words", []),
            is_hook=is_hook,
            hook_title=story.get("pov_hook_title", f"POV: you have {topic}"),
            hook_sub=story.get("pov_subtitle", ""),
        )

        # Character speaks when speaker is NOT "YOU" and NOT narrator
        other_speaking = speaker.upper() not in ("", "YOU", "NARRATOR")
        use_iris = sc.get("transition") == "iris"

        def make_frame_fn(fc, fo, speaking, iris, d):
            def _fn(t):
                # Flap mouth ~6 times per second while other character speaks
                if speaking and 0.1 <= t <= (d - 0.25) and (int(t * 6.5) % 2 == 1):
                    frm = fo
                else:
                    frm = fc
                if iris:
                    frm = _apply_iris_mask(frm, t, d, mode="in")
                return frm
            return _fn

        vclip = VideoClip(
            make_frame_fn(frame_closed, frame_open, other_speaking, use_iris, dur),
            duration=dur,
        ).set_fps(24)
        video_clips.append(vclip)
