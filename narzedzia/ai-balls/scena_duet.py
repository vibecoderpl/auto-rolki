"""Duet: GPT-ball (lewo) i Claude-ball (prawo) na podestach w kuchni.
blender -b -P scena_duet.py -- <still|anim>
"""
import bpy, math, sys, os
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
from mathutils import Vector, Quaternion
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'still'

bpy.ops.wm.read_factory_settings(use_empty=True)
import importlib, kulki, rekawica
from kulki import srgb, mat, empty

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.fps = 30
sc.view_settings.view_transform = 'Standard'
sc.view_settings.exposure = -1.3
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = 96

X = 1.45
gpt = kulki.zbuduj_kule('gpt', (-X, 0, 0))
cla = kulki.zbuduj_kule('claude', (X, 0, 0))

# ---------- scena
wood = mat('drewno', srgb('6B3A1E'), rough=0.4, coat=0.35)
_N, _L = wood.node_tree.nodes, wood.node_tree.links
_wv = _N.new('ShaderNodeTexWave'); _wv.inputs['Scale'].default_value = 2.0; _wv.inputs['Distortion'].default_value = 6; _wv.inputs['Detail'].default_value = 4
_cr = _N.new('ShaderNodeValToRGB'); _cr.color_ramp.elements[0].color = (*srgb('5E321A'), 1); _cr.color_ramp.elements[1].color = (*srgb('7A4628'), 1)
_L.new(_wv.outputs['Fac'], _cr.inputs['Fac']); _L.new(_cr.outputs['Color'], _N['Principled BSDF'].inputs['Base Color'])
for x in (-X, X):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, -2.6)); pod = bpy.context.object; pod.scale = (2.2, 1.8, 3.2)
    pod.modifiers.new('bev', 'BEVEL').width = 0.05; pod.data.materials.append(wood)

bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 9, 0.6), rotation=(math.radians(90), 0, 0))
bgp = bpy.context.object; bgp.scale = (19.0, 19.0 * 941 / 1624, 1)
bm_ = bpy.data.materials.new('tlo'); bm_.use_nodes = True; Nb = bm_.node_tree.nodes; Lb = bm_.node_tree.links
Nb.remove(Nb['Principled BSDF']); em = Nb.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.6
ti = Nb.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(os.path.join(DIR, 'tlo-duet-blur.png'))
Lb.new(ti.outputs['Color'], em.inputs['Color']); Lb.new(em.outputs[0], Nb['Material Output'].inputs['Surface'])
bgp.data.materials.append(bm_)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (*srgb('4A3020'), 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5


def light(name, loc, power, col, size, target=(0, 0, 0), glossy=True):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = col; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    o.visible_glossy = glossy


for x in (-X, X):
    light(f'key{x}', (x - 2.8, -5, 3.2), 900, (1.0, 0.8, 0.6), 1.2, target=(x, 0, 0))
    light(f'rim_l{x}', (x - 3.0, 2.2, 1.2), 7000, (1.0, 0.5, 0.18), 2.0, target=(x, 0, 0))
light('fill', (0, -5, 0), 300, (1.0, 0.88, 0.75), 6, glossy=False)
light('rim_r', (5.5, 2.5, 2.0), 3000, (1.0, 0.7, 0.4), 1.5, target=(X, 0, 0))

cd = bpy.data.cameras.new('cam'); cd.lens = 42
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -9.2, 0.2); cam.rotation_euler = (math.radians(89.5), 0, 0)
cd.dof.use_dof = True; cd.dof.focus_distance = 8.6; cd.dof.aperture_fstop = 2.2


# ---------- animacja
def key(o, attr, f, val):
    setattr(o, attr, val); o.keyframe_insert(attr, frame=f)


def brwi(k, f, kat_l, kat_p, z=0.0):
    """kąty brwi (stopnie; + = wewnętrzny koniec w górę = zmartwienie)."""
    for b, s, kat in zip(k['brows'], (-1, 1), (kat_l, kat_p)):
        if '_q0' not in b: b['_q0'] = list(b.rotation_quaternion)
        q0 = Quaternion(b['_q0'])
        b.rotation_quaternion = q0 @ Quaternion((0, 0, 1), math.radians(-kat * s))
        b.keyframe_insert('rotation_quaternion', frame=f)


def mrug(k, f):
    for e in k['eyes']:
        e0 = k.get('E0', kulki.E0)
        key(e, 'scale', f, e0); s = e0.copy(); s.y = 0.012
        key(e, 'scale', f + 3, s); key(e, 'scale', f + 6, e0)


