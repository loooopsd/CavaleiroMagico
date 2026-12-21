"""Trono de madeira entalhada, vitrais e passadeira da sala do esqueleto • referência: refs/masmorra_flow_v1/trono_chefao_corte.png e _3q.png
exec dentro do Blender; frente do trono = -Y, origem no chão, no centro do assento"""
import bpy,bmesh,math,random,os
import numpy as np
from math import pi,sin,cos,tau,radians,hypot,atan2,sqrt
from mathutils import Vector as V,Matrix as M
TEX='D:/medieval/biblioteca/texturas/'; PASTA='D:/medieval/biblioteca/objetos/video04/'
_l=lambda v:(v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4)
def _mat(nome):
    m=bpy.data.materials.get(nome)
    if m: return m,None
    m=bpy.data.materials.new(nome); m.use_nodes=True; return m,m.node_tree
def _tex(nt,arq,esc,cor=True,rot=(0,0,0)):
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(esc if isinstance(esc,tuple) else (esc,)*3); mp.inputs['Rotation'].default_value=rot; t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(TEX+arq,check_existing=True); t.projection='BOX'; t.projection_blend=.25
    if not cor: t.image.colorspace_settings.name='Non-Color'
    nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],t.inputs[0]); return t
def madeira(nome='Trono • carvalho entalhado',a=(84,46,24),b=(196,128,70),esc=1.6):
    m,nt=_mat(nome)
    if not nt: return m
    b_=nt.nodes['Principled BSDF']; t=_tex(nt,'medieval_wood/medieval_wood_diff_1k.jpg',esc); d=_tex(nt,'medieval_wood/medieval_wood_disp_1k.jpg',esc,False); bw=nt.nodes.new('ShaderNodeRGBToBW'); r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.08; r.color_ramp.elements[1].position=.62; r.color_ramp.elements[0].color=(*[_l(v) for v in a],1); r.color_ramp.elements[1].color=(*[_l(v) for v in b],1)
    k=nt.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value=.55; k.inputs['Distance'].default_value=.02; nt.links.new(t.outputs[0],bw.inputs[0]); nt.links.new(bw.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b_.inputs['Base Color']); nt.links.new(d.outputs[0],k.inputs['Height']); nt.links.new(k.outputs[0],b_.inputs['Normal']); b_.inputs['Roughness'].default_value=.42; b_.inputs['Coat Weight'].default_value=.25; b_.inputs['Coat Roughness'].default_value=.25; return m
def veludo(nome='Trono • veludo vermelho',cor=(176,30,34),esc=7.,gasto=0.):
    m,nt=_mat(nome)
    if not nt: return m
    b=nt.nodes['Principled BSDF']; t=_tex(nt,'rough_linen/rough_linen_diff_1k.jpg',esc) if os.path.exists(TEX+'rough_linen/rough_linen_diff_1k.jpg') else None; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.55; c=(*[_l(v) for v in cor],1); mx.inputs[6].default_value=c; mx.inputs[7].default_value=(1,1,1,1)
    if t: nt.links.new(t.outputs[0],mx.inputs[7]); k=nt.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value=.35; k.inputs['Distance'].default_value=.004; nt.links.new(t.outputs[0],k.inputs['Height']); nt.links.new(k.outputs[0],b.inputs['Normal'])
    if gasto: # pisado, com manchas e desbotado
        g=nt.nodes.new('ShaderNodeNewGeometry'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.1; n.inputs['Detail'].default_value=7; n.inputs['Roughness'].default_value=.62; r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.34; r.color_ramp.elements[1].position=.66; r.color_ramp.elements[0].color=(.34,.26,.25,1); r.color_ramp.elements[1].color=(1,1,1,1); m2=nt.nodes.new('ShaderNodeMix'); m2.data_type='RGBA'; m2.blend_type='MULTIPLY'; m2.inputs[0].default_value=gasto; nt.links.new(g.outputs['Position'],n.inputs['Vector']); nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(mx.outputs[2],m2.inputs[6]); nt.links.new(r.outputs[0],m2.inputs[7]); nt.links.new(m2.outputs[2],b.inputs['Base Color'])
    else: nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.72; b.inputs['Sheen Weight'].default_value=.8; b.inputs['Sheen Roughness'].default_value=.35; b.inputs['Sheen Tint'].default_value=(1,.45,.40,1); return m
def ouro(nome='Trono • ouro velho',cor=(236,176,72),rug=.28):
    m,nt=_mat(nome)
    if not nt: return m
    b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*[_l(v) for v in cor],1); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=rug; n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=40; k=nt.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value=.12; k.inputs['Distance'].default_value=.01; nt.links.new(n.outputs[0],k.inputs['Height']); nt.links.new(k.outputs[0],b.inputs['Normal']); b.inputs['Emission Color'].default_value=(*[_l(v) for v in cor],1); b.inputs['Emission Strength'].default_value=.06; return m
