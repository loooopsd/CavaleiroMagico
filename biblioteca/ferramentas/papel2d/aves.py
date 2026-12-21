"""papel2d • aves.py  (dentro do Blender)
Aves naturais 3D com asa de penas aberta para voo, a partir de elenco04/aves_v03.blend.
Cada ave e um vazio raiz (frente = +X) com ASA.D/ASA.E > MAO.D/MAO.E. bate(t) devolve os angulos do ciclo."""
import bpy,math,bmesh
from mathutils import Vector as V,Matrix as M
from math import sin,cos,pi,tau,radians
LIB='D:/medieval/biblioteca/personagens/elenco04/aves_v03.blend'
def _pena(bm,p,d,n,L,w,curva=.0,uv=None):
    """lamina de pena: p origem, d direcao, n normal"""
    d=d.normalized(); s=n.cross(d).normalized(); seg=7; ant=None
    for i in range(seg+1):
        u=i/seg; ww=w*(.55+.45*min(1,u*4))*(1 if u<.72 else max(.06,math.sqrt(max(0,1-((u-.72)/.28)**2)))); c=p+d*L*u-n*curva*L*u*u
        row=(bm.verts.new(c-s*ww*.62),bm.verts.new(c+n*ww*.10),bm.verts.new(c+s*ww*.38))
        if ant:
            for a in(0,1): bm.faces.new((ant[a],ant[a+1],row[a+1],row[a]))
        ant=row
def _asa(nome,lado,env,mat,pai,esc=1.):
    """asa aberta plana no eixo Y (lado=+1/-1): braco com secundarias e coberteiras, mao com primarias"""
    up=V((0,0,1)); ob=[]
    def cria(n,f,par,loc):
        bm=bmesh.new(); f(bm); me=bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        for p in me.polygons: p.use_smooth=True
        o=bpy.data.objects.new(n,me); pai.users_collection[0].objects.link(o); o.parent=par; o.location=loc; ob.append(o); return o
    e=env; hy=lado
    br=bpy.data.objects.new(nome+' • braço',None); pai.users_collection[0].objects.link(br); br.parent=pai; br.empty_display_size=.03
    mo=bpy.data.objects.new(nome+' • mão',None); pai.users_collection[0].objects.link(mo); mo.parent=br; mo.location=(.02*e,hy*.30*e,0); mo.empty_display_size=.03
    def sec(bm):
        for i in range(9):
            u=i/8; _pena(bm,V((.035*e-.01*e*u,hy*(.02+.28*u)*e,.004*e*(i%2))),V((-1,hy*(.05+.16*u),0)),up,(.205+.03*u)*e,.05*e,.10)
        for i in range(9):
            u=i/8; _pena(bm,V((.055*e,hy*(.015+.285*u)*e,.012*e+.003*e*(i%2))),V((-1,hy*(.05+.12*u),0)),up,.115*e,.052*e,.14)
        for i in range(10):
            u=i/9; _pena(bm,V((.068*e,hy*(.01+.29*u)*e,.02*e)),V((-1,hy*.05,0)),up,.062*e,.046*e,.2)
    def pri(bm):
        for i in range(10):
            u=i/9; a=radians(8+74*u**1.15); _pena(bm,V((.018*e-.004*e*u,hy*(.0+.085*u)*e,.004*e*(i%2))),V((-cos(a),hy*sin(a),0)),up,(.235+.11*sin(pi*(.25+.6*u)))*e,.036*e,.08)
        for i in range(8):
            u=i/7; a=radians(5+66*u); _pena(bm,V((.034*e,hy*(.0+.085*u)*e,.013*e)),V((-cos(a),hy*sin(a),0)),up,.12*e,.04*e,.14)
    cria(nome+' • penas do braço',sec,br,(0,0,0)); cria(nome+' • penas da mão',pri,mo,(0,0,0)); return br,mo
