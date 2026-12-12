"""Star kits: the pieces a 2★ class and its 3★ upgrade add to a troop (docs/design.md "Grade art": stars add pieces to the
grade's model, never a new model). Built in Blender from data/kits.json at bake time (tools/bake-unit.py, KIT=<kit>), so one
kit fits every grade model of the troop: each piece is placed against the posed body (rays find the back, the chest, the top of
a shoulder, the side of the head...) and parented to a bone, so it follows every clip.

data/kits.json: {"<troop>": {"<kit>": {"clan": "gang", "base": "<2★ kit it adds to>", "pieces": [piece, ...]}}}
  piece: {"at": anchor, "shape": "box"|"cyl"|"sphere"|"cone", "off": [r, f, u], "mat": material, ...}
    lengths are in unit heights (h), in the body's own frame: r = its right, f = forward, u = up.
    box: "size": [r, f, u], "rot": [deg about r, f, u];  cyl/cone: "r", "len" (cone: "r1", "r2"), "axis": [r, f, u],
    cyl "sides" (6: a hex prism);  sphere: "r";  torus: "r", "r2", "axis", "teeth": n boxes round its rim ("tooth": [w, d, l],
    "teeth_mat");  "n" + "step": [r, f, u]: n copies along a step.  An anchor ending in _l mirrors the piece to the left.
  anchors: back, chest (the high chest), waist_back, waist_front, head_top, head_r/_l, shoulder_r/_l, hip_r/_l, shin_r/_l (front, below the knee);
    a craft with no rig (the Wasp, build_craft): top, belly, side_r/_l, nose, tail, lengths in craft lengths
  materials: gun, brass, leather, canvas, bone, ghillie, dark, glass, stripe (the clan's colour), stripe2 (its second colour), lamp (a glowing
    red lamp), glow (glowing, in the clan's colour), light (a warm white glow); the glowing ones skip the field look
"""
import math, json, os
from pathlib import Path
import bpy
from mathutils import Vector, Matrix, Euler

ROOT = Path(__file__).resolve().parent.parent
KITS = json.loads((ROOT / 'data' / 'kits.json').read_text())
# the clans' kit colours (game.src.html CLANS: Scrapper Gang #e8704a, Iron Bastion #e0b04a, Signal Corps #5cc0e8), as base
# colours that still read after the field look's darkening
CLAN = {'gang': ((0.78, 0.16, 0.06), (0.45, 0.33, 0.14)), 'bastion': ((0.75, 0.52, 0.05), (0.03, 0.03, 0.03)),
        'signal': ((0.16, 0.56, 0.85), (0.85, 0.85, 0.82))}
BASE = {'gun': ((0.11, 0.11, 0.11), 0.6), 'brass': ((0.45, 0.33, 0.14), 0.8), 'leather': ((0.20, 0.12, 0.06), 0.0),
        'canvas': ((0.26, 0.25, 0.15), 0.0), 'bone': ((0.62, 0.56, 0.42), 0.1), 'ghillie': ((0.17, 0.18, 0.08), 0.0),
        'dark': ((0.015, 0.015, 0.015), 0.2), 'glass': ((0.32, 0.38, 0.4), 0.9)}


def kit_pieces(troop, kit):
    """A kit's pieces, its 2★ base kit's first (a 3★ kit keeps everything the 2★ one had)."""
    k = KITS[troop][kit]
    return (kit_pieces(troop, k['base'])[0] if k.get('base') else []) + k['pieces'], k['clan']


def _mats(clan):
    out = {}
    for name, (rgb, met) in list(BASE.items()) + [('stripe', (CLAN[clan][0], 0.1)), ('stripe2', (CLAN[clan][1], 0.3))]:
        m = bpy.data.materials.new('kit_' + name); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = met
        out[name] = m
    glow = {'lamp': ((1, 0.06, 0.02), 3.5), 'glow': (tuple(min(1, c * 1.15) for c in CLAN[clan][0]), 2.5), 'light': ((1, 0.78, 0.45), 4.0)}
    for name, (rgb, k) in glow.items():
        m = bpy.data.materials.new('kit_' + name); m.use_nodes = True; m['matted'] = True   # skips the matte/field look: it glows
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1)
        (b.inputs.get('Emission Color') or b.inputs['Emission']).default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = k
        out[name] = m
    return out


