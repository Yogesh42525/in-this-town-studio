import re

LOCATIONS = {
    "sky": ["sky", "clouds", "above", "flying", "door in the sky"],
    "street": ["town", "street", "road", "streetlights", "sunset"],
    "school": ["school", "hall", "classroom"],
    "forest": ["forest", "trees", "woods"],
    "house": ["house", "home", "room", "bedroom"],
    "door": ["door", "wooden door", "gate"]
}
PROPS = ["streetlights", "stairs", "ladder", "book", "clock", "car", "sign", "bench", "phone"]
CREATURES = ["dragon", "monster", "robot", "giant eye", "ghost", "wolf", "spider", "alien"]

def parse_script(text, total_frames=300, fps=60):
    parts = [p.strip() for p in re.split(r'(?<=[.!?])\s+', text) if p.strip()]
    if not parts:
        parts = [text.strip()]
    if len(parts) == 1 and len(parts[0].split()) > 8:
        sub = [s.strip() for s in re.split(r'[,;]|(?:\s+then\s+)', parts[0]) if s.strip()]
        if len(sub) > 1:
            parts = sub
    per = total_frames // len(parts)
    beats = []
    for i, p in enumerate(parts):
        low = p.lower()
        loc = "street"
        for k, ws in LOCATIONS.items():
            if any(w in low for w in ws):
                loc = k
                break
        if "sky" in low or "flying" in low or "flies out" in low:
            loc = "sky"
        props = [pr for pr in PROPS if pr in low or (pr == "streetlights" and "streetlight" in low)]
        creatures = [cr for cr in CREATURES if cr in low]
        if not creatures:
            m = re.search(r'(\b(?:a|an|the)\s+(\w+)\s+(?:flies|appears|walks|runs))', low)
            if m and m.group(2) not in ("door", "tree", "house", "wall", "town", "streetlight"):
                creatures.append(m.group(2))
        camera = "wide"
        if loc == "sky" or creatures:
            camera = "low_angle_sky"
        elif i == 1:
            camera = "close_up"
        caption = " ".join(p.replace(",", " ").split()[:4])
        actors = ["narrator"]
        if "brother" in low: actors.append("brother")
        if "mayor" in low: actors.append("mayor")
        if "everyone" in low or "crowd" in low: actors.append("crowd")
        start_f = i * per
        end_f = (i + 1) * per - 1 if i < len(parts) - 1 else total_frames - 1
        beats.append({
            "index": i, "text": p, "caption": caption, "location": loc,
            "props": props, "creatures": creatures, "actors": actors,
            "action": "flicker" if "flicker" in low else ("fly" if "fl" in low else "idle"),
            "camera": camera, "start_frame": start_f, "end_frame": end_f,
        })
    return {"fps": fps, "total_frames": total_frames, "resolution": [1080, 1920], "beats": beats}