def material(tipo):
    n=f'Pena • {tipo}'; m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; tc=nt.nodes.new('ShaderNodeTexCoord'); w=nt.nodes.new('ShaderNodeTexWave'); r=nt.nodes.new('ShaderNodeValToRGB')
    w.inputs['Scale'].default_value=38; w.inputs['Distortion'].default_value=2.2; w.inputs['Detail'].default_value=2; nt.links.new(tc.outputs['Object'],w.inputs['Vector']); nt.links.new(w.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    c=((.006,.007,.011),(.022,.025,.042)) if tipo=='corvo' else ((.23,.25,.29),(.42,.44,.49))
    r.color_ramp.elements[0].color=(*c[0],1); r.color_ramp.elements[1].color=(*c[1],1)
    b.inputs['Roughness'].default_value=.62; b.inputs['Specular IOR Level'].default_value=.22
    return m
def carrega(tipo='corvo'):
    """colecao-base (uma por arquivo); tipo corvo|pombo"""
    nome='Corvo 3D' if tipo=='corvo' else 'Pombo 3D'; c=bpy.data.collections.get(nome)
    if c: return c
    with bpy.data.libraries.load(LIB) as (a,b): b.collections=[nome]
    return b.collections[0]
class Ave:
    """copia animavel. .poe(f,pos,rumo,arfa,rola,esc) e .asas(f,abertura 0..1,fase)"""
    def __init__(s,tipo='corvo',col=None,nome=None):
        base=carrega(tipo); col=col or bpy.context.scene.collection; c=bpy.data.collections.new(nome or ('Ave • '+tipo)); col.children.link(c); s.col=c; mapa={}; s.tipo=tipo
        for o in base.objects:
            q=o.copy(); mapa[o]=q; c.objects.link(q)
            if q.animation_data: q.animation_data_clear()
        for o,q in mapa.items():
            if o.parent: q.parent=mapa[o.parent]; q.matrix_parent_inverse=o.matrix_parent_inverse.copy()
        s.corpo=next(q for o,q in mapa.items() if not o.parent); s.corpo.location=(0,0,0); s.corpo.rotation_mode='XYZ'
        s.raiz=bpy.data.objects.new(c.name+' • raiz',None); c.objects.link(s.raiz); s.raiz.empty_display_size=.1; s.corpo.parent=s.raiz; s.raiz.rotation_mode='XYZ'
        s.fech=[q for o,q in mapa.items() if o.type=='EMPTY' and o.name.startswith('Asa')]; s.fech=[q for e in s.fech for q in [e]+list(e.children)]; s.f0={q:tuple(q.rotation_euler) for q in s.fech if q.type=='EMPTY'}
        s.pernas=[q for o,q in mapa.items() if o.name.startswith(('Coxa','Tarso','Dedo','Unha'))]
        k=1. if tipo=='corvo' else .62; m=material(tipo); p=V((.092,.045,.262)) if tipo=='corvo' else V((.05,.03,.152)); s.ombro=p; s.abertas=[]
        for L,sg in(('D',-1),('E',1)):
            br,mo=_asa('Asa '+L,sg,k,m,s.raiz); br.location=(p.x,sg*p.y,p.z); br.rotation_mode=mo.rotation_mode='XYZ'; s.abertas.append((br,mo,sg))
        s._u={}
    def _ch(s,o,k,v,f):
        u=s._u.get((o.name,k))
        if u and u[0]==v: s._u[(o.name,k)]=(v,f,u[2]); return
        if u and u[2]!=u[1]: setattr(o,k,u[0]); o.keyframe_insert(k,frame=u[1])
        setattr(o,k,v); o.keyframe_insert(k,frame=f); s._u[(o.name,k)]=(v,f,f)
    def poe(s,f,pos,rumo=0.,arfa=0.,rola=0.,esc=1.):
        """rumo em graus no plano XY (0 = +X); arfa positiva sobe o bico"""
        s._ch(s.raiz,'location',tuple(round(i,4) for i in pos),f); s._ch(s.raiz,'rotation_euler',(round(radians(rola),4),round(radians(-arfa),4),round(radians(rumo),4)),f)
        e=esc if isinstance(esc,tuple) else (esc,)*3; s._ch(s.raiz,'scale',tuple(round(i,4) for i in e),f)
    def asas(s,f,voa,fase=0.,amp=1.,freia=0.):
        """voa=True mostra a asa aberta batendo; fase em ciclos; freia 0..1 = pouso (asas altas e para tras)"""
        for o in s.fech:
            if o.type!='EMPTY': s._ch(o,'hide_render',bool(voa),f)
        if voa:   # corpo na horizontal, girando pelos ombros; no pouso volta a ficar em pe
            g=radians(34*(1-freia)); o=s.ombro; x,z=o.x*cos(g)+o.z*sin(g),-o.x*sin(g)+o.z*cos(g); s._ch(s.corpo,'rotation_euler',(0,round(g,4),0),f); s._ch(s.corpo,'location',(round(o.x-x,4),0,round(o.z-z,4)),f)
        else: s._ch(s.corpo,'rotation_euler',(0,0,0),f); s._ch(s.corpo,'location',(0,0,0),f)
        for br,mo,sg in s.abertas:
            for o in(*br.children,*mo.children):
                if o.type=='MESH': s._ch(o,'hide_render',not voa,f)
            if voa:
                a=sin(tau*fase); b=sin(tau*(fase-.17)); up=12+46*a*amp+freia*16
                s._ch(br,'rotation_euler',(round(radians(sg*up),4),round(radians(-10*cos(tau*fase)*amp-freia*26),4),round(radians(sg*(6+freia*8)),4)),f); s._ch(mo,'rotation_euler',(round(radians(sg*(-8+30*b*amp)),4),round(radians(-12*cos(tau*(fase-.17))*amp),4),round(radians(-sg*(4+10*max(0,b))),4)),f)
    def fecha(s,f,g=0.):
        """asa fechada; g = abre de leve (graus), para equilibrar ou empurrar"""
        s.asas(f,False)
        for q,r in s.f0.items():
            sg=1 if '.001' in q.name or q.location.y>0 else -1; s._ch(q,'rotation_euler',(round(r[0]+radians(sg*g),4),r[1],round(r[2]-radians(sg*g*.5),4)),f)
    def pernas_(s,f,vis): 
        for o in s.pernas: s._ch(o,'hide_render',not vis,f)
    def segue(s,t,f,p,hz=4.6,fase=0.,pouso=None,rumo_fim=None,esc=1.,sai=None,jeito=0.,freio=.34):
        """voa por p(t) virada para onde vai; pousa em `pouso` (s) com as asas freando; `sai` = hora em que decola de novo"""
        P=V(p(t)); voando=(pouso is None or t<pouso) or (sai is not None and t>=sai)
        v=V(p(t+.04))-V(p(t-.04)); h=math.hypot(v.x,v.y); rumo=math.degrees(math.atan2(v.y,v.x)) if h>.02 else (rumo_fim or 0); arfa=max(-40,min(45,math.degrees(math.atan2(v.z,max(h,.05)))*.6))
        if voando:
            k=0.
            if pouso is not None and t<pouso:
                k=max(0.,min(1.,1-(pouso-t)/freio)); k=k*k*(3-2*k)
                if rumo_fim is not None: d=(rumo_fim-rumo+180)%360-180; rumo+=d*k
            s.poe(f,P,rumo,arfa*(1-k)+12*k,0,esc); s.asas(f,True,fase+t*hz*(1+.5*k),amp=1.,freia=k); s.pernas_(f,k>.35)
        else:
            s.poe(f,P,(rumo_fim or 0)+jeito*(9*math.sin(tau*(t*.9+fase))),jeito*9*max(0,math.sin(tau*(t*1.7+fase*3)))*-1,0,esc); s.fecha(f,0); s.pernas_(f,True)
    def empurra(s,f,k):
        """so a asa do lado E aberta na vertical, penas para baixo, esticando para o lado (k de 0 a 1); ave de frente para a camera = asa vai para a direita da imagem"""
        s.asas(f,False); v=k>.001
        for e in [q for q in s.fech if q.type=='EMPTY']:
            for q in e.children:
                if q.type!='EMPTY' and e.location.y>0: s._ch(q,'hide_render',v,f)
        for br,mo,sg in s.abertas:
            for o in(*br.children,*mo.children):
                if o.type=='MESH': s._ch(o,'hide_render',not(v and sg==1),f)
            if sg==1: br.rotation_mode='ZYX'; s._ch(br,'rotation_euler',(0.,round(radians(-82),4),round(radians(-62+46*k),4)),f); s._ch(mo,'rotation_euler',(0.,0.,round(radians(128*(1-k)-8*k),4)),f)
