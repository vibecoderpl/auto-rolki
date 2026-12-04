"""AI-balls: wspólny budowniczy postaci-kul w Blenderze.
zbuduj_kule('claude' | 'gpt', polozenie) -> dict z rigiem, głową, oczami, brwiami, dłońmi, rękawicami.
Ustawienia każdej postaci w POSTACIE. Scena i animacja są w osobnych skryptach (np. scena_duet.py).
"""
import bpy, bmesh, math, os
from mathutils import Vector, Quaternion
import rekawica

DIR = os.path.dirname(os.path.abspath(__file__))

POSTACIE = {
    'claude': dict(powerup='orzel', oko=(0.95, 1.25, -14), kolor='E6B080', logo='logo-claude-rgba.png', logo_kolor='D9581C', logo_S=1.85, logo_CZ=0.0,
                   rekawica='EFCFA8', dodatek='muszka', powieka=0.0),
    'gpt': dict(powerup='orzel', oko=(1.0, 1.0, 0), kolor='74AA9C', logo='logo-gpt-rgba.png', logo_kolor='FFFFFF', logo_S=1.85, logo_CZ=0.0,
                rekawica='8FC2B4', dodatek='okulary', powieka=0.42),
    'gemini': dict(powerup='orzel', oko=(1.2, 1.2, 0), kolor='EEF1F7', logo='logo-gemini-rgba.png', logo_kolor=None, logo_S=1.85, logo_CZ=0.0,
                   rekawica='FFFFFF', dodatek='telefon', powieka=0.0, obwodka=True),
    'kimi': dict(powerup='smok', oko=(1.0, 1.0, 0), kolor='232327', logo='logo-kimi-rgba.png', logo_kolor='FFFFFF', logo_S=1.85, logo_CZ=0.0,
                 rekawica='45454C', dodatek='sluchawki', powieka=0.0, obwodka=True),
    'basal': dict(powerup='husaria', oko=(1.05, 0.95, 0), powieka_kat=24, kolor='D4213D', flaga='F4F4F4', logo='logo-basal-rgba.png', logo_kolor='FFFFFF', logo_S=0.42, logo_CZ=-0.5,   # flaga PL: biel na górze, czerwień na dole; małe logo na brzuchu
                  rekawica='F4F4F4', dodatek='tabliczka', powieka=0.3, obwodka=True),
}
EYE = (0.17, 0.195)
EYE_DIRS = [Vector((0.31 * s, -1, 0.3)).normalized() for s in (-1, 1)]
E0 = Vector((EYE[0] * 1.17, EYE[1] * 1.15, 0.1))
SK = 0.0042   # skala rękawicy


def sc():
    return bpy.context.scene


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def mat(name, col, rough=0.4, coat=0.0, sheen=0.0, sss=0.0, coat_rough=0.08, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = coat_rough
    p.inputs['Sheen Weight'].default_value = sheen
    p.inputs['Subsurface Weight'].default_value = sss
    p.inputs['Subsurface Radius'].default_value = (1.0, 0.45, 0.25)
    p.inputs['Subsurface Scale'].default_value = 0.08
    return m


def bump(m, scale, strength):
    N, L = m.node_tree.nodes, m.node_tree.links
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength
    L.new(nz.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], N['Principled BSDF'].inputs['Normal'])


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc().collection.objects.link(e)
    e.parent = parent; e.location = loc
    return e


def smooth(o, lvl=2):
    md = o.modifiers.new('sub', 'SUBSURF'); md.levels = lvl; md.render_levels = lvl
    for p in o.data.polygons: p.use_smooth = True


def on_sphere(name, parent, d, r=1.0):
    n = Vector(d).normalized()
    e = empty(name, parent, n * r)
    e.rotation_mode = 'QUATERNION'
    e.rotation_quaternion = n.to_track_quat('Z', 'Y')
    return e


def sphere(parent, loc=(0, 0, 0), scale=(1, 1, 1), seg=48, m=None, sub=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1)
    o = bpy.context.object; o.parent = parent; o.location = loc; o.scale = scale; smooth(o, sub)
    if m: o.data.materials.append(m)
    return o


