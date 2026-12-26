import numpy as np
from moviepy.editor import AudioClip, CompositeAudioClip

SAMPLE_RATE = 44100


def make_ambient_bgm(duration: float, volume: float = 0.08) -> AudioClip:
    """Warm, continuous moody ambient synth pad that eliminates dead air."""
    chords = (
        (110.00, 220.00, 261.63, 329.63),  # Am7 warm drone
        (87.31, 174.61, 220.00, 261.63),   # Fmaj7
        (130.81, 196.00, 246.94, 329.63),  # Cmaj7
        (98.00, 196.00, 246.94, 293.66),   # G6
    )

    def bgm_frame(t):
        t_arr = np.asarray(t, dtype=np.float64)
        scalar = t_arr.ndim == 0
        if scalar:
            t_arr = t_arr.reshape(1)

        chord_len = 4.0
        idx = (np.floor(t_arr / chord_len).astype(int)) % 4
        local_t = np.mod(t_arr, chord_len)
        env = np.sin(np.pi * np.clip(local_t / chord_len, 0.0, 1.0)) ** 0.65

        wave = np.zeros_like(t_arr)
        for c_i, freqs in enumerate(chords):
            mask = idx == c_i
            if np.any(mask):
                tm = t_arr[mask]
                bar = sum(np.sin(2.0 * np.pi * f * tm) for f in freqs) / len(freqs)
                wave[mask] = bar * env[mask]

        fade = np.minimum(
            np.clip(t_arr / 1.5, 0.0, 1.0),
            np.clip((duration - t_arr) / 1.5, 0.0, 1.0),
        )
        sig = (wave * fade * volume).astype(np.float32)
        stereo = np.column_stack((sig, sig))
        return stereo[0] if scalar else stereo

    return AudioClip(bgm_frame, duration=duration, fps=SAMPLE_RATE)


def make_iris_whoosh(duration: float = 0.38, volume: float = 0.18) -> AudioClip:
    """Soft low-frequency air swoosh for eye-blink / iris vignette transitions."""
    rng = np.random.default_rng(42)
    noise_buf = rng.normal(0.0, 1.0, int(SAMPLE_RATE * (duration + 0.1)))
    # Smooth noise to create a soft low-pass air swoosh
    kernel = np.ones(45) / 45.0
    smooth_noise = np.convolve(noise_buf, kernel, mode="same")

    def whoosh_frame(t):
        t_arr = np.asarray(t, dtype=np.float64)
        scalar = t_arr.ndim == 0
        if scalar:
            t_arr = t_arr.reshape(1)

        prog = np.clip(t_arr / max(duration, 0.01), 0.0, 1.0)
        env = np.sin(np.pi * prog) ** 1.4
        freq = 160.0 - 95.0 * prog
        sub = np.sin(2.0 * np.pi * freq * t_arr) * 0.45

        idx = np.clip((t_arr * SAMPLE_RATE).astype(int), 0, len(smooth_noise) - 1)
        air = smooth_noise[idx] * 1.8

        sig = ((sub + air) * env * volume).astype(np.float32)
        stereo = np.column_stack((sig, sig))
        return stereo[0] if scalar else stereo

    return AudioClip(whoosh_frame, duration=duration, fps=SAMPLE_RATE)


def make_alarm_beep(duration: float = 1.4, volume: float = 0.14) -> AudioClip:
    """Classic digital alarm clock double-pulse beep for morning time cards."""
    def alarm_frame(t):
        t_arr = np.asarray(t, dtype=np.float64)
        scalar = t_arr.ndim == 0
        if scalar:
            t_arr = t_arr.reshape(1)

        # Two double-beep cycles over 1.4s
        cycle = np.mod(t_arr, 0.70)
        beep_on = ((cycle >= 0.05) & (cycle <= 0.15)) | ((cycle >= 0.22) & (cycle <= 0.32))
        tone = np.sin(2.0 * np.pi * 2048.0 * t_arr) + 0.35 * np.sin(2.0 * np.pi * 4096.0 * t_arr)
        sig = (np.where(beep_on, tone, 0.0) * volume).astype(np.float32)
        stereo = np.column_stack((sig, sig))
        return stereo[0] if scalar else stereo

    return AudioClip(alarm_frame, duration=duration, fps=SAMPLE_RATE)


