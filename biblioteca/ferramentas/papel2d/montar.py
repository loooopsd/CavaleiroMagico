"""papel2d • montar.py  (dentro do Blender)
Monta um boneco de papel a partir do .json do tracar.py: mesma hierarquia e ossos do cavaleiro v03.
POSIÇÃO (chao) > FRENTE (copia a rotacao da camera) > PLANO (espessura comprimida) > HEROI • Controles (ossos)
Todos os ossos tem o eixo Z local apontando para a camera: rotation_euler.z = giro no plano do desenho."""
import bpy,json,math,os
from mathutils import Vector as V,Matrix as M
from mathutils.geometry import tessellate_polygon
PASSO=.02      # distancia entre camadas antes da compressao (x 0.003 = 0,06 mm)
ESPESSURA=.003
TINTA=(.015,.007,.006)
def lin(c): return tuple(((v/255)/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in c)

def material(nome,img=None,cor=None,brilho=.33):
    """mesma mistura do cavaleiro: difuso + emissao"""
    m=bpy.data.materials.get(nome)
    if m: return m
    m=bpy.data.materials.new(nome); m.use_nodes=True; t=m.node_tree; t.nodes.clear()
    o=t.nodes.new('ShaderNodeOutputMaterial'); mx=t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=brilho
    d=t.nodes.new('ShaderNodeBsdfDiffuse'); e=t.nodes.new('ShaderNodeEmission'); d.inputs['Roughness'].default_value=.85
    if img:
        x=t.nodes.new('ShaderNodeTexImage'); x.image=img; x.extension='EXTEND'; x.interpolation='Cubic'
        t.links.new(x.outputs[0],d.inputs[0]); t.links.new(x.outputs[0],e.inputs[0])
    else:
        d.inputs[0].default_value=(*cor,1); e.inputs[0].default_value=(*cor,1); m.diffuse_color=(*cor,1)
    t.links.new(d.outputs[0],mx.inputs[1]); t.links.new(e.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0])
    return m

def prende(o,rig,osso):
    b=rig.data.bones[osso]; o.parent=rig; o.parent_type='BONE'; o.parent_bone=osso
    o.matrix_parent_inverse=M.Identity(4); o.matrix_basis=(b.matrix_local@M.Translation((0,b.length,0))).inverted()

def grade(o,passo):
    import bmesh
    b=bmesh.new(); b.from_mesh(o.data); xs=[v.co.x for v in b.verts]; zs=[v.co.z for v in b.verts]
    for eixo,(a,c) in ((V((1,0,0)),(min(xs),max(xs))),(V((0,0,1)),(min(zs),max(zs)))):
        t=a+passo
        while t<c-passo*.3:
            bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=eixo*t,plane_no=eixo,dist=1e-6); t+=passo
    b.to_mesh(o.data); b.free()
def suave(u): u=max(0,min(1,u)); return u*u*(3-2*u)
def malha(col,rig,nome,osso,z,verts,faces,mat,uv=None):
    me=bpy.data.meshes.new(nome); me.from_pydata([(x,-z*PASSO,y) for x,y in verts],[],faces); me.update()
    if uv:
        u=me.uv_layers.new(name='UVMap')
        for l in me.loops: u.data[l.index].uv=uv[l.vertex_index]
    me.materials.append(mat); o=bpy.data.objects.new(nome,me); col.objects.link(o); prende(o,rig,osso); return o

def chave(o,nome,pts,z):
    """shape key absoluta a partir de pontos 2D"""
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    k=o.shape_key_add(name=nome); k.value=0; k.slider_min=-1; k.slider_max=1.5
    for v,(x,y) in zip(k.data,pts): v.co=(x,-z*PASSO,y)

