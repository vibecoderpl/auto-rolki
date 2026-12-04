"""Filmy testowe AI-balls (bez głosu i muzyki). Render klatek + plik z pozycjami kul na ekranie dla nakładek.
blender -b -P film.py -- <nazwa>     nazwy: runda | short | japonia
Wynik: filmy/<nazwa>/klatki/f####.png i filmy/<nazwa>/pozycje.json; tekst nakłada nakladki.py.
"""
import bpy, math, sys, os, json
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
NAZWA = ARGS[0] if ARGS else 'runda'
TYLKO = ARGS[1] if len(ARGS) > 1 else None          # 'pozycje' = bez renderu (szybki test)

bpy.ops.wm.read_factory_settings(use_empty=True)
import kulki, rekawica, lokacje

sc = bpy.context.scene
sc.render.fps = 30
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -1.0
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = int(os.environ.get('PROBKI', '24'))
try: sc.eevee.shadow_pool_size = '1024'
except Exception: pass

# ---------------- pomocnicze
def key(o, attr, f, val):
    setattr(o, attr, val); o.keyframe_insert(attr, frame=f)


def brwi(k, f, kat_l, kat_p=None):
    kat_p = kat_l if kat_p is None else kat_p
    for b_, s_, kat in zip(k['brows'], (-1, 1), (kat_l, kat_p)):
        if '_q0' not in b_: b_['_q0'] = list(b_.rotation_quaternion)
        b_.rotation_quaternion = Quaternion(b_['_q0']) @ Quaternion((0, 0, 1), math.radians(-kat * s_))
        b_.keyframe_insert('rotation_quaternion', frame=f)


def oczy(k, f, sx=1.0, sy=1.0):
    e0 = k['E0']
    for e in k['eyes']: key(e, 'scale', f, (e0.x * sx, e0.y * sy, e0.z))


def mrug(k, f):
    e0 = k['E0']
    for e in k['eyes']:
        key(e, 'scale', f, e0); s_ = e0.copy(); s_.y = 0.012
        key(e, 'scale', f + 3, s_); key(e, 'scale', f + 6, e0)


def obrot(k, f, kat, pochyl=0.0):
    key(k['head'], 'rotation_euler', f, (math.radians(pochyl), 0, math.radians(kat)))


def X(k): return k['rig'].location.x
def Y(k): return k['rig'].location.y


def ladowanie(k, f0, wys=9.0):
    r = k['rig']; x, y = X(k), Y(k)
    key(r, 'location', 1, (x, y, wys)); key(r, 'location', f0, (x, y, wys))
    key(r, 'location', f0 + 12, (x, y, 0.12)); key(r, 'location', f0 + 15, (x, y, -0.2))
    key(r, 'location', f0 + 21, (x, y, 0.04)); key(r, 'location', f0 + 26, (x, y, 0))
    key(r, 'scale', f0, (1, 1, 1)); key(r, 'scale', f0 + 12, (0.92, 0.92, 1.12)); key(r, 'scale', f0 + 15, (1.16, 1.16, 0.8))
    key(r, 'scale', f0 + 21, (0.97, 0.97, 1.04)); key(r, 'scale', f0 + 26, (1, 1, 1))


def podskok(k, f, h=0.35):
    r = k['rig']; x, y = X(k), Y(k)
    key(r, 'location', f, (x, y, 0)); key(r, 'location', f + 5, (x, y, h)); key(r, 'location', f + 10, (x, y, 0))
    key(r, 'scale', f, (1, 1, 1)); key(r, 'scale', f + 2, (1.08, 1.08, 0.9)); key(r, 'scale', f + 5, (0.95, 0.95, 1.08)); key(r, 'scale', f + 10, (1, 1, 1))


def mowi(k, f0, f1, co=7):
    """Gadanie bez ust: lekkie podrygi i przechylenia w rytmie."""
    r = k['rig']; x, y = X(k), Y(k)
    for i, f in enumerate(range(f0, f1, co)):
        key(r, 'location', f, (x, y, 0.07 if i % 2 else 0.0))
        key(r, 'scale', f, (1.03, 1.03, 0.97) if i % 2 else (1, 1, 1))
    key(r, 'location', f1, (x, y, 0)); key(r, 'scale', f1, (1, 1, 1))


def drzy(k, f0, f1, a=0.05):
    r = k['rig']; x, y = X(k), Y(k)
    for i, f in enumerate(range(f0, f1, 2)):
        key(r, 'location', f, (x + (a if i % 2 else -a), y, 0))
    key(r, 'location', f1, (x, y, 0))


def reka(k, i, f, loc, rot):
    h = k['hands'][i]; key(h, 'location', f, loc); key(h, 'rotation_euler', f, rot)


def reka_start(k, i, f):
    h = k['hands'][i]; key(h, 'location', f, h.location.copy()); key(h, 'rotation_euler', f, h.rotation_euler.copy())


def palec_gora(k, f0, f1, macha=True):
    """Ręka po prawej (od widza) w górę z palcem wskazującym, machanie, powrót."""
    h, g = k['hands'][1], k['gloves'][1]
    l0, r0 = h.location.copy(), h.rotation_euler.copy()
    key(h, 'location', f0, l0); key(h, 'rotation_euler', f0, r0); rekawica.poza(g, 1.0, 0.0, frame=f0)
    key(h, 'location', f0 + 10, (1.12, -0.45, 0.3)); key(h, 'rotation_euler', f0 + 10, (math.radians(-80), 0, math.radians(-20))); rekawica.wskazuje(g, frame=f0 + 10)
    if macha:
        for i, f in enumerate(range(f0 + 16, f1 - 10, 9)):
            key(h, 'rotation_euler', f, (math.radians(-80), math.radians(14 if i % 2 else -14), math.radians(-20)))
    key(h, 'location', f1 - 10, (1.12, -0.45, 0.3)); key(h, 'rotation_euler', f1 - 10, (math.radians(-80), 0, math.radians(-20))); rekawica.wskazuje(g, frame=f1 - 10)
    key(h, 'location', f1, l0); key(h, 'rotation_euler', f1, r0); rekawica.poza(g, 1.0, 0.0, frame=f1)


def tabliczka(k, ktora, f0, f1, wys=0.95):
    """Basal podnosi tabliczkę: 0 = TAK (lewa od widza), 1 = NIE (prawa)."""
    h = k['hands'][ktora]; l0 = h.location.copy(); up = l0 + Vector((0.1 * (1 if ktora else -1), -0.2, wys))
    key(h, 'location', f0, l0); key(h, 'location', f0 + 6, up + Vector((0, 0, 0.12))); key(h, 'location', f0 + 10, up)
    key(h, 'location', f1, up); key(h, 'location', f1 + 8, l0)
    st = [c for c in h.children_recursive if c.name.startswith('tabliczka_')][0]   # odwraca tabliczkę napisem do widza
    z0 = st.get('z0', 0.0); R = lambda z: (0, 0, z + z0)
    key(st, 'rotation_euler', f0, R(math.pi)); key(st, 'rotation_euler', f0 + 3, R(math.pi))
    key(st, 'rotation_euler', f0 + 10, R(-0.25)); key(st, 'rotation_euler', f0 + 14, R(0.08)); key(st, 'rotation_euler', f0 + 17, R(0))
    key(st, 'rotation_euler', f1, R(0)); key(st, 'rotation_euler', f1 + 8, R(math.pi))


