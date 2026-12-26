import os
import json
from google import genai
from google.genai import types

MODELS_TO_TRY = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]


def generate_pov_story(topic: str = "PCOS") -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    prompt = f"""
    Create a viral 60-second YouTube Short script in a first-person POV 3D clay/toon storytelling style about: {topic}.
    Follow this exact narrative structure:
    1. Hook (0-6s): Immediate emotional/relatable problem in first-person dialogue.
    2. Escalation: Personal worry, physical symptoms, and a relatable daily event (e.g., school, work, family).
    3. Time-skip card + Resolution: Visiting a professional/expert or discovering the answer with clear, simple facts.
    4. Warm emotional ending.

    Output strictly valid JSON matching this schema:
    {{
      "youtube_title": "POV: You have {topic} #shorts",
      "youtube_description": "Fictional story explaining {topic}. Symptoms vary.",
      "topic_tag": "{topic.upper()}",
      "pov_hook_title": "POV: you have {topic}",
      "pov_subtitle": "Short plain-English subtitle",
      "scenes": [
        {{
          "type": "scene",
          "date_header": "SUNDAY 15 NOVEMBER 2026",
          "speaker": "YOU",
          "voice_role": "protagonist",
          "dialogue": "Mum, I've missed another period.",
          "highlight_words": ["another period"],
          "transition": "iris",
          "image_prompt": "First-person POV shot looking down at dinner table, stylized 3D clay toon render, cute rounded mother character sitting across table in purple sweater, cozy warm dining room, night moon through window, matte soft plastic texture, vertical 9:16"
        }},
        {{
          "type": "time_card",
          "main_time": "7:30 AM",
          "sub_label": "MONDAY MORNING",
          "duration": 1.6
        }}
      ]
    }}

    Rules:
    - Include 12 to 15 total items (mix of "scene" and 2-3 "time_card" items).
    - Keep each dialogue line short (5 to 11 words) so it is punchy and fast-paced.
    - For 2nd-person narration ("Your tracker says..."), set "speaker": "" and "voice_role": "narrator".
    - Every "image_prompt" MUST start with "First-person POV shot," and include "stylized 3D clay toon render, rounded characters with dot eyes and rosy cheeks, matte soft lighting, vertical 9:16".
    - Use "transition": "iris" before/after waking up, blinking, or time cards, otherwise "cut".
    """

    last_err = None
    response = None
    for model_id in MODELS_TO_TRY:
        try:
            response = client.models.generate_content(
                model=model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.8,
                ),
            )
            print(f"Generated script using {model_id}")
            break
        except Exception as e:
            print(f"Model {model_id} failed ({e}), trying fallback...")
            last_err = e

    if response is None:
        raise RuntimeError(f"All Gemini models failed: {last_err}")

    raw_text = response.text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`").removeprefix("json").strip()

    data = json.loads(raw_text)
    data.setdefault("youtube_title", f"POV: You have {topic} #shorts")
    data.setdefault("youtube_description", f"Fictional story explaining {topic}. Symptoms vary.")
    data.setdefault("topic_tag", topic.upper())
    data.setdefault("pov_hook_title", f"POV: you have {topic}")
    data.setdefault("pov_subtitle", f"Understanding {topic}")
    if not data.get("scenes"):
        raise ValueError("Gemini returned an empty scenes list.")
    return data
