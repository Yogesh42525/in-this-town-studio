import os, sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont

WORK = "/kaggle/working"
os.makedirs(f"{WORK}/frames", exist_ok=True)
sys.path.insert(0, f"{WORK}/studio")

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "elevenlabs", "pillow"], check=True)
from elevenlabs.client import ElevenLabs
from engine.planner import parse_script

script = (
    "In this town, the streetlights flicker three times at sunset. "
    "Then a giant dragon flies out of a wooden door in the sky."
)

client = ElevenLabs(api_key=os.environ.get("ELEVENLABS_API_KEY", "sk_f0ad365a5c96365562c86f5f7f1503c73629b2721685f5"))
audio = client.text_to_speech.convert(
    voice_id="pNInz6obpgDQGcFmaJgB",
    model_id="eleven_multilingual_v2",
    text=script,
    voice_settings={"stability": 0.40, "similarity_boost": 0.75, "style": 0.40},
)
raw_voice = f"{WORK}/voice_raw.mp3"
with open(raw_voice, "wb") as f:
    for chunk in audio:
        if chunk:
            f.write(chunk)
voice_mp3 = f"{WORK}/voice.mp3"
subprocess.run([
    "ffmpeg", "-y", "-i", raw_voice,
    "-af", "silenceremove=start_periods=1:start_threshold=-35dB:start_duration=0.05:stop_periods=-1:stop_duration=0.08:stop_threshold=-35dB,atempo=1.25",
    "-c:a", "libmp3lame", voice_mp3
], check=True)

plan_path = f"{WORK}/plan.json"
plan = parse_script(script, total_frames=300, fps=60)
with open(plan_path, "w", encoding="utf-8") as f:
    json.dump(plan, f, indent=2)
print("PLAN:", json.dumps(plan, indent=2), flush=True)

blender_bin = f"{WORK}/blender/blender"
renderer = f"{WORK}/studio/blender/dynamic_renderer.py"
env0 = os.environ.copy(); env0["CUDA_VISIBLE_DEVICES"] = "0"
env1 = os.environ.copy(); env1["CUDA_VISIBLE_DEVICES"] = "1"
p0 = subprocess.Popen([blender_bin, "-b", "--python", renderer, "--", "0", "149", f"{WORK}/frames", plan_path], env=env0)
p1 = subprocess.Popen([blender_bin, "-b", "--python", renderer, "--", "150", "299", f"{WORK}/frames", plan_path], env=env1)
rc0, rc1 = p0.wait(), p1.wait()
if rc0 != 0 or rc1 != 0:
    raise RuntimeError(f"Blender failed: {rc0}, {rc1}")

font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font = ImageFont.truetype(font_path, 92) if os.path.exists(font_path) else ImageFont.load_default()
for f in range(300):
    fp = f"{WORK}/frames/frame_{f:04d}.png"
    if not os.path.exists(fp):
        continue
    im = Image.open(fp).convert("RGB")
    draw = ImageDraw.Draw(im)
    cap = ""
    for b in plan["beats"]:
        if b["start_frame"] <= f <= b["end_frame"]:
            cap = b["caption"]
            break
    if cap:
        txt = " " + cap + " "
        bbox = draw.textbbox((0, 0), txt, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = (im.width - w) // 2
        y = int(im.height * 0.56)
        draw.text((x, y), txt, font=font, fill="white", stroke_width=9, stroke_fill="black")
    im.save(fp)

out_mp4 = f"{WORK}/out_5s.mp4"
subprocess.run([
    "ffmpeg", "-y",
    "-framerate", "60", "-i", f"{WORK}/frames/frame_%04d.png",
    "-i", voice_mp3,
    "-map", "0:v", "-map", "1:a",
    "-filter_complex", "[1:a]apad[a]",
    "-pix_fmt", "yuv420p",
    "-c:v", "libx264", "-preset", "fast", "-crf", "19",
    "-c:a", "aac", "-b:a", "128k",
    "-shortest", out_mp4
], check=True)
print("=== DONE: /kaggle/working/out_5s.mp4 ===", flush=True)
