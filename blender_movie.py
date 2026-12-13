# Blender 4.x script: renders a short stylized 3D motivational story.
# Run with: blender -b -P blender_movie.py
import bpy
import math
import os
from mathutils import Vector

# ---------- clean scene ----------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 60
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 24 * 18
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
OUTPUT_MP4 = os.path.join(OUTPUT_DIR, "motivation_3d.mp4")
scene.render.filepath = OUTPUT_MP4
scene.view_settings.view_transform = "AgX"
scene.render.film_transparent = False

def mat(name, color, metallic=0.0, roughness=0.75, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    if emission:
        bs.inputs["Emission Color"].default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = emission
    return m

coat = mat("Midnight navy hoodie", (0.018, 0.028, 0.055))
hoodmat = mat("Hood fabric", (0.035, 0.045, 0.075))
pants = mat("Charcoal trousers", (0.025, 0.03, 0.045))
skin = mat("Warm skin", (0.42, 0.22, 0.14))
shoe = mat("Shoes", (0.008, 0.009, 0.014))
red = mat("Motivational red", (0.65, 0.025, 0.035), emission=0.8)
groundmat = mat("Wet asphalt", (0.025, 0.035, 0.055), roughness=0.28)
buildingmat = mat("City silhouettes", (0.025, 0.04, 0.07))
rockmat = mat("Mountain stone", (0.10, 0.13, 0.18))
sunmat = mat("Sunrise", (0.95, 0.28, 0.08), emission=1.6)

def smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

def uv(name, loc, scale, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return smooth(o)

def cube(name, loc, scale, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("Soft edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    return o

def cylinder_between(name, a, b, radius, material, parent=None):
    mid = (Vector(a) + Vector(b)) / 2
    direction = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=direction.length, location=mid)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = direction.to_track_quat("Z", "Y")
    o.data.materials.append(material)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return smooth(o)

# ---------- world and floor ----------
world = bpy.data.worlds.new("Cinematic night") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.008, 0.012, 0.03, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.22
cube("Endless road", (0, 0, -0.22), (200, 200, 0.4), groundmat)

# Road markings and puddle-like accents
for i in range(13):
    cube("Road dash", (0, -16 + i * 3, 0.005), (0.10, 1.1, 0.012), red)

# Distant city buildings
for i in range(24):
    x = -17 + i * 1.5
    depth = 1.0 + (i % 3) * 0.5
    height = 3.5 + (i * 7 % 8)
    b = cube("Distant building", (x, 13, height / 2 - 0.1), (1.2, depth, height), buildingmat)
    for j in range(3):
        cube("Lit window", (x - 0.25 + (j % 2) * 0.45, 12.45, 0.4 + (j // 2) * 0.65), (0.10, 0.04, 0.18), red)

# Mountain silhouettes in far background
for i in range(7):
    x = -17 + i * 5.5
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=4.2, radius2=0.0, depth=8 + (i % 3) * 2, location=(x, 26, 3.5))
    bpy.context.object.name = "Distant mountain"
    bpy.context.object.data.materials.append(rockmat)

# ---------- consistent stylized 3D hero ----------
root = bpy.data.objects.new("HERO root", None)
scene.collection.objects.link(root)
root.location = (0, 0, 0)

# Torso and hood; hero is always the same model
torso = uv("Hoodie torso", (0, 0, 1.65), (0.57, 0.38, 0.82), coat, root)
hood = uv("Oversized hood", (0, 0.04, 2.45), (0.48, 0.43, 0.52), hoodmat, root)
face_shadow = uv("Face shadow", (0, -0.30, 2.40), (0.29, 0.08, 0.32), shoe, root)
uv("Left shoulder", (-0.48, 0, 2.05), (0.30, 0.34, 0.34), coat, root)
uv("Right shoulder", (0.48, 0, 2.05), (0.30, 0.34, 0.34), coat, root)

# Arms and legs are separate pivot objects for simple walk-cycle animation
limbs = []
for side in (-1, 1):
    arm_pivot = bpy.data.objects.new("Arm pivot", None)
    scene.collection.objects.link(arm_pivot)
    arm_pivot.parent = root
    arm_pivot.location = (side * 0.52, 0, 2.12)
    arm = cylinder_between("Hoodie sleeve", (side * 0.52, 0, 2.12), (side * 0.68, 0, 1.35), 0.19, coat, root)
    arm.parent = arm_pivot
    arm.location = (side * 0.16, 0, -0.38)
    arm.rotation_euler = (0, 0, 0)
    hand = uv("Hand", (side * 0.68, -0.01, 1.30), (0.14, 0.14, 0.16), skin, arm_pivot)
    hand.location = (side * 0.16, -0.01, -0.83)
    limbs.append(("arm", side, arm_pivot))

    leg_pivot = bpy.data.objects.new("Leg pivot", None)
    scene.collection.objects.link(leg_pivot)
    leg_pivot.parent = root
    leg_pivot.location = (side * 0.24, 0, 1.0)
    leg = cylinder_between("Trouser leg", (side * 0.24, 0, 1.0), (side * 0.28, 0, 0.22), 0.22, pants, root)
    leg.parent = leg_pivot
    leg.location = (0, 0, -0.40)
    foot = uv("Sneaker", (side * 0.28, -0.18, 0.12), (0.24, 0.38, 0.13), shoe, leg_pivot)
    foot.location = (0, -0.18, -0.88)
    limbs.append(("leg", side, leg_pivot))

# ---------- stylized game-like character details ----------
# Hoodie details make the hero read more clearly as a designed 3D character.
zipper_mat = mat("Hoodie zipper", (0.22, 0.25, 0.32), metallic=0.55, roughness=0.35)
trim_mat = mat("Hoodie trim", (0.07, 0.085, 0.12), roughness=0.55)
hood_glow = mat("Small red fabric accents", (0.38, 0.018, 0.03), emission=0.18)

# Front zipper and two drawstrings
cylinder_between("Hoodie front zipper", (0, -0.385, 1.25), (0, -0.385, 2.12), 0.018, zipper_mat, root)
for side in (-1, 1):
    cylinder_between("Hood drawstring", (side * 0.13, -0.405, 2.22), (side * 0.16, -0.415, 1.88), 0.018, trim_mat, root)
    uv("Drawstring tip", (side * 0.16, -0.415, 1.86), (0.035, 0.035, 0.055), hood_glow, root)

# Hood opening rim: a dark oval gives the hood a readable opening.
bpy.ops.mesh.primitive_torus_add(major_radius=0.285, minor_radius=0.045, major_segments=32, minor_segments=10,
                                location=(0, -0.325, 2.42), rotation=(math.radians(90), 0, 0))
hood_rim = bpy.context.object
hood_rim.name = "Hood opening rim"
hood_rim.scale = (1.0, 1.12, 1.0)
hood_rim.data.materials.append(trim_mat)
hood_rim.parent = root
hood_rim.matrix_parent_inverse = root.matrix_world.inverted()

# Subtle shoulder seams and sleeve cuffs
for side in (-1, 1):
    uv("Sleeve cuff", (side * 0.66, -0.01, 1.34), (0.17, 0.18, 0.12), trim_mat, root)
    uv("Shoulder seam", (side * 0.47, -0.30, 2.08), (0.18, 0.035, 0.045), trim_mat, root)

# A small emblem on the chest
uv("Chest emblem", (0.22, -0.378, 1.92), (0.09, 0.025, 0.09), hood_glow, root)

# ---------- lighting ----------
def area(name, loc, power, color, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.name = name
    l.data.energy = power
    l.data.color = color
    l.data.shape = "DISK"
    l.data.size = size
    l.rotation_euler = (math.radians(25), 0, math.radians(25))
    return l

area("Cool city rim", (-5, 1, 8), 1700, (0.18, 0.32, 1.0), 7)
area("Warm key light", (4, -4, 6), 1200, (1.0, 0.24, 0.12), 5)
area("Soft front fill", (0, -7, 4), 450, (0.55, 0.62, 1.0), 5)

# Sunrise orb, slowly appears at the end of the story
uv("Rising sun", (0, 25, 9), (3.2, 0.4, 3.2), sunmat)

# ---------- camera ----------
bpy.ops.object.camera_add(location=(6.8, -10.5, 4.4))
camera = bpy.context.object
camera.name = "Cinematic follow camera"
scene.camera = camera
camera.data.lens = 48
def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
point_at(camera, (0, 0, 1.6))

# Subtle camera move toward the hero
camera.location = (7.2, -12.5, 4.8)
camera.keyframe_insert(data_path="location", frame=1)
camera.location = (5.5, -8.7, 3.9)
camera.keyframe_insert(data_path="location", frame=scene.frame_end)

# Hero advances along the road and toward the sunrise
root.location = (0, -3, 0)
root.keyframe_insert(data_path="location", frame=1)
root.location = (0, 5, 0)
root.keyframe_insert(data_path="location", frame=scene.frame_end)

# Walk cycle, alternating legs and arms
for kind, side, pivot in limbs:
    for frame in range(1, scene.frame_end + 1, 12):
        phase = (frame / 12.0) * math.pi
        amount = 0.42 if kind == "leg" else 0.28
        pivot.rotation_euler[0] = math.sin(phase) * amount * (1 if side == 1 else -1)
        pivot.keyframe_insert(data_path="rotation_euler", frame=frame, index=0)
# Make walk motion loop smoothly
if scene.animation_data and scene.animation_data.action:
    for fc in scene.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = "BEZIER"

# ---------- motivational title cards as 3D text ----------
def text_obj(body, loc, size, material, name):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.align_x = "CENTER"
    curve.size = size
    curve.extrude = 0.006
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.data.materials.append(material)
    # Face camera
    obj.rotation_euler = camera.rotation_euler
    return obj

title = text_obj("KEEP GOING", (0, -2.0, 5.0), 0.72, red, "Opening title")
title.keyframe_insert(data_path="location", frame=1)
title.location.z = 5.8
title.keyframe_insert(data_path="location", frame=60)
title.location.z = 7.5
title.keyframe_insert(data_path="location", frame=130)
title2 = text_obj("YOUR STORY IS NOT OVER", (0, 1.0, 5.5), 0.42, sunmat, "Final message")
title2.keyframe_insert(data_path="location", frame=250)
title2.location.z = 6.2
title2.keyframe_insert(data_path="location", frame=scene.frame_end)

# ---------- output ----------
scene.frame_set(1)
scene.render.image_settings.color_mode = "RGB"
scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = OUTPUT_MP4
# Set camera depth of field off for reliable rendering
camera.data.dof.use_dof = False

print("3D scene ready. Rendering motivation_3d.mp4 ...")
bpy.ops.render.render(animation=True)
print("Finished: " + OUTPUT_MP4)
