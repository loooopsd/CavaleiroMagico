"""papel2d • cena.py: caixa de ferramentas de TODA cena do canal (dentro do Blender).
SAI='D:/medieval/videos/NN_slug/producao/'; exec(open('D:/medieval/biblioteca/ferramentas/papel2d/cena.py',encoding='utf-8').read())
Catálogo comentado do que existe aqui: biblioteca/skill_canal/animacao.md"""
import bpy,sys,os,math,json,importlib,random
from mathutils import Vector as V,Quaternion as Q,Matrix as M,Euler
from bpy_extras.object_utils import world_to_camera_view as projeta
LIB='D:/medieval/biblioteca/'; SAI=globals().get('SAI') or 'D:/medieval/videos/_rascunho/'      # defina SAI antes do exec
for p in (LIB+'ferramentas',LIB+'ferramentas/papel2d',LIB+'cenarios/colina_torre'):
    if p not in sys.path: sys.path.insert(0,p)
import atuar,aves,prado; importlib.reload(atuar); importlib.reload(aves); importlib.reload(prado)
from atuar import *
from atuar import _mix,DESL; DESL[0]=0
s=bpy.context.scene; D=bpy.data; PX=-pi/2
def anexa(arq,nome,link=True):
    with D.libraries.load(LIB+arq+'.blend') as (a,b):
        assert nome in a.collections,(nome,list(a.collections)[:40]); b.collections=[nome]
    c=b.collections[0]
    if link: s.collection.children.link(c)
    return c
def vazio(n,pai=None,col=None):
    o=D.objects.new(n,None); (col or s.collection).objects.link(o); o.parent=pai; o.empty_display_size=.08; return o
def elenco(*ns):
    rampa_terreiro()
    r=[]
    for n in ns:
        c=D.collections.get(n+'_2D') or anexa('personagens/elenco_2d/elenco_2d_v03',n+'_2D'); a=Ator(c); a.nome=n; r.append(a)
        for o in c.all_objects:
            for k in o.constraints:
                if k.type=='COPY_ROTATION': k.target=None
    return r
def camera_nova(nome):
    o=D.objects.get(nome)
    if not o: o=D.objects.new(nome,D.cameras.new(nome)); s.collection.objects.link(o)
    o.data.sensor_width=36; o.data.sensor_fit='AUTO'; o.data.clip_start=.3; o.data.clip_end=2000; o.data.dof.use_dof=False; return o
def adereco(nome,arq='objetos/video04/assets_princesa_v02',pai=None,local=True):
    """copia local (editavel) ou instancia da colecao"""
    c=D.collections.get(nome) or anexa(arq,nome,False)
    if not local:
        o=vazio('Cena • '+nome,pai); o.instance_type='COLLECTION'; o.instance_collection=c; return o
    raiz=vazio('Cena • '+nome,pai); nc=D.collections.new('Cena • '+nome); s.collection.children.link(nc); mapa={}
    for o in c.all_objects: q=o.copy(); mapa[o]=q; nc.objects.link(q)
    for o,q in mapa.items():
        if o.parent in mapa: q.parent=mapa[o.parent]; q.matrix_parent_inverse=o.matrix_parent_inverse.copy()
        else: q.parent=raiz
    raiz['col']=nc.name; return raiz
_ux={}
def chave(o,k,v,f,ix=None):
    """grava quando muda e segura o anterior"""
    i=(o.as_pointer(),k); u=_ux.get(i); v=round(v,5) if isinstance(v,float) else tuple(round(a,5) for a in v) if isinstance(v,(tuple,list,V)) else v
    if u and u[0]==v: _ux[i]=(v,f,u[2]); return
    if u and u[2]!=u[1]: setattr(o,k,u[0]); o.keyframe_insert(k,frame=u[1])
    setattr(o,k,v); o.keyframe_insert(k,frame=f); _ux[i]=(v,f,f)
def na_mao(o,A,f,p,ang=0.,prof=.004,esc=1.,fino=.06,rx=0.,ry=0.):
    """adereço modelado de frente para -Y preso ao papel do ator: p no plano do desenho, ang em graus, fino = achatamento em profundidade"""
    if o.parent!=A.fr: o.parent=A.fr; o.matrix_parent_inverse=M.Identity(4); o.rotation_mode='XYZ'
    e=esc if isinstance(esc,(tuple,list)) else (esc,)*3
    chave(o,'location',(p[0]*A.esc[0]*A.espelho,p[1]*A.esc[1],prof),f); chave(o,'rotation_euler',(PX+radians(rx),radians(ry),radians(ang)*A.espelho),f); chave(o,'scale',(e[0]*A.espelho,e[1]*fino,e[2]),f)