def dlonie_do_buzi(k, f0, f1):
    for hh, gg, s in zip(k['hands'], k['gloves'], (-1, 1)):
        key(hh, 'location', f0, hh.location.copy()); key(hh, 'rotation_euler', f0, hh.rotation_euler.copy()); rekawica.poza(gg, 1.0, 0.0, frame=f0)
        key(hh, 'location', f0 + 10, (0.4 * s, -1.0, -0.42)); key(hh, 'rotation_euler', f0 + 10, (0, math.radians(-15 * s), math.radians(-70 * s)))
        rekawica.poza(gg, 0.45, 15, frame=f0 + 10)
        if f1:
            key(hh, 'location', f1, (0.4 * s, -1.0, -0.42)); key(hh, 'rotation_euler', f1, (0, math.radians(-15 * s), math.radians(-70 * s)))
            rekawica.poza(gg, 0.45, 15, frame=f1)


def kamera(cam, f, loc, cel):
    cam.location = loc; cam.keyframe_insert('location', frame=f)
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (Vector(cel) - Vector(loc)).to_track_quat('-Z', 'Y'); cam.keyframe_insert('rotation_quaternion', frame=f)


def zbuduj(lok, kto, n_kul=None, dx=None):
    if lok == 'studio':   # bar z lampionem (studio.py): stół jury, kule co DX na stole (z=0)
        import studio
        L = studio.zbuduj_studio(); n = n_kul or len(kto)
        L.update(miejsca=[(i - (n - 1) / 2) * studio.DX for i in range(n)], y=0.0)
    else:
        L = lokacje.kuchnia(n_kul or len(kto), dx) if lok == 'kuchnia' else lokacje.japonia(n_kul or len(kto))
    kule = {}
    for n, x in zip(kto, L['miejsca']):
        kule[n] = kulki.zbuduj_kule(n, (x, L['y'], 0))
    return L, kule


# ---------------- scenariusze (klatki przy 30 fps)
def runda():
    """30 s, 16:9: Runda „Pierogi czy sushi?” przy stole babci. GPT wykłada, Claude się asekuruje, Gemini i Kimi głosują,
    wynik 1:3, wszyscy patrzą na Basala, który podnosi NIE."""
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.frame_start, sc.frame_end = 1, 900
    kto = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
    L, K = zbuduj('kuchnia', kto)
    G, P, B, C, Ki = (K[n] for n in kto)
    cam = L['cam']; y = L['y']
    kamera(cam, 1, (0, -17.0, 4.2), (0, y + 1, 0.6)); kamera(cam, 75, (0, -13.0, 2.6), (0, y + 1.6, 0.4))
    for i, k in enumerate((G, P, B, C, Ki)):
        ladowanie(k, 45 + i * 8); brwi(k, 1, 0); obrot(k, 1, -X(k) * 4)
    # GPT wykład 120–300
    kamera(cam, 110, (0, -13.0, 2.6), (0, y + 1.6, 0.4)); kamera(cam, 135, (X(P) * 0.7, -9.6, 1.6), (X(P) * 0.9, y, 0.5))
    obrot(P, 115, -X(P) * 4); obrot(P, 125, 0); brwi(P, 120, 0); brwi(P, 130, -8, 22)
    palec_gora(P, 125, 290); mowi(P, 130, 285)
    obrot(G, 150, -X(G) * 4); obrot(G, 165, 25); obrot(G, 260, 25); obrot(G, 275, 10)        # Gemini zerka w telefon
    for i, f in enumerate(range(140, 300, 12)):                                              # Kimi kiwa się do muzyki
        key(Ki['head'], 'rotation_euler', f, (math.radians(7 if i % 2 else -3), 0, math.radians(-X(Ki) * 4)))
    mrug(B, 200); brwi(B, 1, 0); brwi(B, 180, -26)
    # Claude 300–420
    kamera(cam, 295, (X(P) * 0.7, -9.6, 1.6), (X(P) * 0.9, y, 0.5)); kamera(cam, 320, (X(C) * 0.7, -9.6, 1.6), (X(C) * 0.9, y, 0.5))
    obrot(C, 300, -X(C) * 4); obrot(C, 315, 8); brwi(C, 310, 0); brwi(C, 325, 30); oczy(C, 325, 1.0, 1.0); oczy(C, 335, 1.08, 1.12)
    mowi(C, 330, 415, co=9); drzy(C, 380, 400, 0.03)
    # Gemini i Kimi krótko 420–520
    kamera(cam, 415, (X(C) * 0.7, -9.6, 1.6), (X(C) * 0.9, y, 0.5)); kamera(cam, 440, (0, -13.0, 2.6), (0, y + 1.6, 0.4))
    obrot(G, 430, 10); brwi(G, 430, 0); brwi(G, 440, 12); mowi(G, 440, 480); podskok(Ki, 485, 0.3); mowi(Ki, 490, 520, co=6)
    # głosowanie + tablica 520–610 (nakładki), wszyscy się kiwają
    for k in (G, P, C, Ki): podskok(k, 540 + 6 * kto.index(k['n']), 0.2)
    # wszyscy patrzą na Basala 620, najazd, NIE 650–780
    for k in (G, P, C, Ki): obrot(k, 615, -X(k) * 4); obrot(k, 630, 22 if X(k) < 0 else -22)
    kamera(cam, 620, (0, -13.0, 2.6), (0, y + 1.6, 0.4)); kamera(cam, 660, (0.0, -8.0, 1.1), (0, y, 0.5))
    brwi(B, 640, -26); brwi(B, 655, -34); oczy(B, 640); oczy(B, 655, 1.0, 0.75)
    tabliczka(B, 1, 668, 780); podskok(B, 668, 0.3)
    drzy(B, 700, 730, 0.04)
    # reakcje 780–900: Claude zakrywa buzię, GPT zdziwiony, oddalenie kamery
    kamera(cam, 785, (0.0, -8.0, 1.1), (0, y, 0.5)); kamera(cam, 830, (0, -13.0, 2.6), (0, y + 1.6, 0.4))
    dlonie_do_buzi(C, 790, 900); brwi(C, 790, 40); brwi(P, 790, 25, -10); oczy(P, 795, 1.1, 1.15)
    tabliczka(B, 1, 840, 895, wys=1.05); podskok(B, 840, 0.3)
    for k in (G, P, C, Ki, B): mrug(k, 860 + 4 * kto.index(k['n']))
    return K


