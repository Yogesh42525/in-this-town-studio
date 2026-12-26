import bpy, math, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
start_f = int(argv[0]) if len(argv) > 0 else 0
end_f = int(argv[1]) if len(argv) > 1 else 299
out_dir = argv[2] if len(argv) > 2 else "/kaggle/working/frames"
plan_path = argv[3] if len(argv) > 3 else "/kaggle/working/plan.json"
os.makedirs(out_dir, exist_ok=True)

with open(plan_path, encoding="utf-8") as f:
    plan = json.load(f)
beats = plan["beats"]
OFFSET_STEP = 400.0

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 0
scene.render.threads_mode = "FIXED"
scene.render.threads = int(os.environ.get("BLENDER_THREADS", "1"))
scene.render.threads_mode = "FIXED"
scene.render.threads = 1
scene.render.use_persistent_data = True
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.device = 'GPU'
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.05
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass

try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'CUDA')
    print("CUDA devices:", [(d.name, d.type, d.use) for d in prefs.devices], flush=True)
except Exception as e:
    print("CUDA warning:", e, flush=True)

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
bg = wn.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.15, 0.55, 0.98, 1.0)
bg.inputs["Strength"].default_value = 1.2
wout = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs["Background"], wout.inputs["Surface"])

def mat(name, color, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*color, 1.0)
        b.inputs["Roughness"].default_value = rough
        if emit > 0:
            b.inputs["Emission Color"].default_value = (*color, 1.0)
            b.inputs["Emission Strength"].default_value = emit
    return m

def cube(name, loc, scale, m):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(m)
    return o