def marfim(nome='Trono • osso polido'):
    m,nt=_mat(nome)
    if not nt: return m
    b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*[_l(v) for v in (232,214,178)],1); b.inputs['Roughness'].default_value=.35; n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=14; r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(*[_l(v) for v in (196,168,122)],1); r.color_ramp.elements[1].color=(*[_l(v) for v in (240,226,196)],1); nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color']); return m
def gema(nome='Trono • rubi',cor=(220,20,40)):
    m,nt=_mat(nome)
    if not nt: return m
    b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*[_l(v) for v in cor],1); b.inputs['Roughness'].default_value=.05; b.inputs['Coat Weight'].default_value=1; b.inputs['Emission Color'].default_value=(*[_l(v) for v in cor],1); b.inputs['Emission Strength'].default_value=.35; return m
class Peca:
    def __init__(s,nome,col,mat,pai=None,liso=True,chanfro=0.): s.bm=bmesh.new(); s.n=nome; s.c=col; s.m=mat; s.p=pai; s.l=liso; s.ch=chanfro
    def caixa(s,a,b):
        a,b=V(a),V(b); r=bmesh.ops.create_cube(s.bm,size=1); d=b-a
        for v in r['verts']: v.co=V(((v.co.x+.5)*d.x+a.x,(v.co.y+.5)*d.y+a.y,(v.co.z+.5)*d.z+a.z))
        return s
    def prisma(s,pts,y0,y1):
        A=[s.bm.verts.new((x,y0,z)) for x,z in pts]; B=[s.bm.verts.new((x,y1,z)) for x,z in pts]; n=len(pts); s.bm.faces.new(A); s.bm.faces.new(B[::-1])
        for i in range(n): s.bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i])[::-1])
        return s
    def anel(s,fora,dentro,y0,y1):
        """moldura entre dois contornos com o mesmo numero de pontos"""
        n=len(fora); L=[[s.bm.verts.new((x,y,z)) for x,z in c] for c,y in ((fora,y0),(dentro,y0),(fora,y1),(dentro,y1))]
        for i in range(n):
            j=(i+1)%n
            for a,b in ((0,1),(3,2),(2,0),(1,3)): s.bm.faces.new((L[a][i],L[a][j],L[b][j],L[b][i]))
        return s
    def bola(s,p,r,e=(1,1,1),n=2): 
        q=bmesh.ops.create_icosphere(s.bm,subdivisions=n,radius=r)
        for v in q['verts']: v.co=V((v.co.x*e[0]+p[0],v.co.y*e[1]+p[1],v.co.z*e[2]+p[2]))
        return s
    def torno(s,p,perfil,n=20):
        """perfil [(raio,z)...] em torno do eixo z"""
        R=[[s.bm.verts.new((p[0]+r*cos(tau*k/n),p[1]+r*sin(tau*k/n),p[2]+z)) for k in range(n)] for r,z in perfil]
        for a,b in zip(R,R[1:]):
            for k in range(n): s.bm.faces.new((a[k],a[(k+1)%n],b[(k+1)%n],b[k]))
        s.bm.faces.new(R[0][::-1]); s.bm.faces.new(R[-1]); return s
    def fim(s):
        bmesh.ops.recalc_face_normals(s.bm,faces=s.bm.faces); me=bpy.data.meshes.new(s.n); s.bm.to_mesh(me); s.bm.free(); me.materials.append(s.m)
        for p in me.polygons: p.use_smooth=s.l
        o=bpy.data.objects.new(s.n,me); s.c.objects.link(o); o.parent=s.p
        if s.ch: b=o.modifiers.new('Chanfro','BEVEL'); b.width=s.ch; b.segments=3; b.limit_method='ANGLE'; b.angle_limit=radians(35); b.harden_normals=True
        return o
