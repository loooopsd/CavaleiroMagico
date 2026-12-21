"""Seleção não destrutiva das câmeras de teste no Blender, sem iniciar render."""
import bpy,sys
sys.path.insert(0,'D:/medieval/biblioteca/ferramentas')
import luz_real as L,grama3d
expo={"lama":1.48,"colina":.86,"varanda":.82,"entrada":1.42,"pombo":1.69,"piquenique":1.6,"aerea":.76,"serenata":1.45,"clareira":1.9,"despedida":1.02,"mirante":1.08,"vista":.4}
def selecionar(nome,modo=None):
    sc=bpy.context.scene
    cam=sc.objects['CAM_'+nome]
    modo=modo or ('tarde' if nome=='despedida' else 'dia')
    sc.camera=cam
    grama3d.so_da_camera(cam.name)
    L.preparar(modo,32)
    L.apontar_sol(cam,-60 if nome in ['colina','aerea'] else 70)
    sc.view_settings.exposure=expo.get(nome,.82)
    sc.view_settings.gamma=gamma.get(nome,1.)
    sc.objects['Luz difusa'].data.energy=fill.get(nome,.86)
    return cam

gamma={'colina':.91,'aerea':.8,'vista':.89,'varanda':.91,'trilha':.84,'lama':.9}
fill={'colina':.52,'aerea':.38,'trilha':.4,'varanda':.6,'clareira':1.25,'piquenique':1.22,'lama':1.05}