def sphere(name, loc, scale, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(m)
    return o

def cyl(name, loc, r, d, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(m)
    return o

m_ground = mat("Ground", (0.18, 0.62, 0.12), 0.7)
m_trunk = mat("Trunk", (0.35, 0.18, 0.08), 0.8)
m_leaf = mat("Leaf", (0.08, 0.45, 0.10), 0.7)
m_house1 = mat("House1", (0.48, 0.42, 0.78), 0.6)
m_house2 = mat("House2", (0.75, 0.35, 0.35), 0.6)
m_roof = mat("Roof", (0.85, 0.22, 0.12), 0.6)
m_red = mat("Red", (0.78, 0.08, 0.08), 0.6)
m_jeans = mat("Jeans", (0.10, 0.20, 0.42), 0.7)
m_skin = mat("Skin", (0.95, 0.76, 0.65), 0.6)
m_black = mat("Black", (0.03, 0.03, 0.03), 0.5)
m_white = mat("White", (0.95, 0.95, 0.95), 0.5)
m_pole = mat("Pole", (0.35, 0.35, 0.38), 0.4)
m_wood = mat("Wood", (0.42, 0.22, 0.08), 0.8)
m_gold = mat("Gold", (1.0, 0.82, 0.25), 0.2, emit=18.0)
m_dragon = mat("Dragon", (0.15, 0.08, 0.55), 0.5, emit=0.2)
m_dragon_belly = mat("DragonBelly", (0.78, 0.65, 0.30), 0.5)
m_eye_glow = mat("EyeGlow", (1.0, 0.9, 0.2), 0.2, emit=25.0)

def build_street(ox, b=None):
    for side in (-1, 1):
        for y in (-8, 8, 20):
            cube("Trunk", (ox + side*8, y, 1.5), (1.2, 1.2, 3.0), m_trunk)
            cube("Leaf1", (ox + side*8, y, 3.8), (3.6, 3.6, 1.8), m_leaf)
            cube("Leaf2", (ox + side*8, y, 5.2), (2.8, 2.8, 1.6), m_leaf)
    for hx, hy, hm in [(14, -5, m_house1), (14, 10, m_house2), (-14, -6, m_house2), (-14, 10, m_house1)]:
        cube("House", (ox + hx, hy, 3.0), (6.3, 6.3, 6.0), hm)
        cube("Roof", (ox + hx, hy, 8.6), (7.8, 7.8, 1.6), m_roof)
    bulbs = []
    for side in (-1, 1):
        for y in (-4, 8, 18):
            x = ox + side * 5.5
            cyl("Pole", (x, y, 4.0), 0.25, 8.0, m_pole)
            cube("Arm", (ox + side*4.6, y, 8.0), (2.0, 0.2, 0.3), m_pole)
            bm = m_gold.copy(); bm.name = f"Bulb_{side}_{y}"
            b = sphere("Bulb", (x - side*1.6, y, 7.7), (1.2, 1.2, 1.2), bm)
            bulbs.append(b)
    return bulbs

def build_character(ox, oz=0, role="narrator", loc=(0,0,0)):
    x, y, z = ox + loc[0], loc[1], loc[2]
    shirt = m_red if role == "narrator" else (m_house2 if role == "brother" else m_black)
    cube("LegL", (x-0.4, y, z+1.9), (0.95, 0.95, 1.8), m_jeans)
    cube("LegR", (x+0.4, y, z+1.9), (0.95, 0.95, 1.8), m_jeans)
    cube("Torso", (x, y, z+3.95), (2.1, 1.05, 2.1), shirt)
    cube("ArmL", (x-1.5, y, z+3.95), (0.85, 0.95, 2.05), shirt)
    cube("ArmR", (x+1.5, y, z+3.95), (0.85, 0.95, 2.05), shirt)
    cube("Head", (x, y, z+5.55), (1.5, 1.5, 1.5), m_skin)
    sphere("EyeL", (x-0.32, y-0.66, z+4.65), (0.16, 0.16, 0.22), m_black)
    sphere("EyeR", (x+0.32, y-0.66, z+4.65), (0.16, 0.16, 0.22), m_black)
    cube("Smile", (x, y-0.66, z+4.32), (0.55, 0.08, 0.12), m_black)
    if role == "narrator":
        cube("Hat", (x, y, z+5.25), (1.55, 1.55, 0.55), m_red)
        cube("EarL", (x-0.85, y, z+5.75), (0.45, 0.45, 0.55), m_red)
        cube("EarR", (x+0.85, y, z+5.75), (0.45, 0.45, 0.55), m_red)

def build_sky_door(ox):
    objs = []
    objs.append(cube("DoorL", (ox-5.5, 28, 30), (1.2, 1.2, 14), m_wood))
    objs.append(cube("DoorR", (ox+5.5, 28, 30), (1.2, 1.2, 14), m_wood))
    objs.append(cube("DoorTop", (ox, 28, 37), (12.2, 1.2, 1.2), m_wood))
    objs.append(cube("DoorGlow", (ox, 28.4, 30), (9.6, 0.4, 12.4), m_gold))
    for cx, cy, cz in [(-14, 35, 42), (14, 40, 46), (0, 45, 50)]:
        sphere("Cloud", (ox+cx, cy, cz), (9.5, 3.5, 3.5), m_white)
    return objs

def build_dragon(ox):
    grp = []
    base = Vector((ox, 26, 28))
    grp.append(cube("DragonBody", base + Vector((0,0,0)), (4.2, 5.5, 2.2), m_dragon))
    grp.append(cube("DragonBelly", base + Vector((0,-1.2,-0.3)), (3.4, 3.8, 1.0), m_dragon_belly))
    grp.append(cube("DragonNeck", base + Vector((0, 2.5, 1.8)), (1.8, 3.2, 1.8), m_dragon))
    grp.append(cube("DragonHead", base + Vector((0, 4.8, 3.0)), (2.4, 2.8, 2.0), m_dragon))
    grp.append(cube("DragonSnout", base + Vector((0, 6.3, 2.7)), (1.5, 1.6, 1.2), m_dragon))
    grp.append(cube("HornL", base + Vector((-0.7, 4.8, 4.3)), (0.4, 0.5, 1.4), m_black))
    grp.append(cube("HornR", base + Vector((0.7, 4.8, 4.3)), (0.4, 0.5, 1.4), m_black))
    grp.append(sphere("DragonEyeL", base + Vector((-0.65, 6.0, 3.4)), (0.35, 0.25, 0.35), m_eye_glow))
    grp.append(sphere("DragonEyeR", base + Vector((0.65, 6.0, 3.4)), (0.35, 0.25, 0.35), m_eye_glow))
    wl = cube("WingL", base + Vector((-3.8, 0, 1.5)), (5.5, 3.5, 0.25), m_dragon)
    wl.rotation_euler[1] = math.radians(-25)
    wr = cube("WingR", base + Vector((3.8, 0, 1.5)), (5.5, 3.5, 0.25), m_dragon)
    wr.rotation_euler[1] = math.radians(25)
    grp.extend([wl, wr])
    grp.append(cube("Tail1", base + Vector((0, -4.5, 0.2)), (1.8, 3.5, 1.5), m_dragon))
    grp.append(cube("Tail2", base + Vector((0, -7.5, -0.2)), (1.1, 3.0, 1.0), m_dragon))
    for sx in (-1.4, 1.4):
        grp.append(cube("Leg", base + Vector((sx, -1.5, -1.5)), (1.2, 1.2, 2.2), m_dragon))
    return grp

def build_stairs(ox):
    for i in range(6):
        cube("Stair", (ox + i*1.2, 4, 0.5 + i*0.8), (1.4, 4.0, 0.8), m_wood)

def build_generic_creature(ox, name):
    grp = []
    base = Vector((ox, 18, 12))
    grp.append(sphere(name+"Body", base, (4.4, 4.4, 4.4), m_dragon))
    grp.append(sphere(name+"Eye1", base + Vector((-1.2, -3.5, 1)), (0.8, 0.6, 0.8), m_eye_glow))
    grp.append(sphere(name+"Eye2", base + Vector((1.2, -3.5, 1)), (0.8, 0.6, 0.8), m_eye_glow))
    grp.append(cube(name+"Horn", base + Vector((0, 0, 4)), (1, 1, 3), m_black))
    return grp

beat_data = []
for i, b in enumerate(beats):
    ox = i * OFFSET_STEP
    bulbs, door_objs, dragon_objs = [], [], []
    if b["location"] == "street":
        bpy.ops.mesh.primitive_plane_add(size=120, location=(ox, 10, 0))
        bpy.context.active_object.data.materials.append(m_ground)
        bulbs = build_street(ox, b)
    elif b["location"] == "sky":
        bpy.ops.mesh.primitive_plane_add(size=120, location=(ox, 10, 0))
        bpy.context.active_object.data.materials.append(m_ground)
        for cx, cy, cz in [(-14, 35, 42), (14, 40, 46), (0, 45, 50)]:
            sphere("Cloud", (ox+cx, cy, cz), (9.5, 3.5, 3.5), m_white)
        door_objs = build_sky_door(ox)
        if b["creatures"]:
            dragon_objs = build_dragon(ox)
    else:
        bpy.ops.mesh.primitive_plane_add(size=120, location=(ox, 10, 0))
        bpy.context.active_object.data.materials.append(m_ground)
        build_street(ox, b)
    build_character(ox, 0, "narrator", (0,0,0))
    if "brother" in b.get("actors", []):
        build_character(ox, 0, "brother", (3,0,0))
    if "mayor" in b.get("actors", []):
        build_character(ox, 0, "mayor", (-3,0,0))
    beat_data.append({"beat": b, "ox": ox, "bulbs": bulbs, "door_objs": door_objs, "creature_objs": dragon_objs})

cam_data = bpy.data.cameras.new("Cam")
cam_obj = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
cam_data.lens = 35

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

for f in range(start_f, end_f + 1):
    bd = None
    for x in beat_data:
        if x["beat"]["start_frame"] <= f <= x["beat"]["end_frame"]:
            bd = x
            break
    if bd is None:
        bd = beat_data[-1]
    b = bd["beat"]
    ox = bd["ox"]
    sf = b["start_frame"]
    ef = max(sf + 1, b["end_frame"])
    p = min(1.0, max(0.0, (f - sf) / float(ef - sf)))

    flicker = 12.0
    if b["action"] == "flicker":
        for c in (10, 35, 60):
            if sf + c <= f <= sf + c + 4:
                flicker = 2.0 if (f % 2 == 0) else 25.0
    for bulb in bd["bulbs"]:
        try:
            bulb.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = flicker
        except Exception:
            pass

    for o in bd["door_objs"]:
        if "DoorGlow" in o.name:
            o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 8.0 + 20.0 * p

    if bd["creature_objs"]:
        dz = (p - 0.5) * 6.0
        dy = -p * 8.0
        for o in bd["creature_objs"]:
            if "Wing" in o.name:
                o.rotation_euler[1] = math.radians(-25 if (f % 10 < 5) else 25)
            else:
                o.location.z += dz * 0.15
                o.location.y += dy * 0.15

    if b["camera"] == "wide":
        cam_obj.location = (ox + 11.0, -18.0 + p * 2.0, 6.5)
        look_at(cam_obj, (ox, 2, 4.0))
    elif b["camera"] == "close_up":
        cam_obj.location = (ox + 2.2, -5.8, 4.4)
        look_at(cam_obj, (ox, 0, 4.5))
    else:
        cam_obj.location = (ox + 0.0, -12.0 + p * 3.0, 2.2)
        look_at(cam_obj, (ox, 25, 30))
    scene.frame_set(f)
    scene.render.filepath = os.path.join(out_dir, f"frame_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {f}", flush=True)