def ve(o,vis,f,filhos=True):
    for q in ([o]+list(o.children_recursive) if filhos else [o]):
        if q.get('nunca'): continue
        chave(q,'hide_render',not vis,f)
def solto(o,f,p,rot=None,esc=None):
    chave(o,'location',tuple(p),f)
    if rot is not None: chave(o,'rotation_euler',tuple(radians(a) for a in rot),f)
    if esc is not None: chave(o,'scale',(esc,)*3 if isinstance(esc,(int,float)) else tuple(esc),f)
# ------------------------------------------------ chão por raio
_bvh={}
def arvore(*nomes):
    from mathutils.bvhtree import BVHTree
    k=nomes
    if k not in _bvh:
        dg=bpy.context.evaluated_depsgraph_get(); vs=[];fs=[]
        for n in nomes:
            for o in [o for o in s.objects if o.name==n or o.name.split('.')[0]==n]:
                if o.type!='MESH': continue
                e=o.evaluated_get(dg); me=e.to_mesh(); W=e.matrix_world; b=len(vs); vs+=[W@v.co for v in me.vertices]; fs+=[[b+i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
        _bvh[k]=BVHTree.FromPolygons(vs,fs)
    return _bvh[k]
CHAO=('Colina','Terreiro','Caminho do vale','Margem de barro')
def chao(x,y,alto=60,nomes=None):
    r=arvore(*(nomes or CHAO)).ray_cast(V((x,y,alto)),V((0,0,-1))); return r[0].z if r[0] else 0.
# ------------------------------------------------ luz
def escala_comp(pct):
    g=s.compositing_node_group
    for n in g.nodes:
        if n.type=='BLUR':
            v=n.inputs['Size'].default_value
            if 'px' not in n: n['px']=[float(v[0]),float(v[1])] if v[0]>150 else [0.,0.]
            if n['px'][0]: n.inputs['Size'].default_value=(n['px'][0]*pct/100,n['px'][1]*pct/100)
def rampa_terreiro():
    """a borda do terreiro fica 7 mm acima do caminho e o degrau aparece como um fio preto: a última volta desce para baixo do chão"""
    o=D.objects.get('Terreiro')
    if not o or o.get('rampa'): return
    g={}
    for v in o.data.vertices:
        x=v.co.x/3.4; y=(v.co.y+5)/2.36; r=math.hypot(x,y)
        if r>.3: g.setdefault(round(math.degrees(math.atan2(y,x))/4.5)%80,[]).append((r,v))
    for L in g.values():
        m=max(r for r,_ in L)
        for r,v in L:
            if r>m-.03: v.co.z-=.020
    o['rampa']=True; o.data.update()
def luz_colina(cam,ref='colina',modo='dia',pct=25,amostras=12,gramas=('colina',),vaza=(1.15,.94),fantasma=0.,feixes=None):
    """take contínuo: sol da câmera `ref` da biblioteca, fixo no mundo; câmera própria; gramas = quais coberturas ligar"""
    import vista_v10; s.render.resolution_x=1080; s.render.resolution_y=1920; s.render.resolution_percentage=pct
    vista_v10.selecionar(ref,modo,amostras); s.camera=cam
    for o in s.objects:
        if o.name.startswith('GRAMA_'): o.hide_render=o.name[6:] not in gramas
    for n in s.compositing_node_group.nodes:
        if n.type=='GLARE' and n.inputs['Type'].default_value=='Ghosts': n.inputs['Strength'].default_value=fantasma
        if n.type=='GLARE' and n.inputs['Type'].default_value=='Sun Beams' and feixes is None: n.mute=True
    el=[n for n in s.compositing_node_group.nodes if n.type=='ELLIPSEMASK']
    for n in el:
        if abs(n.inputs['Size'].default_value[0]-.95)>.01: n.inputs['Position'].default_value=vaza
    escala_comp(pct)
def luz_vila(cam,az=-35,modo='dia',pct=25,amostras=12,pontos=None,vaza=(1.15,.94)):
    """vila: sol em azimute fixo do mundo (graus, 0 = leste, 90 = norte); LOD das arvores pelo trajeto da camera"""
    import luz_real as LR, otimizar_render as OR, grama3d; s.render.resolution_x=1080; s.render.resolution_y=1920; s.render.resolution_percentage=pct; s.camera=cam
    LR.ceu(modo); LR.render(modo,amostras); LR.apontar_sol(az_mundo=az); LR.comp(modo,None,vaza); r=OR.preparar_camera(cam,pontos); grama3d.so_da_camera('nenhuma')
    for n in s.compositing_node_group.nodes:
        if n.type=='GLARE' and n.inputs['Type'].default_value=='Ghosts': n.inputs['Strength'].default_value=0
    escala_comp(pct); return r
def saida(nome,t0,t1,pct=25,amostras=12):
    r=s.render; r.fps=30; s.frame_start,s.frame_end=F(t0),F(t1)-1; r.resolution_x,r.resolution_y,r.resolution_percentage=1080,1920,pct
    r.use_sequencer=False; r.use_persistent_data=True; r.use_overwrite=True; r.use_placeholder=False; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'; r.image_settings.compression=15; r.filepath=SAI+'quadros/'+nome+'_'
    s.eevee.taa_render_samples=amostras; s.name='Cena • '+nome
def salva(nome):
    s.frame_set(s.frame_start); p=SAI+nome+'.blend'; bpy.ops.wm.save_as_mainfile(filepath=p,compress=True); return p
def mats_papel(nome,cor,emi=.33):
    m=D.materials.get(nome)
    if m: return m
    m=D.materials.new(nome); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); a=nt.nodes.new('ShaderNodeBsdfDiffuse'); b=nt.nodes.new('ShaderNodeEmission'); x=nt.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value=emi
    c=tuple(atuar_lin(v) for v in cor); a.inputs[0].default_value=(*[i*.85 for i in c],1); b.inputs[0].default_value=(*c,1); nt.links.new(a.outputs[0],x.inputs[1]); nt.links.new(b.outputs[0],x.inputs[2]); nt.links.new(x.outputs[0],o.inputs[0]); return m
def atuar_lin(v): v=v/255 if v>1 else v; return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
TINTA=lambda: mats_papel('Papel • tinta adereço',(38,24,22),.105)
def chapa(nome,pts,mat,pai=None,z=0.,col=None,borda=0.,furos=None):
    """poligono chapado no plano XZ (frente -Y), com contorno de tinta atras"""
    import bmesh
    from mathutils.geometry import tessellate_polygon
    col=col or s.collection; o=None
    def faz(n,P,m,y):
        tris=tessellate_polygon([[V((a,b,0)) for a,b in P]]); me=D.meshes.new(n); me.from_pydata([(a,y,b) for a,b in P],[],[tuple(t) for t in tris]); me.update()
        bm=bmesh.new(); bm.from_mesh(me)
        for f in bm.faces:
            if f.normal.y>0: f.normal_flip()
        bm.to_mesh(me); bm.free(); me.materials.append(m); q=D.objects.new(n,me); col.objects.link(q); q.parent=pai; return q
    if borda:
        n=len(P:=list(pts)); ar=sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n)); sg=1 if ar>0 else -1; B=[]
        for i in range(n):
            a,b,c=V(P[i-1]),V(P[i]),V(P[(i+1)%n]); d=((b-a).normalized()+(c-b).normalized()); d=d.normalized() if d.length>1e-6 else (b-a).normalized(); nn=V((d.y,-d.x))*sg; B.append(tuple(b+nn*borda))
        faz(nome+' • tinta',B,TINTA(),-z+.004)
    return faz(nome,pts,mat,-z)
