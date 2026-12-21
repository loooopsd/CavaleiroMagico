"""Flores reais (Poly Haven, CC0) para o buque, os arranjos da feira e o vaso. Roda no Blender aberto, arquivo vazio.
Substitui as petalas e hastes modeladas a mao da v02. O cone de papel com laco do GPT continua como base."""
import bpy,math,bmesh,random
from mathutils import Vector as V,Matrix as M
from math import sin,cos,pi,tau
PH='D:/medieval/biblioteca/modelos/polyhaven/'; LIB='D:/medieval/biblioteca/objetos/video04/'
s=bpy.context.scene; random.seed(4)
def traz(arq,nomes):
    with bpy.data.libraries.load(PH+arq) as (a,b): b.objects=[x for x in nomes if x in a.objects]
    return {o.name.split('.')[0]:o for o in b.objects}
gz=traz('flower_gazania/flower_gazania_1k.blend',['flower_gazania_g_LOD0','flower_gazania_e_LOD0','flower_gazania_a_LOD0','flower_gazania_b_LOD0'])
ur=traz('flower_ursinia/flower_ursinia_2k.blend',['flower_ursinia_a_LOD0','flower_ursinia_b_LOD0'])
pw=traz('periwinkle_plant/periwinkle_plant_1k.blend',['periwinkle_plant_03_LOD0','periwinkle_plant_05_LOD0'])
def ilhas(me):
    par=list(range(len(me.vertices)))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for e in me.edges: par[f(e.vertices[0])]=f(e.vertices[1])
    d={}
    for v in me.vertices: d.setdefault(f(v.index),[]).append(v.index)
    return sorted(d.values(),key=len,reverse=True)
def recorta(me0,idx,nome,mat=None):
    b=bmesh.new(); b.from_mesh(me0); b.verts.ensure_lookup_table(); k=set(idx); bmesh.ops.delete(b,geom=[v for v in b.verts if v.index not in k],context='VERTS'); me=bpy.data.meshes.new(nome); b.to_mesh(me); b.free()
    for m in me0.materials: me.materials.append(m)
    return me
def centro(me,q): return sum((me.vertices[i].co for i in q),V())/len(q)
# ---- cabeca e talo normalizados (raio 1, eixo +Z, origem na base do calice)
def cabeca(src,npet):
    me=src.data; I=ilhas(me); pet=[q for q in I if len(q)==npet]; pet=max(pet,key=lambda q:centro(me,q).z); c=centro(me,pet); R=max((me.vertices[i].co-c).length for i in pet); resto=[]; talo=None
    for q in I:
        if q is pet: continue
        mx=max((me.vertices[i].co-c).length for i in q); mn=min((me.vertices[i].co-c).length for i in q)
        if mx<R*1.35: resto+=q
        elif mn<R*.5 and (talo is None or len(q)>len(talo)): talo=q
    b=me.vertices[min(resto+pet,key=lambda i:me.vertices[i].co.z)].co
    # normal do disco
    import numpy as np
    P=np.array([me.vertices[i].co[:] for i in pet]); w,vv=np.linalg.eigh(np.cov((P-P.mean(0)).T)); n=V(vv[:,0]); n=n if n.z>0 else -n
    base=c-n*R*.20; rotm=n.rotation_difference(V((0,0,1))).to_matrix().to_4x4()
    T=M.Scale(1/R,4)@rotm@M.Translation(-base); return me,pet,resto,talo,T
COR={'laranja':(.5,1,1.25),'rosa':(.385,.70,1.9),'amarelo':(.56,1.02,1.75),'creme':(.54,.42,2.1),'carmim':(.455,1.08,1.25),'lilas':(.27,.72,1.7)}
def tinge(mat,cor):
    h,sa,v=COR[cor]; n='Flor real • '+cor+' • '+mat.name
    if n in bpy.data.materials: return bpy.data.materials[n]
    m=mat.copy(); m.name=n; t=m.node_tree
    for x in [x for x in t.nodes if x.type=='TEX_IMAGE' and x.image and 'diff' in x.image.name]:
        links=[(l.to_socket) for l in x.outputs[0].links]; hs=t.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value=h; hs.inputs['Saturation'].default_value=sa; hs.inputs['Value'].default_value=v; t.links.new(x.outputs[0],hs.inputs['Color'])
        for q in links: t.links.new(hs.outputs[0],q)
    return m
