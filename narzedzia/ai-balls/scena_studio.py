"""Studio + jury 5 kul. blender -b -P scena_studio.py -- <still|anim> [plik.png]"""
import bpy, math, sys, os
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
from mathutils import Vector, Quaternion
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'still'
OUT = ARGS[1] if len(ARGS) > 1 else os.path.join(DIR, 'studio.png')

bpy.ops.wm.read_factory_settings(use_empty=True)
import kulki, rekawica, studio

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.fps = 30
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -1.3
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = int(os.environ.get('PROBKI', '64'))

S = studio.zbuduj_studio()
KOLEJ = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
SOLO = os.environ.get('SOLO')
kule = {}
for i, n in enumerate(KOLEJ):
    if SOLO and n != SOLO: continue
    x = 0 if SOLO else (i - 2) * studio.DX
    kule[n] = kulki.zbuduj_kule(n, (x, 0, 0))
    kule[n]['head'].rotation_euler = (0, 0, math.radians(-x * 4))

def key(o, attr, f, val):
    setattr(o, attr, val); o.keyframe_insert(attr, frame=f)


def brwi(k, f, kat_l, kat_p):
    for b_, s_, kat in zip(k['brows'], (-1, 1), (kat_l, kat_p)):
        if '_q0' not in b_: b_['_q0'] = list(b_.rotation_quaternion)
        b_.rotation_quaternion = Quaternion(b_['_q0']) @ Quaternion((0, 0, 1), math.radians(-kat * s_))
        b_.keyframe_insert('rotation_quaternion', frame=f)


def mrug(k, f):
    for e in k['eyes']:
        e0 = k.get('E0', kulki.E0)
        key(e, 'scale', f, e0); s_ = e0.copy(); s_.y = 0.012
        key(e, 'scale', f + 3, s_); key(e, 'scale', f + 6, e0)


def obrot(k, f, kat):
    key(k['head'], 'rotation_euler', f, (0, 0, math.radians(kat)))


def ladowanie(k, f0):
    r = k['rig']; x = r.location.x
    key(r, 'location', 1, (x, 0, 9)); key(r, 'location', f0, (x, 0, 9))
    key(r, 'location', f0 + 12, (x, 0, 0.12)); key(r, 'location', f0 + 15, (x, 0, -0.2))
    key(r, 'location', f0 + 21, (x, 0, 0.04)); key(r, 'location', f0 + 26, (x, 0, 0))
    key(r, 'scale', f0, (1, 1, 1)); key(r, 'scale', f0 + 12, (0.92, 0.92, 1.12)); key(r, 'scale', f0 + 15, (1.16, 1.16, 0.8))
    key(r, 'scale', f0 + 21, (0.97, 0.97, 1.04)); key(r, 'scale', f0 + 26, (1, 1, 1))


def podskok(k, f, h=0.35):
    r = k['rig']; x = r.location.x
    key(r, 'location', f, (x, 0, 0)); key(r, 'location', f + 5, (x, 0, h)); key(r, 'location', f + 10, (x, 0, 0))
    key(r, 'scale', f, (1, 1, 1)); key(r, 'scale', f + 2, (1.08, 1.08, 0.9)); key(r, 'scale', f + 5, (0.95, 0.95, 1.08)); key(r, 'scale', f + 10, (1, 1, 1))


if MODE == 'still':
    if SOLO:
        S['cam'].location = (0, -11.5, 1.9); S['cam'].rotation_euler = (math.radians(85), 0, 0); S['cd'].lens = 32; S['cd'].dof.focus_distance = 11.4
    if os.environ.get('SZEROKO'):
        S['cam'].location = (0, -19.0, 2.2); S['cam'].rotation_euler = (math.radians(86), 0, 0); S['cd'].lens = 30; S['cd'].dof.use_dof = False
    if os.environ.get('TWARZE'):
        S['cam'].location = (0, -11.2, 0.55); S['cam'].rotation_euler = (math.radians(89), 0, 0)
        S['cd'].lens = 30; S['cd'].dof.focus_distance = 11.1; S['cd'].dof.aperture_fstop = 5.6
    sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
