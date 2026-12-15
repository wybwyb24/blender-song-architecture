"""Generate one standalone Blender asset in a fresh background session."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import architecture as ar


def options(parser):
    parser.add_argument('kind', choices=['bridge', 'mill', 'temple', 'pavilion', 'house', 'cottage'])


def build(scene, args):
    ar._MATS = ar._materials()
    group = ar._GROUP = bpy.data.collections.new("木构 · " + args.kind)
    scene.collection.children.link(group)
    site = {
        'bridge': (ar.bridge, (5500, 0, 0)),
        'mill': (ar.mill, (ar.MILL_X, 99, 0)),
        'temple': (ar.temple, (10900, 550, 345)),
    }
    if args.kind in site:
        build_site, origin = site[args.kind]
        build_site()
        # Shift lanterns, wheel pivots and structures by the same amount.
        for obj in group.objects:
            obj.location -= Vector(origin)
    else:
        if args.kind == 'pavilion':
            mesh = ar.Mesh("云居院 · 攒尖亭")
            ar._pavilion(mesh, 0, 0, 0, fine=True)
        else:
            straw = args.kind == 'cottage'
            mesh = ar.Mesh("东溪 · 茅舍" if straw else "东溪 · 瓦舍")
            ar._house(mesh, straw=straw, fine=True, lamp=True)
        mesh.send()
    return group, (1, -0.32, 0.38) if args.kind == 'bridge' else (0.8, -1.5, 0.85)


def frame_asset(scene, group, direction):
    scene.frame_set(1)
    meshes = [obj for obj in group.objects if obj.type == 'MESH']
    corners = [obj.matrix_world @ Vector(v) for obj in meshes for v in obj.bound_box]
    lo = Vector([min(v[i] for v in corners) for i in range(3)])
    hi = Vector([max(v[i] for v in corners) for i in range(3)])
    center = (lo + hi) / 2
    size = (hi - lo).length
    eye = Vector(direction).normalized()
    rotation = (-eye).to_track_quat('-Z', 'Y')
    camera = bpy.data.objects.new('Preview', bpy.data.cameras.new('Preview'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = size * 1.1
    camera.data.clip_end = max(100, size * 4)
    camera.location = center + eye * size * 2
    camera.rotation_euler = rotation.to_euler()
    light = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    scene.collection.objects.link(light)
    light.data.energy = 3.0
    light.rotation_euler = (0.65, 0.40, -0.25)
    light.location = center + Vector((0, 0, size))
    if scene.world is None:
        scene.world = bpy.data.worlds.new('Sky')
    scene.world.color = (0.24, 0.28, 0.33)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space = area.spaces.active
            space.clip_end = max(1000, size * 10)
            space.shading.color_type = 'MATERIAL'
            space.overlay.show_extras = False
            view = space.region_3d
            view.view_perspective = 'ORTHO'
            view.view_location = center
            view.view_rotation = rotation
            view.view_distance = 1.35 * size
    triangles = sum(len(obj.data.loop_triangles) for obj in meshes)
    print(f"{len(meshes)} meshes, {triangles:,} triangles, diagonal {size:.2f} m")


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a fresh Blender background session without an input file.")
    parser = argparse.ArgumentParser()
    options(parser)
    parser.add_argument('output', type=Path, help='New .blend file')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.output.is_symlink() or args.output.exists() or args.output.suffix != '.blend':
        parser.error('Use a new .blend file path.')
    path = args.output.expanduser().resolve()
    if path.exists():
        parser.error('Destination already exists.')
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.render.fps = 24
    scene.frame_end = 1440
    group, direction = build(scene, args)
    frame_asset(scene, group, direction)
    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=True)
    if result != {'FINISHED'}:
        raise RuntimeError(f"Could not save {path}")


if __name__ == '__main__':
    main()
