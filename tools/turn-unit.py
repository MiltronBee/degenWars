#!/usr/bin/env python3
"""
Turnaround preview of a Meshy model, for the owner's sign-off before the rig: front, side and back on plain grey.

    python3 tools/turn-unit.py <unit> [<unit> ...]

Reads   assets/units/<unit>/model.glb
Writes  assets/units/<unit>/turn.webp   (1500x700, the three views side by side)

Run with plain python3: it calls Blender in the background for the renders (orthographic, soft studio light, EEVEE),
then joins them with Pillow.
"""
import subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIEWS = (('front', 0), ('side', 90), ('back', 180))   # model yaw in degrees; the camera stays put


def blender_side(unit, outdir):
    import bpy, math
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE_NEXT'
    s.render.resolution_x, s.render.resolution_y = 500, 700
    s.render.film_transparent = False
    s.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.42, 0.42, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
    bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets' / 'units' / unit / 'model.glb'))
    meshes = [o for o in s.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    mid = (lo + hi) / 2; h = hi.z - lo.z
    # a pivot at the model's centre, so each view spins it in place
    tops = [o for o in s.objects if o.parent is None]
    root = bpy.data.objects.new('root', None); s.collection.objects.link(root); root.location = mid
    bpy.context.view_layer.update()
    for o in tops:
        o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
    # the frame (500x700) fits the height, or the widest side view if that is wider (the Wasp is longer than it is tall)
    w = max(hi.x - lo.x, hi.y - lo.y)
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = max(h, w * 700 / 500) * 1.12
    co = bpy.data.objects.new('cam', cam); s.collection.objects.link(co); s.camera = co
    co.location = (mid.x, mid.y - 10 * h, mid.z); co.rotation_euler = (math.radians(90), 0, 0)
    for name, rot, energy in (('key', (50, 0, -35), 3.2), ('fill', (60, 0, 40), 1.4), ('rim', (110, 0, 180), 2.0)):
        L = bpy.data.lights.new(name, 'SUN'); L.energy = energy
        lo_ = bpy.data.objects.new(name, L); s.collection.objects.link(lo_)
        lo_.rotation_euler = tuple(math.radians(a) for a in rot)
    for view, yaw in VIEWS:
        root.rotation_euler = (0, 0, math.radians(yaw))
        s.render.filepath = str(Path(outdir) / f'{view}.png')
        bpy.ops.render.render(write_still=True)


def main():
    from PIL import Image
    for unit in sys.argv[1:]:
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(['blender', '-b', '--python', __file__, '--', '--blender', unit, td], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            sheet = Image.new('RGB', (1500, 700), (128, 128, 128))
            for i, (view, _) in enumerate(VIEWS):
                sheet.paste(Image.open(Path(td) / f'{view}.png').convert('RGB'), (i * 500, 0))
            out = ROOT / 'assets' / 'units' / unit / 'turn.webp'
            sheet.save(out, 'WEBP', quality=82)
            print('wrote', out.relative_to(ROOT), flush=True)


if __name__ == '__main__':
    if '--blender' in sys.argv:
        a = sys.argv[sys.argv.index('--blender') + 1:]
        blender_side(a[0], a[1])
    else:
        main()
