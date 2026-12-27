import os
from moviepy.editor import (
    AudioFileClip,
    CompositeAudioClip,
    ImageClip,
    VideoClip,
    concatenate_videoclips,
)

from story_generator import generate_pov_story
from visual_generator import generate_scene_image, generate_time_card
from char_renderer import detect_emotion
from media_helpers import synth_wav, make_tts, overlay_ui, apply_iris_mask
from youtube_uploader import upload_to_youtube

TMP_DIR = "build_tmp"
os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs("build", exist_ok=True)

def build_video(topic: str = "PCOS", out_video: str = "build/final_short.mp4") -> dict:
    story = generate_pov_story(topic)
    scenes = story["scenes"]

    bg_wav = os.path.join(TMP_DIR, "bg_pad.wav")
    whoosh_wav = os.path.join(TMP_DIR, "whoosh.wav")
    alarm_wav = os.path.join(TMP_DIR, "alarm.wav")
    pop_wav = os.path.join(TMP_DIR, "pop.wav")

    synth_wav(bg_wav, "bg_pad", 75.0)
    synth_wav(whoosh_wav, "whoosh", 0.45)
    synth_wav(alarm_wav, "alarm", 1.4)
    synth_wav(pop_wav, "pop", 0.35)

    video_clips, audio_tracks = [], []
    cursor = 0.0
    first_scene_done = False

    for idx, sc in enumerate(scenes):
        if sc.get("type") == "time_card":
            dur = float(sc.get("duration", 1.6))
            card_png = os.path.join(TMP_DIR, f"card_{idx}.png")
            generate_time_card(sc.get("main_time", "8:00 AM"), sc.get("sub_label", ""), card_png)
            video_clips.append(ImageClip(card_png).set_duration(dur))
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
        audio_tracks.append(AudioFileClip(mp3_path).set_start(cursor + 0.1))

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

        frame_closed = overlay_ui(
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
        frame_open = overlay_ui(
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

        other_speaking = speaker.upper() not in ("", "YOU", "NARRATOR")
        use_iris = sc.get("transition") == "iris"

        def make_frame_fn(fc, fo, speaking, iris, d):
            def _fn(t):
                frm = fo if (speaking and 0.1 <= t <= (d - 0.25) and (int(t * 6.5) % 2 == 0)) else fc
                return apply_iris_mask(frm, t, d) if iris else frm
            return _fn

        vclip = VideoClip(
            make_frame_fn(frame_closed, frame_open, other_speaking, use_iris, dur),
            duration=dur,
        ).set_fps(24)
        video_clips.append(vclip)
        cursor += dur

    final_v = concatenate_videoclips(video_clips, method="compose")
    bg_audio = AudioFileClip(bg_wav).subclip(0, min(74.0, final_v.duration))
    final_a = CompositeAudioClip([bg_audio] + audio_tracks).set_duration(final_v.duration)
    final_v = final_v.set_audio(final_a)

    final_v.write_videofile(
        out_video,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast",
        threads=4,
    )
    return story

if __name__ == "__main__":
    topic_env = os.environ.get("STORY_TOPIC", "").strip() or "PCOS"
    out_path = "build/final_short.mp4"
    meta = build_video(topic=topic_env, out_video=out_path)

    title = meta.get("youtube_title") or meta.get("pov_hook_title") or f"POV: you have {topic_env} #Shorts"
    if "#shorts" not in title.lower():
        title = f"{title[:90]} #Shorts"

    description = meta.get("youtube_description") or (
        f"{meta.get('pov_hook_title', f'POV: you have {topic_env}')}\n\n"
        "#Shorts #POV #Storytime #Animation"
    )

    print("Finished building:", title)
    upload_to_youtube(out_path, title, description)
