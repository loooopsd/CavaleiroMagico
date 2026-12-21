import bpy, json
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
tri=0; inst=0; por={}
for i in dg.object_instances:
    o=i.object
    if o.type not in {'MESH','CURVE','SURFACE','FONT','META'} or o.hide_render: continue
    try:
        me=o.to_mesh(); n=sum(len(p.vertices)-2 for p in me.polygons); o.to_mesh_clear()
    except Exception: continue
    tri+=n; inst+=1
    k=o.name.split('.')[0].rstrip('_0123456789'); por[k]=por.get(k,0)+n
imgs=[(im.name,im.size[0],im.size[1]) for im in bpy.data.images if im.users and im.size[0]]
vram=sum(w*h*4*1.33 for _,w,h in imgs)/1e6
vol=[m.name for m in bpy.data.materials if m.use_nodes and m.users and any(n.type=='OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked for n in m.node_tree.nodes)]
trans=[m.name for m in bpy.data.materials if m.use_nodes and m.users and any(n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value>0.5 for n in m.node_tree.nodes)]
disp=[m.name for m in bpy.data.materials if m.use_nodes and m.users and any(n.type=='OUTPUT_MATERIAL' and n.inputs['Displacement'].is_linked for n in m.node_tree.nodes)]
emis=sum(1 for o in sc.objects if o.type=='MESH' and any(s.material and s.material.use_nodes and any(n.type=='EMISSION' for n in s.material.node_tree.nodes) for s in o.material_slots))
r={'engine':sc.render.engine,'res':[sc.render.resolution_x,sc.render.resolution_y],'samples':sc.cycles.samples,'bounces':sc.cycles.max_bounces,'denoise':sc.cycles.use_denoising,'persistent':sc.render.use_persistent_data,'motion_blur':sc.render.use_motion_blur,'instancias':inst,'triangulos_M':round(tri/1e6,2),'top':sorted(((k,round(v/1e6,2)) for k,v in por.items()),key=lambda x:-x[1])[:8],'texturas':len(imgs),'tex_MB_aprox':round(vram),'luzes':sum(o.type=='LIGHT' and not o.hide_render for o in sc.objects),'mat_volume':vol,'mat_vidro':trans[:8],'mat_displacement':len(disp),'obj_emissivos':emis}
print('PESO='+json.dumps(r,ensure_ascii=False))
