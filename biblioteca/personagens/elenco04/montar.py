import bpy,json,math,os
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
D='D:/medieval/biblioteca/personagens/elenco04/'
s=bpy.context.scene
c=bpy.data.collections['HEROI_base'];c.name=name.upper()+'_2D'
r=c.all_objects['HEROI • Controles'];pl=r.parent;fr=pl.parent;root=fr.parent
root.location=(0,0,0);root.rotation_euler=(0,0,0)
for o in list(r.children):
 if name=='princesa' and o.name.startswith('Cabeça'):
  o.hide_render=True;o.hide_set(True);o['uso']='Base original para troca de rosto'
 else:bpy.data.objects.remove(o,do_unlink=True)
cam=bpy.data.objects.new('CAM_'+name,bpy.data.cameras.new(name));s.collection.objects.link(cam);s.camera=cam
cam.location=(0,-6,.94);cam.rotation_euler.x=math.pi/2;cam.data.type='ORTHO';cam.data.ortho_scale=2.22
fr.constraints[0].target=cam
s.render.resolution_x=600;s.render.resolution_y=900;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Estudio');s.world.color=(.64,.68,.72)
def material(file):
 m=bpy.data.materials.new(file);m.use_nodes=True;t=m.node_tree
 tex=t.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(D+file);tex.image.pack()
 bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
 for k in ['Base Color','Emission Color']:t.links.new(tex.outputs[0],bs.inputs[k])
 bs.inputs['Emission Strength'].default_value=.72;bs.inputs['Roughness'].default_value=.8
 return m
m=material(name+'_cor.png');f=material(name+'.jpg')
bpy.context.view_layer.objects.active=r;r.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def pos(x,y):return Vector(((x-201)*.0036,0,(bottom-y)*.0036))
for b in r.data.edit_bones:b.use_connect=False
for k,pts in joints.items():
 if k.startswith("asa"):r.data.edit_bones.new(k).parent=r.data.edit_bones["torax"]
 b=r.data.edit_bones[k];b.head=pos(*pts[0]);b.tail=pos(*pts[1])
bpy.ops.object.mode_set(mode='OBJECT');r.show_in_front=False;r.hide_set(True)
bpy.context.view_layer.update()
for label,bone,z,loops in json.load(open(D+name+'.json')):
 polys=[[Vector((x,y,0)) for x,y in loop] for loop in loops]
 faces=[(i,i+1,i+2,i+3) for i in range(0,4*len(loops),4)] if name!="princesa" else tessellate_polygon(polys);pts=[q for loop in loops for q in loop]
 mesh=bpy.data.meshes.new(label);obj=bpy.data.objects.new(label,mesh);c.objects.link(obj)
 offset=r.pose.bones[bone].tail
 mesh.from_pydata([pos(x,y)-offset+Vector((0,-z*.035,0)) for x,y in pts],[],faces);mesh.update()
 uv=mesh.uv_layers.new()
 for l in mesh.loops:
  x,y=pts[l.vertex_index];uv.data[l.index].uv=(x/400,1-y/600)
 mesh.materials.append(f if z==9 else m)
 obj.parent=r;obj.parent_type='BONE';obj.parent_bone=bone
 obj.matrix_basis=r.pose.bones[bone].matrix.to_3x3().inverted().to_4x4()
 if z==9:
  obj.shape_key_add(name='Basis');key=obj.shape_key_add(name='Piscar' if 'olho' in label else 'Expressao');key.value=0
  mid=sum(v.co.z for v in key.data)/len(key.data)
  for v in key.data:v.co.z=mid+(v.co.z-mid)*(.08 if 'olho' in label else -1)
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.region_3d.view_perspective='CAMERA';v.overlay.show_overlays=False;v.shading.type='SOLID';v.shading.color_type='TEXTURE';v.shading.light='FLAT'
s.render.filepath=D+name+'.png';s.render.image_settings.file_format='PNG'
s.eevee.taa_render_samples=8
print(len(c.all_objects),pl.scale[:])