def capsula(a,b,r,n=12):
    a=V(a);b=V(b);d=(b-a).normalized();t=math.atan2(d.y,d.x); p=[]
    for i in range(n+1): g=t-math.pi/2+math.pi*i/n; p.append((b.x+r*math.cos(g),b.y+r*math.sin(g)))
    for i in range(n+1): g=t+math.pi/2+math.pi*i/n; p.append((a.x+r*math.cos(g),a.y+r*math.sin(g)))
    return p

# ---------------------------------------------------------------- rosto vetorial
def rosto(col,rig,dados,osso='rosto',z0=9.3,mats=None,px=1.,sufixo=''):
    """dados em metros, plano do desenho (x,z). olho.L=[cx,cy,rx,ry]; sobrancelha.L={pts,cor}; boca=[pts]; boca_r"""
    mats=mats or {}; tin=mats.get('tinta') or material('Papel • tinta',cor=TINTA,brilho=.105)
    esc=material('Papel • boca por dentro',cor=lin((74,16,22)),brilho=.3); lg=material('Papel • lingua',cor=lin((226,96,100)),brilho=.33)
    feito={}
    for L in 'DE':
        s=-1 if L=='D' else 1
        if 'olho.'+L in dados:
            cx,cy,rx,ry=dados['olho.'+L]; n=32; an=[2*math.pi*i/n for i in range(n)]
            base=[(cx+rx*math.cos(a),cy+ry*math.sin(a)) for a in an]; z=z0+.55
            o=malha(col,rig,'Olho.'+L+sufixo,osso,z,base,[tuple(range(n))],tin); feito['Olho.'+L]=o
            def f(g): return [g((x-cx)/rx,(y-cy)/ry) for x,y in base]
            corte=.10
            chave(o,'Piscar',f(lambda u,v:(cx+u*rx*1.25,cy-ry*.28+u*u*ry*.22+v*ry*.085)),z)
            chave(o,'Tedio',f(lambda u,v:(cx+u*rx*1.02,cy+min(v,corte)*ry)),z)
            chave(o,'Surpresa',f(lambda u,v:(cx+u*rx*1.2,cy+v*ry*1.2)),z)
            chave(o,'Feliz',f(lambda u,v:(cx+u*rx*1.35,cy+ry*.22-u*u*ry*.62+v*ry*.11)),z)
            chave(o,'OlharX',f(lambda u,v:(cx+u*rx+rx*.75,cy+v*ry)),z); chave(o,'OlharY',f(lambda u,v:(cx+u*rx,cy+v*ry+ry*.32)),z)
            # palpebra: traco que so existe no tedio
            m=9; us=[-1+2*i/(m-1) for i in range(m)]; yl=cy+corte*ry; e=max(ry*.11,2.4*px)
            b0=[(cx+u*rx*1.5,yl) for u in us]+[(cx+u*rx*1.5,yl) for u in us]; fc=[(i,i+1,m+i+1,m+i) for i in range(m-1)]
            p=malha(col,rig,'Palpebra.'+L+sufixo,osso,z+.2,b0,fc,tin); feito['Palpebra.'+L]=p
            # cai um pouco para fora do rosto
            cai=lambda u:-(max(0,u*s))**2*ry*.16
            chave(p,'Tedio',[(cx+u*rx*1.5,yl+cai(u)+e*(1-.55*u*u)) for u in us]+[(cx+u*rx*1.5,yl+cai(u)-e*(1-.55*u*u)*.8) for u in us],z+.2)
            if 'cilios' in dados:
                for i,(a0,compr,esp) in enumerate(dados['cilios']):
                    a=math.radians(a0); ca,sa=math.cos(a)*s,math.sin(a); p0=(cx+rx*.93*ca,cy+ry*.93*sa)
                    def cil(p0,a,k=1.):
                        ca,sa=math.cos(a)*s,math.sin(a); q1=(p0[0]+ca*compr*k,p0[1]+sa*compr*k); nx,ny=-sa*esp,ca*esp
                        mid=((p0[0]+q1[0])/2+nx*.6,(p0[1]+q1[1])/2+abs(ny)*.5)
                        return [(p0[0]-nx,p0[1]-ny),(mid[0]-nx*.7,mid[1]-ny*.7),q1,(mid[0]+nx*.7,mid[1]+ny*.7),(p0[0]+nx,p0[1]+ny)]
                    w=malha(col,rig,f'Cilio{i}.'+L+sufixo,osso,z+.1,cil(p0,a),[(0,1,2,3,4)],tin); feito[f'Cilio{i}.'+L]=w
                    chave(w,'Piscar',cil((cx+s*rx*(.95+.12*i),cy-ry*(.12+.06*i)),math.radians(-18+14*i)),z+.1)
                    chave(w,'Tedio',cil((cx+s*rx*(1.05+.28*i),yl-ry*.02*i),math.radians(22+10*i),.9),z+.1)
        if 'sobrancelha.'+L in dados:
            q=dados['sobrancelha.'+L]; pts=q['pts']; n=len(pts); mx=sum(p[0] for p in pts)/n; my=sum(p[1] for p in pts)/n; z=z0+1.05
            # inclinacao atual do traco
            sxx=sum((x-mx)**2 for x,y in pts); sxy=sum((x-mx)*(y-my) for x,y in pts); syy=sum((y-my)**2 for x,y in pts)
            inc=.5*math.atan2(2*sxy,sxx-syy); mat=material(q['mat'],cor=q['rgb'],brilho=.2) if 'mat' in q else tin
            o=malha(col,rig,'Sobrancelha.'+L+sufixo,osso,z,pts,[tuple(range(n))],mat); feito['Sobrancelha.'+L]=o
            def gira(a,dy,dx=0,pts=pts): c,d=math.cos(a),math.sin(a); return [(mx+dx+(x-mx)*c-(y-my)*d,my+dy+(x-mx)*d+(y-my)*c) for x,y in pts]
            h=dados.get('alt_sobr',16*px)
            chave(o,'Surpresa',gira(0,h),z); chave(o,'Reta',gira(-inc,0),z)
            chave(o,'Bravo',gira(math.radians(17)*s-inc*.6,-h*.35,-s*h*.15),z); chave(o,'Triste',gira(-math.radians(19)*s-inc,h*.3),z)
            if 'miolo' in q:   # sobrancelha clara: miolo por cima do contorno, com as mesmas chaves
                M2=q['miolo']; o=malha(col,rig,'Sobrancelha miolo.'+L+sufixo,osso,z+.2,M2,[tuple(range(len(M2)))],material(q['mat_miolo'],cor=q['rgb_miolo'],brilho=.33)); feito['Sobrancelha miolo.'+L]=o
                chave(o,'Surpresa',gira(0,h,0,M2),z+.2); chave(o,'Reta',gira(-inc,0,0,M2),z+.2)
                chave(o,'Bravo',gira(math.radians(17)*s-inc*.6,-h*.35,-s*h*.15,M2),z+.2); chave(o,'Triste',gira(-math.radians(19)*s-inc,h*.3,0,M2),z+.2)
    if 'boca' in dados:
        P=dados['boca']; n=len(P); cx=(P[0][0]+P[-1][0])/2; my=sum(p[1] for p in P)/n; w=max(abs(P[-1][0]-P[0][0])/2,1e-4); R=dados.get('boca_r',4*px)
        us=[-1+2*i/(n-1) for i in range(n)]
        def forma(sx=1,k=0,a=0,b=0,e=1.,flat=0,dy=0,larg=None):
            S=(larg/w) if larg else sx; U=[];I=[];xs=[]
            for (x,y),u in zip(P,us):
                yc=(y*(1-flat)+my*flat)+k*(u*u-.35)*w+dy; pr=max(0,1-u*u)**(.5*e); xs.append(cx+(x-cx)*S if not larg else cx+u*larg); U.append(yc+a*pr); I.append(yc-b*pr)
            return xs,U,I
        th=lambda u:R*(.42+.58*math.sqrt(max(0,1-u*u)))
        def fora(f): xs,U,I=f; return [(x,y+th(u)) for x,y,u in zip(xs,U,us)]+[(x,y-th(u)) for x,y,u in zip(xs,I,us)]
        def dentro(f):
            xs,U,I=f; r=[]
            for lado in (U,I): r+=[(cx+(x-cx)*.93,y) for x,y in zip(xs,lado)]
            return r
        def ling(f):
            xs,U,I=f; t=[]
            for x,a,b,u in zip(xs,U,I,us): t.append((cx+(x-cx)*.74,b+(a-b)*.42*math.sqrt(max(0,1-u*u))))
            return t+[(cx+(x-cx)*.74,b+(a-b)*.015) for x,a,b in zip(xs,U,I)]
        fc=[(i,i+1,n+i+1,n+i) for i in range(n-1)]; g=px
        F0=forma(); o1=malha(col,rig,'Boca'+sufixo,osso,z0,fora(F0),fc,tin); o2=malha(col,rig,'Boca • interior'+sufixo,osso,z0+.15,dentro(F0),fc,esc); o3=malha(col,rig,'Boca • lingua'+sufixo,osso,z0+.3,ling(F0),fc,lg)
        K={'Sorrir':forma(1.12,.34),'Triste':forma(1.,-.34),'Reta':forma(flat=1),
           'Fala':forma(flat=.7,a=5*g,b=19*g,e=.8,larg=max(w*.86,20*g)),'Surpresa':forma(flat=1,a=12*g,b=17*g,larg=max(w*.42,14*g)),
           'Bocejo':forma(flat=1,a=20*g,b=50*g,larg=max(w*.7,27*g)),'Cantar':forma(flat=1,a=14*g,b=40*g,e=.75,larg=max(w*.95,34*g))}
        for kn,q in dados.get('formas',{}).items(): K[kn]=forma(**{a:(b*g if a in('a','b','larg','dy') else b) for a,b in q.items()})
        for nome,f in K.items():
            chave(o1,nome,fora(f),z0); chave(o2,nome,dentro(f),z0+.15); chave(o3,nome,ling(f),z0+.3)
        for i,(u0,alt) in enumerate(dados.get('presas',[])):
            def dente(f,h,u0=u0):
                xs,U,I=f; j=min(range(n),key=lambda k:abs(us[k]-u0)); w=max(h*.36,1e-5); return [(xs[j]-w,U[j]+th(u0)*.3),(xs[j]+w,U[j]+th(u0)*.3),(xs[j]+w*.1,U[j]-h)]
            o4=malha(col,rig,f'Presa.{i}'+sufixo,osso,z0+.4,dente(F0,0.),[(0,1,2)],material('Papel • dente',cor=lin((250,246,232)),brilho=.33)); 
            for nome in ('Abrir',):
                if nome in K: chave(o4,nome,dente(K[nome],alt*g),z0+.4)
        feito.update({'Boca':o1,'Boca • interior':o2,'Boca • lingua':o3})
    return feito

