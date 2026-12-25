import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
start_f = int(argv[0]) if len(argv) > 0 else 0
end_f = int(argv[1]) if len(argv) > 1 else 299
out_dir = argv[2] if len(argv) > 2 else "/kaggle/working/frames"
os.makedirs(out_dir, exist_ok=True)

# Clear scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Render settings: 1080x1920 @ 60fps, Cycles CUDA GPU + OIDN
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 60
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 0
scene.render.use_persistent_data = True
scene.render.threads_mode = 'FIXED'
scene.render.threads = 1

scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'
scene.cycles.samples = 16
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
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
except Exception as e:
    print("CUDA warning:", e)

# World: bright blue sky
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
nodes = world.node_tree.nodes
nodes.clear()
bg = nodes.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.15, 0.55, 0.98, 1.0)
bg.inputs["Strength"].default_value = 1.2
out = nodes.new("ShaderNodeOutputWorld")
world.node_tree.links.new(bg.outputs["Background"], out.inputs["Surface"])

def mat_simple(name, color, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        if emit > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
    return m

def add_cube(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj

def add_uv_sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj

def add_cyl(name, loc, radius, depth, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj

# Materials
mat_ground = mat_simple("GroundGreen", (0.18, 0.62, 0.12), 0.7)
mat_ground_dark = mat_simple("GroundStud", (0.08, 0.38, 0.06), 0.8)
mat_trunk = mat_simple("Trunk", (0.35, 0.18, 0.08), 0.8)
mat_leaf = mat_simple("Leaf", (0.08, 0.45, 0.10), 0.7)
mat_house_purple = mat_simple("HousePurple", (0.48, 0.42, 0.78), 0.6)
mat_house_blue = mat_simple("HouseBlue", (0.25, 0.45, 0.78), 0.6)
mat_roof = mat_simple("RoofRed", (0.85, 0.22, 0.12), 0.6)
mat_red = mat_simple("ShirtRed", (0.78, 0.08, 0.08), 0.6)
mat_jeans = mat_simple("JeansBlue", (0.10, 0.20, 0.42), 0.7)
mat_skin = mat_simple("Skin", (0.95, 0.76, 0.65), 0.6)
mat_black = mat_simple("Black", (0.02, 0.02, 0.02), 0.5)
mat_white = mat_simple("White", (0.95, 0.95, 0.95), 0.5)
mat_pole = mat_simple("Pole", (0.35, 0.35, 0.38), 0.4)
mat_bulb = mat_simple("Bulb", (1.0, 0.85, 0.35), 0.3, emit=12.0)
mat_wood = mat_simple("Wood", (0.42, 0.22, 0.08), 0.8)
mat_gold = mat_simple("GoldGlow", (1.0, 0.82, 0.25), 0.2, emit=20.0)

# Procedural studded green ground
bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 10, 0))
ground = bpy.context.active_object
ground.name = "Ground"
gm = bpy.data.materials.new("GroundStudMat")
gm.use_nodes = True
gn = gm.node_tree.nodes
gl = gm.node_tree.links
gn.clear()
g_bsdf = gn.new("ShaderNodeBsdfPrincipled")
g_out = gn.new("ShaderNodeOutputMaterial")
g_tex = gn.new("ShaderNodeTexCoord")
g_map = gn.new("ShaderNodeMapping")
g_map.inputs["Scale"].default_value = (70, 70, 1)
g_brick = gn.new("ShaderNodeTexBrick")
g_brick.inputs["Color1"].default_value = (0.18, 0.62, 0.12, 1)
g_brick.inputs["Color2"].default_value = (0.18, 0.62, 0.12, 1)
g_brick.inputs["Mortar"].default_value = (0.06, 0.32, 0.05, 1)
g_brick.inputs["Scale"].default_value = 1.0
g_brick.inputs["Mortar Size"].default_value = 0.08
g_brick.inputs["Brick Width"].default_value = 0.8
g_brick.inputs["Row Height"].default_value = 0.8
gl.new(g_tex.outputs["Generated"], g_map.inputs["Vector"])
gl.new(g_map.outputs["Vector"], g_brick.inputs["Vector"])
gl.new(g_brick.outputs["Color"], g_bsdf.inputs["Base Color"])
gl.new(g_bsdf.outputs["BSDF"], g_out.inputs["Surface"])
g_bsdf.inputs["Roughness"].default_value = 0.7
ground.data.materials.append(gm)

# Trees
for side in (-1, 1):
    for y in (-8, 4, 14, 24):
        x = side * 9.5
        add_cube("Trunk", (x, y, 1.5), (1.2, 1.2, 3.0), mat_trunk)
        add_cube("Leaf1", (x, y, 3.8), (3.6, 3.6, 1.8), mat_leaf)
        add_cube("Leaf2", (x, y, 5.2), (2.8, 2.8, 1.6), mat_leaf)
        add_cube("Leaf3", (x, y, 6.4), (1.8, 1.8, 1.4), mat_leaf)

# Houses
house_specs = [
    (-14, -6, mat_house_purple), (-14, 8, mat_house_blue),
    (-14, 22, mat_house_purple), (14, -6, mat_house_blue),
    (14, 8, mat_house_purple), (14, 22, mat_house_blue)
]
for hx, hy, hmat in house_specs:
    add_cube("House", (hx, hy, 4.0), (7.0, 7.0, 8.0), hmat)
    add_cube("Roof", (hx, hy, 8.6), (7.8, 7.8, 1.6), mat_roof)
    add_cube("HouseDoor", (hx - (2.0 if hx > 0 else -2.0), hy, 2.4), (1.6, 0.3, 4.2), mat_wood)

# Streetlights + flicker bulbs
bulbs = []
for side in (-1, 1):
    for y in (-4, 8, 20):
        x = side * 5.5
        add_cyl("Pole", (x, y, 4.0), 0.25, 8.0, mat_pole)
        add_cube("LampArm", (x - side * 0.8, y, 8.0), (1.8, 0.3, 0.3), mat_pole)
        bmat = mat_bulb.copy()
        bmat.name = f"BulbMat_{side}_{y}"
        bulb = add_uv_sphere("Bulb", (x - side * 1.6, y, 7.7), (1.2, 1.2, 1.2), bmat)
        bulbs.append(bulb)

# Narrator character at (0, 0, 0)
char_grp = []
char_grp.append(add_cube("LegL", (-0.55, 0, 0.95), (0.95, 0.95, 1.9), mat_jeans))
char_grp.append(add_cube("LegR", (0.55, 0, 0.95), (0.95, 0.95, 1.9), mat_jeans))
char_grp.append(add_cube("ShoeL", (-0.55, -0.1, 0.2), (1.0, 1.1, 0.4), mat_white))
char_grp.append(add_cube("ShoeR", (0.55, -0.1, 0.2), (1.0, 1.1, 0.4), mat_white))
char_grp.append(add_cube("Torso", (0, 0, 2.95), (2.1, 1.05, 2.1), mat_red))
char_grp.append(add_cube("ArmL", (-1.5, 0, 2.95), (0.85, 0.95, 2.05), mat_red))
char_grp.append(add_cube("ArmR", (1.5, 0, 2.95), (0.85, 0.95, 2.05), mat_red))
char_grp.append(add_cube("Head", (0, 0, 4.55), (1.35, 1.25, 1.25), mat_skin))
# Face (front is -Y)
char_grp.append(add_uv_sphere("EyeL", (-0.32, -0.66, 4.65), (0.16, 0.1, 0.22), mat_black))
char_grp.append(add_uv_sphere("EyeR", (0.32, -0.66, 4.65), (0.16, 0.1, 0.22), mat_black))
char_grp.append(add_cube("Smile", (0, -0.66, 4.32), (0.55, 0.08, 0.12), mat_black))
# Red cat beanie + hair
char_grp.append(add_cube("Beanie", (0, 0, 5.25), (1.55, 1.45, 0.55), mat_red))
char_grp.append(add_cube("EarL", (-0.55, 0, 5.75), (0.45, 0.45, 0.55), mat_red))
char_grp.append(add_cube("EarR", (0.55, 0, 5.75), (0.45, 0.45, 0.55), mat_red))
char_grp.append(add_cube("Hair", (-0.2, -0.58, 4.95), (0.95, 0.35, 0.45), mat_trunk))

# Giant wooden door in the sky (at y=28, z=32)
door_objs = []
door_objs.append(add_cube("SkyDoorFrameL", (-5.5, 28, 30), (1.2, 1.2, 14.0), mat_wood))
door_objs.append(add_cube("SkyDoorFrameR", (5.5, 28, 30), (1.2, 1.2, 14.0), mat_wood))
door_objs.append(add_cube("SkyDoorTop", (0, 28, 37.0), (12.2, 1.2, 1.2), mat_wood))
door_objs.append(add_cube("SkyDoorGlow", (0, 28.4, 30), (9.6, 0.4, 12.4), mat_gold))

# Clouds
for cx, cy, cz in [(-12, 35, 42), (14, 40, 46), (0, 45, 50), (-20, 25, 36), (18, 20, 38)]:
    add_uv_sphere("Cloud", (cx, cy, cz), (9, 5, 3.5), mat_white)

# Camera
cam_data = bpy.data.cameras.new("Cam")
cam_obj = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
cam_data.lens = 35

def look_at(obj, target):
    direction = Vector(target) - obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    obj.rotation_euler = rot_quat.to_euler()

# Render frame range
for f in range(start_f, end_f + 1):
    t = f / 60.0
    # Flicker 3 times in shot 0 (frames 15-25, 40-50, 65-75)
    flicker = 12.0
    if f < 100:
        for c in (20, 45, 70):
            if abs(f - c) <= 4:
                flicker = 2.0 if (f % 2 == 0) else 25.0
    else:
        flicker = 6.0
    for b in bulbs:
        b.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = flicker

    # Door glow scales up in shot 2
    if f < 200:
        door_scale = 0.01
    else:
        p = min(1.0, (f - 200) / 60.0)
        door_scale = max(0.05, p)
    for o in door_objs:
        o.scale = (
            o.scale[0] if o.name.endswith(("L","R","Top")) else max(0.05, door_scale),
            o.scale[1] if o.name.endswith(("L","R","Top")) else max(0.05, door_scale),
            o.scale[2] if o.name.endswith(("L","R","Top")) else max(0.05, door_scale),
        )

    # Camera cuts
    if f < 100:
        # Shot 0: wide town street
        cam_obj.location = (11.0, -18.0 + t * 1.5, 6.5)
        look_at(cam_obj, (0, 2, 4.0))
    elif f < 200:
        # Shot 1: close-up narrator looking up
        cam_obj.location = (2.2, -5.8, 4.4)
        look_at(cam_obj, (0, 0, 4.5))
        char_grp[10].rotation_euler[0] = math.radians(-15)
    else:
        # Shot 2: low angle sky + giant door
        cam_obj.location = (0.0, -9.0, 2.2)
        look_at(cam_obj, (0, 25, 32))

    scene.frame_set(f)
    scene.render.filepath = os.path.join(out_dir, f"frame_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {f}", flush=True)
