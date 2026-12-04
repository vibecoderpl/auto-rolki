"""Rękawiczka z Sketchfaba (glove.glb, LucineStudio, CC BY) z kośćmi: 3 palce + kciuk.
Używane przez claude_ball.py: zbuduj_rekawice(s, mat) -> (obiekt_rig, kości).
Układ rękawicy (jednostki z pliku, długość ~180): palce w stronę -Y, mankiet +Y,
wnętrze dłoni w stronę -X, kciuk na górze (+Z).
"""
import bpy, bmesh, math, os
from mathutils import Vector

GLB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'glove.glb')

KOSCI = {  # nazwa: punkty od nasady do czubka
    'kciuk': [(6, -2, 46), (2, -24, 60), (-5, -42, 68)],
    'p1': [(10, 2, 16), (2, -38, 10), (-18, -78, 5)],
    'p2': [(10, 6, -13), (2, -34, -22), (-20, -72, -28)],
    'p3': [(10, 10, -38), (3, -20, -48), (-15, -55, -56)],
}


def importuj_mesh():
    przed = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    nowe = [o for o in bpy.data.objects if o not in przed]
    me = [o for o in nowe if o.type == 'MESH'][0]
    mw = me.matrix_world.copy(); me.parent = None; me.matrix_world = mw
    for o in nowe:
        if o is not me: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT'); me.select_set(True); bpy.context.view_layer.objects.active = me
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bm = bmesh.new(); bm.from_mesh(me.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)   # glTF rozcina wierzchołki na szwach -> pęknięcia przy zginaniu
    bm.to_mesh(me.data); bm.free()
    for p in me.data.polygons: p.use_smooth = True
    me.data.shade_smooth() if hasattr(me.data, 'shade_smooth') else None
    return me


def zbuduj_rekawice(name='rekawica', mat=None):
    me = importuj_mesh(); me.name = name + '_mesh'
    if mat is not None:
        me.data.materials.clear(); me.data.materials.append(mat)
    ad = bpy.data.armatures.new(name + '_arm')
    rig = bpy.data.objects.new(name, ad); bpy.context.scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    root = ad.edit_bones.new('dlon'); root.head = (12, 100, 0); root.tail = (12, 15, 0); root.align_roll(Vector((0, 0, 1)))
    for n, pts in KOSCI.items():
        prev = root
        for i in range(len(pts) - 1):
            b = ad.edit_bones.new(f'{n}.{i}'); b.head = pts[i]; b.tail = pts[i + 1]
            b.align_roll(Vector((0, 0, 1))); b.parent = prev; b.use_connect = i > 0; prev = b
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); me.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    sub = me.modifiers.new('sub', 'SUBSURF'); sub.levels = sub.render_levels = 1
    for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
    return rig, me


def poza(rig, zgiecie=0.0, kciuk=0.0, frame=None):
    """zgiecie 0 = otwarta, 1 = pięść; kciuk: kąt w stopniach (+ = do środka)."""
    for n in ('p1', 'p2', 'p3'):
        for i, k in enumerate((75, 95)):
            pb = rig.pose.bones[f'{n}.{i}']; pb.rotation_euler = (0, 0, math.radians(k * zgiecie))
            if frame is not None: pb.keyframe_insert('rotation_euler', frame=frame)
    for i in range(2):
        pb = rig.pose.bones[f'kciuk.{i}']; pb.rotation_euler = (0, 0, math.radians(kciuk * (1.0 if i == 0 else 0.6)))
        if frame is not None: pb.keyframe_insert('rotation_euler', frame=frame)


def wskazuje(rig, frame=None, kciuk=35):
    """Palec wskazujący (p1) prosty, reszta w pięść, kciuk przyciśnięty."""
    for n, zg in (('p1', 0.0), ('p2', 1.0), ('p3', 1.0)):
        for i, k in enumerate((75, 95)):
            pb = rig.pose.bones[f'{n}.{i}']; pb.rotation_euler = (0, 0, math.radians(k * zg))
            if frame is not None: pb.keyframe_insert('rotation_euler', frame=frame)
    for i in range(2):
        pb = rig.pose.bones[f'kciuk.{i}']; pb.rotation_euler = (0, 0, math.radians(kciuk * (1.0 if i == 0 else 0.6)))
        if frame is not None: pb.keyframe_insert('rotation_euler', frame=frame)