HIER=dict(raiz=None,quadril='raiz',torax='quadril',cabeca='torax',rosto='cabeca',capa='torax')
for L in 'DE': HIER.update({'braco.'+L:'torax','antebraco.'+L:'braco.'+L,'mao.'+L:'antebraco.'+L,'coxa.'+L:'quadril','canela.'+L:'coxa.'+L,'pe.'+L:'canela.'+L})

def esqueleto(col,nome,juntas,cam=None,hier=None):
    HI=dict(HIER); HI.update(hier or {})
    pos=bpy.data.objects.new('POSIÇÃO • '+nome,None); fr=bpy.data.objects.new('FRENTE • câmera • '+nome,None); pl=bpy.data.objects.new('PLANO • espessura • '+nome,None)
    for o in (pos,fr,pl): col.objects.link(o); o.empty_display_size=.15
    fr.parent=pos; pl.parent=fr; pl.scale=(1,ESPESSURA,1)
    k=fr.constraints.new('COPY_ROTATION'); k.name='Olhar para a câmera'; k.target=cam
    ad=bpy.data.armatures.new('Controles • '+nome); r=bpy.data.objects.new('Controles • '+nome,ad); col.objects.link(r); r.parent=pl
    # a camera olha para -Z local dela; FRENTE copiada deita o plano: correcao de 90 graus
    pl.rotation_euler=(-math.pi/2,0,0); vl=bpy.context.view_layer
    vl.update()
    for o in list(vl.objects):
        if o: o.select_set(False)
    vl.objects.active=r; r.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); eb=ad.edit_bones
    for n,pai in HI.items():
        if n not in juntas: continue
        a,b=juntas[n]; e=eb.new(n); e.head=(a[0],0,a[1]); e.tail=(b[0],0,b[1])
        if e.length<.004: e.tail=e.head+V((0,0,.02))
        e.align_roll(V((0,-1,0))); e.use_connect=False
    for n,pai in HI.items():
        if pai and n in eb and pai in eb: eb[n].parent=eb[pai]
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in r.pose.bones: b.rotation_mode='XYZ'
    r.show_in_front=False; return pos,fr,pl,r