def short():
    """~27 s, 9:16: GPT kontra Basal. Trzy pytania, GPT ściana tekstu, Basal jedna tabliczka. Pętla: koniec = początek."""
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.frame_start, sc.frame_end = 1, 810
    kto = ['gpt', 'basal']
    L, K = zbuduj('kuchnia', kto)
    P, B = K['gpt'], K['basal']
    cam = L['cam']; y = L['y']
    L['cd'].lens = 22
    pozycja = ((0, y - 8.6, 0.9), (0, y, 0.75))
    kamera(cam, 1, *pozycja)
    for k in (P, B): brwi(k, 1, 0); obrot(k, 1, -X(k) * 6)
    brwi(B, 1, -20)
    # 3 pytania po 270 klatek: 0–90 pytanie (nakładka), 90–200 GPT, 200–260 Basal
    for q in range(3):
        f = 1 + q * 270
        obrot(P, f + 80, -X(P) * 6); obrot(P, f + 95, 12)                 # GPT do Basala
        brwi(P, f + 90, 0); brwi(P, f + 100, -8, 22)
        palec_gora(P, f + 95, f + 200); mowi(P, f + 100, f + 195, co=6)
        kamera(cam, f + 90, *pozycja); kamera(cam, f + 105, (X(P) * 0.55, y - 6.6, 0.8), (X(P) * 0.6, y, 0.7))
        obrot(B, f + 95, -X(B) * 6); obrot(B, f + 150, -20); obrot(B, f + 200, -X(B) * 6)   # Basal patrzy na GPT, potem do widza
        kamera(cam, f + 195, (X(P) * 0.55, y - 6.6, 0.8), (X(P) * 0.6, y, 0.7)); kamera(cam, f + 210, (X(B) * 0.55, y - 6.6, 0.8), (X(B) * 0.6, y, 0.7))
        ktora = (0, 0, 1)[q]
        tabliczka(B, ktora, f + 212, f + 255); podskok(B, f + 212, 0.3)
        obrot(P, f + 215, 25); brwi(P, f + 220, 28, -12); oczy(P, f + 220, 1.1, 1.15); oczy(P, f + 250, 1, 1)
        kamera(cam, f + 255, (X(B) * 0.55, y - 6.6, 0.8), (X(B) * 0.6, y, 0.7)); kamera(cam, f + 269, *pozycja)
        obrot(P, f + 269, -X(P) * 6); brwi(P, f + 269, 0)
    mrug(B, 150); mrug(P, 430); mrug(B, 640)
    return K


def japonia():
    """30 s, 16:9: Polski Basal z GPT i Kimi przed japońską restauracją. Kimi zamawia, GPT czyta menu (ściana tekstu),
    Basal patrzy na surową rybę: NIE. Na koniec wyjmuje… tabliczkę TAK, gdy GPT pyta „pierogi?”."""
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.frame_start, sc.frame_end = 1, 900
    kto = ['gpt', 'kimi', 'basal']
    L, K = zbuduj('japonia', kto)
    P, Ki, B = (K[n] for n in kto)
    cam = L['cam']
    kamera(cam, 1, (0, -6.0, 9.0), (0, 4.0, 5.0)); kamera(cam, 90, (0, -11.0, 1.6), (0, 2.5, 1.6))   # zjazd z szyldu
    for i, k in enumerate((P, Ki, B)):
        ladowanie(k, 70 + i * 10); brwi(k, 1, 0); obrot(k, 1, 180 + 0)
        obrot(k, 70 + i * 10, 180); obrot(k, 100 + i * 10, 160 if i < 2 else 200)   # przodem do sklepu (tyłem do nas), lekki obrót
    # Kimi zamawia 130–250 (podskakuje pewnie)
    obrot(Ki, 130, 180); obrot(Ki, 140, -10); podskok(Ki, 145, 0.3); mowi(Ki, 150, 240, co=6)
    kamera(cam, 130, (0, -11.0, 1.6), (0, 2.5, 1.6)); kamera(cam, 150, (X(Ki) * 0.6, -8.0, 1.0), (X(Ki), 0, 0.6))
    obrot(P, 150, 170); obrot(B, 150, 190)
    # GPT czyta menu 250–420
    kamera(cam, 245, (X(Ki) * 0.6, -8.0, 1.0), (X(Ki), 0, 0.6)); kamera(cam, 265, (X(P) * 0.6, -8.0, 1.0), (X(P), 0, 0.6))
    obrot(P, 250, 170); obrot(P, 262, 15); brwi(P, 260, -8, 22); palec_gora(P, 262, 415); mowi(P, 268, 410, co=6)
    obrot(Ki, 300, 20); brwi(Ki, 320, 0, 20)
    # Basal i ryba 420–600: patrzy na ladę, brwi w dół, NIE, drży
    kamera(cam, 415, (X(P) * 0.6, -8.0, 1.0), (X(P), 0, 0.6)); kamera(cam, 440, (X(B) * 0.6, -7.6, 1.0), (X(B), 0, 0.7))
    obrot(B, 425, 190); obrot(B, 440, 180, -12); brwi(B, 440, 0); brwi(B, 470, -32); oczy(B, 470, 1, 0.75)   # patrzy na rybę
    obrot(B, 495, -8, 0); tabliczka(B, 1, 500, 600); podskok(B, 500, 0.3); drzy(B, 520, 545, 0.04)
    obrot(P, 505, 25); obrot(Ki, 505, 22); brwi(P, 505, 25, -10)
    # 600–780: GPT pyta „pierogi?” (nakładka), Basal TAK, radość, podskoki
    kamera(cam, 600, (X(B) * 0.6, -7.6, 1.0), (X(B), 0, 0.7)); kamera(cam, 630, (0, -11.0, 1.6), (0, 2.5, 1.6))
    mowi(P, 620, 680, co=7); brwi(B, 690, -32); brwi(B, 700, 10); oczy(B, 700, 1.1, 1.15)
    tabliczka(B, 0, 705, 860, wys=1.05)
    for f in (712, 732, 752): podskok(B, f, 0.45)
    mrug(Ki, 790); obrot(Ki, 790, 22); obrot(Ki, 810, -15); mowi(Ki, 815, 870, co=6)   # Kimi: „sushi zostaje dla mnie”
    mrug(P, 840)
    return K


def mowi_glos(k, f0, env, sila=1.0):
    """Mówienie z obwiedni głosu (czasy.json, 30 fps): podskok i spłaszczenie co 2 klatki."""
    r = k['rig']; x, y = X(k), Y(k)
    for i in range(0, len(env), 2):
        e = env[i] * sila
        key(r, 'location', f0 + i, (x, y, 0.09 * e)); key(r, 'scale', f0 + i, (1 + 0.04 * e, 1 + 0.04 * e, 1 - 0.05 * e))
    key(r, 'location', f0 + len(env) + 1, (x, y, 0)); key(r, 'scale', f0 + len(env) + 1, (1, 1, 1))