def ladowanie(k, f0, x):
    r = k['rig']
    key(r, 'location', f0, (x, 0, 4)); key(r, 'location', f0 + 12, (x, 0, 0.12)); key(r, 'location', f0 + 15, (x, 0, -0.2))
    key(r, 'location', f0 + 21, (x, 0, 0.04)); key(r, 'location', f0 + 26, (x, 0, 0))
    key(r, 'scale', f0 + 12, (0.92, 0.92, 1.12)); key(r, 'scale', f0 + 15, (1.16, 1.16, 0.8)); key(r, 'scale', f0 + 21, (0.97, 0.97, 1.04)); key(r, 'scale', f0 + 26, (1, 1, 1))


if MODE == 'still':
    sc.frame_start = sc.frame_end = 1
    gpt['head'].rotation_euler = (0, 0, math.radians(-18))
    cla['head'].rotation_euler = (0, 0, math.radians(15))
    brwi(gpt, 1, -8, 22)                     # jedna brew uniesiona: wykład
    brwi(cla, 1, 30, 30)                     # Claude zmartwiony
    h = gpt['hands'][1]; h.location = (1.12, -0.45, 0.3); h.rotation_euler = (math.radians(-80), 0, math.radians(-20))
    rekawica.wskazuje(gpt['gloves'][1])
else:
    sc.frame_start, sc.frame_end = 1, 180
    ladowanie(gpt, 1, -X); ladowanie(cla, 8, X)
    for k in (gpt, cla): brwi(k, 1, 0, 0)
    mrug(cla, 34); mrug(gpt, 52)
    # GPT zaczyna wykład: obrót do Claude'a, brew w górę, palec w górę
    key(gpt['head'], 'rotation_euler', 40, (0, 0, 0)); key(gpt['head'], 'rotation_euler', 50, (0, 0, math.radians(-18)))
    brwi(gpt, 44, 0, 0); brwi(gpt, 52, -8, 22)
    h, g = gpt['hands'][1], gpt['gloves'][1]
    key(h, 'location', 44, h.location.copy()); key(h, 'rotation_euler', 44, h.rotation_euler.copy())
    rekawica.poza(g, 1.0, 0.0, frame=44)
    key(h, 'location', 56, (1.12, -0.45, 0.3)); key(h, 'rotation_euler', 56, (math.radians(-80), 0, math.radians(-20)))
    rekawica.wskazuje(g, frame=56)
    for i, f in enumerate(range(62, 122, 10)):          # machanie palcem
        key(h, 'rotation_euler', f, (math.radians(-80), math.radians(14 if i % 2 else -14), math.radians(-20)))
    for i, f in enumerate(range(60, 125, 8)):           # GPT podskakuje przy mówieniu
        key(gpt['rig'], 'location', f, (-X, 0, 0.06 if i % 2 else 0))
    # Claude: obrót do GPT, coraz bardziej zmartwiony, na koniec dłonie do buzi
    key(cla['head'], 'rotation_euler', 46, (0, 0, 0)); key(cla['head'], 'rotation_euler', 58, (0, 0, math.radians(15)))
    brwi(cla, 60, 0, 0); brwi(cla, 70, 30, 30)
    for e in cla['eyes']:
        key(e, 'scale', 70, kulki.E0); key(e, 'scale', 78, (kulki.E0.x * 1.08, kulki.E0.y * 1.12, 0.1))
    for hh, gg, s in zip(cla['hands'], cla['gloves'], (-1, 1)):
        key(hh, 'location', 120, hh.location.copy()); key(hh, 'rotation_euler', 120, hh.rotation_euler.copy())
        rekawica.poza(gg, 1.0, 0.0, frame=120)
        key(hh, 'location', 132, (0.4 * s, -1.0, -0.42)); key(hh, 'rotation_euler', 132, (0, math.radians(-15 * s), math.radians(-70 * s)))
        rekawica.poza(gg, 0.45, 15, frame=132)
    mrug(cla, 150)
    # GPT: na koniec dłoń w dół, wzruszenie
    key(h, 'location', 130, (1.12, -0.45, 0.3)); key(h, 'location', 145, (1.0, -0.45, -0.52))
    key(h, 'rotation_euler', 145, (0, 0, math.radians(-25))); rekawica.wskazuje(g, frame=130); rekawica.poza(g, 1.0, 0.0, frame=145)
    key(gpt['head'], 'rotation_euler', 150, (0, 0, math.radians(-18))); key(gpt['head'], 'rotation_euler', 162, (0, 0, math.radians(-5)))
    mrug(gpt, 160)

sub = 'duet-klatki' if MODE == 'anim' else 'duet-still'
sc.render.filepath = os.path.join(DIR, sub, 'f'); sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(animation=True)