def montar(arq,cam=None,colecao=None):
    R=json.load(open(arq)); pasta=os.path.dirname(arq)+'/'; nome=R['nome']; cn=colecao or nome.upper()+'_2D'
    if cn in bpy.data.collections:
        c=bpy.data.collections[cn]
        for o in list(c.all_objects): bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(c)
    col=bpy.data.collections.new(cn); bpy.context.scene.collection.children.link(col)
    esc=R['altura']/(R['chao']-R['topo']); cx=R['cx']; P=lambda p:((p[0]-cx)*esc,(R['chao']-p[1])*esc)
    el=R['elipse']; R['juntas'].setdefault('rosto',[[el[0],el[1]+20],[el[0],el[1]-60]])
    pos,fr,pl,rig=esqueleto(col,nome,{k:(P(a),P(b)) for k,(a,b) in R['juntas'].items()},cam,R.get('hier'))
    W,H=R['w'],R['h']; mt={}
    for t in {p['tex'] for p in R['pecas']}:
        f=pasta+f'{nome}_{t}.png'; im=bpy.data.images.get(os.path.basename(f))
        if im: bpy.data.images.remove(im)
        im=bpy.data.images.load(f); im.pack(); old=bpy.data.materials.get(f'Papel • {nome} • {t}')
        if old: bpy.data.materials.remove(old)
        mt[t]=material(f'Papel • {nome} • {t}',img=im)
    tn=f'Papel • {nome} • tinta'
    if tn in bpy.data.materials: bpy.data.materials.remove(bpy.data.materials[tn])
    tin=material(tn,cor=lin(R['tinta_rgb']),brilho=.105)
    for p in R['pecas']:
        vs=[];fs=[]
        for gr in p['lacos']:
            base=len(vs); plano=[[V((x,y,0)) for x,y in l] for l in gr]; tri=tessellate_polygon(plano); vs+=[q for l in gr for q in l]; fs+=[tuple(base+i for i in t) for t in tri]
        zz=10.12 if p['nome']=='Bigode' else p['z']; o=malha(col,rig,p['nome'],'rosto' if p['nome']=='Bigode' else p['osso'],zz,[P(q) for q in vs],fs,mt[p['tex']],[(x/W,1-y/H) for x,y in vs])
        if p.get('grade'): grade(o,p['grade']*esc)
        for kn,df in p.get('deforma',{}).items():
            q=[]
            for v in o.data.vertices:
                x,y=v.co.x,v.co.z; yp=R['chao']-y/esc; u=suave((yp-df['y0'])/(df['y1']-df['y0'])); q.append((x*(1+df['dx']*u),y-df['dy']*u*esc))
            chave(o,kn,q,p['z'])
    for q in R['membros']:
        pts=capsula(P(q['a']),P(q['b']),q['r']*esc); malha(col,rig,q['nome'],q['osso'],q['z'],pts,[tuple(range(len(pts)))],tin)
    f=R['rosto']; d={}
    for L in 'DE':
        o=f['olho.'+L]; d['olho.'+L]=[*P(o),o[2]*esc,o[3]*esc]; sb=f['sobrancelha.'+L]; rgb=lin(sb['cor'])
        d['sobrancelha.'+L]=dict(pts=[P(p) for p in sb['pts']]); 
        if max(sb['cor'])>70: d['sobrancelha.'+L].update(mat=f'Papel • {nome} • sobrancelha',rgb=rgb)
        if 'miolo' in sb: d['sobrancelha.'+L].update(miolo=[P(p) for p in sb['miolo']],mat_miolo=f'Papel • {nome} • sobrancelha clara',rgb_miolo=lin(sb['cor_miolo']))
    if 'boca' in f: d['boca']=[P(p) for p in f['boca']]; d['boca_r']=f['boca_r']*esc
    for k in('formas','presas'):
        if k in f: d[k]=f[k]
    if 'cilios' in f: d['cilios']=[(a,c*esc,e*esc) for a,c,e in f['cilios']]
    rosto(col,rig,d,mats=dict(tinta=tin),px=esc)
    for o in col.all_objects:
        if o.type=='MESH' and o.data.shape_keys:
            for k,v in R['inicial'].items():
                q=o.data.shape_keys.key_blocks.get(k)
                if q: q.value=v
    rig['altura']=R['altura']; rig['inicial']=json.dumps(R['inicial'])
    return col,pos,fr,pl,rig