def quadros_vazios(): return None
def papel_solto(nome,u=.5,v=.5,giro=0.,arq='personagens/elenco/elenco',obs=None):
    """acessorio chapado da biblioteca (ACC_*) solto do rig antigo: origem no ponto da pega (u,v em fracao da caixa), giro em graus"""
    c=anexa(arq,nome); bpy.context.view_layer.update(); ms=[o for o in c.all_objects if o and o.type=='MESH' and (not obs or any(k in o.name for k in obs))]
    P=[o.matrix_world@w.co for o in ms for w in o.data.vertices]; lo=V([min(p[i] for p in P) for i in range(3)]); hi=V([max(p[i] for p in P) for i in range(3)]); g=V((lo.x+(hi.x-lo.x)*u,(lo.y+hi.y)/2,lo.z+(hi.z-lo.z)*v)); r=vazio('Cena • '+nome)
    for o in ms:
        me=o.data.copy(); me.transform(M.Rotation(radians(-giro),4,'Y')@M.Translation(-g)@o.matrix_world); q=D.objects.new('Cena • '+o.name,me); s.collection.objects.link(q); q.parent=r
    s.collection.children.unlink(c); return r
def objeto(arq,nome,centro=True):
    with D.libraries.load(LIB+arq+'.blend') as (a,b): b.objects=[nome]
    o=b.objects[0]; s.collection.objects.link(o)
    if centro: # origem no chao, no centro da base
        P=[o.matrix_world@V(q) for q in o.bound_box]; g=V(((min(p.x for p in P)+max(p.x for p in P))/2,(min(p.y for p in P)+max(p.y for p in P))/2,min(p.z for p in P))); me=o.data.copy(); me.transform(M.Translation(-g)@o.matrix_world); o.data=me; o.matrix_world=M.Identity(4)
    return o
