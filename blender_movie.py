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

# ---------- redesigned stylized 3D hero ----------
# A more cohesive game-like silhouette: shaped torso, layered hood,
# tapered sleeves/trousers, hands, shoes and fabric details.
root = bpy.data.objects.new("HERO root", None)
scene.collection.objects.link(root)
root.location = (0, 0, 0)

def shaped_body(name, rings, material, parent):
    # Each ring: (z, radius_x, radius_y). Smooth quad surface.
    verts, faces = [], []
    segments = 32
    for z, rx, ry in rings:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            verts.append((rx * math.cos(a), ry * math.sin(a), z))
    for j in range(len(rings) - 1):
        for i in range(segments):
            a = j * segments + i
            b = j * segments + (i + 1) % segments
            faces.append((a, b, b + segments, a + segments))
    faces.append(tuple(range(segments - 1, -1, -1)))
    last = (len(rings) - 1) * segments
    faces.append(tuple(last + i for i in range(segments)))
    mesh = bpy.data.meshes.new(name + " mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.parent = parent
    for poly in mesh.polygons:
        poly.use_smooth = True
    bevel = obj.modifiers.new("Soft fabric silhouette", "BEVEL")
    bevel.width = 0.045
    bevel.segments = 3
    return obj

def capsule(name, a, b, radius, material, parent=None):
    obj = cylinder_between(name, a, b, radius, material, parent)
    bevel = obj.modifiers.new("Rounded clothing edges", "BEVEL")
    bevel.width = min(radius * 0.45, 0.07)
    bevel.segments = 3
    return obj

# Torso is a single tapered mesh rather than a sphere.
shaped_body("Tailored hoodie body", [
    (0.92, 0.34, 0.25), (1.05, 0.43, 0.29), (1.42, 0.50, 0.32),
    (1.88, 0.59, 0.34), (2.12, 0.48, 0.30), (2.20, 0.34, 0.25)
], coat, root)

# Hood and head shadow form a layered opening.
uv("Hood back volume", (0, 0.07, 2.48), (0.49, 0.43, 0.53), hoodmat, root)
uv("Shadowed face", (0, -0.285, 2.40), (0.285, 0.075, 0.31), shoe, root)
bpy.ops.mesh.primitive_torus_add(major_radius=0.285, minor_radius=0.052,
    major_segments=40, minor_segments=12, location=(0, -0.345, 2.42),
    rotation=(math.radians(90), 0, 0))
hood_rim = bpy.context.object
hood_rim.name = "Thick hood opening"
hood_rim.scale = (1.0, 1.12, 1.0)
hood_rim.data.materials.append(trim_mat if "trim_mat" in globals() else hoodmat)
hood_rim.parent = root
hood_rim.matrix_parent_inverse = root.matrix_world.inverted()

trim_mat = mat("Dark fabric trim", (0.065, 0.08, 0.12), roughness=0.6)
zipper_mat = mat("Brushed metal zipper", (0.25, 0.28, 0.34), metallic=0.65, roughness=0.32)
accent_mat = mat("Muted red stitching", (0.42, 0.018, 0.03), emission=0.15)

# Shoulder silhouette and arms with visible cuffs/hands.
limbs = []
for side in (-1, 1):
    uv("Rounded shoulder", (side * 0.48, 0, 2.02), (0.30, 0.32, 0.30), coat, root)
    pivot = bpy.data.objects.new("Arm pivot " + str(side), None)
    scene.collection.objects.link(pivot)
    pivot.parent = root
    pivot.location = (side * 0.53, 0, 2.02)
    sleeve = capsule("Tapered hoodie sleeve",
        (side * 0.53, 0, 2.02), (side * 0.72, -0.015, 1.28), 0.17, coat, root)
    sleeve.parent = pivot
    sleeve.matrix_parent_inverse = pivot.matrix_world.inverted()
    hand = uv("Hand", (side * 0.73, -0.02, 1.19), (0.115, 0.12, 0.16), skin, root)
    hand.parent = pivot
    hand.matrix_parent_inverse = pivot.matrix_world.inverted()
    cuff = uv("Ribbed sleeve cuff", (side * 0.72, -0.015, 1.31),
              (0.18, 0.18, 0.09), trim_mat, root)
    cuff.parent = pivot
    cuff.matrix_parent_inverse = pivot.matrix_world.inverted()
    limbs.append(("arm", side, pivot))

# Separate tapered trouser legs and shaped sneakers.
for side in (-1, 1):
    leg_pivot = bpy.data.objects.new("Leg pivot " + str(side), None)
    scene.collection.objects.link(leg_pivot)
    leg_pivot.parent = root
    leg_pivot.location = (side * 0.23, 0, 1.02)
    leg = capsule("Tapered trouser leg",
        (side * 0.23, 0, 1.02), (side * 0.27, 0, 0.20), 0.16, pants, root)
    leg.parent = leg_pivot
    leg.matrix_parent_inverse = leg_pivot.matrix_world.inverted()
    sneaker = uv("Layered sneaker", (side * 0.27, -0.16, 0.12),
                 (0.22, 0.34, 0.13), shoe, root)
    sneaker.parent = leg_pivot
    sneaker.matrix_parent_inverse = leg_pivot.matrix_world.inverted()
    sole = uv("Sneaker sole", (side * 0.27, -0.16, 0.055),
              (0.225, 0.345, 0.055), trim_mat, root)
    sole.parent = leg_pivot
    sole.matrix_parent_inverse = leg_pivot.matrix_world.inverted()
    limbs.append(("leg", side, leg_pivot))

# Fabric details: zipper, drawstrings, pocket and small chest mark.
capsule("Front zipper", (0, -0.337, 1.15), (0, -0.355, 2.12), 0.012, zipper_mat, root)
for side in (-1, 1):
    capsule("Hood drawstring", (side * 0.13, -0.405, 2.22),
            (side * 0.16, -0.405, 1.91), 0.012, trim_mat, root)
    uv("Drawstring end", (side * 0.16, -0.405, 1.90), (0.025, 0.025, 0.04), accent_mat, root)
cube("Kangaroo pocket", (0, -0.326, 1.35), (0.52, 0.035, 0.22), trim_mat, 0.07).parent = root
uv("Chest insignia", (0.25, -0.35, 1.88), (0.065, 0.025, 0.075), accent_mat, root)

# A subtle hood seam and waistband help the silhouette read as clothing.
capsule("Hood seam", (-0.31, -0.23, 2.50), (0.31, -0.23, 2.50), 0.012, trim_mat, root)
cube("Hoodie waistband", (0, 0, 0.98), (0.76, 0.53, 0.10), trim_mat, 0.045).parent = root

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

print("3D scene ready. Review the camera view, then render the animation from Render > Render Animation.")