def krzywa(name, parent, pts, bevel, m, radii=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 6; cu.use_fill_caps = True; cu.resolution_u = 24
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for i, (bp, co) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = co; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        if radii: bp.radius = radii[i]
    o = bpy.data.objects.new(name, cu); sc().collection.objects.link(o); o.parent = parent
    cu.materials.append(m)
    return o


def material_kuli(n, cfg):
    col = srgb(cfg['kolor'])
    m = mat(f'kula_{n}', col, rough=0.35, coat=0.45, sss=0.1, coat_rough=0.04)
    N, L = m.node_tree.nodes, m.node_tree.links
    p = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    S, CZ = cfg['logo_S'], cfg['logo_CZ']
    if os.environ.get('LOGO_MALE') and n != 'basal': S, CZ = 0.7, -0.3   # porównanie: logo na brzuchu
    u = N.new('ShaderNodeMath'); u.operation = 'MULTIPLY_ADD'; L.new(sep.outputs['X'], u.inputs[0]); u.inputs[1].default_value = 1 / S; u.inputs[2].default_value = 0.5
    v = N.new('ShaderNodeMath'); v.operation = 'MULTIPLY_ADD'; L.new(sep.outputs['Z'], v.inputs[0]); v.inputs[1].default_value = 1 / S; v.inputs[2].default_value = 0.5 - CZ / S
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(u.outputs[0], cmb.inputs[0]); L.new(v.outputs[0], cmb.inputs[1])
    base = N.new('ShaderNodeMix'); base.data_type = 'RGBA'; base.inputs['A'].default_value = (*col, 1)
    if cfg.get('flaga'):   # górna połowa w kolorze flagi
        fz = N.new('ShaderNodeMath'); fz.operation = 'GREATER_THAN'; L.new(sep.outputs['Z'], fz.inputs[0]); fz.inputs[1].default_value = 0.0
        L.new(fz.outputs[0], base.inputs['Factor']); base.inputs['B'].default_value = (*srgb(cfg['flaga']), 1)
    else:
        base.inputs['Factor'].default_value = 0.0
    img = N.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(os.path.join(DIR, cfg['logo'])); img.extension = 'CLIP'
    L.new(cmb.outputs[0], img.inputs[0])
    front = N.new('ShaderNodeMath'); front.operation = 'LESS_THAN'; L.new(sep.outputs['Y'], front.inputs[0]); front.inputs[1].default_value = 0
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; L.new(img.outputs['Alpha'], a.inputs[0]); L.new(front.outputs[0], a.inputs[1])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    L.new(a.outputs[0], mix.inputs['Factor']); L.new(base.outputs['Result'], mix.inputs['A'])
    if cfg['logo_kolor']: mix.inputs['B'].default_value = (*srgb(cfg['logo_kolor']), 1)
    else: L.new(img.outputs['Color'], mix.inputs['B'])     # logo w swoich kolorach (Gemini)
    L.new(mix.outputs['Result'], p.inputs['Base Color'])
    rmix = N.new('ShaderNodeMath'); rmix.operation = 'MULTIPLY_ADD'
    L.new(a.outputs[0], rmix.inputs[0]); rmix.inputs[1].default_value = 0.25; rmix.inputs[2].default_value = 0.3
    L.new(rmix.outputs[0], p.inputs['Roughness'])
    # ciepła poświata krawędzi z lewej: fresnel * maska strony
    geo = N.new('ShaderNodeNewGeometry')
    ni = N.new('ShaderNodeVectorMath'); ni.operation = 'DOT_PRODUCT'; L.new(geo.outputs['Normal'], ni.inputs[0]); L.new(geo.outputs['Incoming'], ni.inputs[1])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(ni.outputs['Value'], ab.inputs[0])
    fc = N.new('ShaderNodeMath'); fc.operation = 'SUBTRACT'; fc.inputs[0].default_value = 1.0; L.new(ab.outputs[0], fc.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; L.new(fc.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 3.0
    dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(geo.outputs['Normal'], dt.inputs[0]); dt.inputs[1].default_value = (-0.9, 0.0, 0.45)
    cl = N.new('ShaderNodeMath'); cl.operation = 'MAXIMUM'; L.new(dt.outputs['Value'], cl.inputs[0]); cl.inputs[1].default_value = 0.08
    rim = N.new('ShaderNodeMath'); rim.operation = 'MULTIPLY'; L.new(pw.outputs[0], rim.inputs[0]); L.new(cl.outputs[0], rim.inputs[1])
    rs = N.new('ShaderNodeMath'); rs.operation = 'MULTIPLY'; L.new(rim.outputs[0], rs.inputs[0]); rs.inputs[1].default_value = 4.0
    p.inputs['Emission Color'].default_value = (*srgb('FF8A30'), 1); L.new(rs.outputs[0], p.inputs['Emission Strength'])
    return m


def muszka(n, head):
    velvet = mat(f'muszka_{n}', srgb('C84A0A'), rough=0.75, sss=0.1); bump(velvet, 60, 0.15)
    mu = on_sphere(f'muszka_{n}', head, (0, -1, -0.78)); mu.scale = (1.35, 1.1, 1.1)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1)
        o = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(o.data)
        for vv in bm.verts:
            x, y, z = vv.co
            t = min(1.0, max(0.0, (x + 1) / 2)); w = 0.28 + 0.72 * t ** 0.55
            nz = z * 0.15 * w; ny = y * 0.095 * (0.55 + 0.45 * w)
            nx = 0.03 + t * 0.25 - 0.045 * (1 - min(1, abs(z)) ** 2) * t ** 5
            ny += -0.016 * math.cos(z * 3.2) * t * (y < 0)
            vv.co = (nx * s, ny, nz)
        bm.to_mesh(o.data); bm.free()
        o.parent = mu; o.location = (0, 0, 0.06); smooth(o, 1); o.data.materials.append(velvet)
    sphere(mu, (0, 0, 0.1), (0.055, 0.07, 0.08), m=velvet)


def okulary(n, head):
    """Okrągłe druciane okulary: dwa ronda wokół oczu, mostek, zauszniki po powierzchni kuli."""
    metal = mat(f'okulary_{n}', srgb('2A2A2A'), rough=0.25, metal=0.9)
    R = 0.255
    for s in (-1, 1):
        e = on_sphere(f'szklo_{n}{s}', head, (0.31 * s, -1, 0.3), r=1.07)
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=0.017, major_segments=64, minor_segments=12)
        t = bpy.context.object; t.parent = e; t.scale = (1, 1.04, 1); smooth(t, 1); t.data.materials.append(metal)
    def pk(x, z, r=1.065):
        return tuple(Vector((x, -1, z)).normalized() * r)
    krzywa(f'mostek_{n}', head, [pk(-0.1, 0.36), pk(0, 0.39), pk(0.1, 0.36)], 0.016, metal)
    for s in (-1, 1):
        a0 = Vector(pk(0.31 * s, 0.3, 1.07)) + Vector((R * 0.92 * s, 0, 0.02))
        krzywa(f'zausznik_{n}{s}', head, [tuple(a0), tuple(Vector((0.92 * s, -0.42, 0.34)).normalized() * 1.03),
                                         tuple(Vector((1.0 * s, 0.05, 0.3)).normalized() * 1.02)], 0.014, metal)


def powieki(n, head, eyes_empties, ilosc, kolor, e0=None, kat=0.0):
    """Górna powieka w kolorze kuli nad białkiem: znudzenie (prosto) albo złość (kat: wewnętrzny koniec w dół)."""
    e0 = e0 or E0
    m = mat(f'powieka_{n}', srgb(kolor), rough=0.35, coat=0.45, coat_rough=0.04)
    lids = []
    for e, sd in zip(eyes_empties, (-1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
        o = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(o.data)
        prog = 1 - 2 * ilosc
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, prog, 0), plane_no=(0, 1, 0), clear_inner=True)
        bm.to_mesh(o.data); bm.free()
        o.parent = e; o.location = (0, 0, 0.0); o.scale = (e0.x * 1.12, e0.y * 1.12, 0.15)
        o.rotation_euler = (0, 0, math.radians(kat * sd))
        sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.25; sol.use_rim = True
        smooth(o, 1); o.data.materials.append(m); lids.append(o)
    return lids



def sluchawki(n, head):
    """Kimi: słuchawki z pałąkiem nad kulą i mikrofonem przy buzi."""
    czarny = mat(f'sluch_{n}', srgb('1A1A1E'), rough=0.35, coat=0.5)
    niebieski = mat(f'sluch_akcent_{n}', srgb('1783FF'), rough=0.3, coat=0.6)
    poduszka = mat(f'sluch_pod_{n}', srgb('3A3A42'), rough=0.8)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.09, minor_radius=0.055, major_segments=96, minor_segments=16, rotation=(math.radians(90), 0, 0))
    pal = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(pal.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0.02, 0), plane_no=(0, 1, 0), clear_inner=True)   # lokalne Y = góra po obrocie
    bm.to_mesh(pal.data); bm.free()
    pal.parent = head; smooth(pal, 1); pal.data.materials.append(czarny)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.27, depth=0.16, location=(1.02 * s, 0, 0.02), rotation=(0, math.radians(90), 0))
        c = bpy.context.object; c.parent = head
        c.modifiers.new('bev', 'BEVEL').width = 0.04; c.modifiers['bev'].segments = 4
        for pl in c.data.polygons: pl.use_smooth = True
        c.data.materials.append(czarny)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.035, major_segments=48, minor_segments=10, location=(1.11 * s, 0, 0.02), rotation=(0, math.radians(90), 0))
        t = bpy.context.object; t.parent = head; smooth(t, 1); t.data.materials.append(niebieski)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.06, major_segments=48, minor_segments=12, location=(0.95 * s, 0, 0.02), rotation=(0, math.radians(90), 0))
        t = bpy.context.object; t.parent = head; smooth(t, 1); t.data.materials.append(poduszka)
    krzywa(f'mikrofon_{n}', head, [(-1.0, -0.2, -0.12), (-0.92, -0.62, -0.35), (-0.5, -0.98, -0.42)], 0.022, czarny)
    sphere(head, (-0.47, -0.99, -0.42), (0.065, 0.065, 0.065), m=czarny)


