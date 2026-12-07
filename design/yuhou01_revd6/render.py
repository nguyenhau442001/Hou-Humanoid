# Draft render of the YuHou-01 shell (Cycles, CPU).
# cad model export <id> scene.glb --tolerance 0.2 --angle 8
# cad run render.py <front|back> <samples>
import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from cad.blender import load

HERE = Path(__file__).resolve().parent
shot = sys.argv[1] if len(sys.argv) > 1 else "front"
samples = int(sys.argv[2]) if len(sys.argv) > 2 else 32

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
model = load(HERE / "scene.glb")


def hexrgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c]


def close(a, h): return sum(abs(x - y) for x, y in zip(a[:3], hexrgb(h))) < 0.03


# --- material pass: matte shell, satin navy joints, glowing LEDs ---
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b:
        continue
    col = list(b.inputs["Base Color"].default_value)
    if close(col, "#F2F4F7"):   # white shell: soft-touch matte, anti-fingerprint
        b.inputs["Roughness"].default_value = 0.62
        b.inputs["Sheen Weight"].default_value = 0.25
    elif close(col, "#1B2A4A"):  # navy joints: powder-coated aluminium (cool vs warm shell)
        b.inputs["Metallic"].default_value = 0.55
        b.inputs["Roughness"].default_value = 0.34
    elif close(col, "#3B4A66"):  # TPU bumpers: rubber
        b.inputs["Roughness"].default_value = 0.85
    elif close(col, "#0E1830"):
        b.inputs["Roughness"].default_value = 0.25
    elif close(col, "#F08A24"):
        b.inputs["Roughness"].default_value = 0.4
        b.inputs["Coat Weight"].default_value = 0.4
    elif close(col, "#E4E9F0"):
        b.inputs["Roughness"].default_value = 0.25
    elif close(col, "#38C8EE"):  # LEDs emit
        b.inputs["Emission Color"].default_value = (*hexrgb("#38C8EE"), 1)
        b.inputs["Emission Strength"].default_value = 2.2
    elif close(col, "#9FE3F5"):  # frosted LED diffuser, soft glow
        b.inputs["Roughness"].default_value = 0.9
        b.inputs["Emission Color"].default_value = (*hexrgb("#38C8EE"), 1)
        b.inputs["Emission Strength"].default_value = 1.2
    elif close(col, "#C9A24B"):
        b.inputs["Metallic"].default_value = 1.0
        b.inputs["Roughness"].default_value = 0.25
    elif close(col, "#FFFFFF"):
        b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        b.inputs["Emission Strength"].default_value = 3.0

# --- glass covers 2.5 mm in front of the face and chest screens ---
glass = bpy.data.materials.new("cover_glass")
glass.use_nodes = True
gb = glass.node_tree.nodes["Principled BSDF"]
gb.inputs["Transmission Weight"].default_value = 1.0
gb.inputs["Roughness"].default_value = 0.03
gb.inputs["IOR"].default_value = 1.49
gb.inputs["Base Color"].default_value = (1, 1, 1, 1)
gb.inputs["Roughness"].default_value = 0.0


def cover(name, w, h, y, z, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, z))
    o = bpy.context.active_object
    o.name = name
    o.scale = (w, 0.003, h)
    bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new("bevel", "BEVEL")
    md.width = bevel
    md.segments = 10
    md.limit_method = "NONE"
    o.data.materials.append(glass)
    bpy.ops.object.shade_smooth()


cover("face_glass", 0.228, 0.154, -0.1525, 1.604, 0.012)
# the head is tilted 3 deg forward about the neck and lowered 12 mm in the model: follow it
face_glass = bpy.data.objects["face_glass"]
pivot = Vector((0, 0, 1.440))
face_glass.matrix_world = (Matrix.Translation((0, 0, -0.012)) @ Matrix.Translation(pivot)
                           @ Matrix.Rotation(math.radians(3), 4, "X") @ Matrix.Translation(-pivot)
                           @ face_glass.matrix_world)
cover("chest_glass", 0.128, 0.066, -0.1345, 1.275, 0.012)

# --- studio: floor, lights, world ---
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
floor = bpy.context.active_object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hexrgb("#D9DEE6"), 1)
fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
floor.data.materials.append(fm)


def area(name, loc, energy, size, color=(1, 1, 1)):
    lamp = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    lamp.data.energy, lamp.data.size, lamp.data.color = energy, size, color
    lamp.location = loc
    c = lamp.constraints.new("TRACK_TO")
    c.target = aim
    scene.collection.objects.link(lamp)


aim = bpy.data.objects.new("aim", None)
aim.location = (0, 0, 0.92)
scene.collection.objects.link(aim)
sgn = -1 if shot == "front" else 1
area("key", (2.2 * sgn * -0.7, 2.6 * sgn, 2.8), 220, 2.0, (1.0, 0.97, 0.93))
area("fill", (-2.6 * sgn * -0.7, 1.6 * sgn, 1.6), 70, 3.0, (0.9, 0.95, 1.0))
area("rim", (0.8, -2.8 * sgn, 2.6), 260, 1.2, (0.85, 0.92, 1.0))
scene.world = bpy.data.worlds.new("world")
bg = scene.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*hexrgb("#E6EAF0"), 1)
bg.inputs["Strength"].default_value = 0.3

cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
cam.data.lens = 70
cam.location = (1.55 * (1 if shot == "front" else -1), 3.7 * sgn, 1.3)
cam.constraints.new("TRACK_TO").target = aim
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x, scene.render.resolution_y = 1080, 1350
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.render.compositor_device = "CPU"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.render.filepath = str(HERE / f"renders/render_{shot}.png")
bpy.ops.render.render(write_still=True)
print("box", model.box)
