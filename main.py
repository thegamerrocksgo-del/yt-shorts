import os
import random
from story_generator import generate_pov_story
from visual_generator import generate_scene_image, generate_time_card
from tts_engine import create_voice_clip
from video_compositor import render_overlay_png, build_full_video
from youtube_uploader import upload_to_youtube

TOPICS = (
    "PCOS",
    "Iron Deficiency Anemia",
    "Social Anxiety",
    "Insomnia",
    "Migraines",
    "Asthma",
)

def run():
    os.makedirs("build", exist_ok=True)
    topic = os.environ.get("STORY_TOPIC", "").strip() or random.choice(TOPICS)
    print(f"Generating POV story for topic: {topic}")
    story = generate_pov_story(topic)

    base_seed = random.randint(1000, 99999)
    assets = list()
    scene_counter = 0

    for i, s in enumerate(story["scenes"]):
        if s.get("type") == "time_card":
            tc_path = f"build/tc_{i}.png"
            generate_time_card(
                s.get("main_time", "LATER"),
                s.get("sub_label", "NEXT SCENE"),
                tc_path,
            )
            assets.append(
                {
                    "type": "time_card",
                    "img_path": tc_path,
                    "main_time": s.get("main_time", ""),
                    "sub_label": s.get("sub_label", ""),
                    "duration": float(s.get("duration", 1.6)),
                }
            )
        else:
            img_path = f"build/scene_{i}.png"
            aud_path = f"build/aud_{i}.mp3"
            ov_path = f"build/ov_{i}.png"

            prompt = s.get(
                "image_prompt",
                "First-person POV shot, stylized 3D clay toon render, matte soft lighting, vertical 9:16",
            )
            dialogue = s.get("dialogue", "Let's see what happens next.")

            generate_scene_image(prompt, img_path, base_seed + i)
            _, dur = create_voice_clip(
                dialogue, s.get("voice_role", "protagonist"), aud_path
            )
            render_overlay_png(
                date_header=s.get("date_header", "MONDAY 16 NOVEMBER 2026"),
                topic_tag=story["topic_tag"],
                speaker=s.get("speaker", ""),
                dialogue=dialogue,
                highlight_words=s.get("highlight_words") or list(),
                is_opening=(scene_counter == 0),
                pov_subtitle=story["pov_subtitle"],
                out_path=ov_path,
            )
            assets.append(
                {
                    "type": "scene",
                    "img_path": img_path,
                    "audio_path": aud_path,
                    "overlay_path": ov_path,
                    "dialogue": dialogue,
                    "duration": dur,
                    "transition": s.get("transition", "cut"),
                }
            )
            scene_counter += 1

    out_mp4 = "build/final_short.mp4"
    build_full_video(assets, out_mp4)

    if os.environ.get("YT_REFRESH_TOKEN"):
        upload_to_youtube(
            video_path=out_mp4,
            title=story["youtube_title"],
            description=story["youtube_description"],
        )
    else:
        print("YT_REFRESH_TOKEN not set; skipping YouTube upload.")

if __name__ == "__main__":
    run()