def tabliczka(n, head, rig, hands, gloves):
    """Basal: dwie białe tabliczki z czarnym napisem, TAK w lewej (od widza) dłoni, NIE w prawej.
    Basal nie mówi: podnosi jedną z nich. Zwraca uchwyty tabliczek (do animacji podnoszenia)."""
    kij = mat(f'kij_{n}', srgb('8A5A32'), rough=0.6)
    bialy = mat(f'tab_{n}', srgb('C4C0B8'), rough=0.8)
    czarny = mat(f'tab_txt_{n}', srgb('151515'), rough=0.4)
    karton = mat(f'tab_tyl_{n}', srgb('8C6A44'), rough=0.9)      # tył: karton ze znakiem zapytania (w spoczynku do widza)
    jasny = mat(f'tab_pyt_{n}', srgb('EDE6DA'), rough=0.6)
    try:
        import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wideo', 'render')); from fonty import sciezka
        font = bpy.data.fonts.load(sciezka('arialbd.ttf'))
    except Exception:
        font = None
    uchwyty = []
    for h, g, s, napis in ((hands[0], gloves[0], -1, 'TAK'), (hands[1], gloves[1], 1, 'NIE')):
        h.location = (1.08 * s, -0.35, -0.15); h.rotation_euler = (0, 0, math.radians(-25 * s))
        rekawica.poza(g, 1.0, 30)
        # komp: kasuje obrót głowy (driver), więc tabliczka zawsze patrzy w tę samą stronę świata (do kamery albo tyłem)
        komp = empty(f'komp_{n}_{napis}', h, (0.0, -0.06, 0.0))
        dr = komp.driver_add('rotation_euler', 2).driver; dr.type = 'SCRIPTED'
        v = dr.variables.new(); v.name = 'g'; v.type = 'TRANSFORMS'
        v.targets[0].id = head; v.targets[0].transform_type = 'ROT_Z'; v.targets[0].transform_space = 'LOCAL_SPACE'
        dr.expression = '-g'
        st = empty(f'tabliczka_{n}_{napis}', komp, (0.0, 0.0, 0.0))
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.03, depth=0.66, location=(0, 0, 0.24))
        k = bpy.context.object; k.parent = st; k.data.materials.append(kij)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.8))
        b = bpy.context.object; b.parent = st; b.scale = (0.85, 0.06, 0.5)
        b.modifiers.new('bev', 'BEVEL').width = 0.03; b.modifiers['bev'].segments = 3; b.data.materials.append(bialy)
        bpy.ops.object.text_add(location=(0, -0.035, 0.8), rotation=(math.radians(90), 0, 0))
        t = bpy.context.object; t.parent = st; t.data.body = napis; t.data.size = 0.36; t.data.extrude = 0.012
        t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
        if font: t.data.font = font
        t.data.materials.append(czarny)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.034, 0.8))
        ty = bpy.context.object; ty.parent = st; ty.scale = (0.74, 0.008, 0.4); ty.data.materials.append(karton)
        bpy.ops.object.text_add(location=(0, 0.04, 0.8), rotation=(math.radians(90), 0, math.pi))
        q = bpy.context.object; q.parent = st; q.data.body = '?'; q.data.size = 0.42; q.data.extrude = 0.01
        q.data.align_x = 'CENTER'; q.data.align_y = 'CENTER'
        if font: q.data.font = font
        q.data.materials.append(jasny)
        st['z0'] = math.radians(25 * s)      # kasuje skręt dłoni: tabliczka płasko do kamery
        st.rotation_euler = (0, 0, math.pi + st['z0'])   # w spoczynku napis tyłem do widza; obraca się przy podniesieniu (film.tabliczka)
        uchwyty.append(h)
    return uchwyty