def _cast(body, dg, origin, d):
    """Nearest hit of a ray on the posed (evaluated) body."""
    best = None
    for o in body:
        mw = o.matrix_world; inv = mw.inverted()
        ok, loc, _n, _i = o.ray_cast(inv @ origin, (inv.to_3x3() @ d).normalized(), depsgraph=dg)
        if ok:
            w = mw @ loc
            if best is None or (w - origin).length < (best - origin).length: best = w
    return best


def _pieces(pieces, mats, h, MF, anchors, attach):
    """Make the pieces: anchors = {name: (fn -> world point, target)}; attach(obj, target) parents one, keeping its place."""
    cache = {}; made = []
    for p in pieces:
        at = p['at']; mirror = at.endswith('_l')
        if at not in cache: cache[at] = anchors[at][0]()
        base, target = cache[at], anchors[at][1]
        mv = lambda v: Vector((-v[0], v[1], v[2])) if mirror else Vector(v)
        rot = p.get('rot', [0, 0, 0]); rot = [rot[0], -rot[1], -rot[2]] if mirror else rot
        for i in range(p.get('n', 1)):
            off = mv(p.get('off', [0, 0, 0])) + mv(p.get('step', [0, 0, 0])) * i
            pos = base + MF @ (off * h)
            sh = p['shape']; new = []
            if sh == 'torus':
                ax = (MF @ mv(p.get('axis', [0, 1, 0]))).normalized(); U = MF @ Vector((0, 0, 1))
                bpy.ops.mesh.primitive_torus_add(major_radius=p['r'] * h, minor_radius=p['r2'] * h, major_segments=40, minor_segments=8)
                o = bpy.context.object; o.matrix_world = Matrix.Translation(pos) @ Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
                bpy.ops.object.shade_smooth(); o.data.materials.append(mats[p.get('mat', 'gun')]); new.append(o)
                e1 = (U - ax * U.dot(ax)).normalized() if abs(U.dot(ax)) < 0.9 else ax.orthogonal().normalized(); e2 = ax.cross(e1)
                tw, td, tl = p.get('tooth', [0.05, 0.04, 0.05])
                for j in range(p.get('teeth', 0)):
                    a = 2 * math.pi * j / p['teeth']; rad = e1 * math.cos(a) + e2 * math.sin(a)
                    bpy.ops.mesh.primitive_cube_add(size=1); tb = bpy.context.object
                    rm = Matrix((rad.cross(ax), ax, rad)).transposed()   # local z radial, y along the ring's axis
                    tb.matrix_world = Matrix.Translation(pos + rad * (p['r'] + p['r2'] + tl / 2 - 0.01) * h) @ rm.to_4x4() @ Matrix.Diagonal((tw * h, td * h, tl * h, 1))
                    tb.data.materials.append(mats[p['teeth_mat2']] if j % 2 and 'teeth_mat2' in p else mats[p.get('teeth_mat', p.get('mat', 'gun'))]); new.append(tb)
            else:
                if sh == 'box':
                    bpy.ops.mesh.primitive_cube_add(size=1)
                    o = bpy.context.object; sz = p['size']
                    o.matrix_world = Matrix.Translation(pos) @ (MF @ Euler([math.radians(a) for a in rot]).to_matrix()).to_4x4() @ Matrix.Diagonal((sz[0] * h, sz[1] * h, sz[2] * h, 1))
                else:
                    if sh == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=p.get('sides', 14), radius=p['r'] * h, depth=p['len'] * h)
                    elif sh == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=p['r1'] * h, radius2=p['r2'] * h, depth=p['len'] * h)
                    else: bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=p['r'] * h)
                    o = bpy.context.object
                    ax = (MF @ mv(p.get('axis', [0, 0, 1]))).normalized()
                    o.matrix_world = Matrix.Translation(pos) @ Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
                if sh in ('sphere', 'cone') or sh == 'cyl' and p.get('sides', 14) > 8: bpy.ops.object.shade_smooth()
                o.data.materials.append(mats[p.get('mat', 'gun')]); new.append(o)
            for o in new:
                keep = o.matrix_world.copy(); attach(o, target); bpy.context.view_layer.update(); o.matrix_world = keep
            made += new
    return made


