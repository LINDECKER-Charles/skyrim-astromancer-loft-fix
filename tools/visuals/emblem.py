"""The emblem of the fix: an armillary sphere around a star, modelled here, without any file of the game or of the mods.

Run by Blender in background mode, writes emblem.png (brass) and emblem-before.png (dull grey) with a transparent background:
    blender -b --factory-startup --python-exit-code 3 --python tools/visuals/emblem.py -- docs/images [--device cpu|gpu]
"""
import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SIZE, SAMPLES = 900, 96
TARGET, LIFT, SPAN = Vector((0, 0, -0.30)), 11, 3.5  # what the camera looks at, its angle in degrees, the width it sees
LENS, SENSOR = 85, 36
# Place, size, power and colour of the lamps: key, cold edge, warm edge, fill.
LAMPS = [((-4, -5, 4.5), (3, 3), 620, (1.0, 0.86, 0.66)), ((5, 1.5, 2), (1.2, 5), 520, (0.60, 0.80, 1.0)),
         ((-3.5, 4, 3), (1.5, 4), 380, (1.0, 0.92, 0.8)), ((1.5, -6, -1.5), (4, 1), 70, (1.0, 0.8, 0.6))]


# ---------------------------------------------------------------------------------------------------------- materials
def add(tree, kind, inputs=None, **props):
    """A node; `inputs` holds values or sockets to link."""
    node = tree.nodes.new(kind)
    for key, value in props.items():
        setattr(node, key, value)
    for key, value in (inputs or {}).items():
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, node.inputs[key])
        else:
            node.inputs[key].default_value = value
    return node


def ramp(tree, value, low, high):
    return add(tree, "ShaderNodeMapRange", {"Value": value, "From Min": low, "From Max": high}).outputs[0]


def blend(tree, factor, a, b):
    a, b = ((*c, 1) if isinstance(c, tuple) else c for c in (a, b))
    return add(tree, "ShaderNodeMix", {0: factor, 6: a, 7: b}, data_type="RGBA").outputs[2]