def arco(w,z0,zc,n=18):
    """contorno arqueado: meia largura w, base z0, centro do arco zc (anti-horario a partir da base esquerda)"""
    return [(-w,z0),(w,z0)]+[(w*cos(pi*k/n),zc+w*sin(pi*k/n)) for k in range(n+1)]
def capitone(nome,col,mat,pai,w,z0,zc,y,A=.055,sx=.165,sz=.20,nu=64,nv=120):
    """estofado com botoes em losango dentro de um arco, virado para -Y; devolve tambem os pontos dos botoes"""
    top=zc+w*.999; vs=[]; fs=[]
    def alt(x,z):
        p=x/sx+(z-z0)/sz; q=x/sx-(z-z0)/sz; h=(abs(sin(pi*p))*abs(sin(pi*q)))**.38
        wz=w if z<=zc else sqrt(max(0,w*w-(z-zc)**2)); bd=min(wz-abs(x),z-z0,(w-hypot(x,z-zc)) if z>zc else 9); return A*(.25+.75*h)*min(1,max(0,bd)/.05)**.5
    for j in range(nv+1):
        z=z0+(top-z0)*j/nv; wz=w if z<=zc else sqrt(max(1e-5,w*w-(z-zc)**2))
        for i in range(nu+1): x=wz*(2*i/nu-1); vs.append((x,y-alt(x,z),z))
    for j in range(nv):
        for i in range(nu): a=j*(nu+1)+i; fs.append((a,a+1,a+nu+2,a+nu+1))
    me=bpy.data.meshes.new(nome); me.from_pydata(vs,[],fs); me.materials.append(mat)
    for p in me.polygons: p.use_smooth=True
    o=bpy.data.objects.new(nome,me); col.objects.link(o); o.parent=pai; B=[]
    for a in range(-8,40):
        for b in range(-40,40):
            x=sx*(a+b)/2; z=z0+sz*(a-b)/2; wz=w if z<=zc else sqrt(max(0,w*w-(z-zc)**2))
            if z0+.06<z<top-.05 and abs(x)<wz-.05: B.append((x,y-.016,z))
    return o,B
