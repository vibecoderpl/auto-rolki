"""Test chwytu telefonu w rękawicy (układ rękawicy: palce -Y, wnętrze dłoni -X, kciuk +Z).
Z=zgięcie palców, K=kciuk, PX/PY/PZ = środek telefonu, OBR = obrót telefonu wokół X (stopnie)."""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import rekawica
rig, me = rekawica.zbuduj_rekawice()
E = lambda k, d: float(os.environ.get(k, d))
rekawica.poza(rig, E('Z', '0.5'), E('K', '30'))
bpy.ops.mesh.primitive_cube_add(size=1, location=(E('PX', '-36'), E('PY', '-40'), E('PZ', '5')), rotation=(math.radians(E('OBR', '0')), 0, 0))
ph = bpy.context.object; ph.scale = (11, 70, 135)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
ph.modifiers.new('bev', 'BEVEL').width = 5; ph.modifiers['bev'].segments = 4
m = bpy.data.materials.new('t'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.05, 0.06, 0.08, 1)
ph.data.materials.append(m)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 500
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 240
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 4; l = bpy.data.objects.new('s', ld); sc.collection.objects.link(l); l.rotation_euler = (0.6, 0.3, 0.4)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.2, 0.3, 0.5, 1)
ctr = Vector((-10, -10, 5))
for n, d in {'przod': (-1, 0, 0), 'bok': (0, -1, 0), 'skos': (-0.6, -0.6, 0.4), 'tyl': (1, -0.3, 0.2)}.items():
    cam.location = ctr + Vector(d).normalized() * 400
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (ctr - cam.location).to_track_quat('-Z', 'Y')
    sc.render.filepath = f'//c_{n}.png'; bpy.ops.render.render(write_still=True)
