"""papel2d • atuar.py  (dentro do Blender)
Direcao por funcao: cada ator e cada camera e uma funcao do tempo em segundos, gravada quadro a quadro.
Plano do desenho em metros: x para a direita da imagem, z para cima, origem no chao entre os pes.
D = lado direito do personagem (esquerda da imagem)."""
import bpy,math
from mathutils import Vector as V,Matrix as M,Quaternion as Q,Euler
from math import sin,cos,pi,tau,atan2,hypot,radians,degrees
FPS=30; DESL=[0]   # DESL[0] = quadros descontados (cena com simulacao que comeca no quadro 1)
def F(t): return int(round(t*FPS))+1-DESL[0]
def lim(x,a=0.,b=1.): return a if x<a else b if x>b else x
EASE=dict(lin=lambda u:u,suave=lambda u:u*u*(3-2*u),suave2=lambda u:u*u*u*(u*(6*u-15)+10),sai=lambda u:1-(1-u)**3,entra=lambda u:u**3,
 pulo=lambda u:1+2.70158*(u-1)**3+1.70158*(u-1)**2,mola=lambda u:0. if u<=0 else 1. if u>=1 else 2**(-10*u)*sin((u*10-.75)*tau/3)+1,
 arranca=lambda u:(lambda a:a*a*(3-2*a))(u**.62),degrau=lambda u:float(u>=1))
def _mix(a,b,u):
    if isinstance(a,(int,float)): return a+(b-a)*u
    return tuple(_mix(x,y,u) for x,y in zip(a,b))
def tr(t,*p,e='suave'):
    """trilha: (t0,v0),(t1,v1[,easing])..."""
    if t<=p[0][0]: return p[0][1]
    for a,b in zip(p,p[1:]):
        if t<b[0]:
            u=(t-a[0])/(b[0]-a[0]); return _mix(a[1],b[1],EASE[b[2] if len(b)>2 else e](u))
    return p[-1][1]
def rota(t,*p,tens=.5,para=False):
    """passa pelos pontos sem parar (Catmull-Rom no tempo); pontas param se para=True"""
    n=len(p)
    if t<=p[0][0]: return V(p[0][1])
    if t>=p[-1][0]: return V(p[-1][1])
    i=max(k for k in range(n-1) if p[k][0]<=t); P=[V(q[1]) for q in p]; T=[q[0] for q in p]
    def tg(k):
        if len(p[k])>2 and p[k][2]=='para': return P[k]*0
        if k==0: return P[0]*0 if para else (P[1]-P[0])/(T[1]-T[0])*.6
        if k==n-1: return P[0]*0 if para else (P[-1]-P[-2])/(T[-1]-T[-2])*.35
        return (P[k+1]-P[k-1])/(T[k+1]-T[k-1])*2*tens
    h=T[i+1]-T[i]; u=(t-T[i])/h; a,b=tg(i)*h,tg(i+1)*h
    return P[i]*(2*u**3-3*u*u+1)+a*(u**3-2*u*u+u)+P[i+1]*(-2*u**3+3*u*u)+b*(u**3-u*u)
def trilho(t,*p,ini=.6,fim=.6):
    """curva monotona (PCHIP) pelos pontos: continua, sem parar em cada chave e sem passar do ponto. Escalar ou tupla. ini/fim = fracao da velocidade nas pontas"""
    if t<=p[0][0]: return V(p[0][1]) if isinstance(p[0][1],(tuple,list,V)) and len(p[0][1])==3 else p[0][1]
    n=len(p); T=[q[0] for q in p]
    if t>=T[-1]: return V(p[-1][1]) if isinstance(p[-1][1],(tuple,list,V)) and len(p[-1][1])==3 else p[-1][1]
    i=max(k for k in range(n-1) if T[k]<=t)
    def um(Y):
        h=[T[k+1]-T[k] for k in range(n-1)]; d=[(Y[k+1]-Y[k])/h[k] for k in range(n-1)]
        def m(k):
            if k==0: return d[0]*ini
            if k==n-1: return d[-1]*fim
            if d[k-1]*d[k]<=0: return 0.
            w1=2*h[k]+h[k-1]; w2=h[k]+2*h[k-1]; return (w1+w2)/(w1/d[k-1]+w2/d[k])
        u=(t-T[i])/h[i]; a,b=m(i)*h[i],m(i+1)*h[i]
        return Y[i]*(2*u**3-3*u*u+1)+a*(u**3-2*u*u+u)+Y[i+1]*(-2*u**3+3*u*u)+b*(u**3-u*u)
    if isinstance(p[0][1],(int,float)): return um([q[1] for q in p])
    r=[um([q[1][j] for q in p]) for j in range(len(p[0][1]))]; return V(r) if len(r)==3 else tuple(r)