# ---------------------------------------------------------------- cavaleiro: copia versionada do v03 com rosto que fala
def heroi(cam,colecao='HEROI_2D'):
    """parte do HEROI_base ja anexado; troca so as feicoes por vetores com mais expressoes, no mesmo lugar e tamanho"""
    col=bpy.data.collections[colecao]; obs=list(col.all_objects); rig=next(o for o in obs if o.type=='ARMATURE'); pl=rig.parent; fr=pl.parent; pos=fr.parent
    fr.constraints[0].target=cam; pos.location=(0,0,0)
    for b in rig.pose.bones: b.matrix_basis.identity()
    for o in list(obs):
        if o.name.startswith('Rosto •'): bpy.data.objects.remove(o,do_unlink=True)
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    def laco(nome):
        o=next(o for o in obs if o.name.startswith(nome)); h=o.hide_render; o.hide_viewport=False; e=o.evaluated_get(dg); me=e.to_mesh(); W=e.matrix_world; co=[W@v.co for v in me.vertices]
        ed={}
        for f in me.polygons:
            vs=list(f.vertices)
            for a,b in zip(vs,vs[1:]+vs[:1]): k=(min(a,b),max(a,b)); ed[k]=ed.get(k,0)+1
        viz={}
        for (a,b),n in ed.items():
            if n==1: viz.setdefault(a,[]).append(b); viz.setdefault(b,[]).append(a)
        if viz:
            ini=next(iter(viz)); L=[ini]; ant=None
            while True:
                prox=[q for q in viz[L[-1]] if q!=ant]
                if not prox or prox[0]==ini: break
                ant=L[-1]; L.append(prox[0])
                if len(L)>2000: break
        else: L=range(len(co))
        r=[(co[i].x,co[i].z) for i in L]; e.to_mesh_clear(); return r
    def ream(p,n):
        q=list(p)+[p[0]]; s=[0]
        for a,b in zip(q,q[1:]): s.append(s[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
        out=[];j=0
        for i in range(n):
            t=s[-1]*i/n
            while s[j+1]<t: j+=1
            u=(t-s[j])/max(1e-9,s[j+1]-s[j]); out.append((q[j][0]+(q[j+1][0]-q[j][0])*u,q[j][1]+(q[j+1][1]-q[j][1])*u))
        return out
    d={}
    for L in 'DE':
        p=laco('Olho.'+L); xs=[q[0] for q in p]; ys=[q[1] for q in p]; d['olho.'+L]=[(min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(max(xs)-min(xs))/2,(max(ys)-min(ys))/2]
        d['sobrancelha.'+L]=dict(pts=ream(laco('Sobrancelha.'+L),44))
    b=laco('Boca'); x0,x1=min(q[0] for q in b),max(q[0] for q in b); pts=[]
    for i in range(17):
        x=x0+(x1-x0)*(.02+.96*i/16); cr=[]
        for (xa,ya),(xb,yb) in zip(b,b[1:]+b[:1]):
            if (xa-x)*(xb-x)<=0 and xa!=xb: cr.append(ya+(yb-ya)*(x-xa)/(xb-xa))
        pts.append((x,(min(cr)+max(cr))/2))
    esp=max(q[1] for q in b)-min(q[1] for q in b); d['boca']=pts; d['boca_r']=.0062; d['alt_sobr']=.028
    if 'rosto' not in rig.data.bones:
        vl=bpy.context.view_layer; vl.objects.active=rig; rig.hide_set(False); rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); e=rig.data.edit_bones.new('rosto'); e.head=(0,0,1.36); e.tail=(0,0,1.45); e.align_roll(V((0,-1,0))); e.parent=rig.data.edit_bones['cabeca']; bpy.ops.object.mode_set(mode='OBJECT')
        rig.pose.bones['rosto'].rotation_mode='XYZ'
    for o in obs:
        if o.name.startswith(('Olho.','Sobrancelha.','Boca')): 
            sk=o.data.shape_keys
            if sk and sk.animation_data:
                for dr in list(sk.animation_data.drivers): sk.animation_data.drivers.remove(dr)
            o.hide_render=True; o.hide_viewport=True; o['v03']=1
    alvo=bpy.data.collections.get('02 • Expressão') or col; f=rosto(alvo,rig,d,z0=5.75,px=.0021,sufixo=' • fala')
    rig['altura']=1.88; rig['inicial']='{}'; return d

def avulso(arq,rotulo=None,colecao=None):
    """objeto de uma peca so gerado pelo avulso.py: origem na pega, plano XZ, frente para -Y, mesmo material dos bonecos"""
    R=json.load(open(arq)); nome=R['nome']; rot=rotulo or nome; col=colecao or bpy.data.collections.new(rot)
    if not colecao: bpy.context.scene.collection.children.link(col)
    im=bpy.data.images.load(os.path.dirname(arq)+f'/{nome}.png'); im.pack(); mt=material(f'Papel • {nome}',img=im); vs=[];fs=[]; px,py=R['pega']; e=R['esc']; W,H=R['w'],R['h']
    for gr in R['lacos']:
        base=len(vs); tri=tessellate_polygon([[V((x,y,0)) for x,y in l] for l in gr]); vs+=[q for l in gr for q in l]; fs+=[tuple(base+i for i in t) for t in tri]
    me=bpy.data.meshes.new(rot); me.from_pydata([((x-px)*e,0,(py-y)*e) for x,y in vs],[],fs); me.update(); u=me.uv_layers.new(name='UVMap')
    for l in me.loops: x,y=vs[l.vertex_index]; u.data[l.index].uv=(x/W,1-y/H)
    import bmesh; b=bmesh.new(); b.from_mesh(me)
    for f in b.faces:
        if f.normal.y>0: f.normal_flip()
    b.to_mesh(me); b.free(); me.materials.append(mt); o=bpy.data.objects.new(rot,me); col.objects.link(o); return o