def no_papel(o,f,p,A,ang=0.,esc=1.,fino=.3,q=None):
    """objeto solto no mundo, virado para a camera como o papel do ator A (ou quaternio q)"""
    q=(q or A.fr.rotation_quaternion); r=q@Q((0,0,1),radians(ang))@Q((1,0,0),PX); o.rotation_mode='QUATERNION'; u=getattr(no_papel,'_q',{}); a=u.get(o.name)
    if a and a.dot(r)<0: r.negate()
    u[o.name]=r.copy(); no_papel._q=u; e=esc if isinstance(esc,(tuple,list)) else (esc,)*3
    chave(o,'location',tuple(p),f); chave(o,'rotation_quaternion',tuple(r),f); chave(o,'scale',(e[0],e[1]*fino,e[2]),f)
def esconde_fora(o,f): chave(o,'location',(0,0,-50),f)
# ------------------------------------------------ asa que cobre a lente (passagem entre cenas)
def asa_lente(cam):
    """tres fileiras de penas presas a camera; unidade = meia altura do quadro"""
    r=vazio('Asa na lente',cam); r.rotation_euler=(-pi/2,0,0); tons=[mats_papel(f'Pena lente {i}',c,1.) for i,c in enumerate(((13,14,20),(19,21,30),(27,30,42),(44,48,64)))]
    def pena(x,y,L,w,a,m,z,n):
        P=[(-w*.5,0),(-w*.52,-L*.35),(-w*.46,-L*.7),(-w*.30,-L*.90),(0,-L),(w*.30,-L*.92),(w*.46,-L*.7),(w*.52,-L*.35),(w*.5,0)]; c,q=cos(radians(a)),sin(radians(a)); g=lambda P:[(x+u*c-v*q,y+u*q+v*c) for u,v in P]
        chapa(n,g(P),tons[m],r,z); chapa(n+' • haste',g([(-.010,0),(-.004,-L*.93),(.004,-L*.93),(.010,0)]),tons[3],r,z+.002)
    k=0
    for j,(y,L,w,N) in enumerate(((-.20,2.1,.56,9),(.45,1.5,.46,9),(1.02,1.0,.36,9))):
        for i in range(N): u=(i-(N-1)/2)/((N-1)/2); pena(u*1.02,y+.10*(1-u*u),L*(1-.06*u*u),w,9*u,(i+j)%3,.01*j+.003*(i%2)+.001*i/N,f'pena{k}'); k+=1
    chapa('braço da asa',[(-1.35,.75),(-.9,1.22),(-.3,1.42),(.4,1.44),(1.0,1.25),(1.35,.8),(1.2,.62),(.4,.80),(-.4,.80),(-1.2,.60)],tons[0],r,.045); return r
def vaza_chave(f,k):
    """apaga o vazamento de luz da lente enquanto algo escuro cobre o quadro (k de 0 a 1)"""
    g=s.compositing_node_group; a=vaza_chave.__dict__.setdefault('u',{})
    for n in g.nodes:
        if n.type=='MATH' and n.operation=='MULTIPLY' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='SEPARATE_COLOR':
            if 'v0' not in n: n['v0']=n.inputs[1].default_value
            n.inputs[1].default_value=n['v0']*k; n.inputs[1].keyframe_insert('default_value',frame=f)
def asa_passa(o,t,f,entra=None,sai=None):
    """entra=(t0,t1) sobe de baixo ate cobrir; sai=(t0,t1) some por cima"""
    if entra: y=tr(t,(entra[0],-2.9),(entra[1],-.05,'sai'),(entra[1]+.08,.05)); v=t>=entra[0]-.001
    else: y=tr(t,(sai[0],.05),(sai[1],3.1,'entra')); v=t<=sai[1]+.001
    ve(o,v,f)
    if v: k=.5*18/cam.data.lens; chave(o,'location',(0,y*k,-.5),f); chave(o,'scale',(k,k,k),f); chave(o,'rotation_euler',(-pi/2,0,radians(-5+6*y)),f)
