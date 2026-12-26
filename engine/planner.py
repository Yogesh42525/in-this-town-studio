import re

SCRIPT = (
    "In this town, the streetlights flicker three times at sunset. "
    "Then a giant dragon flies out of a wooden door in the sky."
)

def parse_script(text, total_frames=120, fps=24):
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    beats = []
    per = total_frames // max(1, len(sentences))
    for i, sent in enumerate(sentences):
        words = sent.split()
        word_beats = []
        for w_idx, word in enumerate(words):
            word_beats.append({
                "word": word,
                "start": i * per + int(w_idx * (per / len(words))),
                "end": i * per + int((w_idx + 1) * (per / len(words)))
            })
        beats.append({
            "text": sent,
            "caption": " ".join(words[:2]),
            "location": "street" if i == 0 else "sky",
            "props": ["streetlights"] if "streetlight" in sent.lower() else [],
            "creatures": ["dragon"] if "dragon" in sent.lower() else [],
            "actors": [],
            "camera": "wide" if i == 0 else "low_angle_sky",
            "start_frame": i * per,
            "end_frame": (i + 1) * per - 1,
            "word_beats": word_beats,
            "action": "flicker" if "flicker" in sent.lower() else "fly"
        })
    return {"fps": fps, "total_frames": total_frames, "resolution": [1080, 1920], "beats": beats}
