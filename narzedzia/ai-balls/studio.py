"""Studio AI-balls: scena 3D „Polska kontra Japonia”.
Lewa strona: polska kuchnia (ściana w kafle, okno z firanką, kredens, stół z obrusem w kratkę, pierogi).
Prawa strona: japoński bar (listwy z ciemnego drewna, shoji, noren, lampion, deska sushi).
Środek: stół jury. zbuduj_studio() -> dict z kamerą i punktami. Kule dodaje skrypt sceny.
"""
import bpy, bmesh, math, os, random
from mathutils import Vector
from kulki import srgb, mat, bump, smooth, empty

DIR = os.path.dirname(os.path.abspath(__file__))
DX = 2.35          # odstęp kul przy stole
STOL_Z = -1.0      # wierzch stołu (kule o promieniu 1 stoją na z=0)


def box(name, loc, size, m, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    if bevel:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 3
    o.data.materials.append(m); o.parent = parent
    return o


def drewno(name, c1, c2, skala=2.0, rough=0.45):
    m = mat(name, srgb(c1), rough=rough, coat=0.2)
    N, L = m.node_tree.nodes, m.node_tree.links
    tc = N.new('ShaderNodeTexCoord')
    wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = skala; wv.inputs['Distortion'].default_value = 5; wv.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb(c1), 1); cr.color_ramp.elements[1].color = (*srgb(c2), 1)
    L.new(wv.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], N['Principled BSDF'].inputs['Base Color'])
    return m


def kratka(name, c1, c2, skala):
    """Obrus w kratkę (checker)."""
    m = mat(name, srgb(c1), rough=0.8, sheen=0.4)
    N, L = m.node_tree.nodes, m.node_tree.links
    tc = N.new('ShaderNodeTexCoord'); ch = N.new('ShaderNodeTexChecker'); ch.inputs['Scale'].default_value = skala
    ch.inputs['Color1'].default_value = (*srgb(c1), 1); ch.inputs['Color2'].default_value = (*srgb(c2), 1)
    L.new(tc.outputs['Object'], ch.inputs['Vector']); L.new(ch.outputs['Color'], N['Principled BSDF'].inputs['Base Color'])
    return m


def kafle(name, c, fuga, skala):
    m = mat(name, srgb(c), rough=0.25, coat=0.4)
    N, L = m.node_tree.nodes, m.node_tree.links
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = skala; br.inputs['Mortar Size'].default_value = 0.02; br.offset = 0.0
    br.inputs['Color1'].default_value = (*srgb(c), 1); br.inputs['Color2'].default_value = (*srgb(c), 1); br.inputs['Mortar'].default_value = (*srgb(fuga), 1)
    L.new(tc.outputs['Object'], br.inputs['Vector']); L.new(br.outputs['Color'], N['Principled BSDF'].inputs['Base Color'])
    return m


def swiecacy(name, c, moc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*srgb(c), 1)
    p.inputs['Emission Color'].default_value = (*srgb(c), 1); p.inputs['Emission Strength'].default_value = moc
    return m


