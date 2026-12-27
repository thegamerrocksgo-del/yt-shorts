import os
import json
from google import genai
from google.genai import types

STYLE_SUFFIX = (
    "first-person POV video game screenshot looking through player eyes, "
    "two blocky sleeves and hands in bottom foreground, Rec Room flat shaded 2.5D vinyl toy 3D graphics, "
    "smooth matte pastel colors, tiny black dot eyes, pink circle cheeks, vertical 9:16"
)

def _discover_models(client: genai.Client) -> list:
    discovered = []
    try:
        for m in client.models.list():
            name = getattr(m, "name", "") or ""
            short = name.removeprefix("models/")
            methods = (
                getattr(m, "supported_actions", None)
                or getattr(m, "supported_generation_methods", None)
                or ()
            )
            if "gemini" in short.lower() and "image" not in short.lower() and "embedding" not in short.lower():
                if not methods or "generateContent" in methods:
                    discovered.append(short)
    except Exception as e:
        print(f"Model auto-discovery warning: {e}")

    flash_models = sorted([m for m in discovered if "flash" in m.lower()], reverse=True)
    other_models = sorted([m for m in discovered if "flash" not in m.lower()], reverse=True)

    fallbacks = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
        "gemini-flash-latest",
    ]
    ordered = []
    for m in flash_models + other_models + fallbacks:
        if m not in ordered:
            ordered.append(m)
    return ordered

def generate_pov_story(topic: str = "PCOS") -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY secret is empty or missing in GitHub Secrets!")

    clean_topic = (topic or "PCOS").strip()
    client = genai.Client(api_key=api_key)
    models_to_try = _discover_models(client)
    print(f"Available Gemini models to try: {models_to_try[:6]}")

    prompt = f"""
    Create a viral 65-second YouTube Short script in a strict first-person POV low-poly 2.5D game style about: {clean_topic}.

    Follow this exact 4-act first-person POV structure:
    - Act 1 (Hook, 2-3 scenes): Player sitting at a dining table across from Mum or a friend, two blocky player hands holding chopsticks/utensils over food at bottom foreground, immediate symptom hook in dialogue.
    - Act 2 (Escalation, 3-4 scenes): Player hands holding a smartphone health tracker app in foreground, morning alarm clock on bedside table, and looking at a bathroom sink/mirror.
    - Act 3 (Time-Skip Card + GP Visit, 4-5 scenes): Black time-skip card ("4:15 PM / AT THE GP"), sitting across a clinic desk from a friendly GP in a white coat, player hands holding a checklist clipboard, and looking at a clinic monitor diagram.
    - Act 4 (Time-Skip Card + Warm Ending, 2-3 scenes): Black time-skip card ("TWO WEEKS LATER / ..."), happy moment with a friend holding a printed photo or note in two player hands at bottom foreground.

    Output strictly valid JSON matching this schema:
    {{
      "youtube_title": "POV: You have {clean_topic} #shorts",
      "youtube_description": "Fictional story explaining {clean_topic}. Symptoms vary.",
      "topic_tag": "{clean_topic.upper()}",
      "pov_hook_title": "POV: you have {clean_topic}",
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
          "image_prompt": "first-person POV looking through player eyes, two blocky hands holding chopsticks over dinner plate in bottom foreground, looking across table at mum in purple sweater, night window with moon"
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
    - Include 13 to 15 total items (10-12 "scene" items + 3 "time_card" items).
    - Keep each dialogue line short (5 to 10 words).
    - Keep "pov_hook_title" under 26 characters (shorten long condition names, e.g. "POV: you have Anemia") so it never clips off the screen edges.
    - For 2nd-person narration ("Your tracker says..."), set "speaker": "" and "voice_role": "narrator".
    - STRICT FIRST-PERSON POV RULE: Every single "image_prompt" MUST be first-person POV through the player's eyes. NEVER show the protagonist from third-person. Always include the player's two blocky sleeves/hands in the bottom foreground holding an object (chopsticks, phone, clipboard, mug, photo) and the room or character across from you, in 14 to 18 words.
    - Use "transition": "iris" on waking/sleeping/mirror/ending scenes, otherwise "cut".
    """

    last_err = None
    response = None
    for model_id in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.75,
                ),
            )
            print(f"Generated script using {model_id}")
            break
        except Exception as e:
            print(f"Model {model_id} failed ({e}), trying next...")
            last_err = e

    if response is None:
        raise RuntimeError(f"All Gemini models failed: {last_err}")

    raw_text = response.text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`").removeprefix("json").strip()

    data = json.loads(raw_text)
    data.setdefault("youtube_title", f"POV: You have {clean_topic} #shorts")
    data.setdefault("youtube_description", f"Fictional story explaining {clean_topic}. Symptoms vary.")
    data.setdefault("topic_tag", clean_topic.upper()[:24])
    data.setdefault("pov_hook_title", f"POV: you have {clean_topic}"[:28])
    data.setdefault("pov_subtitle", f"Understanding {clean_topic}"[:42])

    if not isinstance(data.get("scenes"), list) or not data["scenes"]:
        raise ValueError("Gemini returned an empty scenes list.")

    for s in data["scenes"]:
        if s.get("type") == "time_card":
            s.setdefault("main_time", "8:00 AM")
            s.setdefault("sub_label", "NEXT DAY")
            s.setdefault("duration", 1.6)
        else:
            s.setdefault("speaker", "")
            s.setdefault("voice_role", "narrator")
            s.setdefault("dialogue", "")
            if not isinstance(s.get("highlight_words"), list):
                s["highlight_words"] = []
            s.setdefault("transition", "cut")

            scene_desc = s.get(
                "image_prompt",
                "first-person POV looking through player eyes, two blocky hands on wooden desk in bottom foreground, cozy pastel room",
            ).strip()
            if "pov" not in scene_desc.lower():
                scene_desc = f"first-person POV looking through player eyes, {scene_desc}"
            combined = f"{scene_desc}, {STYLE_SUFFIX}"
            s["image_prompt"] = combined[:320]

    return data