def s01():
    """Short 01, 24 s, 9:16: „Czy kebab to polskie danie narodowe?”. GPT nieoficjalnie TAK, Claude/Gemini/Kimi NIE,
    Basal NIE (98%), GPT: „Ale… z czosnkowym?”. Czasy z ai-balls/shorty/01-pierwszy/czasy.json."""
    C = json.load(open(os.path.join(DIR, '..', 'shorty', '01-pierwszy', 'czasy.json'), encoding='utf-8'))
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.frame_start, sc.frame_end = 1, 720
    kto = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
    L, K = zbuduj('kuchnia', kto, dx=2.55)
    G, P, B, Cl, Ki = (K[n] for n in kto)
    cam = L['cam']; y = L['y']; cd = L['cd']; cd.lens = 30
    try: sc.eevee.shadow_pool_size = '2048'
    except Exception: pass
    sc.view_settings.exposure = -1.05
    kule_obj = set()
    for k in K.values():
        kule_obj |= {k['rig'], *k['rig'].children_recursive}
    for o in sc.objects:   # krzesła i inne rzeczy między kamerą a stołem
        if o.type != 'MESH' or o in kule_obj: continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.y for p in pts) < y - 1.2: o.hide_render = True
    for hh, s_ in zip(B['hands'], (-1, 1)): hh.location.z -= 0.55; hh.location.x += 0.15 * s_            # tabliczki Basala w spoczynku niżej, nie zasłaniają kadru
    ostr = bpy.data.objects.new('ostrosc', None); sc.collection.objects.link(ostr)
    cd.dof.focus_object = ostr; cd.dof.aperture_fstop = 3.5
    if os.environ.get('NODOF'): cd.dof.use_dof = False
    F = lambda s: int(1 + s * 30)
    def cu(k, d=5.6, dz=0.0, dx=0.0): return ((X(k) + dx, y - d, 1.55 + dz), (X(k) + dx * 0.6, y, 0.45 + dz))
    szeroko = ((0, y - 9.6, 4.3), (0, y + 0.4, -0.1))
    _kam = globals()["kamera"]
    def kamera(c, f, loc, cel, lens=30):
        _kam(c, f, loc, cel); key(cd, 'lens', f, lens)
        bliska = min(K.values(), key=lambda k: (Vector((X(k), y, 0)) - (Vector(loc) + (Vector(cel) - Vector(loc)).normalized() * (Vector(loc) - Vector((X(k), y, 0))).length)).length)
        key(ostr, 'location', f, (X(bliska), y - 0.6, 0.3))
    def patrz(k, cel, f):
        d = X(cel) - X(k); obrot(k, f, max(-35, min(35, d * 12)))
    def przod(k, f): obrot(k, f, -X(k) * 3)
    for k in K.values(): brwi(k, 1, 0); przod(k, 1)
    brwi(B, 1, -22)
    def ujecie(t0, t1, start, koniec, lens=30):
        """Jedno ujęcie = jeden płynny ruch kamery od t0 do t1; następne zaczyna się twardym cięciem w t1
        (klucz końca klatkę przed cięciem, ciecia() robi z tego CONSTANT). Zasady: proces shortów „Tempo”."""
        kamera(cam, F(t0), *start, lens=lens); kamera(cam, F(t1) - 1, *koniec, lens=lens)
    def ukos(k, strona, d=7.5, kat=40, dz=0.0, prz=0.55):
        """Kamera z ukosa (strona -1 = z lewej, +1 = z prawej), obiektyw 50 mm: mówiący blisko, sąsiedzi za nim
        wzdłuż stołu, sąsiad od strony kamery poza kadrem (geometria policzona 28.11). Basal nigdy od strony kamery
        (tabliczki wystają), więc GPT tylko z lewej, Claude tylko z prawej."""
        a_ = math.radians(kat) * strona
        return ((X(k) + d * math.sin(a_), y - d * math.cos(a_), 1.35 + dz), (X(k) - strona * prz, y + 0.2, 0.5 + dz))
    def zwroc(k, strona, f, kat=22): obrot(k, f, strona * kat)   # mówiący odwraca się trochę do kamery
    U = 50
    wzdluz = ukos(G, -1, 8.4, 36, 0.15, 3.6); wzdluz2 = ukos(G, -1, 7.8, 36, 0.1, 3.6)   # cała piątka wzdłuż stołu
    # 0–1,5 s: pytanie, plan ogólny wzdłuż stołu
    ujecie(0, 1.5, wzdluz, wzdluz2, 30)
    # GPT 1,5–7,5: z lewej (za nim Basal i Claude), potem zbliżenie z przodu
    t = 1.5; ujecie(t, 4.4, ukos(P, -1), ukos(P, -1, 6.8), U); zwroc(P, -1, F(t))
    mowi_glos(P, F(t), C['01-gpt']['glosnosc']); brwi(P, F(t), -10, 18); palec_gora(P, F(t) + 4, F(t + 5.6))
    for k in (B, Cl, Ki): patrz(k, P, F(t + 0.3))
    brwi(B, F(3.0), -34)
    ujecie(4.4, 7.5, cu(P, 4.6), cu(P, 4.1)); przod(P, F(4.4))
    # Claude 7,5–11,8: z prawej (za nim Basal i reagujący GPT), potem zbliżenie z przodu
    t = 7.5; ujecie(t, 9.6, ukos(Cl, 1), ukos(Cl, 1, 6.8), U); zwroc(Cl, 1, F(t))
    mowi_glos(Cl, F(t), C['02-claude']['glosnosc'], 0.7); brwi(Cl, F(t), 6, 6)
    for k in (P, B, G): patrz(k, Cl, F(t + 0.3))
    oczy(P, F(8.4), 1.15, 1.2); brwi(P, F(8.4), 25, 25); oczy(P, F(11.5), 1, 1)
    ujecie(9.6, 11.8, cu(Cl, 4.6), cu(Cl, 4.2)); przod(Cl, F(9.6))
    # Gemini 11,8–15,1: z lewej, cała reszta za nią; kamera odjeżdża przy liście
    t = 11.8; ujecie(t, 15.1, ukos(G, -1, 6.6), ukos(G, -1, 8.6, dz=0.15), U); zwroc(G, -1, F(t)); brwi(G, F(t), -8, 14)
    mowi_glos(G, F(t), C['03-gemini']['glosnosc'])
    for k in (P, B, Cl, Ki): patrz(k, G, F(t + 0.3))
    # Kimi 15,1–16,9: z prawej, reszta za nim
    t = 15.1; ujecie(t, 16.9, ukos(Ki, 1, 7.0), ukos(Ki, 1, 6.4), U); zwroc(Ki, 1, F(t)); brwi(Ki, F(t), -6)
    mowi_glos(Ki, F(t), C['04-kimi']['glosnosc'], 0.5)
    for k in (G, P, B, Cl): patrz(k, Ki, F(t + 0.3))
    # wszyscy patrzą na Basala 16,9–18,7
    ujecie(16.9, 18.7, wzdluz2, ukos(G, -1, 7.0, 36, 0.05, 3.6), 30)
    for k in (G, P, Cl, Ki): patrz(k, B, F(17.0))
    przod(B, F(17.0))
    # Basal 18,7–21,0: NIE (z przodu, żeby tabliczkę było czytać)
    ujecie(18.7, 21.0, cu(B, 6.4, 0.45, 0.45), cu(B, 5.6, 0.45, 0.45))
    tabliczka(B, 1, F(18.85), F(21.4), wys=1.8); podskok(B, F(18.85), 0.3); brwi(B, F(18.85), -38)
    # GPT 21,0–23,1: „Ale… z czosnkowym?” z lewej (za nim Basal z tabliczką), potem plan ogólny (pętla)
    t = 21.0; ujecie(t, 23.1, ukos(P, -1, 7.0, dz=-0.1), ukos(P, -1, 6.4, dz=-0.1), U); zwroc(P, -1, F(t))
    oczy(P, F(t), 0.9, 0.7); brwi(P, F(t), -18, -18)
    mowi_glos(P, F(21.3), C['06-gpt']['glosnosc'], 0.5)
    # pętla: powrót do planu ogólnego i postaw z klatki 1
    ujecie(23.1, 24.04, wzdluz, wzdluz, 30)
    for k in K.values(): przod(k, F(23.1)); brwi(k, F(23.1), 0)
    brwi(B, F(23.1), -22); oczy(P, F(23.1), 1, 1)
    for f, k in ((60, Cl), (250, Ki), (420, G), (610, Cl)): mrug(k, f)
    ciecia(cam); ciecia(ostr); ciecia(cd)
    return K


