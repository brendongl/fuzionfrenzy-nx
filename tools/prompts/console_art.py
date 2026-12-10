import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

OUT = Path(sys.argv[sys.argv.index("--") + 1])
WHAT = sys.argv[sys.argv.index("--") + 2:] or ["console", "sideways"]
SIDE_SIZE = (1600, 720)
SIDE_SCALE = 11.6
SIDE_LOOK = (7.0, -40.0, 15.0)
WIDTH = 24.2
HEIGHT = 10.2
DEPTH = 1.4
GRIP = 3.57
SHELL = (0.86, 0.86, 0.84)
SLATE = (0.012, 0.012, 0.014)
KEY = (0.03, 0.03, 0.035)
GLASS = (0.002, 0.002, 0.003)
PANEL = (0.02, 0.022, 0.03)


def material(name, colour, roughness, emission=0.0):
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = next(node for node in made.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Emission Color"].default_value = (*colour, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return made


def finish(obj, made, bevel):
    obj.data.materials.append(made)
    if bevel:
        modifier = obj.modifiers.new("bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 4
        modifier.limit_method = "ANGLE"
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def slab(name, centre, size, made, bevel=0.06, corners=(), radius=0.0):
    mesh = bpy.data.meshes.new(name)
    build = bmesh.new()
    bmesh.ops.create_cube(build, size=1)
    for vertex in build.verts:
        vertex.co = Vector((vertex.co.x * size[0], vertex.co.y * size[1], vertex.co.z * size[2]))
    edges = [edge for edge in build.edges if abs(edge.verts[0].co.y - edge.verts[1].co.y) > 1e-6 and (math.copysign(1, edge.verts[0].co.x), math.copysign(1, edge.verts[0].co.z)) in corners]
    if edges:
        bmesh.ops.bevel(build, geom=edges, offset=radius, segments=16, affect="EDGES", profile=0.5)
    build.to_mesh(mesh)
    build.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = centre
    bpy.context.collection.objects.link(obj)
    return finish(obj, made, bevel)


def disc(name, centre, radius, height, made, bevel=0.04):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=height, location=centre, rotation=(math.pi / 2, 0, 0))
    obj = bpy.context.object
    obj.name = name
    return finish(obj, made, bevel)


def stick(x, z, cap, rim):
    disc("stick_base", (x, -DEPTH / 2 - 0.05, z), 0.95, 0.12, rim)
    disc("stick_neck", (x, -DEPTH / 2 - 0.3, z), 0.45, 0.5, cap)
    disc("stick_cap", (x, -DEPTH / 2 - 0.62, z), 0.78, 0.26, cap, 0.1)


def cluster(x, z, cap):
    for dx, dz in ((0, 0.82), (0, -0.82), (-0.82, 0), (0.82, 0)):
        disc("key", (x + dx, -DEPTH / 2 - 0.06, z + dz), 0.36, 0.2, cap)


def grip(side, shell, cap, rim):
    x = side * (WIDTH - GRIP) / 2
    slab("grip", (x, 0, 0), (GRIP, DEPTH, HEIGHT), shell, 0.12, ((side, 1.0), (side, -1.0)), 1.65)
    stick(x, 2.15 if side < 0 else -1.2, cap, rim)
    cluster(x, -1.2 if side < 0 else 2.15, cap)
    slab("sign", (x - side * 0.95, -DEPTH / 2 - 0.03, 4.05), (0.46, 0.1, 0.12), cap, 0.02)
    if side > 0:
        slab("sign", (x - side * 0.95, -DEPTH / 2 - 0.03, 4.05), (0.12, 0.1, 0.46), cap, 0.02)
        disc("home", (x - side * 0.55, -DEPTH / 2 - 0.03, -3.3), 0.3, 0.12, cap, 0.02)
    else:
        slab("capture", (x - side * 0.55, -DEPTH / 2 - 0.03, -3.3), (0.5, 0.12, 0.5), cap, 0.05)
    slab("shoulder", (x + side * 0.15, -0.1, HEIGHT / 2 - 0.02), (GRIP - 1.2, 0.6, 0.22), rim, 0.08)
    slab("trigger", (x + side * 0.1, DEPTH / 2 + 0.2, HEIGHT / 2 - 0.75), (GRIP - 1.0, 0.9, 1.7), cap, 0.3)


def tablet(slate, glass, panel, cap):
    inner = WIDTH - 2 * GRIP
    slab("tablet", (0, 0, 0), (inner, DEPTH, HEIGHT), slate, 0.08)
    slab("glass", (0, -DEPTH / 2 - 0.01, 0), (inner - 0.25, 0.04, HEIGHT - 0.3), glass, 0.0)
    slab("panel", (0, -DEPTH / 2 - 0.035, 0.05), (15.5, 0.02, 8.72), panel, 0.0)
    slab("power", (-inner / 2 + 1.5, 0, HEIGHT / 2 + 0.03), (0.75, 0.3, 0.1), cap, 0.03)
    slab("volume", (-inner / 2 + 3.6, 0, HEIGHT / 2 + 0.03), (1.9, 0.3, 0.1), cap, 0.03)
    slab("card", (inner / 2 - 3.2, 0, HEIGHT / 2 + 0.01), (3.0, 0.5, 0.06), cap, 0.02)
    for step in range(9):
        slab("vent", (-1.2 + step * 0.55, 0.1, HEIGHT / 2 + 0.005), (0.3, 0.7, 0.05), cap, 0.0)


def light(name, location, power, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.size = size
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    obj.rotation_euler = (Vector((0, 0, 0)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(obj)


def shot(name, location, aim, scale, size):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = scale
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    obj.rotation_euler = (Vector(aim) - Vector(location)).to_track_quat("-Z", "Z" if abs(location[2]) < 30 else "Y").to_euler()
    bpy.context.collection.objects.link(obj)
    scene = bpy.context.scene
    scene.camera = obj
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)


def rail(side, cap, rim):
    x = side * (WIDTH - GRIP) / 2 - side * GRIP / 2
    slab("rail", (x - side * 0.05, 0, 0), (0.1, DEPTH * 0.7, HEIGHT - 2.2), cap, 0.02)
    upper, lower = ("SL", "SR") if side < 0 else ("SR", "SL")
    return {
        upper: slab(upper, (x - side * 0.14, 0, 2.9), (0.12, DEPTH * 0.5, 1.3), rim, 0.03),
        lower: slab(lower, (x - side * 0.14, 0, -2.9), (0.12, DEPTH * 0.5, 1.3), rim, 0.03),
    }


def far_end(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    top = max(corner.z for corner in corners)
    face = [corner for corner in corners if corner.z > top - 1e-3]
    return sum(face, Vector()) / len(face)


def aimed(location, aim, up):
    forward = (Vector(aim) - Vector(location)).normalized()
    right = forward.cross(Vector(up)).normalized()
    return Matrix((right, right.cross(forward), -forward)).transposed().to_euler()


def scene_reset():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)


def sideways(side, shell, cap, rim):
    scene_reset()
    grip(side, shell, cap, rim)
    buttons = rail(side, cap, rim)
    centre = Vector((side * (WIDTH - GRIP) / 2, 0, 0))
    lights()
    up = (-side, 0, 0)
    location = centre + Vector((-side * SIDE_LOOK[0], SIDE_LOOK[1], SIDE_LOOK[2]))
    data = bpy.data.cameras.new("side")
    data.type = "ORTHO"
    data.ortho_scale = SIDE_SCALE
    camera = bpy.data.objects.new("side", data)
    camera.location = location
    camera.rotation_euler = aimed(location, centre, up)
    bpy.context.collection.objects.link(camera)
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = SIDE_SIZE
    name = f"joycon_{'left' if side < 0 else 'right'}_side"
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.update()
    keys = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith("key")]
    points = {f"key_{index}": key.matrix_world.translation for index, key in enumerate(keys)}
    points.update({name: obj.matrix_world.translation for name, obj in buttons.items()})
    points["bumper"] = far_end(next(o for o in bpy.data.objects if o.name.startswith("shoulder")))
    points["trigger"] = far_end(next(o for o in bpy.data.objects if o.name.startswith("trigger")))
    pixels = {}
    for button, point in points.items():
        view = world_to_camera_view(scene, camera, point)
        pixels[button] = [round(view.x * SIDE_SIZE[0], 1), round((1 - view.y) * SIDE_SIZE[1], 1)]
    (OUT / f"{name}.json").write_text(json.dumps(pixels, indent=1, sort_keys=True) + "\n")


def lights():
    light("key", (-14, -30, 22), 9000, 20)
    light("fill", (18, -26, -6), 2500, 24)
    light("top", (0, 6, 40), 6000, 30)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    shell = material("shell", SHELL, 0.45)
    cap = material("cap", KEY, 0.35)
    rim = material("rim", (0.16, 0.16, 0.17), 0.5)
    if "console" in WHAT:
        grip(-1.0, shell, cap, rim)
        grip(1.0, shell, cap, rim)
        tablet(material("slate", SLATE, 0.4), material("glass", GLASS, 0.5), material("panel", PANEL, 0.6, 0.5), cap)
        lights()
        shot("switch_front", (0, -60, 0), (0, 0, 0), 25.2, (1600, 700))
        shot("switch_top", (0, -18.54 + 0.3 * 0.951, 57.06 + 0.3 * 0.309), (0, 0.3 * 0.951, 0.3 * 0.309), 25.2, (1600, 370))
    if "sideways" in WHAT:
        sideways(-1.0, shell, cap, rim)
        sideways(1.0, shell, cap, rim)


main()