def telefon(n, head, hands, gloves):
    """Gemini: smartfon naprawdę w dłoni. Telefon jest dzieckiem rękawicy (jednostki pliku rękawicy):
    tył opiera się o wnętrze dłoni (+X rękawicy), palce obejmują krawędź, ekran patrzy od dłoni.
    Dłoń ustawiona tak, żeby ekran patrzył na oczy Gemini (test chwytu: test_chwyt.py)."""
    from mathutils import Matrix
    h, g = hands[0], gloves[0]
    h.location = (-1.1, -0.66, -0.38)
    ekran_dir = Vector((0.5, -0.84, 0.12)).normalized()      # +X rękawicy -> w stronę oczu (i trochę do kamery)
    up = Vector((0, 0, 1)); y = up.cross(ekran_dir).normalized(); z = ekran_dir.cross(y)
    h.rotation_mode = 'XYZ'; h.rotation_euler = Matrix((ekran_dir, y, z)).transposed().to_euler()
    rekawica.poza(g, 0.5, -20)
    obud = mat(f'tel_{n}', srgb('2B3038'), rough=0.3, coat=0.9)
    ramka = mat(f'tel_ramka_{n}', srgb('9AA3B0'), rough=0.2, metal=0.8)
    ekran = bpy.data.materials.new(f'ekran_{n}'); ekran.use_nodes = True
    pe = ekran.node_tree.nodes['Principled BSDF']; pe.inputs['Base Color'].default_value = (*srgb('0B1530'), 1)
    pe.inputs['Emission Color'].default_value = (*srgb('8AB8FF'), 1); pe.inputs['Emission Strength'].default_value = 3.0
    bpy.ops.mesh.primitive_cube_add(size=1)
    c = bpy.context.object; c.scale = (11, 70, 135)
    bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = c.modifiers.new('bev', 'BEVEL'); bv.width = 5; bv.segments = 5
    for pl in c.data.polygons: pl.use_smooth = True
    c.data.materials.append(ramka); c.data.materials.append(obud)
    for pl in c.data.polygons:
        if abs(pl.normal.x) > 0.9: pl.material_index = 1
    c.parent = g; c.location = (44, -5, 5)       # opuszki przy krawędzi, ekran wolny
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    e = bpy.context.object; e.scale = (125, 62, 1); e.parent = c; e.location = (5.7, 0, 0); e.data.materials.append(ekran)