def pieróg(loc, rot, m):
    """Pieróg: półdysk spłaszczony, z falbanką na brzegu."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.22, depth=0.09, location=loc, rotation=(math.radians(90), 0, rot))
    o = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True)
    bmesh.ops.contextual_create(bm, geom=[e for e in bm.edges if e.is_boundary])
    for v in bm.verts:   # pękaty środek, falbanka na łuku
        r = math.hypot(v.co.x, v.co.y)
        v.co.z *= 1.0 + 1.6 * max(0.0, 1 - r / 0.22)
        if r > 0.18: v.co.z += 0.008 * math.sin(math.atan2(v.co.y, v.co.x) * 18)
    bm.to_mesh(o.data); bm.free()
    smooth(o, 2); o.data.materials.append(m)
    return o


def nigiri(loc, rot, ryba, ryz):
    st = empty('nigiri', None, loc); st.rotation_euler = (0, 0, rot)
    bpy.ops.mesh.primitive_cube_add(size=1); r = bpy.context.object; r.parent = st; r.location = (0, 0, 0.05); r.scale = (0.2, 0.1, 0.09)
    smooth(r, 2); r.data.materials.append(ryz)
    bpy.ops.mesh.primitive_cube_add(size=1); f = bpy.context.object; f.parent = st; f.location = (0, 0, 0.11); f.scale = (0.26, 0.12, 0.035)
    smooth(f, 2); f.data.materials.append(ryba)


def talerz(loc, r, m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=0.04, location=loc)
    o = bpy.context.object; b = o.modifiers.new('bev', 'BEVEL'); b.width = 0.015; b.segments = 3
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(m)
    return o


def zbuduj_studio():
    random.seed(7)
    sc = bpy.context.scene
    try:
        sc.eevee.shadow_pool_size = '1024'
    except Exception:
        pass
    # --- podłoga (deski) i stół jury
    deski = drewno('deski', '5A3420', '7A4A2C', skala=1.2)
    box('podloga', (0, 2, -2.7), (40, 24, 0.2), deski)
    blat = drewno('blat', '6B3A1E', '8A5030', skala=2.5)
    box('stol', (0, 0, STOL_Z - 0.06), (12.2, 2.4, 0.12), blat, bevel=0.04)
    front = drewno('front_stolu', '3E1F10', '55301A', skala=0.6)
    box('stol_front', (0, -1.05, STOL_Z - 0.85), (12.0, 0.15, 1.6), front, bevel=0.03)
    zloto = mat('zloto', srgb('C9A04A'), rough=0.3, metal=0.9)
    box('stol_listwa', (0, -1.14, STOL_Z - 0.18), (12.0, 0.04, 0.06), zloto)

    # --- POLSKA (x < 0): ściana w kafle, okno z firanką, kredens, stolik z obrusem i pierogami
    sciana_pl = kafle('kafle_pl', 'F3F0EA', 'BFB3A2', 5.0)
    box('sciana_pl', (-8.5, 7.5, -1.1), (17, 0.3, 3.2), sciana_pl)
    farba = mat('farba_pl', srgb('F2DFA8'), rough=0.85)
    box('sciana_pl_gora', (-8.5, 7.55, 4.0), (17, 0.3, 7), farba)
    listwa = mat('listwa_pl', srgb('B33A3A'), rough=0.5)
    box('pasek_pl', (-8.5, 7.3, 0.5), (17, 0.1, 0.2), listwa)            # czerwony pasek przez kafle
    rama = mat('rama_okna', srgb('F7F4EE'), rough=0.4)
    szyba = swiecacy('okno_swiatlo', 'FFE6B8', 2.2)
    box('okno', (-7.0, 7.33, 2.9), (3.2, 2.6, 2.6) if False else (3.2, 0.05, 2.6), szyba)
    for x in (-8.6, -5.4, -7.0): box('rama_pion', (x, 7.28, 2.9), (0.14, 0.12, 2.8), rama)
    for z in (1.6, 4.2, 2.9): box('rama_poz', (-7.0, 7.28, z), (3.3, 0.12, 0.14), rama)
    box('parapet', (-7.0, 7.0, 1.5), (3.8, 0.6, 0.12), rama, bevel=0.03)
    firanka = mat('firanka', srgb('FBF8F2'), rough=0.9, sss=0.3)
    for sx in (-1, 1):   # dwie zasłony po bokach okna, miękkie fałdy
        for i in range(5):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.16, depth=3.2, location=(-7.0 + sx * (1.75 + i * 0.22), 7.1 - 0.05 * (i % 2), 2.9))
            f = bpy.context.object; f.scale = (1, 0.5, 1)
            for pl in f.data.polygons: pl.use_smooth = True
            f.data.materials.append(firanka)
    box('karnisz', (-7.0, 7.05, 4.55), (4.8, 0.08, 0.08), mat('karnisz', srgb('8A5A32'), rough=0.4))
    kredens = drewno('kredens', '7A4A2A', '9A6640', skala=3)
    box('kredens', (-12.0, 6.4, 0.0), (3.0, 1.4, 5.4), kredens, bevel=0.05)
    porcelana = mat('porcelana', srgb('F4F6FA'), rough=0.2, coat=0.8)
    kobalt = mat('kobalt', srgb('2747A8'), rough=0.3, coat=0.6)
    for i in range(3):
        talerz((-12.85 + i * 0.85, 5.62, 1.6), 0.34, porcelana).rotation_euler = (math.radians(80), 0, 0)
        talerz((-12.85 + i * 0.85, 5.58, 1.6), 0.2, kobalt).rotation_euler = (math.radians(80), 0, 0)
    # stolik z obrusem w biało-czerwoną kratkę i talerz pierogów (na pierwszym planie z lewej)
    obrus = kratka('obrus', 'F5F1EA', 'C2302E', 6)
    box('stolik_pl', (-7.5, 0.3, -1.06), (3.2, 2.2, 0.08), obrus)
    box('obrus_zwis', (-7.5, -0.82, -1.9), (3.2, 0.04, 0.9), obrus)
    talerz((-7.5, 0.2, -0.99), 0.7, porcelana)
    talerz((-7.5, 0.2, -0.98), 0.62, kobalt).scale = (1, 1, 0.3)
    talerz((-7.5, 0.2, -0.96), 0.55, porcelana).scale = (1, 1, 0.3)
    ciasto = mat('pierog', srgb('EBC98A'), rough=0.55, sss=0.2)
    for i, (dx, dy, r) in enumerate([(-0.22, -0.1, 0.3), (0.2, -0.12, -0.4), (0.0, 0.18, 1.2), (-0.25, 0.22, 2.0), (0.27, 0.2, 2.6)]):
        pieróg((-7.5 + dx, 0.2 + dy, -0.89), r, ciasto)
    # makatka nad stolikiem (wiszący haft)
    makatka = mat('makatka', srgb('FFFFFF'), rough=0.8)
    box('makatka', (-3.2, 7.3, 3.0), (2.4, 0.04, 1.2), makatka)
    for i in range(5):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(-4.1 + i * 0.45, 7.25, 3.0))
        k = bpy.context.object; k.scale = (1, 0.3, 1); k.data.materials.append(listwa if i % 2 else kobalt)

    # --- JAPONIA (x > 0): listwy, shoji, noren, lampion, deska sushi
    ciemne = drewno('drewno_jp', '2E1E14', '4A3020', skala=6, rough=0.35)
    box('sciana_jp', (8.5, 7.5, 1.5), (17, 0.3, 12), ciemne)
    jasne = mat('listwa_jp', srgb('7A5638'), rough=0.4)
    for i in range(28):
        box('listwa', (0.6 + i * 0.58, 7.3, 1.5), (0.12, 0.12, 12), jasne)
    shoji = swiecacy('shoji', 'FFF1D6', 1.6)
    box('shoji', (11.5, 7.28, 2.2), (4.2, 0.04, 3.4), shoji)
    krata = mat('krata_shoji', srgb('3A2616'), rough=0.5)
    for i in range(7): box('shoji_pion', (9.4 + i * 0.7, 7.22, 2.2), (0.06, 0.06, 3.5), krata)
    for i in range(6): box('shoji_poz', (11.5, 7.22, 0.5 + i * 0.68), (4.3, 0.06, 0.06), krata)
    # bar z ciemnego drewna i deska sushi
    box('bar_jp', (7.5, 0.3, -1.06), (3.4, 2.2, 0.1), ciemne, bevel=0.03)
    box('bar_jp_front', (7.5, -0.82, -1.9), (3.4, 0.08, 1.0), ciemne)
    hinoki = drewno('hinoki', 'D9B888', 'E8CCA0', skala=8)
    box('deska', (7.5, 0.2, -0.96), (1.9, 0.75, 0.1), hinoki, bevel=0.02)
    for x in (7.65, 9.15): box('nozka', (x - 0.3, 0.2, -1.03), (0.12, 0.7, 0.06), hinoki)
    ryz = mat('ryz', srgb('F6F3EC'), rough=0.7, sss=0.4)
    losos = mat('losos', srgb('F07A4A'), rough=0.3, coat=0.6, sss=0.3)
    tunczyk = mat('tunczyk', srgb('C8283C'), rough=0.3, coat=0.6, sss=0.3)
    for i, (dx, ryba) in enumerate([(-0.6, losos), (-0.2, tunczyk), (0.2, losos), (0.6, tunczyk)]):
        nigiri((7.5 + dx, 0.2, -0.91), math.radians(8 * (i - 1.5)), ryba, ryz)
    # noren (granatowe pasy nad barem) i lampion
    noren = mat('noren', srgb('1F2D5C'), rough=0.85, sheen=0.4)
    for i in range(4):
        box('noren', (6.4 + i * 1.33, 6.6, 3.6), (1.25, 0.04, 1.8), noren).rotation_euler = (math.radians(4 * (i % 2 - 0.5)), 0, 0)
    box('drazek', (8.4, 6.6, 4.55), (5.6, 0.08, 0.08), mat('drazek', srgb('7A5638'), rough=0.4))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.55, depth=1.3, location=(4.2, 5.5, 3.6))
    lamp = bpy.context.object; lamp.scale = (1, 1, 1); smooth(lamp, 2)
    lamp.data.materials.append(swiecacy('lampion', 'FF7A3C', 4.0))
    for z in (2.95, 4.25): box('lampion_obr', (4.2, 5.5, z), (0.9, 0.9, 0.08), mat('czarny_lak', srgb('151010'), rough=0.3))
    ld = bpy.data.lights.new('lampion_l', 'POINT'); ld.energy = 300; ld.color = (1.0, 0.55, 0.3)
    o = bpy.data.objects.new('lampion_l', ld); sc.collection.objects.link(o); o.location = (4.2, 4.8, 3.6)

    # --- podział sceny: delikatna pionowa „szczelina” między światami
    box('slup', (0, 7.2, 1.5), (0.5, 0.6, 12), drewno('slup', '3A2414', '5A3A22', skala=4))

    # --- świat i światła
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*srgb('2A1E18'), 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.4

    def light(name, loc, power, col, size, target=(0, 0, 0), glossy=True):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = col; ld.size = size
        ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.location = loc
        ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
        ob.visible_glossy = glossy
        return ob

    light('slonce_pl', (-9.5, 12, 4), 3000, (1.0, 0.85, 0.6), 4, target=(-6, 0, 0))      # przez okno
    light('cieply_pl', (-8, -6, 6), 1500, (1.0, 0.8, 0.6), 6, target=(-6, 2, -1), glossy=False)
    light('chlodny_jp', (8, -6, 6), 1300, (0.85, 0.9, 1.0), 6, target=(6, 2, -1), glossy=False)
    for i in range(5):
        x = (i - 2) * DX
        light(f'key{i}', (x - 2.5, -5, 3.2), 700, (1.0, 0.84, 0.66), 1.2, target=(x, 0, 0))
        light(f'rim{i}', (x - 2.6, 2.2, 1.2), 4500, (1.0, 0.55, 0.22), 2.0, target=(x, 0, 0))
    light('fill', (0, -9, 1), 700, (1.0, 0.92, 0.82), 12, glossy=False)

    cd = bpy.data.cameras.new('cam'); cd.lens = 32
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0, -14.0, 2.4); cam.rotation_euler = (math.radians(82), 0, 0)
    cd.dof.use_dof = True; cd.dof.focus_distance = 14.2; cd.dof.aperture_fstop = 3.2
    return dict(cam=cam, cd=cd)