def trono(nome='05 • Trono',link=True):
    col=bpy.data.collections.new(nome)
    if link: bpy.context.scene.collection.children.link(col)
    r=bpy.data.objects.new(nome+' • raiz',None); col.objects.link(r); W,G,P,R,O=madeira(),ouro(),marfim(),veludo(),gema()
    q=Peca('Trono • estrutura',col,W,r,False,.012)
    for s in(-1,1):
        q.caixa((s*.62-.075,.28,0),(s*.62+.075,.45,2.42)); q.caixa((s*.62-.095,.26,.0),(s*.62+.095,.47,.16)); q.caixa((s*.62-.095,.26,2.30),(s*.62+.095,.47,2.40)); q.caixa((s*.62-.075,-.52,0),(s*.62+.075,-.37,.84)); q.caixa((s*.62-.095,-.54,0),(s*.62+.095,-.35,.14)); q.caixa((s*.62-.095,-.56,.84),(s*.62+.095,.30,.93)); q.caixa((s*.62-.035,-.40,.24),(s*.62+.035,.30,.34)); q.caixa((s*.62-.03,-.40,.34),(s*.62+.03,.30,.80))
    q.caixa((-.56,-.50,.22),(.56,-.40,.43)); q.caixa((-.56,-.42,.34),(.56,.34,.43)); q.caixa((-.56,.33,.30),(.56,.42,2.02)); q.fim()
    f=arco(.56,.46,1.78); d=arco(.46,.56,1.78); Peca('Trono • moldura do encosto',col,W,r,False,.012).anel(f,d,.24,.36).fim()
    g=[(-.70,2.16),(.70,2.16),(.56,2.40),(.40,2.46),(.30,2.62),(.14,2.72),(0,3.02),(-.14,2.72),(-.30,2.62),(-.40,2.46),(-.56,2.40)]; Peca('Trono • frontão',col,W,r,False,.014).prisma(g,.27,.41).fim()
    h=[(x*.78,2.16+(z-2.16)*.80+.03) for x,z in g]; Peca('Trono • frontão relevo',col,W,r,False,.01).prisma(h,.235,.28).fim()
    k=[(.11*cos(tau*i/28),2.50+.11*sin(tau*i/28)) for i in range(28)]; k2=[(.075*cos(tau*i/28),2.50+.075*sin(tau*i/28)) for i in range(28)]; Peca('Trono • medalhão',col,G,r,True,.006).anel(k,k2,.20,.25).fim(); Peca('Trono • rubi do frontão',col,O,r).bola((0,.235,2.50),.078,(1,.45,1),3).fim()
    e,B=capitone('Trono • encosto capitonê',col,R,r,.46,.56,1.78,.33); t=Peca('Trono • botões',col,R,r)
    for b in B: t.bola(b,.017,(1,.6,1),2)
    t.fim(); t=Peca('Trono • tachas',col,G,r); pts=arco(.485,.535,1.78,24); L=[]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        n=max(1,round(hypot(b[0]-a[0],b[1]-a[1])/.052)); L+=[(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)]
    for x,z in L: t.bola((x,.235,z),.0135,(1,.7,1),1)
    for i in range(22): t.bola((-.53+1.06*i/21,-.505,.395),.0135,(1,.7,1),1)
    t.fim()
    # almofada com volume, costura e cordao
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=26,use_grid_fill=True)
    for v in bm.verts:
        x,y,z=v.co*2; k=(1-abs(x)**5)*(1-abs(y)**5); rx=(1-.06*abs(z)**3); fr=.012*sin(x*21+y*7)*abs(z)*(1-k*.5); v.co=V((x*.535*rx,-.10+y*.42*rx,.50+z*(.045+.055*k)+fr*(z>0)))
    me=bpy.data.meshes.new('Trono • almofada'); bm.to_mesh(me); bm.free(); me.materials.append(R)
    for p in me.polygons: p.use_smooth=True
    o=bpy.data.objects.new('Trono • almofada',me); col.objects.link(o); o.parent=r
    c=bpy.data.curves.new('Trono • cordão',"CURVE"); c.dimensions='3D'; c.bevel_depth=.013; c.bevel_resolution=3; sp=c.splines.new('POLY'); P4=[(.50*sg1,-.10+.40*sg2) for sg1,sg2 in((-1,-1),(1,-1),(1,1),(-1,1))]; N=[]
    for i in range(4):
        a,b=P4[i],P4[(i+1)%4]
        for j in range(8): N.append((a[0]+(b[0]-a[0])*j/8,a[1]+(b[1]-a[1])*j/8))
    sp.points.add(len(N)-1)
    for p,(x,y) in zip(sp.points,N): p.co=(x*1.05,y*1.0-.10*.0,.505,1)
    sp.use_cyclic_u=True; c.materials.append(G); o=bpy.data.objects.new('Trono • cordão',c); col.objects.link(o); o.parent=r
    for s in(-1,1):
        Peca('Trono • punho',col,P,r).torno((s*.62,-.46,.93),[(.05,0),(.07,.02),(.045,.045),(.085,.085),(.10,.13),(.085,.175),(.04,.205),(.004,.213)]).fim(); Peca('Trono • pináculo',col,W,r).torno((s*.62,.365,2.42),[(.085,0),(.095,.03),(.05,.06),(.075,.12),(.085,.17),(.055,.23),(.028,.31),(.004,.42)]).fim(); Peca('Trono • bola do pináculo',col,G,r).bola((s*.62,.365,2.85),.035).fim(); Peca('Trono • rubi do braço',col,O,r).bola((s*.62,-.565,.60),.035,(1,.5,1)).fim(); Peca('Trono • aro do braço',col,G,r).bola((s*.62,-.525,.60),.052,(1,.35,1)).fim()
    for o in col.objects: o['peca']='trono'
    return col,r