# ---------- Power-upy: symbol kultury kraju modelu, wyskakuje zza kuli (złość / wygrana)
def _pioro(parent, loc, kierunek, dl, szer, m, obrot=0.0, normalna=(0, -1, 0)):
    """Pióro: spłaszczona elipsoida skierowana wzdłuż `kierunek`, płaska strona do `normalna` (do kamery)."""
    from mathutils import Matrix
    d = Vector(kierunek).normalized()
    yv = Vector(normalna); yv = (yv - d * yv.dot(d)).normalized(); xv = yv.cross(d)
    e = empty('pioro', parent, loc); e.rotation_mode = 'QUATERNION'
    e.rotation_quaternion = Matrix((xv, yv, d)).transposed().to_quaternion() @ Quaternion((0, 0, 1), obrot)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1)
    o = bpy.context.object; o.parent = e; o.location = (0, 0, dl * 0.5); o.scale = (szer, szer * 0.3, dl * 0.5)
    for pl in o.data.polygons: pl.use_smooth = True
    o.data.materials.append(m)
    return o


def _bezier(pts, t):
    """Punkt na łamanej Catmulla-Roma przez pts, t w [0,1]."""
    n = len(pts) - 1; x = min(t * n, n - 1e-6); i = int(x); u = x - i
    p0 = Vector(pts[max(i - 1, 0)]); p1 = Vector(pts[i]); p2 = Vector(pts[i + 1]); p3 = Vector(pts[min(i + 2, n)])
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def husaria(n, root):
    """Skrzydła husarskie: dwa łuki (czerwona rama) nad kulą, gęsto obsadzone białymi piórami."""
    rama = mat(f'husaria_rama_{n}', srgb('8C1C1C'), rough=0.4, coat=0.5)
    zloto = mat(f'husaria_zloto_{n}', srgb('D4A640'), rough=0.3, metal=0.9)
    biale = mat(f'husaria_pioro_{n}', srgb('F6F4EE'), rough=0.6, sss=0.2)
    szare = mat(f'husaria_pioro2_{n}', srgb('C9C6BE'), rough=0.6)
    for s in (-1, 1):
        pts = [(0.55 * s, 0.75, -0.3), (0.85 * s, 0.95, 0.8), (0.72 * s, 0.85, 1.85), (0.35 * s, 0.55, 2.55)]
        krzywa(f'husaria_luk_{n}{s}', root, pts, 0.055, rama)
        sphere(root, pts[-1], (0.09, 0.09, 0.09), m=zloto)
        N = 34
        for i in range(N):
            t = 0.04 + 0.94 * i / (N - 1)
            p0 = _bezier(pts, t); p1 = _bezier(pts, min(t + 0.02, 1)); tan = (p1 - p0).normalized()
            out = Vector((s, 0.35, 0.0)).normalized()
            out = (out - tan * out.dot(tan)).normalized()
            dl = 0.6 + 0.25 * math.sin(math.pi * t)
            _pioro(root, tuple(p0), tuple(out * 0.9 + tan * 0.45), dl, 0.085, biale if i % 3 else szare)