elif MODE == 'powerup':
    # 10 s: Basal się złości -> skrzydła husarskie; GPT -> orzeł; Kimi -> smok. Kamera podjeżdża do każdego.
    sc.frame_start, sc.frame_end = 1, 300
    G, P, B, C, K = (kule[n] for n in KOLEJ)
    cam = S['cam']
    for k in (G, P, B, C, K): brwi(k, 1, 0, 0)

    def pop(k, f_on, f_off):
        r = k['powerup']; z = (0.001, 0.001, 0.001)
        key(r, 'scale', f_on - 1, z); key(r, 'scale', f_on + 6, (1.25, 1.25, 1.25)); key(r, 'scale', f_on + 11, (0.92, 0.92, 0.92)); key(r, 'scale', f_on + 15, (1, 1, 1))
        key(r, 'scale', f_off, (1, 1, 1)); key(r, 'scale', f_off + 6, z)
        x = k['rig'].location.x
        key(k['rig'], 'scale', f_on - 6, (1, 1, 1)); key(k['rig'], 'scale', f_on - 1, (1.12, 1.12, 0.85)); key(k['rig'], 'scale', f_on + 4, (0.92, 0.92, 1.12)); key(k['rig'], 'scale', f_on + 10, (1, 1, 1))
        key(k['rig'], 'location', f_on - 1, (x, 0, 0)); key(k['rig'], 'location', f_on + 4, (x, 0, 0.35)); key(k['rig'], 'location', f_on + 10, (x, 0, 0))

    def jazda(f0, f1, x):
        key(cam, 'location', f0, cam.location.copy()); key(cam, 'location', f1, (x * 0.85, -10.5, 2.1))

    key(cam, 'location', 1, (0, -14.0, 2.4))
    # Basal
    jazda(10, 30, B['rig'].location.x); brwi(B, 25, 0, 0); brwi(B, 35, -30, -30)
    for e in B['eyes']: key(e, 'scale', 30, B['E0']); key(e, 'scale', 38, (B['E0'].x, B['E0'].y * 0.6, 0.1))
    pop(B, 45, 115)
    for k, kat in ((G, 22), (P, 20), (C, -20), (K, -24)): obrot(k, 40, -k['rig'].location.x * 4); obrot(k, 50, kat)
    # GPT
    jazda(110, 135, P['rig'].location.x); brwi(P, 130, 0, 0); brwi(P, 140, -20, -20)
    pop(P, 150, 205)
    for k in (G, B, C, K): obrot(k, 145, 18 if k['rig'].location.x < P['rig'].location.x else -18)
    # Kimi
    jazda(200, 225, K['rig'].location.x); brwi(K, 220, 0, 0); brwi(K, 230, -25, -25)
    pop(K, 240, 292)
    for k in (G, P, B, C): obrot(k, 235, -24)
    for k in (G, P, B, C, K): mrug(k, 270 + KOLEJ.index(k['n']) * 3)
    sc.render.filepath = os.path.join(DIR, 'powerup-klatki', 'f'); sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
