import os, subprocess
from elevenlabs.client import ElevenLabs

API_KEY = os.environ.get("ELEVENLABS_API_KEY", "sk_f0ad3e65a5c96365562c86f5ff7f1503c73629b2721685f5")
VOICE_ID = "pNInz6obpgDQGcFmaJgB"  # ElevenLabs Adam

def generate_voice(script_text, out_mp3="gneef_voice.mp3", speed=1.25):
    client = ElevenLabs(api_key=API_KEY)
    audio = client.text_to_speech.convert(
        voice_id=VOICE_ID,
        text=script_text,
        model_id="eleven_multilingual_v2",
        voice_settings={
            "stability": 0.80,
            "similarity_boost": 0.75,
            "style": 0.40,
        },
    )
    raw = "narration_raw.mp3"
    with open(raw, "wb") as f:
        for chunk in audio:
            f.write(chunk)
    subprocess.run(["ffmpeg", "-y", "-i", raw, "-filter:a", f"atempo={speed}", out_mp3], check=True)
    print("Saved:", out_mp3)

if __name__ == "__main__":
    text = open("script.txt", encoding="utf-8").read().strip()
    generate_voice(text)