def orzel(n, root):
    """Skrzydła bielika (orzeł USA): rozpostarte, ciemnobrązowe lotki, jaśniejsze pokrywy."""
    braz = mat(f'orzel_lotki_{n}', srgb('3B2414'), rough=0.6)
    braz2 = mat(f'orzel_pokrywy_{n}', srgb('5E3C22'), rough=0.6)
    zolty = mat(f'orzel_kosc_{n}', srgb('4A2C18'), rough=0.5)
    for s in (-1, 1):
        kraw = [(0.55 * s, 0.7, 0.25), (1.3 * s, 0.85, 1.05), (2.1 * s, 0.9, 1.25), (2.75 * s, 0.85, 0.95)]
        krzywa(f'orzel_kraw_{n}{s}', root, kraw, 0.13, braz2, (1.0, 0.9, 0.6, 0.3))
        N = 22
        for i in range(N):                      # lotki: długie, coraz dłuższe ku końcowi, wachlarz w dół
            t = 0.08 + 0.9 * i / (N - 1)
            p0 = _bezier(kraw, t)
            kier = Vector((s * (0.25 + 1.1 * t), 0.15, -1.0 + 0.55 * t))
            dl = 0.55 + 0.75 * t
            _pioro(root, tuple(p0 + Vector((0, 0.02 * (i % 2), 0))), tuple(kier), dl, 0.17 + 0.05 * t, braz)
        for i in range(18):                     # pokrywy: krótsze, jaśniejsze, bliżej krawędzi
            t = 0.03 + 0.9 * i / 17
            p0 = _bezier(kraw, t) + Vector((0, -0.05, -0.02))
            _pioro(root, tuple(p0), (s * 0.3, 0.05, -1.0), 0.55, 0.16, braz2)