def build(s, arm, body, h, troop, kit):
    """Add the kit's pieces to the posed body (the bake's idle frame), each parented to its bone. Returns the new meshes."""
    pieces, clan = kit_pieces(troop, kit); mats = _mats(clan)
    dg = bpy.context.evaluated_depsgraph_get()
    A = arm.matrix_world.to_3x3().normalized()
    R, F, U = A @ Vector((-1, 0, 0)), A @ Vector((0, -1, 0)), A @ Vector((0, 0, 1))   # Meshy bodies face -Y; their right is -X
    MF = Matrix((R, F, U)).transposed()                                                 # frame (r, f, u) -> world
    pb = lambda n: arm.matrix_world @ arm.pose.bones[n].head
    chest = (pb('Spine') + pb('Spine01')) / 2; head = pb('Head') + U * 0.05 * h

    def side(o, d, fallback):   # cast from h away back toward o along -d; the surface point, or a fallback
        return _cast(body, dg, o + d * h, -d) or fallback
    anchors = {
        'back': (lambda: side(chest, -F, chest - F * 0.1 * h), 'Spine'),
        'chest': (lambda: side(chest, F, chest + F * 0.1 * h), 'Spine'),
        'waist_back': (lambda: side(pb('Hips') + U * 0.03 * h, -F, pb('Hips') - F * 0.1 * h), 'Hips'),
        'waist_front': (lambda: side(pb('Hips') + U * 0.03 * h, F, pb('Hips') + F * 0.1 * h), 'Hips'),
        'shin_r': (lambda: side((pb('RightLeg') * 2 + pb('RightFoot')) / 3, F, (pb('RightLeg') * 2 + pb('RightFoot')) / 3 + F * 0.05 * h), 'RightLeg'),   # the front of the shin, below the knee
        'shin_l': (lambda: side((pb('LeftLeg') * 2 + pb('LeftFoot')) / 3, F, (pb('LeftLeg') * 2 + pb('LeftFoot')) / 3 + F * 0.05 * h), 'LeftLeg'),
        'head_top': (lambda: side(head, U, head + U * 0.08 * h), 'Head'),
        'head_r': (lambda: side(head, R, head + R * 0.08 * h), 'Head'),
        'head_l': (lambda: side(head, -R, head - R * 0.08 * h), 'Head'),
        'shoulder_r': (lambda: side(pb('RightArm'), U, pb('RightArm') + U * 0.05 * h), 'RightShoulder'),
        'shoulder_l': (lambda: side(pb('LeftArm'), U, pb('LeftArm') + U * 0.05 * h), 'LeftShoulder'),
        'hip_r': (lambda: side(pb('Hips') - U * 0.03 * h, R, pb('Hips') + R * 0.14 * h), 'Hips'),
        'hip_l': (lambda: side(pb('Hips') - U * 0.03 * h, -R, pb('Hips') - R * 0.14 * h), 'Hips'),
    }

    def attach(o, bone):
        o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
    made = _pieces(pieces, mats, h, MF, anchors, attach)
    print('KIT', troop, kit, len(made), 'pieces')
    return made


def build_craft(s, craft, body, h, troop, kit):
    """The same for a craft with no rig (tools/bake-hover.py, the Wasp): pieces on its top, belly, flanks, nose and tail,
    parented to the craft, which carries the body and rotors. h = the craft's length; its nose is local -X, so its right is +Y."""
    pieces, clan = kit_pieces(troop, kit); mats = _mats(clan)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    A = body.matrix_world.to_3x3().normalized()
    R, F, U = A @ Vector((0, 1, 0)), A @ Vector((-1, 0, 0)), A @ Vector((0, 0, 1))
    MF = Matrix((R, F, U)).transposed()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for v in body.data.vertices:
        w = body.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    c = (lo + hi) / 2

    def side(d):
        return _cast([body], dg, c + d * h, -d) or c + d * 0.2 * h
    anchors = {'top': (lambda: side(U), None), 'belly': (lambda: side(-U), None), 'side_r': (lambda: side(R), None),
               'side_l': (lambda: side(-R), None), 'nose': (lambda: side(F), None), 'tail': (lambda: side(-F), None)}

    def attach(o, _):
        o.parent = craft
    if os.environ.get('KIT_DEBUG'):
        for a in anchors: q = anchors[a][0](); print('ANCHOR', a, [round(x, 3) for x in MF.inverted() @ (q - c) / h])
        print('BOUNDS', [round(x, 3) for x in MF.inverted() @ (lo - c) / h], [round(x, 3) for x in MF.inverted() @ (hi - c) / h])
    made = _pieces(pieces, mats, h, MF, anchors, attach)
    print('KIT', troop, kit, len(made), 'pieces')
    return made