def para_angulo(p,a):
    """(guinada, inclinacao) em graus para olhar de p para a; guinada 0 = norte (+Y), positiva para a esquerda"""
    d=V(a)-V(p); return degrees(atan2(-d.x,d.y)),degrees(atan2(d.z,hypot(d.x,d.y)))
def olha(p,g,i):
    """ponto de mira a partir de guinada e inclinacao em graus"""
    g,i=radians(g),radians(i); return V(p)+V((-sin(g)*cos(i),cos(g)*cos(i),sin(i)))
def ruido(t,s=0,amp=1.,f=1.): return amp*(.6*sin(tau*f*t*.63+s*1.7)+.4*sin(tau*f*t*1.37+s*4.1))
def treme(t,t0,amp,dur=.45,f=17): 
    if not t0<=t<t0+dur: return V((0,0,0))
    k=amp*(1-(t-t0)/dur)**2; return V((k*sin(tau*f*(t-t0)),k*.6*cos(tau*f*1.13*(t-t0)),k*sin(tau*f*.91*(t-t0)+1)))
def pisca(t,*ts,dur=.16):
    """0..1 no instante das piscadas"""
    v=0.
    for a in ts:
        u=(t-a)/dur
        if 0<=u<=1: v=max(v,sin(pi*u)**.6)
    return v
def limpa(o):
    if o.animation_data: o.animation_data_clear()