CAB={}; 
def monta_cabeca(tipo,cor):
    k=(tipo,cor)
    if k in CAB: return CAB[k]
    me,pet,resto,talo,T=cabeca(gz['flower_gazania_g_LOD0'],165) if tipo=='gazania' else cabeca(ur['flower_ursinia_a_LOD0'],161)
    r=recorta(me,pet+resto,f'Flor {tipo} {cor}'); r.transform(T); sp=set()
    r.materials.append(tinge(r.materials[0],cor)); I=ilhas(r); g=set(max(I,key=len))
    for p in r.polygons: p.material_index=1 if p.vertices[0] in g else 0; p.use_smooth=True
    CAB[k]=r; return r
me,pet,resto,talo,T=cabeca(gz['flower_gazania_g_LOD0'],165); TALO=recorta(me,talo,'Talo real'); co=[v.co.copy() for v in TALO.vertices]; z0,z1=min(c.z for c in co),max(c.z for c in co)
# endireita o talo: cada anel volta ao eixo, comprimento 1, raio natural
NB=12
def eixo(z):
    q=[c for c in co if abs(c.z-z)<(z1-z0)/NB*.9]; return sum(q,V())/len(q) if q else V((0,0,z))
esp=max((c.xy-eixo(c.z).xy).length for c in co)
for v in TALO.vertices:
    e=eixo(v.co.z); d=(v.co-e); v.co=V((d.x/esp,d.y/esp,(v.co.z-z0)/(z1-z0)))
folhas=[]
for k in ('flower_gazania_a_LOD0','flower_gazania_b_LOD0'):
    me=gz[k].data
    for q in ilhas(me)[:3]:
        f=recorta(me,q,'Folha real'); c=[v.co for v in f.vertices]; b=min(c,key=lambda p:p.xy.length).copy(); p=max(c,key=lambda p:(p-b).length).copy(); L=(p-b).length; R=(p-b).rotation_difference(V((0,0,1))).to_matrix().to_4x4(); f.transform(M.Scale(1/L,4)@R@M.Translation(-b)); folhas.append(f)
def colecao(n): c=bpy.data.collections.new(n); s.collection.children.link(c); return c
def poe(c,me,nome,mat): o=bpy.data.objects.new(nome,me); c.objects.link(o); o.matrix_world=mat; return o
def eixos(dir,giro=0): return V((0,0,1)).rotation_difference(V(dir).normalized()).to_matrix().to_4x4()@M.Rotation(giro,4,'Z')
def flor(c,tipo,cor,pos,dir,raio,pe,grosso=.0072):
    pos=V(pos);pe=V(pe); poe(c,monta_cabeca(tipo,cor),f'Flor {cor}',M.Translation(pos)@eixos(dir,random.uniform(0,tau))@M.Scale(raio,4)); d=pos-pe
    poe(c,TALO,'Talo',M.Translation(pe)@eixos(d,random.uniform(0,tau))@M.Diagonal((grosso,grosso,d.length*1.0,1)))
def folha(c,pos,dir,tam): poe(c,random.choice(folhas),'Folha',M.Translation(V(pos))@eixos(dir,random.uniform(0,tau))@M.Scale(tam,4))
def liso(nome,cor,r=.75,tr=0,bump=.0,esc=60):
    m=bpy.data.materials.new(nome); m.use_nodes=True; t=m.node_tree; p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value=(*cor,1); p.inputs['Roughness'].default_value=r
    tc=t.nodes.new('ShaderNodeTexCoord'); n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=esc; n.inputs['Detail'].default_value=8; t.links.new(tc.outputs['Object'],n.inputs['Vector'])
    mx=t.nodes.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.35; mx.inputs[1].default_value=(*cor,1); t.links.new(n.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],p.inputs['Base Color'])
    if bump: b=t.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.002; t.links.new(n.outputs[0],b.inputs['Height']); t.links.new(b.outputs[0],p.inputs['Normal'])
    return m
