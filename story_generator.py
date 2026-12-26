import os
import json
from google import genai
from google.genai import types

MODELS_TO_TRY = ("gemini-3.8-flash", "gemini-3.5-flash-lite")

ART_STYLE = (
    "First-person POV screenshot from a cozy untextured low-poly indie game like Untitled Goose Game or Job Simulator, "
    "flat solid matte pastel colors, zero realistic textures, zero fabric grain, zero depth of field blur, "
    "zero cinematic lighting, simple smooth geometric shapes, characters have round matte heads, "
    "tiny black dot eyes, flat pink oval blush cheeks, chunky mitten hands, and simple solid-color hair, "
    "vertical 9:16"
)

def generate_pov_story(topic: str = "PCOS") -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    prompt = f"""
    Create a viral 65-second YouTube Short script in the EXACT style of a first-person POV cozy low-poly indie game story about: {topic}.

    Follow this exact 4-act structure and shot variety:
    - Act 1 (Hook, 2-3 scenes): Sitting across from a family member or friend (e.g., at a dinner table or desk), player hands at bottom of screen holding food/utensils, immediate personal problem in dialogue.
    - Act 2 (Personal Escalation, 3-4 scenes): Walking down a hallway, holding a dark-mode smartphone app in two chunky player hands showing big chunky pixel numbers/stats, sleeping/waking up with a time card, and looking into a bathroom mirror showing subtle symptoms.
    - Act 3 (Time-Skip Card + GP/Expert Visit, 4-5 scenes): Black time-skip card ("4:15 PM / AT THE GP"), sitting across a clinic desk from a friendly GP in a white coat, looking down at a clipboard checklist with green checkmarks, and looking at a clinic monitor with simple flat diagram graphics.
    - Act 4 (Time-Skip Card + Warm Ending, 2-3 scenes): Black time-skip card ("TWO WEEKS LATER / ..."), happy moment with a friend, holding a printed photo/note in both hands at the bottom of the frame.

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
          "camera_move": "tilt_up",
          "image_prompt": "{ART_STYLE}, looking across a wooden dining table at a friendly mum character in a purple sweater, two player sleeves and stubby hands holding chopsticks over a plate of food at the bottom of the frame, night window with yellow crescent moon"
        }},
        {{
          "type": "time_card",
          "main_time": "7:30 AM",
          "sub_label": "MONDAY MORNING",
          "duration": 1.6
        }}
      ]
    }}

    CRITICAL RULES:
    1. Include 13 to 16 total items (10-13 "scene" items + 3 "time_card" items).
    2. Keep every dialogue line short (5 to 10 words) so it hits fast and cleanly.
    3. For 2nd-person narrator lines ("Your tracker says..."), set "speaker": "" and "voice_role": "narrator".
    4. STRICT CAMERA PERSPECTIVE: Every single scene MUST be first-person POV looking through the player's eyes. NEVER draw the protagonist from a 3rd-person camera angle (the ONLY exception is 1 bathroom mirror reflection scene). Always include "two chunky player sleeves and stubby hands at the bottom of the screen" holding the phone, clipboard, food, or resting on the desk/bed.
    5. DIEGETIC SCREENS & PROPS: At least 4 scenes must show close-up props held in the player's hands or on the desk with bold chunky retro pixel-style text/icons (such as a phone tracker screen, a clipboard checklist with green checkmarks, a clinic monitor chart, or a printed photo).
    6. Every "image_prompt" MUST begin with "{ART_STYLE},".
    7. Set "camera_move" to one of: "tilt_up", "tilt_down", "slow_push", or "gentle_sway".
    8. Set "transition" to "iris" on waking/sleeping/mirror/ending scenes, otherwise "cut".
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
                    temperature=0.75,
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

    for s in data["scenes"]:
        if s.get("type") != "time_card":
            raw_p = s.get("image_prompt", "")
            if not raw_p.startswith("First-person POV screenshot from a cozy untextured low-poly"):
                s["image_prompt"] = f"{ART_STYLE}, {raw_p}"

    return data
