import bpy,sys,os
sys.path.insert(0,os.path.dirname(__file__))
from vista_v10 import selecionar
s=bpy.context.scene
for name,frame in [('cha',1),('livro',41),('varanda',89),('colina',1)]:
 s.frame_set(frame);selecionar(name,amostras=12)
 s.render.resolution_percentage=50
 s.render.filepath='//previews_v11/'+name+'.png'
 bpy.ops.render.render(write_still=True)