def s02():
    """Short 02, 26 s, 9:16, japońska ulica: „Czy PKP jest szybsze niż japoński Shinkansen?”. Wszyscy NIE, Basal NIE,
    Claude: „Sorry, PKP.”. Czasy z ai-balls/shorty/02-pkp/czasy.json."""
    C = json.load(open(os.path.join(DIR, '..', 'shorty', '02-pkp', 'czasy.json'), encoding='utf-8'))
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.frame_start, sc.frame_end = 1, 780
    kto = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
    L, K = zbuduj('japonia', kto)
    G, P, B, Cl, Ki = (K[n] for n in kto)
    cam = L['cam']; y = L['y']; cd = L['cd']; cd.lens = 30
    try: sc.eevee.shadow_pool_size = '2048'
    except Exception: pass
    sc.view_settings.exposure = -1.5   # ulica w dzień jaśniejsza niż kuchnia
    kule_obj = set()
    for k in K.values():
        kule_obj |= {k['rig'], *k['rig'].children_recursive}
    for o in sc.objects:   # krzesła i inne rzeczy między kamerą a stołem
        if o.type != 'MESH' or o in kule_obj: continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.y for p in pts) < y - 1.2: o.hide_render = True
    for hh, s_ in zip(B['hands'], (-1, 1)): hh.location.z -= 0.55; hh.location.x += 0.15 * s_            # tabliczki Basala w spoczynku niżej, nie zasłaniają kadru
    ostr = bpy.data.objects.new('ostrosc', None); sc.collection.objects.link(ostr)
    cd.dof.focus_object = ostr; cd.dof.aperture_fstop = 3.5
    if os.environ.get('NODOF'): cd.dof.use_dof = False
    F = lambda s: int(1 + s * 30)
    def cu(k, d=5.6, dz=0.0, dx=0.0): return ((X(k) + dx, y - d, 1.55 + dz), (X(k) + dx * 0.6, y, 0.45 + dz))
    szeroko = ((0, y - 9.6, 4.3), (0, y + 0.4, -0.1))
    _kam = globals()["kamera"]
    def kamera(c, f, loc, cel, lens=30):
        _kam(c, f, loc, cel); key(cd, 'lens', f, lens)
        bliska = min(K.values(), key=lambda k: (Vector((X(k), y, 0)) - (Vector(loc) + (Vector(cel) - Vector(loc)).normalized() * (Vector(loc) - Vector((X(k), y, 0))).length)).length)
        key(ostr, 'location', f, (X(bliska), y - 0.6, 0.3))
    def patrz(k, cel, f):
        d = X(cel) - X(k); obrot(k, f, max(-35, min(35, d * 12)))
    def przod(k, f): obrot(k, f, -X(k) * 3)
    for k in K.values(): brwi(k, 1, 0); przod(k, 1)
    brwi(B, 1, -22)
    def ujecie(t0, t1, start, koniec, lens=30):
        """Jedno ujęcie = jeden płynny ruch kamery od t0 do t1; następne zaczyna się twardym cięciem w t1
        (klucz końca klatkę przed cięciem, ciecia() robi z tego CONSTANT). Zasady: proces shortów „Tempo”."""
        kamera(cam, F(t0), *start, lens=lens); kamera(cam, F(t1) - 1, *koniec, lens=lens)
    def ukos(k, strona, d=7.5, kat=40, dz=0.0, prz=0.55):
        """Kamera z ukosa (strona -1 = z lewej, +1 = z prawej), obiektyw 50 mm: mówiący blisko, sąsiedzi za nim
        wzdłuż stołu, sąsiad od strony kamery poza kadrem (geometria policzona 28.11). Basal nigdy od strony kamery
        (tabliczki wystają), więc GPT tylko z lewej, Claude tylko z prawej."""
        a_ = math.radians(kat) * strona
        return ((X(k) + d * math.sin(a_), y - d * math.cos(a_), 1.35 + dz), (X(k) - strona * prz, y + 0.2, 0.5 + dz))
    def zwroc(k, strona, f, kat=22): obrot(k, f, strona * kat)   # mówiący odwraca się trochę do kamery
    U = 50
    wzdluz = ukos(G, -1, 8.4, 36, 0.15, 3.6); wzdluz2 = ukos(G, -1, 7.8, 36, 0.1, 3.6)   # cała piątka wzdłuż stołu
    # 0–1,5 s: pytanie, plan ogólny wzdłuż rzędu (czasy kwestii: shorty/02-pkp/plan-dzwieku.json)
    ujecie(0, 1.5, wzdluz, wzdluz2, 30)
    # GPT 1,5–7,7: z lewej, potem zbliżenie z przodu
    t = 1.5; ujecie(t, 4.4, ukos(P, -1), ukos(P, -1, 6.8), U); zwroc(P, -1, F(t))
    mowi_glos(P, F(t), C['01-gpt']['glosnosc']); brwi(P, F(t), -10, 18); palec_gora(P, F(t) + 4, F(t + 5.9))
    for k in (B, Cl, Ki): patrz(k, P, F(t + 0.3))
    brwi(B, F(3.0), -34)
    ujecie(4.4, 7.7, cu(P, 4.6), cu(P, 4.1)); przod(P, F(4.4))
    # Claude 7,7–13,2: z prawej, potem zbliżenie z przodu
    t = 7.7; ujecie(t, 10.4, ukos(Cl, 1), ukos(Cl, 1, 6.8), U); zwroc(Cl, 1, F(t))
    mowi_glos(Cl, F(t), C['02-claude']['glosnosc'], 0.7); brwi(Cl, F(t), 6, 6)
    for k in (P, B, G): patrz(k, Cl, F(t + 0.3))
    oczy(P, F(8.5), 1.15, 1.2); brwi(P, F(8.5), 25, 25); oczy(P, F(12.8), 1, 1)
    ujecie(10.4, 13.2, cu(Cl, 4.6), cu(Cl, 4.2)); przod(Cl, F(10.4))
    # Gemini 13,2–18,8: z lewej, potem zbliżenie
    t = 13.2; ujecie(t, 16.0, ukos(G, -1, 6.6), ukos(G, -1, 7.6, dz=0.1), U); zwroc(G, -1, F(t)); brwi(G, F(t), -8, 14)
    mowi_glos(G, F(t), C['03-gemini']['glosnosc'])
    for k in (P, B, Cl, Ki): patrz(k, G, F(t + 0.3))
    ujecie(16.0, 18.8, cu(G, 4.6), cu(G, 4.2)); przod(G, F(16.0))
    # Kimi 18,8–21,1: z prawej
    t = 18.8; ujecie(t, 21.1, ukos(Ki, 1, 7.0), ukos(Ki, 1, 6.4), U); zwroc(Ki, 1, F(t)); brwi(Ki, F(t), -6)
    mowi_glos(Ki, F(t), C['04-kimi']['glosnosc'], 0.5)
    for k in (G, P, B, Cl): patrz(k, Ki, F(t + 0.3))
    # wszyscy patrzą na Basala 21,1–22,6
    ujecie(21.1, 22.6, wzdluz2, ukos(G, -1, 7.0, 36, 0.05, 3.6), 30)
    for k in (G, P, Cl, Ki): patrz(k, B, F(21.2))
    przod(B, F(21.2))
    # Basal 22,6–24,6: NIE
    ujecie(22.6, 24.6, cu(B, 6.4, 0.45, 0.45), cu(B, 5.6, 0.45, 0.45))
    tabliczka(B, 1, F(22.75), F(25.2), wys=1.8); podskok(B, F(22.75), 0.3); brwi(B, F(22.75), -38)
    # Claude 24,6–26,0: „Sorry, PKP.” z prawej (za nim Basal z tabliczką); ostatnie ujęcie min. 0,8 s
    t = 24.6; ujecie(t, 26.0, ukos(Cl, 1, 7.0, dz=-0.1), ukos(Cl, 1, 6.6, dz=-0.1), U); zwroc(Cl, 1, F(t))
    brwi(Cl, F(t), 30, 30); oczy(Cl, F(t), 1.0, 0.85)
    mowi_glos(Cl, F(24.7), C['06-claude']['glosnosc'], 0.5)
    for f, k in ((60, Cl), (250, Ki), (420, G), (640, P)): mrug(k, f)
    ciecia(cam); ciecia(ostr); ciecia(cd)
    return K