else:
    # 15 s: wejście jury, GPT wykłada, Claude się martwi, Basal pokazuje TAK, potem NIE, wszyscy patrzą na Basala
    sc.frame_start, sc.frame_end = 1, 450
    G, P, B, C, K = (kule[n] for n in KOLEJ)
    cam, cd = S['cam'], S['cd']
    key(cam, 'location', 1, (0, -18.0, 3.4)); key(cam, 'location', 120, (0, -14.0, 2.4))      # najazd na start
    key(cam, 'location', 330, (0, -14.0, 2.4)); key(cam, 'location', 360, (0.0, -10.5, 2.0))   # zbliżenie na Basala
    key(cam, 'location', 420, (0.0, -10.5, 2.0)); key(cam, 'location', 450, (0, -14.0, 2.4))
    for i, k in enumerate((G, P, B, C, K)):
        ladowanie(k, 10 + i * 14)
        brwi(k, 1, 0, 0)
        obrot(k, 1, -k['rig'].location.x * 4)
    mrug(C, 120); mrug(G, 130); mrug(K, 150)
    # Gemini: zerka w telefon i z powrotem
    obrot(G, 110, 9); obrot(G, 125, 30); obrot(G, 175, 30); obrot(G, 190, 9)
    # Kimi: kiwa głową w rytm (słucha muzyki)
    for i, f in enumerate(range(100, 330, 12)):
        key(K['head'], 'rotation_euler', f, (math.radians(7 if i % 2 else -3), 0, math.radians(-19)))
    # GPT: odwraca się do Claude'a? nie, do widza, palec w górę i wykład
    h, g = P['hands'][1], P['gloves'][1]
    key(h, 'location', 120, h.location.copy()); key(h, 'rotation_euler', 120, h.rotation_euler.copy()); rekawica.poza(g, 1.0, 0.0, frame=120)
    key(h, 'location', 132, (1.12, -0.45, 0.3)); key(h, 'rotation_euler', 132, (math.radians(-80), 0, math.radians(-20))); rekawica.wskazuje(g, frame=132)
    for i, f in enumerate(range(140, 240, 10)):
        key(h, 'rotation_euler', f, (math.radians(-80), math.radians(14 if i % 2 else -14), math.radians(-20)))
        key(P['rig'], 'location', f, (P['rig'].location.x, 0, 0.06 if i % 2 else 0))
    brwi(P, 125, 0, 0); brwi(P, 135, -8, 22)
    key(h, 'location', 245, (1.12, -0.45, 0.3)); key(h, 'location', 258, (1.0, -0.45, -0.52))
    key(h, 'rotation_euler', 258, (0, 0, math.radians(-25))); rekawica.wskazuje(g, frame=245); rekawica.poza(g, 1.0, 0.0, frame=258)
    # Claude: patrzy na GPT, coraz bardziej zmartwiony
    obrot(C, 150, -9); obrot(C, 165, 25); brwi(C, 165, 0, 0); brwi(C, 180, 30, 30)
    for e in C['eyes']:
        key(e, 'scale', 180, kulki.E0); key(e, 'scale', 190, (C['E0'].x * 1.1, C['E0'].y * 1.14, 0.1))
    # Basal: na początku zły, potem TAK (lewa ręka w górę), wszyscy patrzą, potem NIE
    brwi(B, 1, 0, 0); brwi(B, 100, -28, -28)
    ht, hn = B['hands']
    t0, n0 = ht.location.copy(), hn.location.copy()
    key(ht, 'location', 260, t0); key(ht, 'location', 272, t0 + Vector((-0.1, -0.15, 0.9))); key(ht, 'location', 300, t0 + Vector((-0.1, -0.15, 0.9))); key(ht, 'location', 312, t0)
    podskok(B, 266, 0.25)
    for k, kat in ((G, 20), (P, 18), (C, -18), (K, -22)):
        obrot(k, 268, kat)
    brwi(P, 270, 25, -10)          # GPT zdziwiony
    key(hn, 'location', 330, n0); key(hn, 'location', 342, n0 + Vector((0.1, -0.15, 0.9))); key(hn, 'location', 400, n0 + Vector((0.1, -0.15, 0.9))); key(hn, 'location', 412, n0)
    podskok(B, 336, 0.25); mrug(B, 380)
    brwi(C, 340, 30, 30); brwi(C, 350, 40, 40)
    for e in C['eyes']: key(e, 'scale', 345, (C['E0'].x * 1.1, C['E0'].y * 1.14, 0.1)); key(e, 'scale', 355, (C['E0'].x * 1.25, C['E0'].y * 1.3, 0.1))
    mrug(G, 400); mrug(P, 410)
    sc.render.filepath = os.path.join(DIR, 'studio-klatki', 'f'); sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