# ------------------------------------------------ contato: ponto do mundo -> coordenada do desenho (na linha do olhar da camera)
def no_plano(A,P):
    q=A.encara(A._camq); C=A._camp; n=q@V((0,0,1)); d=V(P)-C; k=(V(A.p)-C).dot(n)/d.dot(n); l=q.inverted()@(C+d*k-V(A.p)); return V((l.x/(A.esc[0]*A.espelho),l.y/A.esc[1]))
# ------------------------------------------------ lama que cobre a lente
def lama_lente(cam):
    """borroes presos a camera; unidade = meia altura do quadro. Mesma semente nas duas cenas"""
    r=vazio('Lama na lente',cam); r.rotation_euler=(-pi/2,0,0); esc=mats_papel('Lama lente',(138,92,54),.85); cl=mats_papel('Lama lente clara',(176,124,78),.85); es=mats_papel('Lama lente escura',(116,76,43),.85); br=mats_papel('Lama lente brilho',(244,220,188),.9); rnd=random.Random(7); L=[]
    G=[(x*.36+rnd.uniform(-.05,.05),y*.42+rnd.uniform(-.05,.05)) for y in(-2,-1,0,1,2) for x in(-1,0,1)]; rnd.shuffle(G)
    for i,(x,y) in enumerate(G):
        e=vazio(f'Borrão.{i}',r); e['c']=(x,y); f1,f2,f3=[rnd.uniform(0,tau) for _ in range(3)]; N=34; R=rnd.uniform(.42,.50)
        rr=lambda a:R*(1+.10*sin(3*a+f1)+.09*sin(5*a+f2)+.06*sin(8*a+f3)); P=[(rr(tau*k/N)*cos(tau*k/N),rr(tau*k/N)*sin(tau*k/N)) for k in range(N)]
        chapa(f'borrao{i}',P,esc if i%2 else es,e,.006*i,borda=.018); chapa(f'borrao{i}b',[(p*.60-.05,q*.60+.06) for p,q in P],cl if i%3==0 else esc,e,.006*i+.001); chapa(f'borrao{i}c',[(-R*.42+.075*cos(tau*k/12)*1.5-.03*sin(tau*k/12),R*.46+.03*sin(tau*k/12)+.05*cos(tau*k/12)) for k in range(12)],br,e,.006*i+.002)
        for k in range(3): a=f1+k*2.1; d=R*1.28; chapa(f'borrao{i}p{k}',[(d*cos(a)+.05*cos(tau*j/10),d*sin(a)+.05*sin(tau*j/10)) for j in range(10)],esc if i%2 else es,e,.006*i,borda=.012)
        L.append(e)
    return r,L
def lama_base(r,f): k=.5*18/r.parent.data.lens; chave(r,'location',(0,0,-.5),f); chave(r,'scale',(k,k,k),f)
def lama_bate(r,L,t,f,t0,t1):
    """os borroes batem na lente um a um entre t0 e t1 e escorrem de leve"""
    lama_base(r,f)
    for i,e in enumerate(L):
        u=(t-(t0+(t1-t0)*i/len(L)))/.07; ve(e,u>0,f); x,y=e['c']
        if u>0: k=tr(u,(0,.15),(1,1.12,'sai'),(2,1)); chave(e,'location',(x,0,y-.03*max(0,t-t0)),f); chave(e,'scale',(k,1,k),f)
def prado_vivo():
    """chao do prado com manchas e textura visiveis de cima (so nas cenas do take proprio)"""
    nt=D.materials['Prado'].node_tree; nt.nodes['Mix (Legacy)'].inputs[0].default_value=.5; nt.nodes['Mix (Legacy).001'].inputs[0].default_value=.75