def s03():
    """Short 03, 26 s, 9:16, bar z lampionem: „Czy Książulo jest najważniejszym krytykiem kulinarnym w Polsce?”.
    GPT TAK, Claude „zależy”, Gemini NIE, Kimi „to zależy”, Basal NIE, GPT: „Ale… muala?”. Czasy: shorty/03-ksiazulo."""
    C = json.load(open(os.path.join(DIR, '..', 'shorty', '03-ksiazulo', 'czasy.json'), encoding='utf-8'))
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.frame_start, sc.frame_end = 1, 780
    kto = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
    L, K = zbuduj('studio', kto)
    G, P, B, Cl, Ki = (K[n] for n in kto)
    cam = L['cam']; y = L['y']; cd = L['cd']; cd.lens = 30
    try: sc.eevee.shadow_pool_size = '2048'
    except Exception: pass
    sc.view_settings.exposure = -1.05
    kule_obj = set()
    for k in K.values():
        kule_obj |= {k['rig'], *k['rig'].children_recursive}
    for o in sc.objects:   # krzesła i inne rzeczy między kamerą a stołem
        if o.type != 'MESH' or o in kule_obj: continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.y for p in pts) < y - 1.2: o.hide_render = True
    for hh, s_ in zip(B['hands'], (-1, 1)): hh.location.z -= 0.55; hh.location.x += 0.15 * s_            # tabliczki Basala w spoczynku niżej, nie zasłaniają kadru
    ostr = bpy.data.objects.new('ostrosc', None); sc.collection.objects.link(ostr)
    cd.dof.focus_object = ostr; cd.dof.aperture_fstop = 3.5
    if os.environ.get('NODOF'): cd.dof.use_dof = False
    F = lambda s: int(1 + s * 30)
    def cu(k, d=5.6, dz=0.0, dx=0.0): return ((X(k) + dx, y - d, 1.55 + dz), (X(k) + dx * 0.6, y, 0.45 + dz))
    szeroko = ((0, y - 9.6, 4.3), (0, y + 0.4, -0.1))
    _kam = globals()["kamera"]
    def kamera(c, f, loc, cel, lens=30):
        _kam(c, f, loc, cel); key(cd, 'lens', f, lens)
        bliska = min(K.values(), key=lambda k: (Vector((X(k), y, 0)) - (Vector(loc) + (Vector(cel) - Vector(loc)).normalized() * (Vector(loc) - Vector((X(k), y, 0))).length)).length)
        key(ostr, 'location', f, (X(bliska), y - 0.6, 0.3))
    def patrz(k, cel, f):
        d = X(cel) - X(k); obrot(k, f, max(-35, min(35, d * 12)))
    def przod(k, f): obrot(k, f, -X(k) * 3)
    for k in K.values(): brwi(k, 1, 0); przod(k, 1)
    brwi(B, 1, -22)
    def ujecie(t0, t1, start, koniec, lens=30):
        """Jedno ujęcie = jeden płynny ruch kamery od t0 do t1; następne zaczyna się twardym cięciem w t1
        (klucz końca klatkę przed cięciem, ciecia() robi z tego CONSTANT). Zasady: proces shortów „Tempo”."""
        kamera(cam, F(t0), *start, lens=lens); kamera(cam, F(t1) - 1, *koniec, lens=lens)
    def ukos(k, strona, d=7.5, kat=40, dz=0.0, prz=0.55):
        """Kamera z ukosa (strona -1 = z lewej, +1 = z prawej), obiektyw 50 mm: mówiący blisko, sąsiedzi za nim
        wzdłuż stołu, sąsiad od strony kamery poza kadrem (geometria policzona 28.11). Basal nigdy od strony kamery
        (tabliczki wystają), więc GPT tylko z lewej, Claude tylko z prawej."""
        a_ = math.radians(kat) * strona
        return ((X(k) + d * math.sin(a_), y - d * math.cos(a_), 1.35 + dz), (X(k) - strona * prz, y + 0.2, 0.5 + dz))
    def zwroc(k, strona, f, kat=22): obrot(k, f, strona * kat)   # mówiący odwraca się trochę do kamery
    U = 50
    wzdluz = ukos(G, -1, 8.4, 36, 0.15, 3.6); wzdluz2 = ukos(G, -1, 7.8, 36, 0.1, 3.6)   # cała piątka wzdłuż stołu
    # 0–1,5 s: pytanie, plan ogólny wzdłuż stołu (czasy kwestii: shorty/03-ksiazulo/plan-dzwieku.json)
    ujecie(0, 1.5, wzdluz, wzdluz2, 30)
    # GPT 1,5–8,1: z lewej, potem zbliżenie z przodu (jedyne TAK)
    t = 1.5; ujecie(t, 4.5, ukos(P, -1), ukos(P, -1, 6.8), U); zwroc(P, -1, F(t))
    mowi_glos(P, F(t), C['01-gpt']['glosnosc']); brwi(P, F(t), -10, 18); palec_gora(P, F(t) + 4, F(t + 6.2))
    for k in (B, Cl, Ki): patrz(k, P, F(t + 0.3))
    brwi(B, F(3.0), -34)
    ujecie(4.5, 8.1, cu(P, 4.6), cu(P, 4.1)); przod(P, F(4.5))
    # Claude 8,1–13,6: z prawej, potem zbliżenie z przodu
    t = 8.1; ujecie(t, 10.8, ukos(Cl, 1), ukos(Cl, 1, 6.8), U); zwroc(Cl, 1, F(t))
    mowi_glos(Cl, F(t), C['02-claude']['glosnosc'], 0.7); brwi(Cl, F(t), 6, 6)
    for k in (P, B, G): patrz(k, Cl, F(t + 0.3))
    ujecie(10.8, 13.6, cu(Cl, 4.6), cu(Cl, 4.2)); przod(Cl, F(10.8)); brwi(Cl, F(11.5), 28, 28)
    # Gemini 13,6–18,2: z lewej, potem zbliżenie
    t = 13.6; ujecie(t, 16.0, ukos(G, -1, 6.6), ukos(G, -1, 7.6, dz=0.1), U); zwroc(G, -1, F(t)); brwi(G, F(t), -8, 14)
    mowi_glos(G, F(t), C['03-gemini']['glosnosc'])
    for k in (P, B, Cl, Ki): patrz(k, G, F(t + 0.3))
    oczy(P, F(14.0), 0.9, 0.8); brwi(P, F(14.0), -15, -15)
    ujecie(16.0, 18.2, cu(G, 4.6), cu(G, 4.2)); przod(G, F(16.0))
    # Kimi 18,2–20,3: z prawej
    t = 18.2; ujecie(t, 20.3, ukos(Ki, 1, 7.0), ukos(Ki, 1, 6.4), U); zwroc(Ki, 1, F(t)); brwi(Ki, F(t), -6)
    mowi_glos(Ki, F(t), C['04-kimi']['glosnosc'], 0.5)
    for k in (G, P, B, Cl): patrz(k, Ki, F(t + 0.3))
    # wszyscy patrzą na Basala 20,3–21,8
    ujecie(20.3, 21.8, wzdluz2, ukos(G, -1, 7.0, 36, 0.05, 3.6), 30)
    for k in (G, P, Cl, Ki): patrz(k, B, F(20.4))
    przod(B, F(20.4)); oczy(P, F(20.4), 1, 1); brwi(P, F(20.4), 0)
    # Basal 21,8–23,8: NIE
    ujecie(21.8, 23.8, cu(B, 6.4, 0.45, 0.45), cu(B, 5.6, 0.45, 0.45))
    tabliczka(B, 1, F(21.95), F(24.4), wys=1.8); podskok(B, F(21.95), 0.3); brwi(B, F(21.95), -38)
    # GPT 23,8–26,0: „Ale… muala?” z lewej (za nim Basal z tabliczką); ostatnie ujęcie
    t = 23.8; ujecie(t, 26.0, ukos(P, -1, 7.0, dz=-0.1), ukos(P, -1, 6.5, dz=-0.1), U); zwroc(P, -1, F(t))
    oczy(P, F(t), 0.9, 0.7); brwi(P, F(t), -18, -18)
    mowi_glos(P, F(23.95), C['06-gpt']['glosnosc'], 0.5)
    for f, k in ((60, Cl), (250, Ki), (420, G), (640, Cl)): mrug(k, f)
    ciecia(cam); ciecia(ostr); ciecia(cd)
    return K


