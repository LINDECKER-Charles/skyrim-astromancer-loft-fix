"""Blender side of the renders: assembles a scene of SceneExport and renders cameras in it (Cycles).

Run by Blender in background mode, the environment variable PYNIFLY naming the folder that holds PyNifly's io_scene_nifly:
    blender -b --factory-startup --python scene3d.py -- build  ASSETS OUT.blend
    blender -b --factory-startup --python scene3d.py -- shoot  ASSETS IN.blend SHOTS.json OUT_DIR [--draft]
                                                             [--device cpu|gpu] [--threads N]

`build` turns every reference of ASSETS/scene.json into an instance of its mesh, with the textures, vertex colours and
transparency the game gives it, its lights and its landscape. `shoot` renders the shots of a JSON list: name, size,
camera, target, lens, sky... Units: 1 Blender metre = 100 game units.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

UNIT = 0.01
CELL = 4096
LAND_TILE = 2048 / 6  # game units covered by one repeat of a landscape texture
DEFAULT_LAND = "textures/landscape/dirt02.dds"
NO_BLOCK = 0xFFFFFFFF

# Shader flags of the meshes (BSLightingShaderProperty / BSEffectShaderProperty).
F1_VERTEX_ALPHA, F1_PALETTE, F1_ENVMAP = 1 << 3, 1 << 4, 1 << 7
F1_MODEL_NORMALS, F1_REFRACTION, F1_FIRE_REFRACTION = 1 << 12, 1 << 15, 1 << 16
F1_DECAL, F1_DYNAMIC_DECAL = 1 << 26, 1 << 27
F1_EXTERNAL_EMITTANCE = 1 << 29  # windows: lit by the time of day, dark under the sun
F2_VERTEX_COLORS, F2_GLOW, F2_TREE_ANIM, F2_EFFECT_LIT = 1 << 5, 1 << 6, 1 << 29, 1 << 30


def srgb(c):
    """8-bit sRGB components to linear."""
    return [(v / 255 / 12.92) if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]


def matrix(buf):
    r, t, s = buf.rotation, buf.translation, buf.scale
    return Matrix.Translation((t[0], t[1], t[2])) @ Matrix([[r[i][j] * s for j in range(3)] for i in range(3)]).to_4x4()


def placement(position, rotation, scale=1.0):
    """World matrix of a reference: clockwise angles, applied Z then Y then X."""
    return (Matrix.Translation(Vector(position) * UNIT)
            @ Euler([-a for a in rotation], "ZYX").to_matrix().to_4x4() @ Matrix.Scale(scale * UNIT, 4))


# ---------------------------------------------------------------------------------------------------------- materials
class Materials:
    def __init__(self, data):
        self.data = Path(data).resolve()
        self.cache = {}

    def image(self, path, colour):
        if not path:
            return None
        file = self.data / path
        if not file.is_file():
            return None
        img = bpy.data.images.load(str(file), check_existing=True)
        img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        img.alpha_mode = "CHANNEL_PACKED"
        return img

    def get(self, key):
        """`key`: dict describing the surface (see Meshes.surface); one material per distinct surface."""
        token = json.dumps(key, sort_keys=True)
        if token not in self.cache:
            self.cache[token] = self.effect(key) if key["effect"] else self.lit(key)
        return self.cache[token]

    @staticmethod
    def new(name):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        return mat, nodes, links, out

    def texture(self, nodes, path, colour, clamp=False):
        img = self.image(path, colour)
        if img is None:
            return None
        node = nodes.new("ShaderNodeTexImage")
        node.image = img
        node.extension = "EXTEND" if clamp else "REPEAT"
        return node

    @staticmethod
    def math(nodes, links, op, a, b):
        node = nodes.new("ShaderNodeMath")
        node.operation = op
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]

    @staticmethod
    def multiply(nodes, links, a, b):
        node = nodes.new("ShaderNodeVectorMath")
        node.operation = "MULTIPLY"
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (tuple, list)):
                socket.default_value = value[:3]
            else:
                links.new(value, socket)
        return node.outputs[0]

    def normal(self, nodes, links, path):
        """Tangent-space normal map: the game's green channel points down."""
        tex = self.texture(nodes, path, colour=False)
        if tex is None:
            return None, None
        split = nodes.new("ShaderNodeSeparateColor")
        links.new(tex.outputs["Color"], split.inputs[0])
        join = nodes.new("ShaderNodeCombineColor")
        links.new(split.outputs[0], join.inputs[0])
        links.new(self.math(nodes, links, "SUBTRACT", 1.0, split.outputs[1]), join.inputs[1])
        links.new(split.outputs[2], join.inputs[2])
        node = nodes.new("ShaderNodeNormalMap")
        links.new(join.outputs[0], node.inputs["Color"])
        return node.outputs["Normal"], tex.outputs["Alpha"]

    def lit(self, k):
        mat, nodes, links, out = self.new("lit")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        diffuse = self.texture(nodes, k["diffuse"], colour=True)
        colour = diffuse.outputs["Color"] if diffuse else None
        alpha = diffuse.outputs["Alpha"] if diffuse else 1.0
        if k["colours"]:
            attr = nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            colour = self.multiply(nodes, links, colour or (0.5, 0.5, 0.5), attr.outputs["Color"])
            if k["vertexAlpha"] and diffuse:
                alpha = self.math(nodes, links, "MULTIPLY", alpha, attr.outputs["Alpha"])
        if colour is not None:
            links.new(colour, bsdf.inputs["Base Color"])
        normal, gloss = (None, None) if k["modelNormals"] else self.normal(nodes, links, k["normal"])
        if normal is not None:
            links.new(normal, bsdf.inputs["Normal"])
        rough = max(0.25, 1.0 - math.sqrt(max(k["glossiness"], 1.0) / 1000) * 1.6)
        bsdf.inputs["Roughness"].default_value = rough
        level = min(1.0, k["specular"]) * 0.5
        if gloss is not None:
            links.new(self.math(nodes, links, "MULTIPLY", gloss, level), bsdf.inputs["Specular IOR Level"])
        else:
            bsdf.inputs["Specular IOR Level"].default_value = level * 0.4
        if k["envmap"]:
            mask = self.texture(nodes, k["envMask"], colour=False)
            amount = min(0.85, k["envmap"] * 0.6)
            bsdf.inputs["Roughness"].default_value = min(rough, 0.4)
            source = mask.outputs["Color"] if mask else gloss
            if source is not None:
                links.new(self.math(nodes, links, "MULTIPLY", source, amount), bsdf.inputs["Metallic"])
        glow = self.texture(nodes, k["glow"], colour=True) if k["glow"] else None
        if glow is not None:
            links.new(self.multiply(nodes, links, glow.outputs["Color"], k["emissive"]), bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = min(k["emissiveMult"], 6.0)
        if k["alphaTest"] is not None:
            links.new(self.math(nodes, links, "GREATER_THAN", alpha, max(k["alphaTest"], 0.02)), bsdf.inputs["Alpha"])
        elif k["blend"]:
            links.new(self.math(nodes, links, "MULTIPLY", alpha, k["alpha"]), bsdf.inputs["Alpha"])
        links.new(bsdf.outputs[0], out.inputs["Surface"])
        return mat

    def effect(self, k):
        """Effect meshes: flames, glows, webs, mist. Seen by the camera; the light comes from the light references."""
        mat, nodes, links, out = self.new("effect")
        diffuse = self.texture(nodes, k["diffuse"], colour=True, clamp=False)
        transparent = nodes.new("ShaderNodeBsdfTransparent")
        if diffuse is None:
            links.new(transparent.outputs[0], out.inputs["Surface"])
            return mat
        colour, alpha = diffuse.outputs["Color"], diffuse.outputs["Alpha"]
        palette = self.texture(nodes, k["palette"], colour=True, clamp=True) if k["palette"] else None
        if palette is not None:
            split = nodes.new("ShaderNodeSeparateColor")
            links.new(colour, split.inputs[0])
            uv = nodes.new("ShaderNodeCombineXYZ")
            links.new(split.outputs[1], uv.inputs[0])
            uv.inputs[1].default_value = 0.5
            links.new(uv.outputs[0], palette.inputs["Vector"])
            colour = palette.outputs["Color"]
        colour = self.multiply(nodes, links, colour, k["emissive"])
        if k["colours"]:
            attr = nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            colour = self.multiply(nodes, links, colour, attr.outputs["Color"])
            alpha = self.math(nodes, links, "MULTIPLY", alpha, attr.outputs["Alpha"])
        alpha = self.math(nodes, links, "MULTIPLY", alpha, k["alpha"])
        if k["lit"]:
            surface = nodes.new("ShaderNodeBsdfTranslucent")
        else:
            surface = nodes.new("ShaderNodeEmission")
            surface.inputs["Strength"].default_value = min(k["emissiveMult"], 2.0)
        mat.cycles.emission_sampling = "NONE"
        if k["additive"]:
            scaled = nodes.new("ShaderNodeVectorMath")
            scaled.operation = "SCALE"
            links.new(colour, scaled.inputs[0])
            links.new(alpha, scaled.inputs["Scale"])
            links.new(scaled.outputs[0], surface.inputs["Color"])
            mix = nodes.new("ShaderNodeAddShader")
            links.new(transparent.outputs[0], mix.inputs[0])
            links.new(surface.outputs[0], mix.inputs[1])
        else:
            links.new(colour, surface.inputs["Color"])
            mix = nodes.new("ShaderNodeMixShader")
            links.new(alpha, mix.inputs[0])
            links.new(transparent.outputs[0], mix.inputs[1])
            links.new(surface.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], out.inputs["Surface"])
        return mat