PAPEL=liso('Papel kraft claro',(.83,.70,.50),.85,bump=.5,esc=90); SEDA=liso('Papel de seda',(.93,.88,.82),.7,bump=.35,esc=40); FITA=liso('Fita de cetim',(.44,.035,.075),.32,bump=.1,esc=20)
def cone(c,nome,mat,r0,r1,z0,z1,bab,nb,fase=0,esp=.0016):
    """papel enrolado com babado na borda e ponta sobreposta"""
    n,k=120,14; v=[];f=[]
    for i in range(n+1):
        u=i/n; a=-pi/2+fase+u*tau*1.10
        for j in range(k+1):
            w=j/k; r=r0+(r1-r0)*w**1.15+.0035*u; amp=bab*w**2.2; r+=amp*sin(nb*a+fase); z=z0+(z1-z0)*w+amp*.9*cos(nb*a*.5+1.3*fase)+.022*w**3*abs(sin(a*2+fase)); v.append((r*cos(a),r*sin(a),z))
    for i in range(n):
        for j in range(k): q=i*(k+1)+j; f.append((q,q+k+1,q+k+2,q+1))
    me=bpy.data.meshes.new(nome); me.from_pydata(v,[],f); me.materials.append(mat); [setattr(p,'use_smooth',True) for p in me.polygons]; o=bpy.data.objects.new(nome,me); c.objects.link(o); m=o.modifiers.new('Espessura','SOLIDIFY'); m.thickness=esp; return o
def fita(c,nome,pts,larg,mat=None):
    cu=bpy.data.curves.new(nome,'CURVE'); cu.dimensions='3D'; sp=cu.splines.new('NURBS'); sp.points.add(len(pts)-1); sp.use_endpoint_u=True; sp.order_u=3
    for p,q in zip(sp.points,pts): p.co=(*q,1)
    cu.extrude=larg/2; cu.bevel_depth=.0009; cu.materials.append(mat or FITA); o=bpy.data.objects.new(nome,cu); c.objects.link(o); return o
def papel(c):
    cone(c,'Papel do buquê',PAPEL,.020,.118,.02,.27,.010,9); cone(c,'Papel de seda',SEDA,.019,.112,.04,.295,.014,11,.8)
    z=.125; r=.058; fita(c,'Fita',[(r*cos(a),r*sin(a),z+.004*sin(3*a)) for a in [i*tau/18 for i in range(20)]],.018)
    for sx in(-1,1):
        fita(c,'Laço',[(0,-r-.004,z),(sx*.03,-r-.022,z+.030),(sx*.062,-r-.016,z+.020),(sx*.058,-r-.010,z-.010),(sx*.026,-r-.012,z-.008),(0,-r-.006,z)],.016); fita(c,'Ponta do laço',[(0,-r-.006,z),(sx*.016,-r-.014,z-.03),(sx*.030,-r-.006,z-.07),(sx*.036,-r-.016,z-.105)],.015)
    b=bpy.data.meshes.new('Nó'); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=.011); bm.to_mesh(b); bm.free(); b.materials.append(FITA); o=poe(c,b,'Nó',M.Translation((0,-r-.008,z))@M.Diagonal((1.1,.8,1,1)))
def pontas(c,n=9):
    for i in range(n): a=i*2.4; r=.011*math.sqrt(i/n); d=V((cos(a)*.22,sin(a)*.22,-1)); poe(c,TALO,'Talo',M.Translation((r*cos(a),r*sin(a),.10))@eixos(d)@M.Diagonal((.0072,.0072,.15+.025*sin(i*2.1),1)))
