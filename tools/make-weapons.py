"""Procedural weapon props for the roster (Meshy drops held weapons, so they are separate pieces on the forearm/hand).

    blender -b --python tools/make-weapons.py

Writes assets/props/{railrifle,pike,shield,sword,twincannon,coilcannon}.glb and the Legendary/Prototype weapons <prop>-g3/-g4.glb. The LONG axis of each is Z (tools/bake-unit.py attach_prop aligns
the longest axis with the forearm). Low-poly, flat-shaded, art-brief palette; the field look grimes them in the bake.
"""
import bpy, math
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgb, metal=0.3, rough=0.65):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m


def part(kind, mat_, loc=(0, 0, 0), rot=(0, 0, 0), **kw):
    getattr(bpy.ops.mesh, 'primitive_' + kind + '_add')(location=loc, rotation=rot, **kw)
    o = bpy.context.object; o.data.materials.append(mat_); return o


def box(m, size, loc, rot=(0, 0, 0)):
    o = part('cube', m, loc, rot, size=1); o.scale = size; return o


def save(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join(); bpy.ops.object.shade_flat()
    bpy.ops.export_scene.gltf(filepath=str(ROOT / 'assets' / 'props' / f'{name}.glb'), export_format='GLB')
    print('wrote', name)


STEEL = (0.40, 0.40, 0.38); DARK = (0.08, 0.08, 0.07); OLIVE = (0.21, 0.22, 0.14); OXIDE = (0.36, 0.16, 0.10)
BRASS = (0.45, 0.33, 0.14); ORANGE = (0.85, 0.40, 0.08)

# --- rail rifle: long barrel with cooling fins, boxy receiver, scope, muzzle brake (Longshot) ---------------------
reset(); s, d, o = mat('steel', STEEL, 0.8, 0.45), mat('dark', DARK, 0.4, 0.6), mat('olive', OLIVE, 0.2, 0.7)
ps = [part('cylinder', s, (0, 0, 0.55), vertices=10, radius=0.028, depth=1.1),            # barrel
      box(o, (0.10, 0.08, 0.32), (0, 0, -0.10)),                                          # receiver
      box(d, (0.06, 0.05, 0.16), (0, -0.07, -0.18)),                                      # magazine
      part('cylinder', d, (0, 0, 1.12), vertices=8, radius=0.05, depth=0.10),            # muzzle brake
      part('cylinder', d, (0.075, 0, 0.0), vertices=10, radius=0.03, depth=0.26),        # scope
      part('cylinder', mat('orange', ORANGE, 0.1, 0.5), (0.075, 0, 0.14), vertices=10, radius=0.034, depth=0.02)]
for i in range(6): ps.append(part('cylinder', d, (0, 0, 0.18 + i * 0.07), vertices=10, radius=0.045, depth=0.018))   # fins
save('railrifle', ps)

# --- drill pike: long shaft, drill head with spiral flutes, guard prongs, butt drill (Lancer) -------------------
reset(); s, d, o = mat('steel', STEEL, 0.8, 0.45), mat('dark', DARK, 0.4, 0.6), mat('olive', OLIVE, 0.2, 0.7)
ps = [part('cylinder', o, (0, 0, 0), vertices=8, radius=0.03, depth=2.2),
      part('cone', s, (0, 0, 1.30), vertices=8, radius1=0.075, radius2=0.0, depth=0.40),
      part('cone', s, (0, 0, -1.20), vertices=8, radius1=0.0, radius2=0.05, depth=0.22),
      part('cylinder', d, (0, 0, 1.08), vertices=8, radius=0.05, depth=0.08)]
for side in (-1, 1): ps.append(box(d, (0.16, 0.025, 0.04), (side * 0.07, 0, 1.02)))
for i in range(3):
    a = i * 2 * math.pi / 3
    ps.append(part('cone', s, (0.035 * math.cos(a), 0.035 * math.sin(a), 1.28), (0.15 * math.sin(a), -0.15 * math.cos(a), a), vertices=4, radius1=0.025, radius2=0.0, depth=0.32))
save('pike', ps)

# --- tower shield: tall riveted boiler-plate slab, oxide-red band, bolted grip (Lancer) --------------------------
reset(); s, d, o, r = mat('steel', STEEL, 0.6, 0.5), mat('dark', DARK, 0.4, 0.6), mat("olive", (0.15, 0.16, 0.10), 0.3, 0.7), mat('oxide', OXIDE, 0.2, 0.7)
ps = [box(o, (0.46, 0.05, 1.25), (0, 0, 0)),
      box(o, (0.40, 0.03, 1.20), (0, -0.035, 0)),                                         # inner plate step
      box(r, (0.465, 0.055, 0.14), (0, 0, 0.10)),                                         # oxide-red band
      box(d, (0.06, 0.08, 0.30), (0, 0.06, 0))]                                           # grip bracket (behind)
for x in (-0.20, 0.20):
    for z in (-0.55, -0.27, 0.0, 0.27, 0.55):
        ps.append(part('uv_sphere', s, (x, -0.03, z), segments=6, ring_count=4, radius=0.018))
ps.append(box(o, (0.46, 0.05, 0.02), (0, -0.01, 0.0)))                                    # horizontal seam
save('shield', ps)

# --- sword: long heavy blade made from a sharpened machine part, brass guard (Commander) --------------------------
reset(); s, d, b = mat('steel', (0.50, 0.50, 0.48), 0.85, 0.35), mat('dark', DARK, 0.4, 0.6), mat('brass', BRASS, 0.8, 0.4)
blade = box(s, (0.11, 0.022, 1.05), (0, 0, 0.62))
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
for v in blade.data.vertices:                                                             # clipped point at the tip
    if v.co.z > 0.4 and v.co.x > 0: v.co.z -= 0.18
ps = [blade, box(b, (0.24, 0.06, 0.04), (0, 0, 0.08)),                                    # guard
      part('cylinder', d, (0, 0, -0.06), vertices=8, radius=0.025, depth=0.22),          # grip
      part('uv_sphere', b, (0, 0, -0.19), segments=8, ring_count=6, radius=0.035)]       # pommel
for i in range(4): ps.append(box(d, (0.03, 0.026, 0.05), (-0.035, 0, 0.3 + i * 0.18)))   # machined slots
save('sword', ps)

# --- twin autocannon: over-under barrels (they read as two from the side), ivory receiver, brass bands, drum (Legendary Grunt) ---
IVORY = (0.62, 0.58, 0.48)
reset(); s, d, b, iv = mat('steel', (0.30, 0.30, 0.29), 0.8, 0.45), mat('dark', DARK, 0.4, 0.6), mat('brass', BRASS, 0.85, 0.35), mat('ivory', IVORY, 0.2, 0.6)
ps = [box(iv, (0.16, 0.12, 0.40), (0, 0, -0.05)),                                       # receiver
      part('cylinder', s, (0.035, 0, 0.50), vertices=10, radius=0.032, depth=0.80),     # upper barrel
      part('cylinder', s, (-0.045, 0, 0.50), vertices=10, radius=0.032, depth=0.80),    # lower barrel
      box(iv, (0.13, 0.10, 0.16), (0, 0, 0.18)),                                        # barrel shroud
      part('cylinder', d, (-0.14, 0, -0.05), (math.pi / 2, 0, 0), vertices=14, radius=0.10, depth=0.09),   # drum magazine
      part('cylinder', b, (-0.14, 0, -0.05), (math.pi / 2, 0, 0), vertices=14, radius=0.06, depth=0.095)]
for z in (0.30, 0.62, 0.88): ps.append(box(b, (0.15, 0.085, 0.035), (-0.005, 0, z)))   # brass barrel bands
for x in (0.035, -0.045): ps.append(part('cylinder', d, (x, 0, 0.92), vertices=8, radius=0.042, depth=0.06))   # muzzles
save('twincannon', ps)

# --- coil cannon: a barrel through three copper induction rings, a capacitor pack on top (Prototype Grunt) ---------------------
COPPER = (0.70, 0.36, 0.18); CERAMIC = (0.72, 0.71, 0.68)
reset(); s, d, c, ce = mat('steel', (0.34, 0.35, 0.38), 0.9, 0.3), mat('dark', DARK, 0.4, 0.6), mat('copper', COPPER, 0.9, 0.3), mat('ceramic', CERAMIC, 0.1, 0.5)
ps = [box(s, (0.15, 0.12, 0.38), (0, 0, -0.06)),                                        # receiver
      part('cylinder', s, (0, 0, 0.46), vertices=12, radius=0.035, depth=0.86),         # barrel
      box(ce, (0.09, 0.10, 0.30), (0.12, 0, -0.02)),                                    # capacitor pack (on top)
      part('cylinder', d, (0, 0, 0.90), vertices=10, radius=0.05, depth=0.05)]          # muzzle
for z in (0.30, 0.52, 0.74): ps.append(part('torus', c, (0, 0, z), major_radius=0.075, minor_radius=0.022, major_segments=16, minor_segments=6))
for z in (0.0, 0.10): ps.append(part('cylinder', c, (0.17, 0, z), vertices=8, radius=0.012, depth=0.05))   # terminals
save('coilcannon', ps)


# ===== Legendary (g3) and Prototype (g4) weapons of the other troops, from their approved grade concepts (2026-12-11) =====
# Each keeps its Common weapon's length along Z and the same layout (attach_prop centres a prop on its bounding box and
# scales its long axis to bake.json's length), so the grip and pose carry over; only the look changes.
# Legendary: ivory furniture, brass fittings, steel. Prototype: ceramic, blued steel, copper induction coils, a magenta glow.
GLOW = (1.0, 0.2, 0.75)


def glow_mat(name='glow', rgb=GLOW, strength=2.0):
    m = mat(name, rgb, 0.0, 0.4); b = m.node_tree.nodes['Principled BSDF']
    (b.inputs.get('Emission Color') or b.inputs.get('Emission')).default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def coils(m, zs, r, minor=0.016, at=(0, 0)):
    return [part('torus', m, (at[0], at[1], z), major_radius=r, minor_radius=minor, major_segments=16, minor_segments=6) for z in zs]


def legendary():
    return mat('steel', (0.52, 0.52, 0.50), 0.85, 0.35), mat('dark', DARK, 0.4, 0.6), mat('brass', (0.55, 0.40, 0.16), 0.85, 0.35), mat('ivory', (0.66, 0.62, 0.52), 0.2, 0.6)


def prototype():
    return mat('steel', (0.34, 0.35, 0.40), 0.9, 0.3), mat('dark', DARK, 0.4, 0.6), mat('copper', COPPER, 0.9, 0.3), mat('ceramic', CERAMIC, 0.1, 0.5)


def pike_head(s, d, z0=1.10):
    """the Lancer's drill point: a stepped fluted spike (reads as a spiral) from z0 to z0 + 0.40"""
    ps = [part('cone', s, (0, 0, z0 + 0.20), vertices=8, radius1=0.075, radius2=0.0, depth=0.40)]
    for i, (z, r) in enumerate([(0.05, 0.085), (0.15, 0.068), (0.25, 0.05)]):
        ps.append(part('cylinder', s, (0, 0, z0 + z), (0, 0, i * 0.4), vertices=6, radius=r, depth=0.03))
    return ps


# --- Legendary pike: steel shaft, brass collar and grip bands, a fork guard at the butt (Lancer g3) ---
reset(); s, d, b, iv = legendary()
ps = [part('cylinder', s, (0, 0, 0), vertices=8, radius=0.03, depth=2.2)] + pike_head(s, d)
ps += [part('cylinder', b, (0, 0, 1.05), vertices=8, radius=0.055, depth=0.10),                     # brass collar
       part('cylinder', b, (0, 0, 0.92), vertices=8, radius=0.042, depth=0.04),
       part('cone', s, (0, 0, -1.20), vertices=8, radius1=0.0, radius2=0.05, depth=0.22),            # butt drill
       part('cylinder', b, (0, 0, -1.04), vertices=8, radius=0.05, depth=0.06)]
for side in (-1, 1): ps.append(box(b, (0.025, 0.025, 0.20), (side * 0.06, 0, -0.98)))               # fork prongs
for z in (0.25, -0.25): ps.append(part('cylinder', b, (0, 0, z), vertices=8, radius=0.038, depth=0.05))   # grip bands
save('pike-g3', ps)

# --- Prototype pike: blued shaft, copper coils below the head and above the butt (Lancer g4) ---
reset(); s, d, c, ce = prototype()
ps = [part('cylinder', s, (0, 0, 0), vertices=8, radius=0.03, depth=2.2)] + pike_head(s, d)
ps += [part('cylinder', ce, (0, 0, 1.04), vertices=8, radius=0.05, depth=0.10),
       part('cone', s, (0, 0, -1.20), vertices=8, radius1=0.0, radius2=0.05, depth=0.22)]
ps += coils(c, (0.82, 0.89, 0.96), 0.06) + coils(c, (-0.98, -0.91, -0.84), 0.055)
save('pike-g4', ps)

# --- Legendary shield: ivory tower slab, brass rim and boss (Lancer g3). Front is -Y, the grip +Y, as the Common's ---
reset(); s, d, b, iv = legendary()
ps = [box(iv, (0.46, 0.05, 1.25), (0, 0, 0)),
      box(iv, (0.40, 0.03, 1.18), (0, -0.035, 0)),                                                    # raised face
      box(d, (0.06, 0.08, 0.30), (0, 0.06, 0)),                                                       # grip bracket
      part('cylinder', b, (0, -0.06, -0.05), (math.pi / 2, 0, 0), vertices=16, radius=0.12, depth=0.04),   # boss
      part('uv_sphere', b, (0, -0.08, -0.05), segments=10, ring_count=6, radius=0.06)]
for x in (-0.225, 0.225): ps.append(box(b, (0.035, 0.07, 1.25), (x, -0.005, 0)))                    # brass rim, sides
for z in (-0.61, 0.61): ps.append(box(b, (0.48, 0.07, 0.035), (0, -0.005, z)))                      # top and bottom
for z in (0.30, 0.42): ps.append(box(d, (0.30, 0.045, 0.012), (0, -0.04, z)))                        # tally strokes, dark
save('shield-g3', ps)

# --- Prototype shield: ceramic slab, a glowing copper rim, blued boss and spine (Lancer g4) ---
reset(); s, d, c, ce = prototype(); g = glow_mat(strength=1.2)
ps = [box(ce, (0.46, 0.05, 1.25), (0, 0, 0)),
      box(ce, (0.40, 0.03, 1.18), (0, -0.035, 0)),
      box(d, (0.06, 0.08, 0.30), (0, 0.06, 0)),
      box(s, (0.06, 0.06, 1.10), (0, -0.04, 0)),                                                      # spine
      part('uv_sphere', s, (0, -0.07, 0.0), segments=10, ring_count=6, radius=0.09)]                 # boss
for x in (-0.225, 0.225): ps.append(box(c, (0.03, 0.07, 1.25), (x, -0.005, 0)))
for z in (-0.61, 0.61): ps.append(box(c, (0.48, 0.07, 0.03), (0, -0.005, z)))
for x in (-0.205, 0.205): ps.append(box(g, (0.012, 0.072, 1.15), (x, -0.006, 0)))                   # glow seam inside the rim
save('shield-g4', ps)

# --- Legendary rail rifle: ivory stock and receiver, brass scope and bands, long fluted barrel (Longshot g3) ---
reset(); s, d, b, iv = legendary()
ps = [part('cylinder', s, (0, 0, 0.55), vertices=10, radius=0.028, depth=1.1),
      box(iv, (0.11, 0.08, 0.34), (0, 0, -0.09)),                                                     # receiver
      box(iv, (0.07, 0.05, 0.14), (0, -0.07, -0.19)),                                                 # stock grip
      box(iv, (0.09, 0.07, 0.30), (0, 0, 0.18)),                                                      # fore-end
      part('cylinder', d, (0, 0, 1.12), vertices=8, radius=0.052, depth=0.10),                       # muzzle brake
      part('cylinder', b, (0.08, 0, 0.0), vertices=10, radius=0.034, depth=0.30),                    # brass scope
      part('cylinder', b, (0.08, 0, 0.16), vertices=10, radius=0.042, depth=0.05),                   # its bell
      part('cylinder', mat('amber', (1.0, 0.72, 0.18), 0.1, 0.4), (0.08, 0, 0.19), vertices=10, radius=0.036, depth=0.012)]
for z in (0.42, 0.70, 0.98): ps.append(part('cylinder', b, (0, 0, z), vertices=10, radius=0.038, depth=0.03))
save('railrifle-g3', ps)

# --- Prototype rail rifle: ceramic receiver, blued barrel through copper coils, magenta scope lens (Longshot g4) ---
reset(); s, d, c, ce = prototype(); g = glow_mat()
ps = [part('cylinder', s, (0, 0, 0.55), vertices=10, radius=0.028, depth=1.1),
      box(ce, (0.11, 0.08, 0.34), (0, 0, -0.09)),
      box(d, (0.06, 0.05, 0.16), (0, -0.07, -0.18)),
      box(ce, (0.09, 0.07, 0.24), (0, 0, 0.16)),
      part('cylinder', d, (0, 0, 1.12), vertices=8, radius=0.05, depth=0.10),
      part('cylinder', s, (0.08, 0, 0.0), vertices=10, radius=0.03, depth=0.28),
      part('cylinder', g, (0.08, 0, 0.15), vertices=10, radius=0.032, depth=0.015)]
ps += coils(c, (0.78, 0.86, 0.94), 0.05, 0.014)
save('railrifle-g4', ps)

# --- Legendary drill: a long ivory housing with brass bands and a steel fluted point (Outrider g3), as tools/make-props.py ---
def drill_point(s, z0=0.32):
    ps = [part('cone', s, (0, 0, z0 + 0.28), (0, 0, math.radians(22)), vertices=8, radius1=0.10, radius2=0.0, depth=0.55)]
    for i in range(3):
        a = i * 2 * math.pi / 3
        ps.append(part('cone', s, (0.055 * math.cos(a), 0.055 * math.sin(a), z0 + 0.23), (0.18 * math.sin(a), -0.18 * math.cos(a), a), vertices=4, radius1=0.035, radius2=0.0, depth=0.42))
    return ps

reset(); s, d, b, iv = legendary()
ps = [part('cylinder', iv, (0, 0, 0.15), vertices=12, radius=0.115, depth=0.30),
      part('cylinder', b, (0, 0, 0.31), vertices=12, radius=0.13, depth=0.05)] + drill_point(s)
for z in (0.05, 0.18): ps.append(part('cylinder', b, (0, 0, z), vertices=12, radius=0.122, depth=0.025))
save('drill-g3', ps)

# --- Prototype drill: ceramic housing wound with copper coils, blued point (Outrider g4) ---
reset(); s, d, c, ce = prototype()
ps = [part('cylinder', ce, (0, 0, 0.15), vertices=12, radius=0.11, depth=0.30),
      part('cylinder', d, (0, 0, 0.31), vertices=12, radius=0.125, depth=0.05)] + drill_point(s)
ps += coils(c, (0.06, 0.14, 0.22), 0.118, 0.018)
save('drill-g4', ps)

# --- Legendary sword: long steel blade, wide brass guard, ivory grip, brass pommel (Commander g3) ---
def blade(m, w=0.11):
    o = box(m, (w, 0.022, 1.05), (0, 0, 0.62))
    for v in o.data.vertices:
        if v.co.z > 0.4 and v.co.x > 0: v.co.z -= 0.18
    return o

reset(); s, d, b, iv = legendary()
ps = [blade(s), box(b, (0.30, 0.06, 0.045), (0, 0, 0.08)),
      part('cone', b, (0.16, 0, 0.11), (0, -0.5, 0), vertices=6, radius1=0.025, radius2=0.0, depth=0.08),   # quillon tips
      part('cone', b, (-0.16, 0, 0.11), (0, 0.5, 0), vertices=6, radius1=0.025, radius2=0.0, depth=0.08),
      part('cylinder', iv, (0, 0, -0.06), vertices=8, radius=0.027, depth=0.22),
      part('uv_sphere', b, (0, 0, -0.19), segments=8, ring_count=6, radius=0.038),
      box(b, (0.022, 0.026, 0.70), (-0.02, 0, 0.48))]                                                 # brass fuller
save('sword-g3', ps)

# --- Prototype sword: blued blade with a magenta edge, copper coils round its root, ceramic guard (Commander g4) ---
reset(); s, d, c, ce = prototype(); g = glow_mat(strength=1.5)
ps = [blade(s), box(g, (0.016, 0.024, 0.78), (0.052, 0, 0.53)),                                      # glowing edge
      box(ce, (0.22, 0.06, 0.045), (0, 0, 0.08)),
      part('cylinder', d, (0, 0, -0.06), vertices=8, radius=0.025, depth=0.22),
      part('uv_sphere', c, (0, 0, -0.19), segments=8, ring_count=6, radius=0.035)]
ps += coils(c, (0.16, 0.22, 0.28), 0.07, 0.014)
save('sword-g4', ps)