# ------------------------------------------------------------------------------------------------------------- meshes
class Meshes:
    def __init__(self, data, materials):
        sys.path.insert(0, os.environ["PYNIFLY"])
        from io_scene_nifly.pyn.pynifly import NifFile
        self.open = NifFile
        self.data = Path(data).resolve()
        self.materials = materials
        self.cache = {}
        self.failed = {}

    def get(self, model, swaps=None, opened=False):
        """Blender mesh of a NIF with a reference's texture swaps, all its visible shapes joined; None if it has none."""
        key = (model, json.dumps(swaps) if swaps else "", opened)
        if key not in self.cache:
            try:
                self.cache[key] = self.load(model, {s["shape"]: s["maps"] for s in swaps or []}, opened)
            except Exception as e:  # noqa: BLE001 - one unreadable mesh must not stop the scene; it is reported
                self.failed[model] = f"{type(e).__name__}: {e}"
                self.cache[key] = None
        return self.cache[key]

    def load(self, model, swaps, opened):
        nif = self.open(str(self.data / model))
        pose = self.open_pose(nif) if opened else {}
        parts = [p for p in (self.shape(model, nif, s, swaps, pose) for s in nif.shapes) if p]
        return self.join(Path(model).stem, parts) if parts else None

    @staticmethod
    def open_pose(nif):
        """Local matrices of the nodes the sequence "Open" moves, at its last key: how a door stands when open."""
        manager = nif.root.controller
        sequence = getattr(manager, "sequences", {}).get("Open") if manager else None
        pose = {}
        for link in sequence.controlled_blocks if sequence else []:
            node, interpolator = nif.nodes.get(link.node_name), link.interpolator
            data_id = getattr(interpolator.properties, "dataID", NO_BLOCK) if interpolator else NO_BLOCK
            if node is None or data_id == NO_BLOCK:
                continue
            data = nif.read_node(id=data_id)
            location, rotation, scale = matrix(node.transform).decompose()
            if data.translations:
                location = Vector(data.translations[-1].value)
            if data.qrotations:
                rotation = Quaternion(data.qrotations[-1].value)
            elif data.xrotations or data.yrotations or data.zrotations:
                angles = [keys[-1].value if keys else 0 for keys in (data.xrotations, data.yrotations, data.zrotations)]
                rotation = Euler(angles, "XYZ").to_quaternion()
            if data.scales:
                scale = Vector([data.scales[-1].value] * 3)
            pose[link.node_name] = Matrix.LocRotScale(location, rotation, scale)
        return pose

    def shape(self, model, nif, shape, swaps, pose):
        node, xform = shape, pose.get(shape.name, matrix(shape.transform))
        while node is not None:
            name = (node.name or "").lower()
            if node.flags & 1 or "editormarker" in name or node.blockname == "NiBillboardNode":
                return None
            node = node.parent
            if node is not None and node.name != nif.rootName:
                xform = pose.get(node.name, matrix(node.transform)) @ xform
        surface = self.surface(shape, swaps.get(shape.name))
        if surface is None or not shape.verts or not shape.tris:
            return None
        if surface["diffuse"] and not (self.data / surface["diffuse"]).is_file():  # texture of a mod that is not read
            self.failed[f"{model} ({shape.name})"] = f"no {surface['diffuse']}"
            return None
        verts = [xform @ Vector(v) for v in shape.verts]
        normals = [(xform.to_3x3() @ Vector(n)).normalized() for n in shape.normals or []] if not surface["modelNormals"] else []
        if surface.pop("decal") and len(normals) == len(verts):
            verts = [v + n * 0.4 for v, n in zip(verts, normals)]
        p = shape.shader.properties
        uvs = [(u * p.UV_Scale_U + p.UV_Offset_U, 1 - (v * p.UV_Scale_V + p.UV_Offset_V)) for u, v in shape.uvs]
        return verts, normals, uvs, shape.colors, shape.tris, self.materials.get(surface)

    @staticmethod
    def surface(shape, swap):
        """What the game's shader does with the shape, reduced to what the renderer uses."""
        if not shape.shader_block_name:  # collision drawn as a shape
            return None
        shader, p = shape.shader, shape.shader.properties
        f1, f2 = p.Shader_Flags_1, p.Shader_Flags_2
        if f1 & (F1_REFRACTION | F1_FIRE_REFRACTION):
            return None
        tex = {k: norm(v) for k, v in shader.textures.items()}
        effect = shape.shader_block_name == "BSEffectShaderProperty"
        alpha = shape.alpha_property.properties if shape.has_alpha_property else None
        blend = bool(alpha and alpha.flags & 1)
        test = alpha.threshold / 255 if alpha and alpha.flags & (1 << 9) else None
        maps = (swap or []) + [None] * 3
        e = p.Emissive_Color
        return {
            "effect": effect,
            "lit": bool(effect and f2 & F2_EFFECT_LIT),  # webs, mist: shaded by the lights of the place
            "diffuse": maps[0] or tex.get("Diffuse"),
            "normal": maps[1] or tex.get("Normal"),
            "glow": (maps[2] or tex.get("Glow")) if f2 & F2_GLOW and not f1 & F1_EXTERNAL_EMITTANCE else None,
            "palette": tex.get("Greyscale") if f1 & F1_PALETTE else None,
            "envmap": round(p.Env_Map_Scale, 2) if f1 & F1_ENVMAP and not effect else 0,
            "envMask": tex.get("EnvMask"),
            "colours": bool(f2 & F2_VERTEX_COLORS and shape.properties.hasVertexColors),
            "vertexAlpha": bool(f1 & F1_VERTEX_ALPHA) and not f2 & F2_TREE_ANIM,  # trees: strength of the wind
            "modelNormals": bool(f1 & F1_MODEL_NORMALS),
            "decal": bool(f1 & (F1_DECAL | F1_DYNAMIC_DECAL)),
            "blend": blend,
            "additive": blend and (alpha.flags >> 5) & 0xF == 0,
            "alphaTest": round(test, 3) if test is not None and not effect else None,
            "alpha": round(e[3], 3) if effect else round(min(1.0, p.Alpha), 3),
            "emissive": [round(e[i], 3) for i in range(3)],
            "emissiveMult": round(p.Emissive_Mult, 3),
            "glossiness": 0 if effect else round(p.Glossiness, 1),
            "specular": 0 if effect else round(p.Spec_Str, 2),
        }

    @staticmethod
    def join(name, parts):
        verts, faces, materials, index, slots = [], [], [], [], {}
        for v, _, _, _, tris, mat in parts:
            base = len(verts)
            verts.extend(v)
            slot = slots.setdefault(mat.name, len(slots))
            if slot == len(materials):
                materials.append(mat)
            faces.extend((a + base, b + base, c + base) for a, b, c in tris)
            index.extend([slot] * len(tris))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", index)
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        uvs = [uv for p in parts for uv in p[2]]
        layer = mesh.uv_layers.new(name="UV")
        layer.uv.foreach_set("vector", [c for loop in mesh.loops for c in uvs[loop.vertex_index]])
        colours = [c for p in parts for c in (p[3] or [(1, 1, 1, 1)] * len(p[0]))]
        attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", [v for c in colours for v in c])
        normals = [n for p in parts for n in (p[1] if len(p[1]) == len(p[0]) else [Vector((0, 0, 0))] * len(p[0]))]
        mesh.normals_split_custom_set_from_vertices(normals)
        return mesh


