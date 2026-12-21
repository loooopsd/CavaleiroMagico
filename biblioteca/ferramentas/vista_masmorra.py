"""Aplique uma câmera com a compensação de luz do respectivo plano."""
import bpy
def selecionar(nome,sc=None):
 sc=sc or bpy.context.scene
 o=sc.objects[nome if nome.startswith('CAM_') else 'CAM_'+nome]
 sc.camera=o
 sc.view_settings.exposure=o['ev']
 sc.view_settings.gamma=o['gamma']
 sc.compositing_node_group.nodes['Cor por vista'].inputs['Saturation'].default_value=o['sat']
 return o
def fechar(valor,sc=None):
 sc=sc or bpy.context.scene
 sc['fecho']=max(0.,min(1.,float(valor)))
 sc.update_tag();bpy.context.view_layer.update()
if __name__=='__main__':
 selecionar(bpy.context.scene.camera.name)

