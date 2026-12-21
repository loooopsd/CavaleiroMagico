import bpy,sys,os
sys.path.insert(0,os.path.dirname(__file__))
from vista_v10 import selecionar
s=bpy.context.scene
for name in sys.argv[sys.argv.index('--')+1:]:
 selecionar(name,amostras=8)
 s.render.resolution_percentage=33
 s.render.filepath='//previews_v10/'+name+'.png'
 bpy.ops.render.render(write_still=True)