def poca_molhada():
    """poça lisa e molhada, sem o granulado que cintila em plano médio"""
    m=D.materials.new('Poça de lama lisa'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; g=nt.nodes.new('ShaderNodeNewGeometry'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.6; n.inputs['Detail'].default_value=2.5; r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.68; r.color_ramp.elements[0].color=(.135,.066,.028,1); r.color_ramp.elements[1].color=(.265,.142,.066,1); k=nt.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value=.35; k.inputs['Distance'].default_value=.05
    nt.links.new(g.outputs['Position'],n.inputs['Vector']); nt.links.new(n.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color']); nt.links.new(n.outputs['Fac'],k.inputs['Height']); nt.links.new(k.outputs[0],b.inputs['Normal']); b.inputs['Roughness'].default_value=.2; b.inputs['Coat Weight'].default_value=.4
    for sl in D.objects['Poça'].material_slots: sl.material=m
    return m
def lama_malha(nome='Pelota de lama'):
    import bmesh; m=D.materials.get(nome)
    if not m:
        m=D.materials.new(nome); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.23,.118,.052,1); b.inputs['Roughness'].default_value=.22; b.inputs['Coat Weight'].default_value=.5
    L=[]
    for j in range(4):
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); rnd=random.Random(j+3); a=[rnd.uniform(0,tau) for _ in range(6)]
        for v in bm.verts: c=v.co; v.co=c*(1+.16*sin(2.3*c.x+a[0])+.14*sin(2.9*c.y+a[1])+.13*sin(2.6*c.z+a[2]))
        me=D.meshes.new(f'Pelota de lama {j}'); bm.to_mesh(me); bm.free(); me.materials.append(m)
        for p in me.polygons: p.use_smooth=True
        L.append(me)
    return L
# ------------------------------------------------ masmorra
def luz_masmorra(cam,ev=.25,gama=1.12,sat=1.12,pct=25,amostras=24,limiar=1.6,bloom=.32,vaza=(.5,.5)):
    """interior: exposição, gama e saturação fixas no take; bloom contido (só chama, vitral e metal)"""
    s.render.resolution_x=1080; s.render.resolution_y=1920; s.render.resolution_percentage=pct; s.camera=cam; s.view_settings.exposure=ev; s.view_settings.gamma=gama; g=s.compositing_node_group; g.nodes['Cor por vista'].inputs['Saturation'].default_value=sat; s.eevee.taa_render_samples=amostras
    for n in g.nodes:
        if n.type=='GLARE':
            k=n.inputs['Type'].default_value
            if k=='Bloom': n.inputs['Threshold'].default_value=limiar; n.inputs['Strength'].default_value=bloom; n.inputs['Size'].default_value=.55; n.inputs['Clamp'].default_value=True; n.inputs['Maximum'].default_value=6
            if k=='Fog Glow': n.inputs['Strength'].default_value=.16; n.inputs['Threshold'].default_value=3.
            if k=='Ghosts': n.inputs['Strength'].default_value=0
    escala_comp(pct)
def mat_luz(nome,cor,forca=3.):
    m=D.materials.get(nome)
    if m: return m
    m=D.materials.new(nome); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeEmission'); b.inputs[0].default_value=(*[atuar_lin(v) for v in cor],1); b.inputs[1].default_value=forca; nt.links.new(b.outputs[0],o.inputs[0]); return m
def estouro():
    """nó de exposição no começo do compositor: a luz da saída engole o quadro"""
    g=s.compositing_node_group; n=g.nodes.get('Estouro')
    if n: return n
    n=g.nodes.new('CompositorNodeExposure'); n.name='Estouro'; rl=next(x for x in g.nodes if x.type=='R_LAYERS'); L=[l for l in g.links if l.from_node==rl and l.from_socket.name=='Image']; dest=[l.to_socket for l in L]
    for l in L: g.links.remove(l)
    g.links.new(rl.outputs['Image'],n.inputs['Image'])
    for d in dest: g.links.new(n.outputs[0],d)
    return n
def estouro_chave(f,ev): n=estouro(); i=n.inputs['Exposure']; i.default_value=ev; i.keyframe_insert('default_value',frame=f)
def arma(A,f,espada,escudo):
    """liga e desliga espada e escudo durante a cena (usar com equipa(True,True))"""
    if not A.__dict__.get("_armas"):
        A._armas=[o for o in A.rig.children_recursive if o.name.startswith(("Espada","Escudo","Relevo • Espada","Relevo • Escudo")) or (o.parent_bone=="mao.E" and not o.name.startswith("Mão"))]; A.partes=[o for o in A.partes if o not in A._armas]
    for o in A._armas:
        for nome,liga in (('Espada',espada),('Escudo',escudo)):
            if o.name.startswith((nome,'Relevo • '+nome)) or (nome=='Escudo' and o.parent_bone=='mao.E' and not o.name.startswith('Mão')): chave(o,'hide_render',bool(o.get('h0',0)) or not liga,f)
def corre_frente(A,u,alt=.20,amp=1.,x=.13):
    """corrida de frente para a câmera (u = fase em radianos): joelho sobe encurtado, corpo quica e torce"""
    for L,fa,sg in (('D',0.,-1),('E',pi,1)): c=sin(u+fa); A.perna(L,sg*(x-.03*max(0,c)),.06+alt*max(0,c),dobra=.45*(1 if L=='E' else -1),pe=sg*8*max(0,c))
    A.p=A.p+V((0,0,.055*amp*abs(sin(u)))); A.gira('torax',4.5*amp*sin(u)); A.gira('cabeca',-3.*amp*sin(u+.5)); A.move('quadril',.012*sin(u),0)
def estrela(nome,pai=None,cor=(255,244,206),forca=4.):
    """brilho de quatro pontas para metal"""
    r=vazio(nome,pai); P=[]
    for k in range(8): a=tau*k/8; q=1. if k%2==0 else .16; P.append((q*cos(a),q*sin(a)))
    chapa(nome+' pontas',P,mat_luz('Brilho • estrela',cor,forca),r); return r

# ------------------------------------------------ vestido que senta (formas da saia numa copia local da malha)
def formas_sentar(P,peca='Corpo',cint=.80,barra=.235,canto=.83):
    """cria as formas Poltrona e Grama na saia. cint = altura da cintura, barra = altura da barra no meio, canto = fracao onde fica a ponta da barra"""
    import montar,bisect
    o=next(q for q in P.partes if q.name.split('.')[0]==peca); o.data=o.data.copy(); montar.grade(o,.03)
    b=P.rig.data.bones[o.parent_bone]; W=b.matrix_local@M.Translation((0,b.length,0))@o.matrix_basis; Wi=W.inverted()
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    C=[W@v.co for v in o.data.vertices]; N=80; larg=[[.02,.02] for _ in range(N+1)]
    # largura real em cada altura: cruza as ARESTAS com a linha (faixa sem vértice media a saia estreita demais e abria um degrau reto no pano)
    for e in o.data.edges:
        a,b=C[e.vertices[0]],C[e.vertices[1]]; ua,ub=[(cint-c.z)/(cint-barra)*N for c in(a,b)]
        if ua>ub: a,b,ua,ub=b,a,ub,ua
        for k in range(max(0,math.ceil(ua)),min(N,math.floor(ub))+1):
            x=a.x+(b.x-a.x)*((k-ua)/(ub-ua) if ub-ua>1e-9 else 0); larg[k][0]=max(larg[k][0],-x); larg[k][1]=max(larg[k][1],x)
    def w0(u,d): q=lim(u)*N; k=min(N-1,int(q)); return larg[k][d]+(larg[k+1][d]-larg[k][d])*(q-k)
    li=lambda u,*p: tr(u,*p,e='lin')
    def perfil(W1,Z1):
        def f(x,z):
            u=(cint-z)/(cint-barra)
            if u<=0: return x,z
            d=0 if x<0 else 1; r=lim(x/max(.03,w0(u,d)),-1.02,1.02); w=W1(min(u,canto),d)*(math.sqrt(max(0,1-((u-canto)/(1.02-canto))**2)) if u>canto else 1.); return r*w,Z1(u)
        return f
    poltrona=perfil(lambda u,d: tr(u,(0,w0(0,d)),(.16,.235),(.34,.325),(.55,.345),(1,.325)),lambda u: li(u,(0,cint),(.12,.735),(.34,.645),(.60,.50),(1,.265)))
    grama=perfil(lambda u,d: w0(0,d)+(.60-w0(0,d))*sin(pi/2*min(1,u/canto))**1.05,   # parte SEMPRE da largura real do quadril; valor fixo abria um degrau reto
        lambda u: li(u,(0,cint),(.15,.735),(canto,.475),(1,.415)))
    for n,f in (('Poltrona',poltrona),('Grama',grama)):
        k=o.shape_key_add(name=n); k.value=0; k.slider_min=0; k.slider_max=1
        for c,d in zip(C,k.data): x,z=f(c.x,c.z); d.co=Wi@V((x,c.y,z))
    P.saia=o; return o
def senta(P,f,poltrona=0.,grama=0.):
    for n,v in (('Poltrona',poltrona),('Grama',grama)):
        k=P.saia.data.shape_keys.key_blocks[n]; i=(k.as_pointer(),'value'); u=_ux.get(i); v=round(v,4)
        if u and u[0]==v: _ux[i]=(v,f,u[2]); continue
        if u and u[2]!=u[1]: k.value=u[0]; k.keyframe_insert('value',frame=u[1])
        k.value=v; k.keyframe_insert('value',frame=f); _ux[i]=(v,f,f)

# ------------------------------------------------ o dia passa: sol anda, ceu vira de 'dia' para 'tarde' (k de 0 a 1)
def ceu_do_dia():
    import luz_real as LR; w=s.world; nt=w.node_tree; n,l=nt.nodes,nt.links
    if n.get('FIM'): return
    sid=lambda c,i: next(q for q in c if q.identifier==i); cfg=LR.PRESETS['tarde']
    img=D.images.get(cfg['hdri']) or D.images.load(LR.HDRI_DIR+'/'+cfg['hdri']); sol,hz=LR._analisar_hdri(img); w['sol_tarde']=list(sol); tc=n['Texture Coordinate']; lp=n['Light Path']; bg=n['BG']
    mp=n.new('ShaderNodeMapping'); mp.name='ROT2'; env=n.new('ShaderNodeTexEnvironment'); env.image=img; env.interpolation='Cubic'; env.name='Ceu tarde'; cl=n.new('ShaderNodeVectorMath'); cl.operation='MINIMUM'; cl.inputs[1].default_value=(8,8,8)
    l.new(tc.outputs['Generated'],mp.inputs['Vector']); l.new(mp.outputs[0],env.inputs['Vector']); l.new(env.outputs[0],cl.inputs[0])
    m2=n.new('ShaderNodeMix'); m2.data_type='RGBA'; l.new(lp.outputs['Is Camera Ray'],sid(m2.inputs,'Factor_Float')); l.new(cl.outputs[0],sid(m2.inputs,'A_Color')); hs=n.new('ShaderNodeHueSaturation'); hs.name='Cor do poente'; hs.inputs['Saturation'].default_value=1.8; hs.inputs['Value'].default_value=.58; l.new(env.outputs[0],hs.inputs['Color']); l.new(hs.outputs[0],sid(m2.inputs,'B_Color'))   # so o que a camera ve: poente com cor, sem mexer na luz
    fim=n.new('ShaderNodeMix'); fim.data_type='RGBA'; fim.name='FIM'; ant=bg.inputs['Color'].links[0].from_socket; l.new(ant,sid(fim.inputs,'A_Color')); l.new(sid(m2.outputs,'Result_Color'),sid(fim.inputs,'B_Color')); l.new(sid(fim.outputs,'Result_Color'),bg.inputs['Color']); sid(fim.inputs,'Factor_Float').default_value=0
    for o in (nt,D.objects['SOL_REAL'],D.objects['SOL_REAL'].data): limpa(o)
    D.objects['SOL_REAL'].rotation_mode='QUATERNION'
def hora(f,az,el,k,giro=0.,exp=None,lift=None):
    """az/el do sol no mundo (graus), k = quanto ja virou tarde; giro = giro extra das nuvens"""
    import luz_real as LR; w=s.world; n=w.node_tree.nodes; A,B=LR.PRESETS['dia'],LR.PRESETS['tarde']; sid=lambda c,i: next(q for q in c if q.identifier==i)
    if 'hexs' not in w: w['hexs']=1
    so=V(w['sol_hdri']); st=V(w['sol_tarde']); r1=atan2(so.y,so.x)-radians(az)+radians(giro); r2=atan2(st.y,st.x)-radians(az)
    for nome,r in (('ROT',r1),('ROT2',r2)): i=n[nome].inputs['Rotation']; i.default_value=(0,0,r); i.keyframe_insert('default_value',frame=f)
    i=sid(n['FIM'].inputs,'Factor_Float'); i.default_value=k; i.keyframe_insert('default_value',frame=f)
    i=sid(n['FORCA'].inputs,'A_Float'); i.default_value=_mix(A['forca'],B['forca'],k); i.keyframe_insert('default_value',frame=f)
    o=D.objects['SOL_REAL']; d=V((cos(radians(az))*cos(radians(el)),sin(radians(az))*cos(radians(el)),sin(radians(el)))); q=(-d).to_track_quat('-Z','Y')
    u=hora.__dict__.get('q'); 
    if u and u.dot(q)<0: q.negate()
    hora.q=q.copy(); o.rotation_quaternion=q; o.keyframe_insert('rotation_quaternion',frame=f)
    ca,cb=LR.hexcol(A['sol_cor'])[:3],LR.hexcol(B['sol_cor'])[:3]; o.data.color=_mix(ca,cb,k); o.data.energy=_mix(A['sol'],B['sol'],k); o.data.keyframe_insert('color',frame=f); o.data.keyframe_insert('energy',frame=f)
    g=s.compositing_node_group
    for m in g.nodes:
        if m.type=='COLORBALANCE':
            for nome,c in (('Color Lift','lift'),('Color Gain','ganho')):
                i=m.inputs[nome]; i.default_value=(*_mix(A[c],lift if lift and c=='lift' else B[c],k),1); i.keyframe_insert('default_value',frame=f)
    e=_mix(A['expo'],B['expo'],k) if exp is None else exp; s.view_settings.exposure=e; s.view_settings.keyframe_insert('exposure',frame=f)

# ------------------------------------------------ presets de gesto e efeito tirados do vídeo 04 (t = segundos; tudo preso a um ator)
exec(open(LIB+'ferramentas/papel2d/gestos.py',encoding='utf-8').read())