def smok(n, root):
    """Chiński smok: czerwone ciało owinięte za kulą, złote kolce, głowa nad ramieniem."""
    czerw = mat(f'smok_{n}', srgb('C81E1E'), rough=0.35, coat=0.6)
    zloto = mat(f'smok_zloto_{n}', srgb('E6B23A'), rough=0.3, metal=0.8)
    oko = mat(f'smok_oko_{n}', srgb('FFE14A'), rough=0.2)
    pts = []
    for i in range(14):
        a = math.radians(-150 + i * 30)
        pts.append((1.45 * math.cos(a), 0.6 + 0.75 * math.sin(a) * 0.6, -0.7 + i * 0.17))
    pts[-1] = (-1.1, -0.1, 1.75)                     # głowa z lewej, nad ramieniem, w stronę widza
    radii = [0.25 + 0.75 * i / (len(pts) - 1) for i in range(len(pts))]
    krzywa(f'smok_cialo_{n}', root, pts, 0.27, czerw, radii)
    for i in range(1, 40):                           # złote kolce na grzbiecie
        t = i / 40; p0 = _bezier(pts, t); p1 = _bezier(pts, min(t + 0.01, 1))
        r = 0.27 * (0.25 + 0.75 * t)
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.07 * (0.5 + t), radius2=0.0, depth=0.24 * (0.5 + t), location=tuple(p0 + Vector((0, 0, r))))
        c = bpy.context.object; c.parent = root; c.data.materials.append(zloto)
    g = empty(f'smok_glowa_{n}', root, pts[-1]); g.rotation_euler = (0, 0, math.radians(20)); g.scale = (1.7, 1.7, 1.7)
    bpy.ops.mesh.primitive_cube_add(size=1); hd = bpy.context.object; hd.parent = g; hd.location = (0, -0.25, 0); hd.scale = (0.5, 0.75, 0.38)
    smooth(hd, 2); hd.data.materials.append(czerw)
    for sx in (-1, 1):
        sphere(g, (0.17 * sx, -0.32, 0.15), (0.08, 0.08, 0.08), m=oko)
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.06, radius2=0.0, depth=0.45, location=(0.15 * sx, 0.1, 0.3), rotation=(math.radians(-55), math.radians(15 * sx), 0))
        r_ = bpy.context.object; r_.parent = g; r_.data.materials.append(zloto)
        krzywa(f'smok_wasy_{n}{sx}', g, [(0.12 * sx, -0.6, -0.05), (0.45 * sx, -0.75, -0.15), (0.75 * sx, -0.6, -0.4)], 0.015, zloto)
    sphere(g, (0, -0.63, 0.02), (0.12, 0.06, 0.08), m=zloto)   # nos


def powerup(n, k):
    """Buduje power-up postaci jako dziecko głowy; zwraca korzeń (skala 0 = schowany)."""
    cfg = POSTACIE[n]
    root = empty(f'powerup_{n}', k['head'])
    {'husaria': husaria, 'orzel': orzel, 'smok': smok}[cfg['powerup']](n, root)
    return root

