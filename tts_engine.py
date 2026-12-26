import asyncio
import edge_tts
from moviepy.editor import AudioFileClip

VOICE_MAP = {
    "protagonist": "en-GB-SoniaNeural",
    "narrator": "en-GB-SoniaNeural",
    "mum": "en-GB-LibbyNeural",
    "friend": "en-GB-MaisieNeural",
    "doctor": "en-GB-RyanNeural",
    "gp": "en-GB-RyanNeural",
}


async def _synthesize(text: str, voice: str, out_path: str):
    communicate = edge_tts.Communicate(text, voice, rate="+6%")
    await communicate.save(out_path)


def create_voice_clip(text: str, role: str, out_path: str) -> tuple:
    voice = VOICE_MAP.get(role.lower(), "en-GB-SoniaNeural")
    asyncio.run(_synthesize(text, voice, out_path))
    clip = AudioFileClip(out_path)
    duration = float(clip.duration)
    clip.close()
    return out_path, duration