def make_camera_shutter(duration: float = 0.22, volume: float = 0.22) -> AudioClip:
    """Crisp mechanical camera shutter click + mirror snap."""
    rng = np.random.default_rng(7)
    click_noise = rng.normal(0.0, 1.0, int(SAMPLE_RATE * (duration + 0.1)))

    def shutter_frame(t):
        t_arr = np.asarray(t, dtype=np.float64)
        scalar = t_arr.ndim == 0
        if scalar:
            t_arr = t_arr.reshape(1)

        idx = np.clip((t_arr * SAMPLE_RATE).astype(int), 0, len(click_noise) - 1)
        # Two sharp transient clicks (curtain open at 0.01s, close at 0.09s)
        env1 = np.exp(-((t_arr - 0.015) ** 2) / 0.00008)
        env2 = np.exp(-((t_arr - 0.095) ** 2) / 0.00012) * 0.8
        mech = np.sin(2.0 * np.pi * 950.0 * t_arr) * (env1 + env2) * 0.5
        sig = ((click_noise[idx] * (env1 + env2) + mech) * volume).astype(np.float32)
        stereo = np.column_stack((sig, sig))
        return stereo[0] if scalar else stereo

    return AudioClip(shutter_frame, duration=duration, fps=SAMPLE_RATE)


def make_ui_pop(duration: float = 0.09, volume: float = 0.12) -> AudioClip:
    """Subtle soft UI pop when tapping phone/clipboard or switching scenes."""
    def pop_frame(t):
        t_arr = np.asarray(t, dtype=np.float64)
        scalar = t_arr.ndim == 0
        if scalar:
            t_arr = t_arr.reshape(1)

        prog = np.clip(t_arr / max(duration, 0.01), 0.0, 1.0)
        env = np.sin(np.pi * prog) * np.exp(-prog * 3.5)
        freq = 420.0 + 380.0 * prog
        sig = (np.sin(2.0 * np.pi * freq * t_arr) * env * volume).astype(np.float32)
        stereo = np.column_stack((sig, sig))
        return stereo[0] if scalar else stereo

    return AudioClip(pop_frame, duration=duration, fps=SAMPLE_RATE)


def build_sfx_track(assets: list, total_duration: float) -> tuple[CompositeAudioClip, list]:
    """Builds the full background music + timed SFX audio track for the video."""
    bgm = make_ambient_bgm(total_duration, volume=0.08)
    audio_tracks = list((bgm,))
    created_refs = list((bgm,))

    cursor = 0.0
    for item in assets:
        if item["type"] == "time_card":
            dur = float(item["duration"])
            label_blob = f"{item.get('main_time', '')} {item.get('sub_label', '')}".upper()
            if "AM" in label_blob or "MORNING" in label_blob or "WAKE" in label_blob:
                alarm = make_alarm_beep(min(1.4, dur), volume=0.13).set_start(cursor + 0.1)
                audio_tracks.append(alarm)
                created_refs.append(alarm)
            cursor += dur
            continue

        dur = float(item["duration"]) + 0.25
        dialogue_lower = item.get("dialogue", "").lower()

        if item.get("transition") == "iris":
            whoosh_in = make_iris_whoosh(0.35, volume=0.16).set_start(cursor)
            whoosh_out = make_iris_whoosh(0.35, volume=0.16).set_start(max(cursor, cursor + dur - 0.35))
            audio_tracks.extend((whoosh_in, whoosh_out))
            created_refs.extend((whoosh_in, whoosh_out))
        else:
            pop = make_ui_pop(0.09, volume=0.10).set_start(cursor)
            audio_tracks.append(pop)
            created_refs.append(pop)

        if any(word in dialogue_lower for word in ("photo", "blink", "camera", "picture", "smile")):
            shutter = make_camera_shutter(0.22, volume=0.22).set_start(max(cursor, cursor + dur - 0.45))
            audio_tracks.append(shutter)
            created_refs.append(shutter)

        cursor += dur

    return CompositeAudioClip(audio_tracks), created_refs
