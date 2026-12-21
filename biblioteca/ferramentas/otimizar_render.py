# otimizar_render.py — otimizacoes sem perda visivel, aplicadas por camera antes de cada render.
#   preparar_camera(cam)  1) arvores: cheias perto da camera, LOD longe (lod_arvores.por_camera)
#                         2) agua simulada da fonte (FR_dominio): so liga se a fonte aparece no quadro e nao esta
#                            escondida atras de predio (raycast). Fora do quadro ela custava ~25 % do tempo.
#   luz_real.vista() ja chama. Para um video: chamar no inicio de cada plano (pos = pontos do trajeto da camera).
import bpy, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import lod_arvores as LA


def _pontos_fonte():
    dom = bpy.data.objects.get('FR_dominio')
    if not dom: return [], None
    c = dom.matrix_world.translation; dx, dy, dz = (d / 2 for d in dom.dimensions)
    pts = [c + Vector((x, y, z)) for x in (-dx * .8, 0, dx * .8) for y in (-dy * .8, 0, dy * .8) for z in (-dz * .6, 0, dz * .4)]
    return pts, dom


def fonte_visivel(cam, pos=None):
    pts, dom = _pontos_fonte()
    if not dom: return False
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    olhos = [Vector(p) for p in pos] if pos else [cam.matrix_world.translation.copy()]
    for olho in olhos:
        for p in pts:
            v = world_to_camera_view(sc, cam, p) if not pos else Vector((0.5, 0.5, 1))
            if v.z <= 0 or not (-0.05 <= v.x <= 1.05 and -0.05 <= v.y <= 1.05): continue
            d = p - olho; dist = d.length
            hit, loc, _, _, ob, _ = sc.ray_cast(dg, olho, d.normalized(), distance=dist - 0.05)
            if not hit or ob.name.startswith(('FR_', 'GRAMA_')) or ob.name == dom.name:
                return True
            # bateu em algo da propria fonte (rochas) conta como visivel
            if any(c.name in ('FONTE_ROCHOSA', 'FONTE_FLUIDO') for c in ob.users_collection): return True
    return False


def preparar_camera(cam=None, pos=None):
    cam = cam or bpy.context.scene.camera
    r = LA.por_camera(cam, pos)
    dom = bpy.data.objects.get('FR_dominio')
    if dom:
        vis = fonte_visivel(cam, pos)
        dom.hide_render = not vis; r['agua'] = vis
    return r
