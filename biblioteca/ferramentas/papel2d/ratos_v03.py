# Medidas em metros. +X aponta para o focinho. O perfil segue a foto flow.jpg.
import bmesh
def pbr(nome,cor,rough,esc=0,c2=None):
    m=K.pmat(nome,cor,rough);t=m.node_tree;bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    if esc:
        n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=esc;n.inputs['Detail'].default_value=4
        b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.28;b.inputs['Distance'].default_value=.0015;t.links.new(n.outputs[0],b.inputs['Height']);t.links.new(b.outputs[0],bs.inputs['Normal'])
        if c2:
            r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=K.hexcol(cor);r.color_ramp.elements[1].color=K.hexcol(c2);r.color_ramp.elements[0].position=.28;r.color_ramp.elements[1].position=.72;t.links.new(n.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],bs.inputs['Base Color'])
    return m
def ball(bm,c,r,idx,ang=0,n=16):
    a=bmesh.ops.create_uvsphere(bm,u_segments=n,v_segments=max(6,n//2),radius=1,matrix=M.Translation(c)@M.Rotation(ang,4,'Y')@M.Diagonal((*r,1)))['verts']
    for v in a:
        for f in v.link_faces:f.material_index=idx
def tube(bm,ps,rs,idx,n=9):
    prev=None
    for i,p in enumerate(ps):
        w=(V(ps[min(i+1,len(ps)-1)])-V(ps[max(0,i-1)])).normalized()
        e=w.cross(V((0,0,1)) if abs(w.z)<.96 else V((1,0,0))).normalized();g=w.cross(e)
        ring=[bm.verts.new(V(p)+rs[i]*(cos(tau*j/n)*e+sin(tau*j/n)*g)) for j in range(n)]
        if prev:
            for j in range(n):bm.faces.new([prev[j-1],prev[j],ring[j],ring[j-1]]).material_index=idx
        prev=ring
def obj(n,bm,mats,parent=None,p=(0,0,0)):
    m=D.meshes.new(n);bm.to_mesh(m);bm.free();o=D.objects.new(n,m);s.collection.objects.link(o);o.parent=parent;o.location=p
    for a in mats:m.materials.append(a)
    for f in m.polygons:f.use_smooth=True
    return o
def fabrica():
    pelo=pbr('Aguti • subpelo','#4e2f20',.71,36,'#977352')
    ms=[pelo,pbr('Ventre','#e6cbb0',.77,46,'#fff3e0'),pbr('Orelha e cauda','#b66c60',.48,52,'#f5b5a2'),pbr('Olho','#100c0a',.108),pbr('Bigode','#f1dcc1',.44),pbr('Nariz','#ad5552',.32,22,'#ffc0ae'),pbr('Sombra da orelha','#b16a58',.63),pbr('Pelo claro','#bc8955',.68),pbr('Pelo escuro','#523723',.65)]
    root=vazio('Rato • raiz');rnd=random.Random(251)
    def pelagem(bm,perfil,q):
        def pt(i,u):
            x,z,ry,rz=perfil[i];return V((x,ry*cos(u),z+rz*sin(u)))
        N=36
        for i in range(len(perfil)):
            ring=[bm.verts.new(pt(i,tau*j/N)) for j in range(N)]
            if i:
                for j in range(N):bm.faces.new([last[j-1],last[j],ring[j],ring[j-1]]).material_index=int(sin(tau*(j-.5)/N)<-.60+rnd.uniform(-.08,.08))
            last=ring
        for k in range(q):
            i=rnd.randrange(0,len(perfil)-1);u=rnd.uniform(0,tau);v=rnd.random()
            p=pt(i,u).lerp(pt(i+1,u),v);d=(pt(i,u)-pt(i+1,u)).normalized();out=V((0,cos(u),sin(u)));dx=V((0,-sin(u),cos(u)))
            n=dx.cross(d).normalized()
            if n.dot(out)<0:n=-n
            if q<15000 and p.x>.043 and abs(p.z-.027)<.021 and p.x<.083:continue
            L=rnd.uniform(.006,.017)*(.66 if q<15000 else 1)
            p-=n*.00048
            drift=dx*rnd.uniform(-.26,.26)+d
            wide=(dx+n*rnd.uniform(-.8,.8)) * rnd.uniform(.00032,.00105)
            mid=p+L*(.46*drift+.32*n)
            tip=p+L*(drift+rnd.uniform(.28,.64)*n)
            a,b,c1,d1,e=[bm.verts.new(w) for w in [p-wide,p+wide,mid+wide*.63,mid-wide*.63,tip]]
            idx=1 if sin(u)<-.58+rnd.uniform(-.09,.09) else rnd.choice([0,0,0,7,8,8])
            for face in [[a,b,c1,d1],[d1,c1,e]]:
                if (face[1].co-face[0].co).cross(face[2].co-face[0].co).dot(n)<0:face.reverse()
                bm.faces.new(face).material_index=idx
    bm=bmesh.new()
    pelagem(bm,[(-.172,.081,.001,.002),(-.16,.09,.041,.051),(-.139,.103,.066,.078),(-.111,.112,.082,.09),(-.07,.116,.089,.096),(-.036,.116,.087,.094),(.012,.114,.079,.087),(.046,.118,.069,.079),(.086,.129,.05,.061),(.112,.139,.002,.005)],25700)
    body=obj('Lombo',bm,ms,root)
    bm=bmesh.new();pelagem(bm,[(-.047,0,.003,.004),(-.028,.006,.048,.055),(0,.01,.065,.07),(.036,.013,.066,.068),(.069,.011,.052,.05),(.093,.005,.039,.034),(.119,0,.022,.018),(.126,0,.002,.002)],10900)
    for sg in [-1,1]:
        ball(bm,(.001,sg*.046,.067),(.026,.014,.036),2,-.42,22);ball(bm,(.003,sg*.052,.067),(.019,.010,.026),6,-.38,22)
        ball(bm,(.063,sg*.052,.027),(.016,.014,.017),3,n=20)
        ball(bm,(.069,sg*.063,.034),(.003,.002,.003),4,n=10)
        ball(bm,(.098,sg*.016,-.008),(.022,.018,.017),1)
        for k in range(8):
            p=(.107,sg*.026,-.006+.001*k)
            tube(bm,[p,(.11,sg*.05,.003),(.074+.01*k,sg*rnd.uniform(.08,.114),rnd.uniform(-.026,.045))],[.00065,.00047,.00008],4,4)
    ball(bm,(.122,0,0),(.012,.014,.009),5)
    head=obj('Focinho',bm,ms,body,(.068,0,.131))
    for i in range(4):
        bm=bmesh.new();front=i<2;sg=1 if i%2 else -1
        tube(bm,[(0,0,0),(-.012,0,-.031),(.005,0,-.069)],[.025,.018,.008],1,14)
        ball(bm,(.015,0,-.072),(.023,.011,.008),2)
        for j in range(-2,3):ball(bm,(.035-.002*abs(j),j*.005,-.075),(.013,.003,.0035),2,-.18,10)
        obj('Pata'+str(i),bm,ms,root,(.07 if front else -.098,sg*.046,.079))
    bm=bmesh.new();tube(bm,[(-.02*i,.049*sin(.36*i),.01-.057*(1-math.exp(-.85*i))) for i in range(19)],[.012-.0006*i for i in range(19)],2,12)
    obj('Cauda',bm,ms,root,(-.152,0,.056))
    return root

def queijo():
    bm=bmesh.new()
    pts=[(-.094,-.053),(.063,-.053),(.078,-.032),(.085,0),(.081,.028),(.07,.055),(-.094,-.046)]
    v=[[bm.verts.new((x,y,z)) for x,y in pts] for z in (0,.086)]
    bm.faces.new(v[0][::-1]);bm.faces.new(v[1]).material_index=1
    for i in range(len(pts)):bm.faces.new([v[0][i-1],v[0][i],v[1][i],v[1][i-1]]).material_index=int(i in [2,3,4,5])
    q=obj('Emmental',bm,[pbr('Massa amanteigada','#ed951e',.41,21,'#ffdc61'),pbr('Casca curada','#bc5911',.54,49,'#ffbf41')])
    bm=bmesh.new()
    for x,y,z,r in [(-.068,-.055,.022,.009),(-.04,-.053,.05,.01),(-.003,-.054,.063,.012),(.018,-.055,.031,.011),(.051,-.053,.055,.007),(-.021,-.055,.026,.007),(.034,.012,.087,.013),(-.022,-.026,.086,.008),(.06,-.028,.088,.007),(.08,.01,.05,.013)]:
        ball(bm,(x,y,z),(r,)*3,0,n=20)
    cut=obj('Olhos',bm,[]);mo=q.modifiers.new('Cavidades','BOOLEAN');mo.object=cut;mo.solver='EXACT'
    bpy.context.view_layer.objects.active=q;bpy.ops.object.modifier_apply(modifier=mo.name);D.objects.remove(cut,do_unlink=True)
    assert len(q.data.vertices)>100
    for p in q.data.polygons:
        if p.area>.0005:p.use_smooth=False
    m=q.modifiers.new('Arestas','BEVEL');m.width=.0019;m.segments=3;m.limit_method='ANGLE'
    bpy.ops.object.modifier_apply(modifier=m.name);return q
def clona(a,n):
    b=a.copy();b.name=n;s.collection.objects.link(b)
    def dup(p,q):
        for ob in p.children:
            z=ob.copy();s.collection.objects.link(z);z.parent=q;dup(ob,z)
    dup(a,b);return b
def bicho(o,f,t,x,y,z,e=1,d=1,passo=0,fase=0,olhar=0,virar=0,dorme=False,salto=0):
    solto(o,f,(x,y,z),(0,0,virar),(d*e,e,e));u=tau*(fase+t*.43);k=tau*fase
    for ob in o.children:
        if ob.name.startswith('Lombo'):
            chave(ob,'scale',(1,1,1+.023*sin(u)+.04*passo*abs(sin(k))),f)
            cab=ob.children[0];chave(cab,'rotation_euler',(0,radians(olhar+3*sin(1.7*u)),radians(3*cos(u*.72))),f)
        elif ob.name.startswith('Cauda'):chave(ob,'rotation_euler',(0,0,.12*sin(u*2.2)),f)
        else:
            i=int(ob.name[4]);w=k+pi*(i in (1,2))
            sleep=dorme
            a=(1-passo)*(0 if sleep else 1)
            phase=t*(10 if t<12 else 6.4)+i*1.78+fase
            tap=max(0,sin(phase))**3
            lift=.017*a*tap*(1 if i<2 else .55)
            lift+=.041*salto
            chave(ob,'location',((.07 if i<2 else -.098)+passo*.036*cos(w)+a*.012*cos(phase)*tap,ob.location.y,.079+.028*passo*max(0,sin(w))+lift),f)
            chave(ob,'rotation_euler',(.08*a*sin(phase),passo*.24*cos(w)-lift*10,.13*a*sin(phase)),f)
