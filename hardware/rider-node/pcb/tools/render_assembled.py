"""Draw the board with its three modules plugged in. A computer picture, not a photograph.

1. kicad-cli pcb export glb --subst-models --include-tracks --include-pads --include-zones \\
     --include-silkscreen --include-soldermask --user-origin 99x81mm -o board.glb PathChinh_RiderNode.kicad_pcb
2. blender -b -P tools/render_assembled.py -- board.glb picture.png [samples] [bare]
   "bare" leaves the modules out and looks straight down.

The board comes from KiCad. The modules are simple models at their usual sizes, in millimetres.
"""
import math
import sys

import bpy
from mathutils import Vector

glb, out, *rest = sys.argv[sys.argv.index("--") + 1 :]
samples = int(rest[0]) if rest else 160
bare = "bare" in rest
MM = 0.001
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
at = lambda x, y, z=0: Vector(((x - 49) * MM, (31 - y) * MM, z * MM))  # board corner coordinates


def material(name, colour, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    return m


BLACK = material("black board", (0.012, 0.013, 0.015), 0.35, coat=0.4)
BLUE = material("blue board", (0.008, 0.07, 0.30), 0.35, coat=0.4)
PLASTIC = material("plastic", (0.014, 0.014, 0.015), 0.55)
CHIP = material("chip", (0.018, 0.018, 0.02), 0.45)
SHIELD = material("shield", (0.72, 0.73, 0.74), 0.32, 1)
GOLD = material("gold", (0.9, 0.62, 0.22), 0.28, 1)
STEEL = material("steel", (0.6, 0.6, 0.62), 0.3, 1)
WHITE = material("ink", (0.86, 0.86, 0.84), 0.6)
DARK = material("engraving", (0.16, 0.16, 0.17), 0.6)
CREAM = material("ceramic", (0.66, 0.55, 0.40), 0.6)
TAN = material("capacitor", (0.45, 0.30, 0.18), 0.5)


def box(x, y, z, w, d, h, mat, bevel=0.0):
    """Centre x, y on the board; z is the underside; sizes w along x, d along y, h up."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=at(x, y, z + h / 2))
    o = bpy.context.object
    o.scale = (w * MM, d * MM, h * MM)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel * MM, 3
    return o


def rod(x, y, z, r, h, mat, sides=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r * MM, depth=h * MM, vertices=sides, location=at(x, y, z + h / 2))
    bpy.context.object.data.materials.append(mat)


def ink(text, x, y, z, size, mat=WHITE, turn=0, align="CENTER"):
    bpy.ops.object.text_add(location=at(x, y, z + 0.02), rotation=(0, 0, math.radians(turn)))
    o = bpy.context.object
    o.data.body, o.data.size, o.data.extrude = text, size * MM, 0.00001
    o.data.align_x, o.data.align_y = align, "CENTER"
    o.data.materials.append(mat)


def header(x, y, count, z=1.6):
    """Pins and the black strip under a module that stands on an 8.5 mm socket."""
    box(x, y + (count - 1) * 1.27, z + 8.5, 2.5, count * 2.54 - 0.1, 2.5, PLASTIC, 0.15)
    for k in range(count):
        box(x, y + k * 2.54, z + 8, 0.6, 0.6, 5.6, GOLD)
        rod(x, y + k * 2.54, z + 12.6, 0.85, 0.35, STEEL)


# KiCad's top copper surface is at z = 1.6 when the board's underside is at 0. Read it, do not assume it.
tops = [(o.matrix_world @ Vector(c)).z for o in bpy.data.objects if o.type == "MESH" and "_PCB" in o.data.name for c in o.bound_box]
Z = max(tops) / MM if tops else 1.6
print("board top at", round(Z, 2), "mm;", len(bpy.data.objects), "objects")

from_kicad = set(bpy.data.objects)

# ESP32 DevKit: 27.9 x 54.4 mm, in two 19-pin sockets
for x in (23.5, 48.9):
    box(x, 30.86, Z, 2.5, 48.3, 8.5, PLASTIC, 0.15)
    header(x, 8, 19, Z)
z = Z + 11
box(36.2, 29.2, z, 27.9, 54.4, 1.6, BLACK, 0.25)
z += 1.6
box(36.2, 14.75, z, 18, 25.5, 0.8, BLACK)
box(36.2, 17.9, z + 0.8, 15.8, 17.6, 2.4, SHIELD, 0.35)
ink("ESP32", 36.2, 15.4, z + 3.2, 3.2, DARK)
ink("WROOM-32", 36.2, 18.6, z + 3.2, 1.7, DARK)
for k in range(6):  # printed antenna
    box(30.2 + k * 2.4, 4.9, z + 0.8, 0.5, 3.8, 0.05, GOLD)
    box(31.4 + k * 2.4 if k < 5 else 42.2, 3.1 if k % 2 else 6.7, z + 0.8, 2.4 if k < 5 else 0.5, 0.5, 0.05, GOLD)
box(36.2, 53.8, z, 7.6, 5.6, 2.7, STEEL, 0.5)  # USB
box(36.2, 56.65, z + 0.5, 6.0, 0.1, 1.6, PLASTIC)
for x in (28.9, 43.5):
    box(x, 53.6, z, 3.8, 3.4, 1.6, STEEL, 0.2)
    rod(x, 53.6, z + 1.6, 0.95, 0.6, PLASTIC)
ink("EN", 28.9, 50.7, z, 1.3)
ink("BOOT", 43.5, 50.7, z, 1.3)
box(36.2, 44.6, z, 5, 5, 0.9, CHIP, 0.1)
box(30.2, 36.5, z, 6.5, 3.6, 1.6, CHIP, 0.15)
for x, y in ((41, 37), (41, 39.4), (43.4, 37), (31, 42), (31, 44.4), (41.8, 45)):
    box(x, y, z, 1.9, 1.1, 0.7, TAN)
box(43.6, 41, z, 1.6, 0.9, 0.6, WHITE)

# GY-521 motion sensor: 16 x 21 mm
header(60, 5, 8, Z)
z = Z + 11
box(66.1, 13.9, z, 15.6, 20.8, 1.6, BLUE, 0.25)
z += 1.6
box(68.8, 13.6, z, 4, 4, 0.95, CHIP, 0.08)
rod(67.4, 12.2, z + 0.95, 0.25, 0.02, DARK)
box(66.2, 20, z, 2.9, 1.6, 1.1, CHIP, 0.08)
for x, y in ((64.6, 11), (64.6, 13), (64.6, 15), (72.2, 11), (72.2, 15.4), (68.8, 8.4), (70.8, 19.6)):
    box(x, y, z, 1.7, 0.9, 0.6, TAN if x < 70 else CHIP)
for y in (5.6, 22.2):
    rod(71.6, y, z - 1.62, 1.5, 1.66, material("hole", (0.4, 0.4, 0.42), 0.8))
for k, n in enumerate("VCC GND SCL SDA XDA XCL AD0 INT".split()):
    ink(n, 61.7, 5 + k * 2.54, z, 0.95, align="LEFT")

# NEO-6M GPS: 36 x 26 mm, with its ceramic antenna lying on the module
header(60, 34.5, 4, Z)
z = Z + 11
box(76.4, 38.3, z, 36, 25.5, 1.6, BLUE, 0.25)
z += 1.6
box(70.4, 38.3, z, 12.2, 16, 2.4, SHIELD, 0.3)
ink("NEO-6M", 70.4, 38.3, z + 2.4, 2.0, DARK, 90)
for k, n in enumerate("VCC RX TX GND".split()):
    ink(n, 61.7, 34.5 + k * 2.54, z, 0.95, align="LEFT")
rod(66.5, 48, z, 1.2, 1.2, GOLD)
box(85.6, 38.3, z, 15.5, 22, 0.8, CHIP, 0.1)
box(85.6, 38.3, z + 0.8, 15.2, 21.6, 4, CREAM, 0.2)
box(85.6, 38.3, z + 4.8, 11.5, 16.5, 0.06, SHIELD)
rod(86.8, 40, z + 4.86, 1.0, 0.35, STEEL)

if bare:
    for o in set(bpy.data.objects) - from_kicad:
        bpy.data.objects.remove(o)

# KiCad exports the solder mask as a pale film. Make it look like a finished board.
MASK = material("solder mask", (0.0, 0.075, 0.036), 0.4, coat=0.15)
MASK.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.93  # Tracks show faintly
for o in bpy.data.objects:
    if o.type == "MESH" and "soldermask" in o.data.name:
        o.data.materials.clear()
        o.data.materials.append(MASK)

# --- table, light and camera ---------------------------------------------------
low = min((o.matrix_world @ Vector(c)).z for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, low - 0.0002))
bpy.context.object.data.materials.append(material("table", (0.62, 0.65, 0.63), 0.75))


def lamp(x, y, z, size, power, colour=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=(x, y, z))
    o = bpy.context.object
    o.data.size, o.data.energy, o.data.color = size, power, colour
    o.rotation_euler = (Vector((0, 0, 0)) - o.location).to_track_quat("-Z", "Y").to_euler()


lamp(-0.26, 0.17, 0.27, 0.07, 6.5, (1, 0.96, 0.90))  # Small and low, so it casts a clear shadow
lamp(0.34, 0.12, 0.30, 0.35, 0.9, (0.92, 0.96, 1))
lamp(0.0, -0.36, 0.34, 0.40, 0.7)
world = bpy.data.worlds.new("w")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.89, 0.9, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.16

bpy.ops.object.camera_add(location=(0.0005, -0.0036, 0.262) if bare else (-0.052, -0.142, 0.212))
cam = bpy.context.object
target = Vector((0.0005, -0.0035, 0.004))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens, cam.data.clip_start = 70, 0.001
scene = bpy.context.scene
scene.camera = cam
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising = samples, True
scene.render.resolution_x, scene.render.resolution_y = 1800, 1200
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.filepath = out
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = True
            scene.cycles.device = "GPU"
            break
except Exception as e:  # The processor still works, only slower
    print("no GPU:", e)
print("materials", [m.name for m in bpy.data.materials][:30])
bpy.ops.render.render(write_still=True)
