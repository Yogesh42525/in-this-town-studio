import os, sys, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont

WORK = "/kaggle/working"
os.makedirs(f"{WORK}/frames", exist_ok=True)

# 1. ElevenLabs Adam voice (1.25x, no gaps)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "elevenlabs", "pillow"], check=True)
from elevenlabs.client import ElevenLabs

client = ElevenLabs(api_key="sk_f0ad3e65a5c96365562c86f5ff7f1503c73629b2721685f5")
text = (
    "In this town, the streetlights flicker three times at sunset. "
    "That is when the giant wooden door appears in the sky."
)
audio = client.text_to_speech.convert(
    voice_id="pNInz6obpgDQGcFmaJgB",
    text=text,
    model_id="eleven_multilingual_v2",
    voice_settings={"stability": 0.40, "similarity_boost": 0.75, "style": 0.40},
)
raw_voice = f"{WORK}/voice_raw.mp3"
with open(raw_voice, "wb") as f:
    for chunk in audio:
        f.write(chunk)

voice_mp3 = f"{WORK}/voice.mp3"
subprocess.run([
    "ffmpeg", "-y", "-i", raw_voice,
    "-af", "silenceremove=start_periods=1:start_threshold=-35dB:start_duration=0.05:stop_periods=-1:stop_duration=0.08:stop_threshold=-35dB,atempo=1.25",
    "-c:a", "libmp3lame", voice_mp3
], check=True)

# 2. Launch 2 Blender GPU workers (GPU 0: 0-149, GPU 1: 150-299)
blender_bin = f"{WORK}/blender/blender"
script_path = f"{WORK}/render_town.py"
env0 = os.environ.copy(); env0["CUDA_VISIBLE_DEVICES"] = "0"
env1 = os.environ.copy(); env1["CUDA_VISIBLE_DEVICES"] = "1"

p0 = subprocess.Popen([blender_bin, "-b", "--python", script_path, "--", "0", "149", f"{WORK}/frames"], env=env0)
p1 = subprocess.Popen([blender_bin, "-b", "--python", script_path, "--", "150", "299", f"{WORK}/frames"], env=env1)
rc0 = p0.wait()
rc1 = p1.wait()
if rc0 != 0 or rc1 != 0:
    raise RuntimeError(f"Blender failed: {rc0}, {rc1}")

# 3. Burn captions onto frames with Pillow
font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font = ImageFont.truetype(font_path, 92) if os.path.exists(font_path) else ImageFont.load_default()

captions = [
    (0, 99, "In this town"),
    (100, 199, "streetlights flicker"),
    (200, 299, "the door appears"),
]
for f in range(300):
    fp = f"{WORK}/frames/frame_{f:04d}.png"
    if not os.path.exists(fp):
        continue
    txt = ""
    for a, b, c in captions:
        if a <= f <= b:
            txt = c
            break
    if txt:
        im = Image.open(fp).convert("RGB")
        draw = ImageDraw.Draw(im)
        bbox = draw.textbbox((0, 0), txt, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = (im.width - w) // 2
        y = int(im.height * 0.56)
        draw.text((x, y), txt, font=font, fill="white", stroke_width=9, stroke_fill="black")
        im.save(fp)

# 4. Combine frames + voice into 5s 1080x1920 60fps MP4
out_mp4 = f"{WORK}/out_5s.mp4"
subprocess.run([
    "ffmpeg", "-y", "-framerate", "60", "-i", f"{WORK}/frames/frame_%04d.png",
    "-i", voice_mp3,
    "-filter_complex", "[1:a]apad[a]",
    "-map", "0:v", "-map", "[a]",
    "-t", "5", "-c:v", "libx264", "-preset", "fast", "-crf", "19",
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
    out_mp4
], check=True)

print("=== DONE: /kaggle/working/out_5s.mp4 ===", flush=True)