class Ator:
    """ator de papel: rig de ossos no plano + rosto com shape keys"""
    def __init__(s,col,cam=None,passo=1):
        s.col=bpy.data.collections[col] if isinstance(col,str) else col; obs=s.col.all_objects
        s.rig=next(o for o in obs if o.type=='ARMATURE'); s.pl=s.rig.parent; s.fr=s.pl.parent; s.pos=s.fr.parent
        for o in (s.pos,s.fr,s.pl,s.rig): limpa(o)
        s.k=next((c for c in s.fr.constraints if c.type=='COPY_ROTATION'),None)
        if s.k: s.k.mute=True
        s.fr.rotation_mode='QUATERNION'; s.pos.rotation_euler=(0,0,0); s.pos.scale=(1,1,1); s.pl.scale=(1,.003,1); s.cam=cam; s.inclina=1.; s.gx=0.
        s.B={}
        for b in s.rig.data.bones:
            h,t=b.head_local,b.tail_local; s.B[b.name]=dict(h=V((h.x,h.z)),t=V((t.x,t.z)),a=atan2(t.z-h.z,t.x-h.x),L=b.length,pai=b.parent.name if b.parent else None)
        s.ordem=[]; 
        def poe(n):
            if n in s.ordem: return
            p=s.B[n]['pai']
            if p: poe(p)
            s.ordem.append(n)
        for n in s.B: poe(n)
        for p in s.rig.pose.bones: p.rotation_mode='XYZ'; p.matrix_basis=M.Identity(4)
        for b in s.rig.data.bones: b.inherit_scale='NONE'
        s.SK={}
        for o in s.rig.children_recursive:
            sk=getattr(o.data,'shape_keys',None) if o.type in('MESH','CURVE') else None
            if not sk or o.get('v03'): continue
            if sk.animation_data: sk.animation_data_clear()
            for kb in list(sk.key_blocks)[1:]: kb.slider_min,kb.slider_max=-1.,2.; s.SK.setdefault((s._parte(o.name),kb.name),[]).append(kb)
        import json; s.ini=json.loads(s.rig.get('inicial','{}')); s.props=[]; s.some=None; s.partes=[o for o in s.rig.children_recursive if not o.hide_render]; s.zera(); s._u={}
    @staticmethod
    def _parte(n):
        """olho, sobrD, sobrE ou boca: rosto(Surpresa=1) vale para todos; rosto(sobr_Surpresa=1), sobrD_... e boca_... valem so para a parte"""
        if n.startswith('Sobrancelha'): return 'sobr'+n[12]
        if n.startswith(('Olho','Palpebra','Cilio')): return 'olho'+(n.split('.')[1] if '.' in n and n.split('.')[1] in 'DE' else '')   # olhoD_Piscar=1 fecha um olho so
        return 'boca'
    def recomeca(s):
        """apaga as chaves e a memoria (para refazer a atuacao no mesmo arquivo)"""
        for o in (s.pos,s.fr,s.pl,s.rig): limpa(o)
        for ks in s.SK.values():
            for kb in ks:
                if kb.id_data.animation_data: kb.id_data.animation_data_clear()
        s._u={}; s._qa=None; return s
    def equipa(s,espada=True,escudo=True,pocoes=True):
        for o in s.rig.children_recursive:
            for nome,liga in (('Espada',espada),('Escudo',escudo)):
                eh=o.name.startswith((nome,'Relevo • '+nome)) or (nome=='Escudo' and o.parent_bone=='mao.E' and not o.name.startswith('Mão'))
                if eh:
                    if 'h0' not in o: o['h0']=int(o.hide_render)
                    o.hide_render=bool(o['h0']) or not liga; o.hide_viewport=o.hide_render
        s.partes=[o for o in s.rig.children_recursive if not o.hide_render]; return s
    # ---- estado
    def zera(s):
        s.r={n:0. for n in s.B}; s.d={n:(0.,0.) for n in s.B}; s.e={n:(1.,1.) for n in s.B}; s.f=dict(s.ini); s.p=V((0,0,0)); s.esc=(1.,1.); s.espelho=1; s.pz={}
    def frente(s,L,k=1.):
        """antebraco e mao passam na frente de tudo (cavaleiro: as camadas do braco ficam atras do peitoral)"""
        s.pz['antebraco.'+L]=.47*k; return s
    # osso que o personagem nao tem (capa, asa, cauda...) e ignorado
    def gira(s,osso,g):
        if osso in s.r: s.r[osso]+=radians(g)
        return s
    def move(s,osso,x=0,z=0):
        if osso in s.d: a=s.d[osso]; s.d[osso]=(a[0]+x,a[1]+z)
        return s
    def estica(s,osso,sx=1,sz=1): s.e[osso]=(sx,sz); return s
    def rosto(s,**k):
        for n,v in k.items(): s.f[n]=v
        return s
    def vira(s,x=0,z=0): return s.move('rosto',x*.07,z*.06)   # -1..1: cabeca vira para o lado / cima
    # ---- FK no plano: giros somam, escala so ao longo do proprio osso (heranca de escala desligada)
    def base(s,n):
        """(origem, angulo total) do osso na pose"""
        p=s.B[n]['pai']; h=s.B[n]['h']
        if not p: return V((h.x+s.d[n][0],h.y+s.d[n][1])),s.r[n]
        o,a=s.base(p); q=s.no_osso(p,h); dx,dz=s.d[n]; q=q+V((dx*cos(a)-dz*sin(a),dx*sin(a)+dz*cos(a))); return q,a+s.r[n]
    def no_osso(s,n,p):
        o,a=s.base(n); v=V(p)-s.B[n]['h']; g=s.B[n]['a']; u=v.x*cos(g)+v.y*sin(g); w=-v.x*sin(g)+v.y*cos(g); ex,ez=s.e[n]; u*=ez;w*=ex; g+=a
        return V((o.x+u*cos(g)-w*sin(g),o.y+u*sin(g)+w*cos(g)))
    def ponto(s,n,p=None):
        """posicao na pose de um ponto em repouso (padrao: ponta do osso)"""
        return s.no_osso(n,s.B[n]['t'] if p is None else p)
    def total(s,n): return s.base(n)[1]
    def _ik(s,a,b,c,x,z,dobra,maxe,ang):
        """dobra em [-1,1]; valores intermediarios encurtam o membro, como se dobrasse para a camera"""
        S,_=s.base(a); A,Bb=s.B[a]['L'],s.B[b]['L']; bt=s.base(s.B[a]['pai'])[1]; dx,dz=x-S.x,z-S.y; L=max(hypot(dx,dz),abs(A-Bb)*1.02+1e-4)
        if L>(A+Bb)*.999:
            k=min(L/((A+Bb)*.999),maxe); m=min(1,(A+Bb)*.999*k/L); dx*=m;dz*=m;L*=m; al=0.
        else:
            al=math.acos(lim((L*L+A*A-Bb*Bb)/(2*L*A),-1,1))*abs(dobra); k=1.
            if abs(dobra)<.999:
                q2=Bb*Bb-A*A; p1=A*L*cos(al); k=(L*L/(2*p1)) if abs(q2)<1e-6 else (-p1+math.sqrt(max(0,p1*p1+q2*L*L)))/q2
                k=lim(k,.25,1.)
        sg=1 if dobra>=0 else -1; t=atan2(dz,dx)+al*sg; A*=k; ex,ez=S.x+A*cos(t),S.y+A*sin(t); f=atan2(S.y+dz-ez,S.x+dx-ex)
        nrm=lambda v:atan2(sin(v),cos(v)); s.r[a]=nrm(t-s.B[a]['a']-bt); s.r[b]=nrm(f-t-s.B[b]['a']+s.B[a]['a']); s.e[a]=(1.,k); s.e[b]=(1.,hypot(S.x+dx-ex,S.y+dz-ez)/Bb)
        if ang is not None: s.r[c]=nrm(radians(ang)-f+s.B[b]['a']-s.B[c]['a'])
        return V((S.x+dx,S.y+dz))
    def _mira(s,a,c,x,z,ang,maxe):
        """membro de um osso so (filhote): aponta para (x,z) e estica ate maxe"""
        S,_=s.base(a); A=s.B[a]['L']; bt=s.base(s.B[a]['pai'])[1]; dx,dz=x-S.x,z-S.y; t=atan2(dz,dx); k=lim(hypot(dx,dz)/A,.4,maxe); nrm=lambda v:atan2(sin(v),cos(v)); s.r[a]=nrm(t-s.B[a]['a']-bt); s.e[a]=(1.,k)
        if ang is not None and c in s.B: s.r[c]=nrm(radians(ang)-t+s.B[a]['a']-s.B[c]['a'])
        return V((S.x+A*k*cos(t),S.y+A*k*sin(t)))
    def _dobra_auto(s,L,x,z):
        """cotovelo sempre para fora/baixo; transicao continua"""
        S,_=s.base('braco.'+L); sg=1 if L=='D' else -1; g=degrees(atan2(z-S.y,(x-S.x)*-sg))  # 0 = lado de fora, 90 = cima
        g=g if g>-90 else g+360 if g<-180 else g
        if -90<=g<=0: d=tr(g,(-72,-1.),(-38,1.))
        elif g<-90: d=-1.
        else: d=1. if g<150 else tr(g,(150,1.),(178,-1.))
        return d*sg
    def braco(s,L,x,z,dobra=None,mao=None,estica=1.12):
        """leva o punho a (x,z) no plano; dobra=+1 cotovelo a esquerda do eixo; mao=angulo absoluto em graus (90 = para cima)"""
        if 'antebraco.'+L not in s.B: return s._mira('braco.'+L,'mao.'+L,x,z,mao,estica)
        return s._ik('braco.'+L,'antebraco.'+L,'mao.'+L,x,z,dobra if dobra is not None else s._dobra_auto(L,x,z),estica,mao)
    def perna(s,L,x,z,dobra=None,pe=0,estica=1.35):
        """tornozelo em (x,z) medido do chao; pe=inclinacao do sapato em graus"""
        r=s._ik('coxa.'+L,'canela.'+L,'pe.'+L,x,z,dobra if dobra is not None else (1 if L=='E' else -1),estica,None)
        tot=s.total('canela.'+L); s.r['pe.'+L]=atan2(sin(radians(pe)-tot),cos(radians(pe)-tot)); return r
    def tornozelo(s,L): t=s.B['canela.'+L]['t']; return t.x,t.y
    def andar(s,dist,passada=.62,altura=.085,lado=1.,vivo=1.):
        """dist = metros andados (com sinal no eixo x da imagem); pe de apoio fica preso ao chao. lado = quanto do passo aparece de lado"""
        fs=dist/passada
        for L,o in (('D',0.),('E',.5)):
            q=(fs+o)%1.; tx,tz=s.tornozelo(L); h=passada/2*lado
            if q<.5: x=tx+h*(.5-2*q)*1.0; z=tz; pe=0
            else:
                u=(q-.5)*2; x=tx+h*(-.5+EASE['suave'](u)); z=tz+altura*sin(pi*u)**1.1; pe=(-22*sin(pi*u)+10*sin(tau*u))*(1 if passada*lado>0 else -1)*(1 if lado else 0)
            s.perna(L,x,z,dobra=(1 if lado>=0 else -1) if abs(lado)>.25 else None,pe=pe)
        s.move('quadril',0,-.012*vivo+.018*vivo*abs(sin(tau*fs))); s.gira('torax',1.6*vivo*sin(tau*fs)); s.gira('cabeca',-1.5*vivo*sin(tau*fs+.5)); return s
    def balanca_bracos(s,dist,passada=.62,amp=24):
        fs=dist/passada
        s.gira('braco.D',amp*sin(tau*fs)); s.gira('braco.E',amp*sin(tau*fs)); s.gira('antebraco.D',-9); s.gira('antebraco.E',9)
    def vivo(s,t,semente=0,amp=1.):
        """respiro e peso: nada fica parado"""
        s.gira('torax',amp*ruido(t,semente,.9,.42)); s.gira('cabeca',amp*ruido(t,semente+3,1.5,.36)); s.move('quadril',amp*ruido(t,semente+5,.004,.3),amp*.004*sin(tau*.45*t+semente))
        s.gira('braco.D',amp*ruido(t,semente+7,1.6,.4)); s.gira('braco.E',amp*ruido(t,semente+9,1.6,.4)); s.gira('capa',amp*ruido(t,semente+11,2.2,.5)); return s
    # ---- gravacao
    def _chave(s,k,v,poe,f):
        """grava so quando muda e segura o valor antigo ate o ultimo quadro em que ele valeu (sem deriva entre chaves)"""
        u=s._u.get(k)
        if u is None: poe(v,f); s._u[k]=(v,f,f); return
        w,fv,fg=u
        if v!=w:
            if fg!=fv: poe(w,fv)
            poe(v,f); s._u[k]=(v,f,f)
        else: s._u[k]=(w,f,fg)
    def grava(s,f):
        for n in s.ordem:
            b=s.rig.pose.bones[n]; dx,dz=s.d[n]
            # deslocamento no plano -> eixos locais do osso
            a=s.B[n]['a']; ux,uz=cos(a),sin(a); ly=dx*ux+dz*uz; lx=dx*uz-dz*ux
            def pr(v,q): b.rotation_euler=(0,0,v); b.keyframe_insert('rotation_euler',index=2,frame=q)
            def pl(v,q): b.location=v; b.keyframe_insert('location',frame=q)
            def pe(v,q): b.scale=(v[0],v[1],1.); b.keyframe_insert('scale',frame=q)
            s._chave(n+'r',round(s._desenrola(n,s.r[n]),5),pr,f); s._chave(n+'l',(round(lx,5),round(ly,5),round(s.pz.get(n,0.),4)),pl,f); s._chave(n+'e',tuple(round(i,4) for i in s.e[n]),pe,f)
        for pt in ('olhoD','olhoE','olho'):
            le=lambda n: next((s.f[c] for c in (pt+'_'+n,'olho_'+n,n) if c in s.f),0.); p=lim(le('Piscar'))
            if p>0:
                for n in ('Tedio','Feliz','Surpresa'):
                    if le(n): s.f[pt+'_'+n]=le(n)*(1-p)
        for (pt,n),ks in s.SK.items():
            def ps(v,q):
                for kb in ks: kb.value=v; kb.keyframe_insert('value',frame=q)
            v=s.f.get(pt+'_'+n); v=s.f.get(pt[:4]+'_'+n) if v is None else v; s._chave('sk'+pt+n,round(s.f.get(n,0.) if v is None else v,4),ps,f)
        def pp(v,q): s.pos.location=v; s.pos.keyframe_insert('location',frame=q)
        s._chave('pos',tuple(round(i,5) for i in s.p),pp,f)
        if hasattr(s,'_camq'): s.encara(s._camq,f)
        d=(s._camp-V(s.p)).length if hasattr(s,'_camp') else 4
        def pc(v,q): s.pl.scale=v; s.pl.keyframe_insert('scale',frame=q)
        s._chave('esc',(round(s.esc[0]*s.espelho,4),round(.003*max(1,d/4)**1.4,4),round(s.esc[1],4)),pc,f)
        def ph(v,q):
            for o in s.partes:
                o.hide_render=bool(v) or bool(o.get('h1',0)); o.keyframe_insert('hide_render',frame=q)
        if s.some is not None: s._chave('some',int(s.some),ph,f)
    def encara(s,q,f=None):
        """plano paralelo a imagem; s.inclina<1 deixa o boneco mais de pe em camera alta; s.gx = giro extra no plano (graus)"""
        fw=q@V((0,0,-1)); yaw=atan2(fw.y,fw.x)-pi/2; pit=math.asin(lim(fw.z,-1,1)); e=Euler((pi/2+pit*s.inclina,0,yaw),'XYZ').to_quaternion()@Q((0,0,1),radians(s.gx))
        ant=getattr(s,'_qa',None)
        if ant and ant.dot(e)<0: e.negate()
        s._qa=e.copy(); s.fr.rotation_quaternion=e
        if f is not None: s.fr.keyframe_insert('rotation_quaternion',frame=f)
        return e
    def _desenrola(s,n,a):
        u=s._u.get('rot'+n)
        if u is not None:
            while a-u>pi: a-=tau
            while a-u<-pi: a+=tau
        s._u['rot'+n]=a; return a
    def mundo(s,x,z,prof=0.,frq=None):
        """ponto do plano -> mundo (prof = metros em direcao a camera)"""
        q=frq or s.fr.rotation_quaternion; return s.p+q@V((x*s.esc[0]*s.espelho,z*s.esc[1],prof))

def toca(atores,cam,f0,f1,quadro,camera,passo=1,props=None):
    """camera(t)->(pos,alvo,mm[,roll]); quadro(t)-> posiciona os atores; props(t,f)-> chaves extras"""
    limpa(cam); limpa(cam.data); cam.rotation_mode='QUATERNION'; ant=None
    for f in range(f0,f1+1,passo):
        t=(f-1+DESL[0])/FPS; c=camera(t); p,a,mm=V(c[0]),V(c[1]),c[2]; q=(a-p).to_track_quat('-Z','Y')
        if len(c)>3 and c[3]: q=q@Q((0,0,1),radians(c[3]))
        if ant and ant.dot(q)<0: q.negate()
        ant=q.copy(); cam.location=p; cam.rotation_quaternion=q; cam.data.lens=mm
        cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f); cam.data.keyframe_insert('lens',frame=f)
        if len(c)>4 and c[4]: cam.data.dof.focus_distance=c[4]; cam.data.dof.keyframe_insert('focus_distance',frame=f)
        for A in atores: A.zera(); A._camq=q; A._camp=p
        quadro(t)
        for A in atores: A.grava(f)
        if props: props(t,f)