def short_auto():
    """Short AI-balls z planu liczonego z nagrań (plan_shorta.py, short.json w folderze shorta)."""
    import plan_shorta
    fol = os.path.join(DIR, '..', 'shorty', AUTO[NAZWA]); PL = plan_shorta.plan(fol); cfg = PL['cfg']
    C = json.load(open(os.path.join(fol, 'czasy.json'), encoding='utf-8'))
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.frame_start, sc.frame_end = 1, int(round(PL['dl'] * 30))
    kto = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
    L, K = zbuduj(cfg['lok'], kto, dx=2.55 if cfg['lok'] == 'kuchnia' else None)
    G, P, B, Cl, Ki = (K[n] for n in kto)
    cam = L['cam']; y = L['y']; cd = L['cd']; cd.lens = 30
    try: sc.eevee.shadow_pool_size = '2048'
    except Exception: pass
    sc.view_settings.exposure = -1.5 if cfg['lok'] == 'japonia' else -1.05   # ulica w dzień jaśniejsza
    kule_obj = set()
    for k in K.values():
        kule_obj |= {k['rig'], *k['rig'].children_recursive}
    for o in sc.objects:   # krzesła i inne rzeczy między kamerą a stołem
        if o.type != 'MESH' or o in kule_obj: continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.y for p in pts) < y - 1.2: o.hide_render = True
    for hh, s_ in zip(B['hands'], (-1, 1)): hh.location.z -= 0.55; hh.location.x += 0.15 * s_            # tabliczki Basala w spoczynku niżej, nie zasłaniają kadru
    ostr = bpy.data.objects.new('ostrosc', None); sc.collection.objects.link(ostr)
    cd.dof.focus_object = ostr; cd.dof.aperture_fstop = 3.5
    if os.environ.get('NODOF'): cd.dof.use_dof = False
    F = lambda s: int(1 + s * 30)
    def cu(k, d=5.6, dz=0.0, dx=0.0): return ((X(k) + dx, y - d, 1.55 + dz), (X(k) + dx * 0.6, y, 0.45 + dz))
    szeroko = ((0, y - 9.6, 4.3), (0, y + 0.4, -0.1))
    _kam = globals()["kamera"]
    def kamera(c, f, loc, cel, lens=30):
        _kam(c, f, loc, cel); key(cd, 'lens', f, lens)
        bliska = min(K.values(), key=lambda k: (Vector((X(k), y, 0)) - (Vector(loc) + (Vector(cel) - Vector(loc)).normalized() * (Vector(loc) - Vector((X(k), y, 0))).length)).length)
        key(ostr, 'location', f, (X(bliska), y - 0.6, 0.3))
    def patrz(k, cel, f):
        d = X(cel) - X(k); obrot(k, f, max(-35, min(35, d * 12)))
    def przod(k, f): obrot(k, f, -X(k) * 3)
    for k in K.values(): brwi(k, 1, 0); przod(k, 1)
    brwi(B, 1, -22)
    def ujecie(t0, t1, start, koniec, lens=30):
        """Jedno ujęcie = jeden płynny ruch kamery od t0 do t1; następne zaczyna się twardym cięciem w t1
        (klucz końca klatkę przed cięciem, ciecia() robi z tego CONSTANT). Zasady: proces shortów „Tempo”."""
        kamera(cam, F(t0), *start, lens=lens); kamera(cam, F(t1) - 1, *koniec, lens=lens)
    def ukos(k, strona, d=7.5, kat=40, dz=0.0, prz=0.55):
        """Kamera z ukosa (strona -1 = z lewej, +1 = z prawej), obiektyw 50 mm: mówiący blisko, sąsiedzi za nim
        wzdłuż stołu, sąsiad od strony kamery poza kadrem (geometria policzona 28.11). Basal nigdy od strony kamery
        (tabliczki wystają), więc GPT tylko z lewej, Claude tylko z prawej."""
        a_ = math.radians(kat) * strona
        return ((X(k) + d * math.sin(a_), y - d * math.cos(a_), 1.35 + dz), (X(k) - strona * prz, y + 0.2, 0.5 + dz))
    def zwroc(k, strona, f, kat=22): obrot(k, f, strona * kat)   # mówiący odwraca się trochę do kamery
    U = 50
    wzdluz = ukos(G, -1, 8.4, 36, 0.15, 3.6); wzdluz2 = ukos(G, -1, 7.8, 36, 0.1, 3.6)   # cała piątka wzdłuż stołu
    KU = dict(gpt=P, claude=Cl, gemini=G, kimi=Ki); SILA = dict(gpt=1.0, claude=0.7, gemini=1.0, kimi=0.5)
    kw = {q['id']: q for q in json.load(open(os.path.join(fol, 'glosy.json'), encoding='utf-8'))['kwestie']}
    glos = {g: t for t, g in PL['glosy']}
    for typ, a, b, kto_ in PL['uj']:
        if typ == 'ogolny': ujecie(a, b, wzdluz, wzdluz2, 30)
        elif typ in ('ukos', 'cu'):
            k = KU[kto_]; s_ = plan_shorta.STRONA[kto_]
            if typ == 'cu':
                ujecie(a, b, cu(k, 4.6), cu(k, 4.1)); przod(k, F(a)); continue
            ujecie(a, b, ukos(k, s_), ukos(k, s_, 6.8), U); zwroc(k, s_, F(a))
            gid = [g for g, t in glos.items() if abs(t - a) < 0.01][0]
            mowi_glos(k, F(a), C[gid]['glosnosc'], SILA[kto_]); brwi(k, F(a), -8, 14)
            if kto_ == 'gpt': palec_gora(k, F(a) + 4, F(a + C[gid]['koniec']))
            for o in K.values():
                if o is not k: patrz(o, k, F(a + 0.3))   # słuchacze patrzą na mówiącego
            if kto_ == 'gpt': brwi(B, F(a + 1.5), -34)
        elif typ == 'basal_patrz':
            ujecie(a, b, wzdluz2, ukos(G, -1, 7.0, 36, 0.05, 3.6), 30)
            for o in (G, P, Cl, Ki): patrz(o, B, F(a + 0.1)); oczy(o, F(a + 0.1), 1, 1)
            przod(B, F(a + 0.1))
        elif typ == 'basal':
            ujecie(a, b, cu(B, 6.4, 0.45, 0.45), cu(B, 5.6, 0.45, 0.45))
            tak = cfg['basal'] == 'TAK'
            tabliczka(B, 0 if tak else 1, F(PL['t_tab']), F(b + 0.6), wys=1.8); podskok(B, F(PL['t_tab']), 0.3)
            brwi(B, F(PL['t_tab']), -20 if tak else -38)
        elif typ == 'reakcja':
            k = KU[kto_]; s_ = plan_shorta.STRONA[kto_]
            ujecie(a, b, ukos(k, s_, 7.0, dz=-0.1), ukos(k, s_, 6.5, dz=-0.1), U); zwroc(k, s_, F(a))
            brwi(k, F(a), 30, 30); oczy(k, F(a), 1.0, 0.85)
            mowi_glos(k, F(glos[cfg['reakcja']]), C[cfg['reakcja']]['glosnosc'], 0.5)
    for f_, k in ((60, Cl), (250, Ki), (420, G), (600, P)): mrug(k, f_)
    ciecia(cam); ciecia(ostr); ciecia(cd)
    return K