def norm(path):
    if not path:
        return None
    path = path.replace("\\", "/").lower().strip()
    at = path.rfind("textures/")
    return path[at:] if at >= 0 else "textures/" + path.lstrip("/")


# ---------------------------------------------------------------------------------------------------------- landscape
QUADRANTS = {"BottomLeft": (0, 0), "BottomRight": (1, 0), "TopLeft": (0, 1), "TopRight": (1, 1)}


def landscape(land, materials, collection):
    """One mesh per quadrant: its base texture, then each painted layer mixed in by the opacity of its vertices."""
    for quadrant, (qx, qy) in QUADRANTS.items():
        if quadrant in land["hidden"]:
            continue
        layers = sorted((l for l in land["layers"] if l["quadrant"] == quadrant), key=lambda l: (l["opacity"] is not None, l["number"]))
        verts, uvs = [], []
        for y in range(17):
            for x in range(17):
                gx, gy = qx * 16 + x, qy * 16 + y
                wx, wy = land["x"] * CELL + gx * 128, land["y"] * CELL + gy * 128
                verts.append((wx * UNIT, wy * UNIT, land["heights"][gy][gx] * UNIT))
                uvs.append((wx / LAND_TILE, wy / LAND_TILE))
        faces = [(y * 17 + x, y * 17 + x + 1, (y + 1) * 17 + x + 1, (y + 1) * 17 + x) for y in range(16) for x in range(16)]
        mesh = bpy.data.meshes.new(f"land {land['x']},{land['y']} {quadrant}")
        mesh.from_pydata(verts, [], faces)
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        layer = mesh.uv_layers.new(name="UV")
        layer.uv.foreach_set("vector", [c for loop in mesh.loops for c in uvs[loop.vertex_index]])
        mat, nodes, links, out = materials.new("land")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.95
        bsdf.inputs["Specular IOR Level"].default_value = 0.1
        if not layers or layers[0]["opacity"] is not None:
            layers.insert(0, {"maps": [], "opacity": None})
        colour = None
        for i, l in enumerate(layers):
            tex = materials.texture(nodes, l["maps"][0] if l["maps"] and l["maps"][0] else DEFAULT_LAND, colour=True)
            if tex is None:
                continue
            if colour is None:
                colour = tex.outputs["Color"]
                continue
            attr = mesh.attributes.new(f"layer{i}", "FLOAT", "POINT")
            attr.data.foreach_set("value", l["opacity"] or [1.0] * 289)
            weight = nodes.new("ShaderNodeAttribute")
            weight.attribute_name = f"layer{i}"
            mix = nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            links.new(weight.outputs["Fac"], mix.inputs[0])
            links.new(colour, mix.inputs[6])
            links.new(tex.outputs["Color"], mix.inputs[7])
            colour = mix.outputs[2]
        if colour is not None:
            links.new(colour, bsdf.inputs["Base Color"])
        links.new(bsdf.outputs[0], out.inputs["Surface"])
        mesh.materials.append(mat)
        collection.objects.link(bpy.data.objects.new(mesh.name, mesh))