def vitral_png(arq=PASTA+'vitral_v01.png',W=512,H=1400,sem=5):
    """janela gótica: medalhões, losangos e chumbo. Sem obra de ninguém: desenho por regra"""
    if os.path.exists(arq): return arq
    rng=np.random.default_rng(sem); J=np.array([[226,32,44],[24,74,196],[20,150,92],[250,190,40],[128,44,170],[40,170,214],[240,112,30]],float)/255; yy,xx=np.mgrid[0:H,0:W].astype(float); x=(xx-W/2)/(W/2); y=(H-yy)/(W/2)          # unidade = meia largura
    # fundo em celas irregulares
    n=260; px=rng.uniform(-1,1,n); py=rng.uniform(0,H/(W/2),n); ci=rng.choice([1,1,1,4,5,2],n); d1=np.full(x.shape,9.); d2=np.full(x.shape,9.); ix=np.zeros(x.shape,int)
    for i in range(n):
        d=np.hypot(x-px[i],y-py[i]); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); ix=np.where(m,i,ix); d1=np.where(m,d,d1)
    luz=rng.uniform(.62,1.25,n); C=J[ci][ix]*luz[ix][...,None]; chumbo=(d2-d1)<.034
    for k,cy in enumerate((.95,2.15,3.35,4.45)):
        dx,dy=x,y-cy; r=np.hypot(dx,dy); a=np.arctan2(dy,dx); R=.66 if k<3 else .5; m=r<R; s=((a/(2*np.pi)*12+.5*(k%2))%12).astype(int); cor=np.where((s%2==0)[...,None],J[0 if k%2==0 else 3],J[3 if k%2==0 else 0]); cor=np.where((r<R*.62)[...,None],np.where((((a/(2*np.pi)*6)%6).astype(int)%2==0)[...,None],J[1],J[5]),cor); cor=np.where((r<R*.26)[...,None],J[3] if k%2==0 else J[0],cor); C=np.where(m[...,None],cor*(1.05+.12*np.cos(6*a))[...,None],C)
        fr=lambda q,n_: np.abs(((a/(2*np.pi)*n_+q)%1)-.5)>.5-.02*n_/(2*np.pi)/np.maximum(r,.05)
        l=(np.abs(r-R)<.030)|(np.abs(r-R*.62)<.020)|(np.abs(r-R*.26)<.018)|(fr(.5*(k%2),12)&(r<R)&(r>R*.62))|(fr(0,6)&(r<R*.62)&(r>R*.26)); chumbo=np.where(r<R+.030,l,chumbo)
    bd=1-np.abs(x); b=bd<.13; q=((y*4.5).astype(int)+(x>0))%2; C=np.where(b[...,None],np.where((q==0)[...,None],J[0],J[3]),C); chumbo=np.where(b,(np.abs(bd-.13)<.02)|((y*4.5)%1<.10),chumbo)
    g=np.clip(1+.16*(rng.random((H//8+1,W//8+1)).repeat(8,0).repeat(8,1)[:H,:W]-.5),0,2); C=np.clip(C*g[...,None],0,1); C[chumbo]=.012
    img=bpy.data.images.new('vitral_v01',W,H,alpha=False); A=np.ones((H,W,4),np.float32); A[...,:3]=C[::-1]; img.pixels.foreach_set(A.ravel()); img.filepath_raw=arq; img.file_format='PNG'; img.save(); bpy.data.images.remove(img); return arq
def vitral(nome,col,w,h,forca=2.2,mat_pedra=None):
    """janela de frente para -Y, origem no peitoril; arco ogival"""
    m,nt=_mat('Vitral • luz %.1f'%forca)
    if nt:
        nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); e=nt.nodes.new('ShaderNodeEmission'); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(vitral_png(),check_existing=True); e.inputs[1].default_value=forca; nt.links.new(t.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],o.inputs[0])
    a=h-w*1.732 if h>w*1.9 else h*.45; R=2*w; P=[(-w,0),(w,0)]+[(-w+R*cos(radians(60)*k/14),a+R*sin(radians(60)*k/14)) for k in range(15)]+[(w-R*cos(radians(60)*(14-k)/14),a+R*sin(radians(60)*(14-k)/14)) for k in range(1,15)]
    me=bpy.data.meshes.new(nome); me.from_pydata([(x,0,z) for x,z in P],[],[tuple(range(len(P)))]); uv=me.uv_layers.new(name='UV'); hh=2.734*w*2
    for l in me.loops: v=me.vertices[l.vertex_index].co; uv.data[l.index].uv=((v.x/w+1)/2,min(.999,v.z/max(h,hh*.5)))
    me.materials.append(m); o=bpy.data.objects.new(nome,me); col.objects.link(o)
    c=1+.20/w; F=[(x*c,(z-a)*c+a if z>a else (z if z>0 else -.16)) for x,z in P]; q=Peca(nome+' • moldura',col,mat_pedra or madeira(),o,False,.03).anel(F,P,-.16,.06).fim(); return o
def passadeira(nome,col,perfil,w,mat,borda,lado=1):
    """tapete que acompanha os degraus: perfil [(x,z)...] no mundo, largura w em y, centrado em y0=0"""
    vs=[];fs=[];mi=[]; cs=[-w,-w+.07,-w+.14,w-.14,w-.07,w]; n=len(cs)
    for i,(x,z) in enumerate(perfil): vs+=[(x,c,z) for c in cs]
    for i in range(len(perfil)-1):
        for k in range(n-1): a=i*n+k; fs.append((a,a+n,a+n+1,a+1)); mi.append(1 if k in(1,3) else 0)
    me=bpy.data.meshes.new(nome); me.from_pydata(vs,[],fs); me.materials.append(mat); me.materials.append(borda)
    for p,k in zip(me.polygons,mi): p.material_index=k
    o=bpy.data.objects.new(nome,me); col.objects.link(o); d=o.modifiers.new('Pano','SOLIDIFY'); d.thickness=.022; d.offset=1; b=o.modifiers.new('Macio','BEVEL'); b.width=.012; b.segments=2; return o
def estandarte(nome,col,w,h,pano,borda,emblema=None):
    """bandeira com ponta, presa por cima numa vara; ondula com modificador; frente -Y, origem no centro da vara"""
    nu,nv=14,30; vs=[];fs=[];mi=[]
    for j in range(nv+1):
        v=j/nv
        for i in range(nu+1): x=w*(2*i/nu-1); L=h*(1-.22*abs(x/w)); vs.append((x,.02*sin(6*pi*(i/nu))*v,-L*v))
    for j in range(nv):
        for i in range(nu): a=j*(nu+1)+i; fs.append((a+nu+1,a+nu+2,a+1,a)); mi.append(1 if i in(0,nu-1) or j==nv-1 else 2 if emblema and i in(6,7) else 0)
    me=bpy.data.meshes.new(nome); me.from_pydata(vs,[],fs); me.materials.append(pano); me.materials.append(borda); me.materials.append(emblema or pano)
    for p,k in zip(me.polygons,mi): p.material_index=k; p.use_smooth=True
    o=bpy.data.objects.new(nome,me); col.objects.link(o); g=o.vertex_groups.new(name='solto')
    for i,v in enumerate(vs): g.add([i],min(1,-v[2]/h),'REPLACE')
    m=o.modifiers.new('Vento','WAVE'); m.use_normal=True; m.use_x=False; m.use_y=True; m.height=.05; m.width=1.3; m.narrowness=1.2; m.speed=.035; m.vertex_group='solto'; m.use_cyclic=True; m.time_offset=-200
    Peca(nome+' • vara',col,madeira(),o).caixa((-w*1.12,-.03,-.03),(w*1.12,.03,.03)).bola((-w*1.15,0,0),.06).bola((w*1.15,0,0),.06).fim(); return o