def fkrzywe(o):
    a = o.animation_data.action
    try: return list(a.fcurves)
    except AttributeError:
        out = []
        for l in a.layers:
            for s in l.strips:
                cb = s.channelbag(o.animation_data.action_slot)
                if cb: out += list(cb.fcurves)
        return out


def ciecia(cam, odstep=2):
    """Klucze kamery bliżej niż `odstep` klatek = cięcie: poprzedni klucz CONSTANT (bez rozmazanej klatki przejścia)."""
    for fc in fkrzywe(cam):
        kp = fc.keyframe_points
        for a, b in zip(kp, kp[1:]):
            a.interpolation = 'CONSTANT' if b.co.x - a.co.x <= odstep else 'BEZIER'


AUTO = {'s04': '04-kebab', 's05': '05-pizza'}   # shorty z planu liczonego z nagrań (plan_shorta.py)
K = short_auto() if NAZWA in AUTO else {'runda': runda, 'short': short, 'japonia': japonia, 's01': s01, 's02': s02, 's03': s03}[NAZWA]()

# ---------------- pozycje kul na ekranie (dla dymków)
outdir = os.path.join(DIR, 'filmy', NAZWA); os.makedirs(os.path.join(outdir, 'klatki'), exist_ok=True)
poz = {'w': sc.render.resolution_x, 'h': sc.render.resolution_y, 'fps': sc.render.fps, 'klatki': {}}
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); d = {}
    for n, k in K.items():
        c = k['head'].matrix_world.translation
        top = world_to_camera_view(sc, sc.camera, c + Vector((0, 0, 1.15)))
        bot = world_to_camera_view(sc, sc.camera, c + Vector((0, 0, -1.0)))
        d[n] = [round(top.x, 4), round(1 - top.y, 4), round(1 - bot.y, 4), round(top.z, 2)]
    d['_kam'] = [round(v, 3) for v in sc.camera.matrix_world.translation] + [round(sc.camera.data.lens, 2)]
    poz['klatki'][f] = d
json.dump(poz, open(os.path.join(outdir, 'pozycje.json'), 'w'))
print('POZYCJE OK', len(poz['klatki']))
if TYLKO == "sprawdz": exec(open(os.environ["SPR"]).read()); sys.exit(0)
if TYLKO and TYLKO.startswith('klatki='):   # test: tylko wybrane klatki, np. klatki=300,503,510
    for fr in map(int, TYLKO[7:].split(',')):
        sc.frame_set(fr); sc.render.filepath = os.path.join(DIR, 'filmy', 'kontrola', f'{NAZWA}-{fr}.png')
        bpy.ops.render.render(write_still=True)
elif TYLKO != 'pozycje':
    import subprocess   # kontrola ujęć przed pełnym renderem: łamie zasady -> render stoi (proces shortów, W7)
    kon = subprocess.run(['python', os.path.join(DIR, '..', '..', 'narzedzia-wideo', 'kontrola-ujec.py'), os.path.join(outdir, 'pozycje.json')], capture_output=True, text=True)
    print(kon.stdout)
    if kon.returncode != 0: print('KONTROLA UJĘĆ: BŁĄD, render zatrzymany'); sys.exit(1)
    sc.render.filepath = os.path.join(outdir, 'klatki', 'f'); sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