def zbuduj_kule(n, polozenie=(0, 0, 0)):
    cfg = POSTACIE[n]
    rig = empty(f'rig_{n}', None, polozenie)
    head = empty(f'head_{n}', rig)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=80, radius=1)
    body = bpy.context.object; body.name = f'kula_{n}'; body.parent = head
    for pl in body.data.polygons: pl.use_smooth = True
    ox, oy, ok = cfg.get('oko', (1, 1, 0))
    EX, EY = EYE[0] * ox, EYE[1] * oy
    e0 = Vector((E0.x * ox, E0.y * oy, E0.z))
    for vt in body.data.vertices:   # zagłębienia na oczy (kształt i przechył oka postaci)
        nn = vt.co.normalized(); off = 0.0
        for d, sd in zip(EYE_DIRS, (-1, 1)):
            lc = d.to_track_quat('Z', 'Y').inverted() @ nn
            if lc.z <= 0: continue
            a_ = math.radians(-ok * sd); cx, cy = lc.x * math.cos(a_) - lc.y * math.sin(a_), lc.x * math.sin(a_) + lc.y * math.cos(a_)
            dd = math.hypot(cx / (EX + 0.02), cy / (EY + 0.02))
            sm = min(1, max(0, (1.12 - dd) / 0.3)); sm = sm * sm * (3 - 2 * sm)
            off += -0.075 * sm + 0.009 * math.exp(-((dd - 1.13) / 0.13) ** 2)
        vt.co = nn * (1 + off)
    smooth(body, 1)
    body.data.materials.append(material_kuli(n, cfg))

    white = mat(f'oko_{n}', (1.0, 1.0, 1.0), rough=0.15, coat=1.0, sss=0.1)
    brown = mat(f'brew_{n}', srgb('3B2216'), rough=0.35, coat=0.6)
    eyes, eye_e, brows = [], [], []
    for s in (-1, 1):
        e = on_sphere(f'oko_{n}{s}', head, (0.31 * s, -1, 0.3), r=0.955); eye_e.append(e)
        e.rotation_quaternion = e.rotation_quaternion @ Quaternion((0, 0, 1), math.radians(ok * s))
        eyes.append(sphere(e, (0, 0, -0.02), tuple(e0), seg=48, m=white))
        b = on_sphere(f'brew_{n}{s}', head, (0.30 * s, -1, 0.64 + (oy - 1) * 0.2))
        bo = krzywa(f'brewc_{n}{s}', b, [(-0.2, -0.014, -0.025), (0, 0.026, 0.0), (0.2, -0.014, -0.025)], 0.072, brown, (0.3, 1.0, 0.3))
        bo.scale = (1, 1, 0.55); brows.append(b)
    if cfg.get('obwodka'):   # białe oczy na białej kuli: cienka ciemna obwódka (jak w countryballs)
        ciemny = mat(f'obwodka_{n}', srgb('2B2B2B'), rough=0.4)
        for e in eye_e:
            bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.075, major_segments=64, minor_segments=10)
            t = bpy.context.object; t.parent = e; t.location = (0, 0, 0.035); t.scale = (e0.x * 1.0, e0.y * 1.0, 0.22)
            smooth(t, 1); t.data.materials.append(ciemny)
    if cfg['powieka'] > 0:
        powieki(n, head, eye_e, cfg['powieka'], cfg.get('flaga') or cfg['kolor'], e0, cfg.get('powieka_kat', 0.0))   # oczy są w górnej połowie
    if cfg['dodatek'] == 'muszka': muszka(n, head)
    if cfg['dodatek'] == 'okulary': okulary(n, head)

    glove = mat(f'dlon_{n}', srgb(cfg['rekawica']), rough=0.42, coat=0.25, sss=0.1)
    hands, gloves = [], []
    for s in (-1, 1):
        h = empty(f'dlon_{n}{s}', head, (1.0 * s, -0.45, -0.52))
        h.rotation_euler = (0, 0, math.radians(-25 * s))
        g, _ = rekawica.zbuduj_rekawice(f'rek_{n}{s}', glove)
        g.parent = h; g.scale = (-SK * s, SK, SK)          # plik = prawa rękawica; po prawej stronie ekranu lustro
        g.location = (-6 * SK * s, -10 * SK, -4 * SK)
        rekawica.poza(g, 1.0, 0.0)
        hands.append(h); gloves.append(g)
    if cfg['dodatek'] == 'sluchawki': sluchawki(n, head)
    if cfg['dodatek'] == 'tabliczka': tabliczka(n, head, rig, hands, gloves)
    if cfg['dodatek'] == 'telefon': telefon(n, head, hands, gloves)
    k = dict(n=n, rig=rig, head=head, eyes=eyes, brows=brows, hands=hands, gloves=gloves, E0=e0)
    if cfg.get('powerup') and os.environ.get('POWERUP') == '1':   # power-upy odrzucone 27.11 (zostają w kodzie, domyślnie wyłączone)
        k['powerup'] = powerup(n, k)
        if os.environ.get('POWERUP_POKAZ') != '1': k['powerup'].scale = (0.001, 0.001, 0.001)
    return k
