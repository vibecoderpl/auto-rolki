"""Lokacje z modeli Sketchfab (CC BY, autorzy w assets/LICENCJA.txt).
kuchnia(): kuchnia babci (Orlando Vallés), kule na stole, stół = z -1 (kula promień 1 stoi na z=0).
japonia(): japońska restauracja (annzep), kule na ulicy przed ladą.
Każda funkcja zwraca dict: 'cam' (obiekt kamery), 'cd' (dane kamery), 'miejsca' (lista x pozycji kul).
"""
import bpy, math, os
from mathutils import Vector, Matrix
from kulki import srgb

DIR = os.path.dirname(os.path.abspath(__file__))


def _import(plik, skala, przesun, obrot_z=0.0):
    przed = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(DIR, 'assets', plik))
    nowe = [o for o in bpy.data.objects if o not in przed]
    root = bpy.data.objects.new(f'lok_{plik}', None); bpy.context.scene.collection.objects.link(root)
    for o in nowe:
        if o.parent is None: o.parent = root
    root.scale = (skala, skala, skala); root.location = przesun; root.rotation_euler = (0, 0, obrot_z)
    bpy.context.view_layer.update()
    return root, nowe


def _swiatlo(name, loc, moc, kolor, rozmiar, cel, typ='AREA', glossy=True):
    ld = bpy.data.lights.new(name, typ); ld.energy = moc; ld.color = kolor
    if typ == 'AREA': ld.size = rozmiar
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(cel) - Vector(loc)).to_track_quat('-Z', 'Y')
    o.visible_glossy = glossy
    return o


def _kamera(loc, cel, lens, fstop, ogn):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('cam'); cd.lens = lens
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = loc; cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (Vector(cel) - Vector(loc)).to_track_quat('-Z', 'Y')
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = ogn
    return cam, cd


def _swiat(kolor, moc):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*srgb(kolor), 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = moc


def _swiatla_kul(miejsca, z=0.0):
    for i, x in enumerate(miejsca):
        _swiatlo(f'key{i}', (x - 2.5, -5, 3.2 + z), 650, (1.0, 0.84, 0.66), 1.2, (x, 0, z))
        _swiatlo(f'rim{i}', (x - 2.6, 2.2, 1.2 + z), 3500, (1.0, 0.55, 0.22), 2.0, (x, 0, z))


def kuchnia(n_kul=5, dx=None):
    """Stół babci: blat ~z 85 cm, środek stołu (-190, 85) cm w pliku. Skala 0.05 j/cm."""
    S = 0.075
    stol_z, stol_x, stol_y = 85.0, -190.0, 84.0
    _, nowe = _import('kuchnia-pl.glb', S, (-stol_x * S, -stol_y * S, -1.0 - stol_z * S))
    for o in nowe:   # schowaj drobne przedmioty stojące na blacie (dzbanek), żeby nie zasłaniały kul
        if o.type != 'MESH': continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
        if -1.6 < mn.z < -0.4 and (mx - mn).length < 8 and abs((mn.x + mx.x) / 2) < 10 and abs((mn.y + mx.y) / 2) < 6:
            o.hide_render = True; print('UKRYTE', o.name)
    _swiat('2A2018', 0.6)
    dx = dx or (2.3 if n_kul >= 5 else 2.6)
    miejsca = [(i - (n_kul - 1) / 2) * dx for i in range(n_kul)]
    # ciepłe światło lampy nad stołem + okno + wypełnienie (model jest bardzo ciemny)
    _swiatlo('lampa', (0, 0.5, 7.0), 1600, (1.0, 0.72, 0.42), 0, (0, 0, 0), typ='POINT')
    _swiatlo('okno', (-9, 6, 4), 2500, (1.0, 0.9, 0.75), 5, (0, 0, 0))
    _swiatlo('fill', (0, -8.5, 2.5), 900, (1.0, 0.85, 0.7), 8, (0, 2, 0), glossy=False)
    _swiatlo('tlo', (6, 6, 4), 1500, (1.0, 0.75, 0.5), 6, (10, 9, 2), glossy=False)
    _swiatla_kul(miejsca)
    cam, cd = _kamera((0, -13.0, 2.6), (0, -1.0, 0.4), 24, 4.0, 10.6)
    return dict(cam=cam, cd=cd, miejsca=miejsca, y=-2.6)


def japonia(n_kul=3):
    """Przed ladą japońskiej restauracji (front = -Y w pliku). Skala 1.25; kule stoją na ulicy przed ladą."""
    S = 1.25
    _import('restauracja-jp.glb', S, (0, 4.0, -1.07 - 0.2 * S))   # płyty chodnika na z=-1 (kule na nich, nie w nich)
    _swiat('9FB8D8', 0.9)
    dx = 2.4
    miejsca = [(i - (n_kul - 1) / 2) * dx for i in range(n_kul)]
    _swiatlo('slonce', (-8, -10, 14), 9, (1.0, 0.93, 0.82), 0, (0, 4, 0), typ='SUN')
    _swiatlo('lampiony', (0, 0.5, 8), 1500, (1.0, 0.7, 0.45), 10, (0, 3, 2))
    _swiatlo('fill', (0, -10, 3), 900, (0.9, 0.95, 1.0), 10, (0, 0, 0), glossy=False)
    _swiatla_kul(miejsca)
    # ulica przed sklepem (kamienne płyty modelu kończą się przy ladzie): duża płaszczyzna pod kulami
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, -10, -1.0))
    m = bpy.data.materials.new('ulica'); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*srgb('8C8780'), 1); p.inputs['Roughness'].default_value = 0.85
    bpy.context.object.data.materials.append(m)
    cam, cd = _kamera((0, -11.0, 1.6), (0, 2.5, 1.6), 26, 4.0, 11.0)
    return dict(cam=cam, cd=cd, miejsca=miejsca, y=0.0)
