"""Test: jury 5 kul za jednym stołem, szeroki kadr (czy logo nie jest za małe).
LOGO_DUZE=1 -> logo na całą kulę.  blender -b -P scena_jury.py -- <plik_wyjsciowy.png>
"""
import bpy, math, sys, os
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = ARGS[0] if ARGS else os.path.join(DIR, 'jury.png')

bpy.ops.wm.read_factory_settings(use_empty=True)
import kulki, rekawica
from kulki import srgb, mat

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -1.3
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = 64

KOLEJ = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
DX = 2.35
kule = {}
for i, n in enumerate(KOLEJ):
    x = (i - 2) * DX
    k = kulki.zbuduj_kule(n, (x, 0, 0)); kule[n] = k
    k['head'].rotation_euler = (0, 0, math.radians(-x * 4))      # lekko do środka / do kamery

# miny: GPT znudzony wykładowca, Claude zmartwiony, Basal zły, Gemini i Kimi zaciekawieni
def brwi(k, kat_l, kat_p):
    from mathutils import Quaternion
    for b, s, kat in zip(k['brows'], (-1, 1), (kat_l, kat_p)):
        b.rotation_quaternion = b.rotation_quaternion @ Quaternion((0, 0, 1), math.radians(-kat * s))
brwi(kule['gpt'], -8, 22); brwi(kule['claude'], 30, 30); brwi(kule['basal'], -28, -28); brwi(kule['gemini'], 12, 12); brwi(kule['kimi'], 0, 18)
h = kule['gpt']['hands'][1]; h.location = (1.12, -0.45, 0.3); h.rotation_euler = (math.radians(-80), 0, math.radians(-20))
rekawica.wskazuje(kule['gpt']['gloves'][1])

# stół jury
wood = mat('drewno', srgb('6B3A1E'), rough=0.4, coat=0.35)
_N, _L = wood.node_tree.nodes, wood.node_tree.links
_wv = _N.new('ShaderNodeTexWave'); _wv.inputs['Scale'].default_value = 2.0; _wv.inputs['Distortion'].default_value = 6; _wv.inputs['Detail'].default_value = 4
_cr = _N.new('ShaderNodeValToRGB'); _cr.color_ramp.elements[0].color = (*srgb('5E321A'), 1); _cr.color_ramp.elements[1].color = (*srgb('7A4628'), 1)
_L.new(_wv.outputs['Fac'], _cr.inputs['Fac']); _L.new(_cr.outputs['Color'], _N['Principled BSDF'].inputs['Base Color'])
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -2.6)); st = bpy.context.object; st.scale = (13.5, 2.2, 3.2)
st.modifiers.new('bev', 'BEVEL').width = 0.05; st.data.materials.append(wood)

bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 11, 0.8), rotation=(math.radians(90), 0, 0))
bgp = bpy.context.object; bgp.scale = (30.0, 30.0 * 941 / 1624, 1)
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


for i in range(5):
    x = (i - 2) * DX
    light(f'key{i}', (x - 2.5, -5, 3.2), 800, (1.0, 0.82, 0.62), 1.2, target=(x, 0, 0))
    light(f'rim{i}', (x - 2.6, 2.2, 1.2), 5000, (1.0, 0.5, 0.18), 2.0, target=(x, 0, 0))
light('fill', (0, -7, 0), 700, (1.0, 0.9, 0.8), 10, glossy=False)

cd = bpy.data.cameras.new('cam'); cd.lens = 35
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -15.5, 1.2); cam.rotation_euler = (math.radians(86.5), 0, 0)
cd.dof.use_dof = True; cd.dof.focus_distance = 15.0; cd.dof.aperture_fstop = 2.8

if os.environ.get('BLISKO'):   # zbliżenie na jedną kulę: BLISKO=gemini
    i = KOLEJ.index(os.environ['BLISKO']); x = (i - 2) * DX
    cam.location = (x - 0.6, -5.2, 0.4); cam.rotation_euler = (math.radians(88), 0, math.radians(-4)); cd.lens = 50; cd.dof.focus_distance = 4.6
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
