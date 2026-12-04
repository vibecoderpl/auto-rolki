import bpy, sys, os, math
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
ARGS = sys.argv[sys.argv.index('--') + 1:]
LOK, OUT = ARGS[0], ARGS[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
import kulki, lokacje
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXP', '-1.0'))
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = 32
if LOK == 'kuchnia':
    L = lokacje.kuchnia(5); kto = ['gemini', 'gpt', 'basal', 'claude', 'kimi']
else:
    L = lokacje.japonia(3); kto = ['gpt', 'kimi', 'basal']
for n, x in zip(kto, L['miejsca']):
    k = kulki.zbuduj_kule(n, (x, L['y'], 0)); k['head'].rotation_euler = (0, 0, math.radians(-x * 4))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