def metal(name, colour, patina, edge, roughness):
    """Worn metal: patina in patches and in the hollows, bare on the edges."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    surface = tree.nodes["Principled BSDF"]
    where = add(tree, "ShaderNodeTexCoord").outputs["Object"]
    patches = add(tree, "ShaderNodeTexNoise", {"Vector": where, "Scale": 5.5, "Detail": 12.0, "Roughness": 0.78}).outputs[0]
    grain = add(tree, "ShaderNodeTexNoise", {"Vector": where, "Scale": 26.0, "Detail": 6.0, "Roughness": 0.7}).outputs[0]
    hollow = add(tree, "ShaderNodeAmbientOcclusion", {"Distance": 0.22}, samples=8).outputs["AO"]
    rounded = add(tree, "ShaderNodeBevel", {"Radius": 0.035}, samples=6).outputs[0]
    facing = add(tree, "ShaderNodeVectorMath", {0: add(tree, "ShaderNodeNewGeometry").outputs["Normal"], 1: rounded},
                 operation="DOT_PRODUCT").outputs["Value"]

    stained = tuple(c * 0.34 + p * 0.66 for c, p in zip(colour, patina))
    base = blend(tree, ramp(tree, patches, 0.62, 0.36), colour, stained)
    base = blend(tree, ramp(tree, hollow, 0.75, 0.25), base, patina)
    base = blend(tree, ramp(tree, facing, 0.995, 0.90), base, edge)
    tree.links.new(base, surface.inputs["Base Color"])
    rough = add(tree, "ShaderNodeMapRange", {"Value": grain, "From Min": 0.3, "From Max": 0.7,
                                             "To Min": roughness, "To Max": roughness + 0.26}).outputs[0]
    tree.links.new(rough, surface.inputs["Roughness"])
    bump = add(tree, "ShaderNodeBump", {"Height": grain, "Strength": 0.16, "Distance": 0.03}).outputs[0]
    tree.links.new(bump, surface.inputs["Normal"])
    surface.inputs["Metallic"].default_value = 1.0
    return material


def bright():
    return {"brass": metal("brass", (0.83, 0.52, 0.17), (0.16, 0.085, 0.03), (1.0, 0.80, 0.42), 0.24),
            "gold": metal("gold", (0.95, 0.62, 0.20), (0.32, 0.17, 0.05), (1.0, 0.86, 0.50), 0.20),
            "iron": metal("iron", (0.20, 0.20, 0.21), (0.05, 0.045, 0.04), (0.62, 0.62, 0.64), 0.36),
            "star": metal("star", (1.0, 0.80, 0.46), (0.80, 0.50, 0.20), (1.0, 0.95, 0.80), 0.16)}


def dull():
    grey = metal("dull", (0.20, 0.20, 0.20), (0.055, 0.052, 0.05), (0.50, 0.50, 0.50), 0.52)
    return dict.fromkeys(("brass", "gold", "iron", "star"), grey)


# ----------------------------------------------------------------------------------------------------------- geometry
def turn(x=0, y=0, z=0):
    return Euler([math.radians(v) for v in (x, y, z)]).to_matrix().to_4x4()


def solid(verts, faces, material, place, bevel=0.0, smooth=True):
    mesh = bpy.data.meshes.new("part")
    mesh.from_pydata(verts, [], faces)
    work = bmesh.new()
    work.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(work, faces=work.faces)
    work.to_mesh(mesh)
    work.free()
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.materials.append(material)
    part = bpy.data.objects.new("part", mesh)
    part.matrix_world = place
    bpy.context.scene.collection.objects.link(part)
    if bevel:
        edges = part.modifiers.new("bevel", "BEVEL")
        edges.width, edges.segments, edges.limit_method, edges.angle_limit = bevel, 3, "ANGLE", math.radians(32)
    if smooth:
        part.modifiers.new("normals", "WEIGHTED_NORMAL").keep_sharp = True


def lathe(profile, material, place, ring=False, turns=128, bevel=0.012):
    """`profile`: (radius, height) points turned around Z, joined end to end for a ring, capped otherwise."""
    count = len(profile)
    angles = [math.tau * i / turns for i in range(turns)]
    verts = [(r * math.cos(a), r * math.sin(a), z) for a in angles for r, z in profile]
    faces = [(i * count + j, (i + 1) % turns * count + j, (i + 1) % turns * count + (j + 1) % count, i * count + (j + 1) % count)
             for i in range(turns) for j in range(count if ring else count - 1)]
    if not ring:
        faces += [tuple(i * count + end for i in range(turns)) for end in (0, count - 1)]
    solid(verts, faces, material, place, bevel)


def hoop(radius, width, thick, material, place):
    a, b, h = radius - thick / 2, radius + thick / 2, width / 2
    lathe([(a, -h), (b, -h), (b, h), (a, h)], material, place, ring=True, turns=192, bevel=0.014)


def ball(radius, material, at, steps=24):
    angles = [math.pi * i / steps for i in range(steps + 1)]
    lathe([(max(1e-4, radius * math.sin(a)), -radius * math.cos(a)) for a in angles], material, Matrix.Translation(at),
          turns=48, bevel=0)


def notch(half_width, half_height, thick, material, place):
    corners = [(-half_width, -half_height), (half_width, -half_height), (half_width, half_height), (-half_width, half_height)]
    verts = [(x, y, z) for y in (-thick / 2, thick / 2) for x, z in corners]
    faces = [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    solid(verts, faces, material, place, 0.004)


def star(long, short, waist, depth, material, place):
    """Eight faceted points, long and short in turn, facing the camera."""
    reach = [long, waist, short, waist] * 4
    rim = [(r * math.sin(math.tau * i / 16), 0, r * math.cos(math.tau * i / 16)) for i, r in enumerate(reach)]
    faces = [(i, (i + 1) % 16, 16) for i in range(16)] + [((i + 1) % 16, i, 17) for i in range(16)]
    solid([*rim, (0, -depth, 0), (0, depth, 0)], faces, material, place, smooth=False)


def sphere(brass, gold, iron, star_metal):
    side, polar = turn(z=24), turn(z=24) @ turn(y=28)
    hoop(1.0, 0.16, 0.12, brass, side @ turn(x=90))
    hoop(0.87, 0.11, 0.08, brass, polar @ turn(y=90))
    band = polar @ turn(x=-6, y=-8)
    hoop(0.80, 0.20, 0.06, gold, band)
    for i in range(24):
        notch(0.012, 0.07, 0.03, iron, band @ turn(z=15 * i) @ Matrix.Translation((0.835, 0, 0)) @ turn(z=90))
    axis = polar.to_3x3() @ Vector((0, 0, 1))
    rod = Matrix.Translation(-axis * 1.24) @ axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    lathe([(0.032, 0), (0.032, 2.48)], brass, rod, turns=40)
    for end in (-1, 1):
        ball(0.085, gold, axis * 1.26 * end)
    star(0.66, 0.38, 0.17, 0.20, star_metal, Matrix.Translation((0, -0.12, 0.06)) @ turn(z=8))
    lathe([(0.62, -1.86), (0.62, -1.77), (0.54, -1.71), (0.30, -1.64), (0.15, -1.53), (0.10, -1.42), (0.20, -1.34),
           (0.20, -1.27), (0.10, -1.20), (0.12, -1.10), (0.20, -1.04), (0.20, -0.98)], brass, Matrix())


# ------------------------------------------------------------------------------------------------------------- studio
def aim(thing, at, target):
    thing.location = at
    thing.rotation_euler = (target - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(thing)


def studio():
    scene = bpy.context.scene
    lift = math.radians(LIFT)
    scene.camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.camera.data.lens, scene.camera.data.sensor_width = LENS, SENSOR
    aim(scene.camera, TARGET + Vector((0, -math.cos(lift), math.sin(lift))) * SPAN * LENS / SENSOR, TARGET)
    for at, size, power, colour in LAMPS:
        lamp = bpy.data.lights.new("lamp", "AREA")
        lamp.shape, lamp.size, lamp.size_y, lamp.energy, lamp.color = "RECTANGLE", *size, power, colour
        aim(bpy.data.objects.new("lamp", lamp), at, TARGET)
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    up = add(tree, "ShaderNodeSeparateXYZ", {"Vector": add(tree, "ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
    sky = blend(tree, ramp(tree, up, -0.25, 0.55), (0.030, 0.020, 0.012), (0.42, 0.46, 0.52))
    tree.links.new(sky, tree.nodes["Background"].inputs["Color"])
    tree.nodes["Background"].inputs["Strength"].default_value = 0.7


def settings(device):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    if device == "gpu":
        cycles = bpy.context.preferences.addons["cycles"].preferences
        cycles.compute_device_type = "OPTIX"
        cycles.get_devices()
        for found in cycles.devices:
            found.use = found.type == "OPTIX"
    scene.cycles.device = device.upper()
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = SAMPLES, True, 6
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.view_settings.look, scene.view_settings.exposure = "AgX - Medium High Contrast", 0.35


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--device", choices=("cpu", "gpu"), default="cpu")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    for name, metals in (("emblem", bright), ("emblem-before", dull)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        settings(args.device)
        studio()
        kit = metals()
        sphere(kit["brass"], kit["gold"], kit["iron"], kit["star"])
        bpy.context.scene.render.filepath = str((args.out / f"{name}.png").resolve())
        bpy.ops.render.render(write_still=True)
        print(f"rendered {name}", flush=True)


main()
