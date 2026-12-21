"""mede onde cada rosto cai no quadro (0–1, y para baixo) e grava em qa/rostos_<cena>.json
blender -b cena.blend --python rostos.py -- PASTA <cena> <f0> <f1> <desloc global>"""
import bpy,sys,json,os
from bpy_extras.object_utils import world_to_camera_view as wc
from mathutils import Vector as V
a=sys.argv[sys.argv.index('--')+1:]; PASTA,cena,f0,f1,des=a[0],a[1],int(a[2]),int(a[3]),int(a[4]); s=bpy.context.scene
s.render.use_simplify=True; s.render.simplify_subdivision=0
def raiz(o):
    while o.parent: o=o.parent
    return o
P={}
for o in s.objects:
    if o.type=='MESH' and o.parent_type=='BONE' and o.parent_bone in('rosto',) and raiz(o).name.startswith('POSIÇÃO'): P.setdefault(raiz(o).name.split('•')[-1].strip(),[]).append(o)
# fora da conta: tudo que pesa e não mexe com rosto
fora=0
for o in s.objects:
    if o.type in('MESH','EMPTY','CURVE') and not raiz(o).name.startswith('POSIÇÃO') and o.name not in('CAM',) and not o.animation_data: o.hide_viewport=True; fora+=1
print('ATORES',{k:len(v) for k,v in P.items()},'fora',fora); R={}
for f in range(f0,f1+1):
    s.frame_set(f); c=s.camera; d={}
    for k,L in P.items():
        q=[]
        for o in L:
            if o.hide_render: continue
            for b in o.bound_box:
                u=wc(s,c,o.matrix_world@V(b))
                if u.z>.05: q.append((u.x,1-u.y,u.z))
        if len(q)<8: continue
        x=[i[0] for i in q]; y=[i[1] for i in q]; z=sum(i[2] for i in q)/len(q)
        if max(x)<0 or min(x)>1 or max(y)<0 or min(y)>1: continue
        d[k]=[round(v,3) for v in(min(x),max(x),min(y),max(y),z)]
    R[f+des]=d
os.makedirs(PASTA+'/qa',exist_ok=True); json.dump(R,open(PASTA+f'/qa/rostos_{cena}.json','w')); print('ROSTOS',cena,len(R))
