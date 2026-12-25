import os, sys, json, subprocess, math
from PIL import Image, ImageDraw, ImageFont

WORK = "/kaggle/working"
os.makedirs(f"{WORK}/frames", exist_ok=True)
sys.path.insert(0, f"{WORK}/studio")

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "elevenlabs", "pillow"], check=True)
from elevenlabs.client import ElevenLabs
from engine.planner import parse_script, SCRIPT

client = ElevenLabs(api_key=os.environ.get("ELEVENLABS_API_KEY", "sk_f0ad3e65a5c96365562c86f5ff7f1503c73629b2721685f5"))
audio = client.text_to_speech.convert(
    voice_id="pNInz6obpgDQGcFmaJgB", model_id="eleven_multilingual_v2",
    text=SCRIPT, voice_settings={"stability": 0.40, "similarity_boost": 0.75, "style": 0.40},
)
raw_voice = f"{WORK}/voice_raw.mp3"
with open(raw_voice, "wb") as f:
    for chunk in audio:
        if chunk: f.write(chunk)
voice_mp3 = f"{WORK}/voice.mp3"
# Gneef 1.3x speed + silence removal
subprocess.run([
    "ffmpeg", "-y", "-i", raw_voice,
    "-af", "silenceremove=start_periods=1:start_threshold=-35dB:start_duration=0.05:stop_periods=-1:stop_duration=0.08:stop_threshold=-35dB,atempo=1.30",
    "-c:a", "libmp3lame", voice_mp3
], check=True)

plan_path = f"{WORK}/plan.json"
plan = parse_script(SCRIPT, total_frames=120, fps=24)
with open(plan_path, "w") as f: json.dump(plan, f)

blender_bin = f"{WORK}/blender/blender"
renderer = f"{WORK}/studio/blender/dynamic_renderer.py"

gpu_count = int(subprocess.check_output("nvidia-smi -L | wc -l", shell=True, text=True).strip() or "1")
print("GPU_COUNT:", gpu_count, flush=True)

# 4 segments on 4 vCPUs -> 120 frames @ 24fps (5s)
segments = [(0, 29), (30, 59), (60, 89), (90, 119)]
procs = []
for idx, (sf, ef) in enumerate(segments):
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = str(idx % gpu_count)  # feed all GPUs continuously
    env["BLENDER_THREADS"] = "1"                       # 1 vCPU per segment
    procs.append(subprocess.Popen(
        [blender_bin, "-b", "--python", renderer, "--", str(sf), str(ef), f"{WORK}/frames", plan_path],
        env=env
    ))

rcs = [p.wait() for p in procs]
if any(rc != 0 for rc in rcs):
    raise RuntimeError(f"Blender failed: {rcs}")

font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font = ImageFont.truetype(font_path, 110) if os.path.exists(font_path) else ImageFont.load_default()
for f in range(120):
    fp = f"{WORK}/frames/frame_{f:04d}.png"
    if not os.path.exists(fp): continue
    im = Image.open(fp).convert("RGB")
    draw = ImageDraw.Draw(im)
    # Find active word beat
    active_word = ""
    for b in plan["beats"]:
        for wb in b["word_beats"]:
            if wb["start"] <= f <= wb["end"]:
                active_word = wb["word"]; break
    if active_word:
        txt = f" {active_word.upper()} "
        bbox = draw.textbbox((0, 0), txt, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x, y = (im.width - w) // 2, int(im.height * 0.45) # center screen
        draw.text((x, y), txt, font=font, fill="white", stroke_width=12, stroke_fill="black")
    im.save(fp)

out_mp4 = f"{WORK}/out_5s.mp4"
# Add background music (if available) and mux
subprocess.run([
    "ffmpeg", "-y", "-framerate", "24", "-i", f"{WORK}/frames/frame_%04d.png",
    "-i", voice_mp3, "-map", "0:v", "-map", "1:a",
    "-filter_complex", "[1:a]apad[a]", "-pix_fmt", "yuv420p",
    "-c:v", "libx264", "-preset", "fast", "-crf", "16",
    "-c:a", "aac", "-b:a", "128k", "-shortest", out_mp4
], check=True)
print("=== DONE: /kaggle/working/out_5s.mp4 ===", flush=True)