# ---- disposicao do buque: tres coroas, a frente (-Y) sempre cheia
DISP=[(0,0,.405,'rosa',.072)]+[(.074*cos(a),.074*sin(a),.372,c,.064) for a,c in zip([-pi/2+i*tau/6 for i in range(6)],['amarelo','creme','carmim','laranja','rosa','amarelo'])]+[(.128*cos(a),.128*sin(a),.318,c,.056) for a,c in zip([-pi/2+.30+i*tau/9 for i in range(9)],['rosa','laranja','creme','lilas','amarelo','rosa','creme','carmim','lilas'])]
def buque(nome,comido=False):
    c=colecao(nome); papel(c); pontas(c)
    for i in range(16): a=i*2.4; r=.135 if i%2 else .095; folha(c,(r*.6*cos(a),r*.6*sin(a),.23),(cos(a)*.6,sin(a)*.6,1),.11+.025*(i%3))
    if not comido:
        for i,(x,y,z,cor,R) in enumerate(DISP): flor(c,'gazania' if i%4!=3 else 'gazania',cor,(x+random.uniform(-.006,.006),y,z+random.uniform(-.008,.008)),(x*6.0,y*6.0-.18,1),R,(x*.12,y*.12,.12))
        for i in range(7): a=i*tau/7+.5; flor(c,'ursinia','laranja' if i%2 else 'creme',(.100*cos(a),.100*sin(a),.395-.03*(i%2)),(cos(a)*.8,sin(a)*.8-.2,1),.026,(.01*cos(a),.01*sin(a),.15),.0038)
    else:
        for i,(x,y,z,cor,R) in enumerate(DISP):
            d=V((x*2.2,y*2.2,1)).normalized(); L=.16+.05*sin(i*1.9); poe(c,TALO,'Talo mordido',M.Translation((x*.35,y*.35,.15))@eixos(d,i)@M.Diagonal((.0072,.0072,L,1)))
        # uma flor sobrevivente, tombada e mordida
        me=monta_cabeca('gazania','rosa').copy(); b=bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b,geom=[f for f in b.faces if f.calc_center_median().x>.12 and f.calc_center_median().xy.length>.28],context='FACES'); b.to_mesh(me); b.free()
        pos=V((.085,-.075,.325)); poe(c,me,'Flor mordida',M.Translation(pos)@eixos((.75,-.75,.25),.4)@M.Scale(.062,4)); poe(c,TALO,'Talo',M.Translation((.02,-.02,.15))@eixos(pos-V((.02,-.02,.15)))@M.Diagonal((.0072,.0072,(pos-V((.02,-.02,.15))).length,1)))
    return c
# ---- petala solta para a mordida
def petalas():
    c=colecao('05 • Pétalas')
    for k,cor in enumerate(('rosa','amarelo','creme','carmim')):
        me=monta_cabeca('gazania',cor); b=bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index!=1 or abs(math.atan2(f.calc_center_median().y,f.calc_center_median().x))>.16 or f.calc_center_median().xy.length<.35],context='FACES'); m2=bpy.data.meshes.new('Pétala '+cor); b.to_mesh(m2); b.free(); m2.transform(M.Scale(.07,4)@M.Translation((-.65,0,-.25)))
        for m in me.materials: m2.materials.append(m)
        poe(c,m2,'Pétala '+cor,M.Translation((k*.1,0,0)))
    return c
def arranjo(nome,raio,alt,cores,n=13,R=.075,abre=1.):
    """tufo para balde, vaso ou cesto: origem no nivel da boca do recipiente"""
    c=colecao(nome)
    for i in range(n):
        r=raio*math.sqrt((i+.4)/n)*abre; a=i*2.39996; z=alt*(1-.42*(r/(raio*abre))**2)+random.uniform(-.02,.02); flor(c,'gazania',cores[i%len(cores)],(r*cos(a),r*sin(a),z),(r*cos(a)/raio*.9,r*sin(a)/raio*.9-.25,1),R*random.uniform(.85,1.1),(r*.35*cos(a),r*.35*sin(a),-.05))
    for i in range(int(n*1.1)): a=i*2.1; r=raio*(.35+.5*(i%3)/2); folha(c,(r*.5*cos(a),r*.5*sin(a),0),(cos(a)*.8,sin(a)*.8,1.1),alt*random.uniform(.7,1.0))
    return c
