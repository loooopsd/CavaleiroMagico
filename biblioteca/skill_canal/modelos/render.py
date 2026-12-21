"""blender -b cena.blend --python render.py -- SAIDA(prefixo) QUADROS(a-b[:passo] ou lista) PCT AMOSTRAS [pular]  • prefixo_####.png"""
import bpy,sys,time,os
a=sys.argv[sys.argv.index('--')+1:]; pre,qs,pct,am=a[0],a[1],int(a[2]),int(a[3]); pula=len(a)>4
s=bpy.context.scene; Q=[]
for p in qs.split(','):
    if '-' in p: x,_,st=p.partition(':'); i,j=map(int,x.split('-')); Q+=list(range(i,j+1,int(st or 1)))
    else: Q.append(int(p))
mb=float(os.environ.get('BORRAO','0')); s.render.use_motion_blur=mb>0; s.render.motion_blur_shutter=mb or .5; p0=s.render.resolution_percentage; s.render.resolution_percentage=pct; s.eevee.taa_render_samples=am; g=s.compositing_node_group
for n in (g.nodes if g else []):
    if n.type=='BLUR' and 'px' in n and n['px'][0]: n.inputs['Size'].default_value=(n['px'][0]*pct/100,n['px'][1]*pct/100)
    elif n.type=='BLUR': v=n.inputs['Size'].default_value; n.inputs['Size'].default_value=(v[0]*pct/p0,v[1]*pct/p0)      # desfoque do fundo também é em pixels: sem isto o céu sai 4x mais nítido que na prévia
os.makedirs(os.path.dirname(pre),exist_ok=True); s.render.use_overwrite=True; T=time.time()
# animation=True mantem o motor vivo entre quadros (2 s contra 7 s por quadro)
st=Q[1]-Q[0] if len(Q)>1 else 1
if len(Q)>1 and all(b-a==st for a,b in zip(Q,Q[1:])):
    s.frame_start,s.frame_end,s.frame_step=Q[0],Q[-1],st; s.render.filepath=pre+'_'; s.render.use_overwrite=not pula; s.render.image_settings.file_format='PNG'
    cont=[time.time()]
    def fim(sc,*x): print(f'QUADRO {sc.frame_current} {time.time()-cont[0]:.1f}s',flush=True); cont[0]=time.time()
    bpy.app.handlers.render_post.append(fim); bpy.ops.render.render(animation=True)
else:
  for f in Q:
    o=f'{pre}_{f:04d}.png'
    if pula and os.path.exists(o) and os.path.getsize(o)>2000: continue
    t=time.time(); s.frame_set(f); s.render.filepath=o; bpy.ops.render.render(write_still=True); print(f'QUADRO {f} {time.time()-t:.1f}s',flush=True)
print(f'TOTAL {len(Q)} quadros {time.time()-T:.0f}s',flush=True)