# ----------------------------------------------------------------------------------------------------------- daylight
def direction(azimuth, elevation):
    """Unit vector toward a compass azimuth (0 = north, 90 = east) and an elevation, in degrees."""
    a, h = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)))


def daylight(sky):
    """Sun lamp and a gradient sky with soft clouds; replaces those of the previous shot."""
    scene = bpy.context.scene
    sun = bpy.data.objects.get("sun")
    if sun is None:
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        scene.collection.objects.link(sun)
    azimuth, elevation = sky.get("sun", (112, 34))
    sun.rotation_euler = direction(azimuth, elevation).to_track_quat("Z", "Y").to_euler()
    sun.data.energy = sky.get("sunStrength", 4.0)
    sun.data.color = sky.get("sunColour", (1.0, 0.89, 0.72))
    sun.data.angle = math.radians(sky.get("sunAngle", 2.5))  # apparent size: softness of the shadows

    nodes, links = scene.world.node_tree.nodes, scene.world.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputWorld")
    split = nodes.new("ShaderNodeSeparateXYZ")
    way = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    links.new(way, split.inputs[0])
    up = Materials.math(nodes, links, "MAXIMUM", split.outputs[2], 0.0)
    ramp = nodes.new("ShaderNodeValToRGB")
    links.new(up, ramp.inputs[0])
    low, high = ramp.color_ramp.elements
    low.color = (*sky.get("horizon", (0.62, 0.68, 0.74)), 1)
    high.color = (*sky.get("zenith", (0.12, 0.27, 0.55)), 1)
    high.position = 0.55
    # clouds: noise on a plane overhead, so they flatten toward the horizon
    flat = Materials.math(nodes, links, "DIVIDE", 1.0, Materials.math(nodes, links, "ADD", up, 0.2))
    plane = nodes.new("ShaderNodeVectorMath")
    plane.operation = "SCALE"
    links.new(way, plane.inputs[0])
    links.new(flat, plane.inputs["Scale"])
    noise = nodes.new("ShaderNodeTexNoise")
    links.new(plane.outputs[0], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = sky.get("cloudScale", 1.1)
    noise.inputs["Detail"].default_value = 9
    noise.inputs["Roughness"].default_value = 0.6
    cover = nodes.new("ShaderNodeMapRange")
    cover.interpolation_type = "SMOOTHSTEP"
    links.new(noise.outputs[0], cover.inputs[0])
    start = 1.0 - sky.get("cloudCover", 0.5)
    cover.inputs[1].default_value, cover.inputs[2].default_value = start, start + 0.25
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    links.new(cover.outputs[0], mix.inputs[0])
    links.new(ramp.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (*sky.get("cloud", (0.95, 0.91, 0.86)), 1)
    background = nodes.new("ShaderNodeBackground")
    links.new(mix.outputs[2], background.inputs[0])
    background.inputs[1].default_value = sky.get("skyStrength", 1.0)
    links.new(background.outputs[0], out.inputs["Surface"])


# -------------------------------------------------------------------------------------------------------------- build
def build(assets, target):
    scene = json.loads((Path(assets) / "scene.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = Materials(Path(assets) / "data")
    meshes = Meshes(Path(assets) / "data", materials)
    root = bpy.context.scene.collection
    groups = {}
    for name in ("objects", "lights", "land"):
        groups[name] = bpy.data.collections.new(name)
        root.children.link(groups[name])
    for o in scene["objects"]:
        world = placement(o["position"], o["rotation"], o["scale"])
        if o["model"]:
            mesh = meshes.get(o["model"], o["textures"], o["openByDefault"])
            if mesh is not None:
                obj = bpy.data.objects.new(o["formKey"], mesh)
                obj.matrix_world = world
                obj["model"], obj["editorId"], obj["winner"] = o["model"], o["editorId"] or "", o["winner"]
                groups["objects"].objects.link(obj)
        if o["light"]:
            light = bpy.data.lights.new(o["formKey"], "POINT")
            radius = o["light"]["radius"] * UNIT
            light.color = srgb(o["light"]["color"])
            light.energy = 12.0 * max(o["light"]["fade"], 0.1) * radius ** 2
            light.shadow_soft_size = 0.12
            obj = bpy.data.objects.new(o["formKey"], light)
            obj.location = world.translation
            obj["editorId"] = o["editorId"] or ""
            groups["lights"].objects.link(obj)
    for land in scene["land"]:
        landscape(land, materials, groups["land"])
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    bpy.context.scene.world = world
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(target).resolve()))
    print(f"built: {len(groups['objects'].objects)} objects, {len(meshes.cache)} meshes, {len(materials.cache)} materials, "
          f"{len(groups['lights'].objects)} lights -> {target}")
    for model, why in sorted(meshes.failed.items()):
        print(f"  unread {model}: {why}")
    for image in sorted(i.filepath for i in bpy.data.images if i.source == "FILE" and not i.has_data and not i.size[0]):
        print(f"  unread {image}: not decoded")


# -------------------------------------------------------------------------------------------------------------- shoot
def use_device(scene, device):
    scene.cycles.device = "CPU"
    scene.cycles.denoising_use_gpu = device == "gpu"
    if device == "cpu":
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"


def shoot(assets, blend, shots, output, draft, device, threads):
    bpy.ops.wm.open_mainfile(filepath=str(Path(blend).resolve()))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_device(scene, device)
    scene.render.threads_mode = "FIXED"
    scene.render.threads = threads
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.sample_clamp_indirect = 4.0
    scene.render.use_persistent_data = True
    scene.render.use_simplify = True
    scene.cycles.texture_limit_render = "1024" if draft else "2048"
    scene.view_settings.view_transform = "AgX"
    lights = {l.name: l.energy for l in bpy.data.lights}
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    for shot in json.loads(Path(shots).read_text(encoding="utf-8")):
        w, h = shot.get("size", [1920, 1080])
        scale = 0.4 if draft else 1.0
        scene.render.resolution_x, scene.render.resolution_y = round(w * scale), round(h * scale)
        scene.cycles.samples = min(48, shot.get("samples", 48)) if draft else shot.get("samples", 192)
        eye, look = Vector(shot["camera"]) * UNIT, Vector(shot["target"]) * UNIT
        camera.location = eye
        camera.rotation_euler = (look - eye).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = shot.get("lens", 24)
        camera.data.shift_x, camera.data.shift_y = shot.get("shift", (0, 0))  # view camera: keeps verticals vertical
        camera.data.clip_end = 5000
        for lamp in [o for o in bpy.data.objects if o.get("fill")]:
            bpy.data.objects.remove(lamp)
        for position, watts, colour in shot.get("fill", []):
            data = bpy.data.lights.new("fill", "POINT")
            data.energy, data.color, data.shadow_soft_size = watts, colour, 0.5
            lamp = bpy.data.objects.new("fill", data)
            lamp.location, lamp["fill"] = Vector(position) * UNIT, True
            scene.collection.objects.link(lamp)
        for light in bpy.data.lights:
            if light.name in lights:
                light.energy = lights[light.name] * shot.get("lights", 0.05)  # lanterns barely show by day
        daylight(shot.get("sky", {}))
        scene.view_settings.exposure = shot.get("exposure", shot.get("sky", {}).get("exposure", 0.0))
        scene.view_settings.look = shot.get("look", "AgX - Medium High Contrast")
        scene.render.filepath = str((Path(output) / f"{shot['name']}.png").resolve())
        bpy.ops.render.render(write_still=True)
        print(f"rendered {shot['name']}", flush=True)


def main():
    ap = argparse.ArgumentParser(prog="scene3d.py")
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("assets")
    b.add_argument("blend")
    s = sub.add_parser("shoot")
    for name in ("assets", "blend", "shots", "output"):
        s.add_argument(name)
    s.add_argument("--draft", action="store_true")
    s.add_argument("--device", choices=("cpu", "gpu"), default="cpu")
    s.add_argument("--threads", type=int, default=6)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.command == "build":
        build(args.assets, args.blend)
    else:
        shoot(args.assets, args.blend, args.shots, args.output, args.draft, args.device, args.threads)


main()
