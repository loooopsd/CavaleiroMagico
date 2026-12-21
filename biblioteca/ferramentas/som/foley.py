"""Foley sintetizado, leitura da biblioteca de efeitos e mesa de mixagem (numpy/scipy; nenhum serviço externo).

    from foley import *
    m=Mesa(62.0)                                  # duração em segundos
    m.poe('tuc',12.3,passo('pedra',1),-24,pan=-.2)      # nível = volume percebido (K, janela de 100 ms), não pico
    m.poe('mordida',19.47,mordida(3),-13)
    fx=m.soma()                                   # estéreo 48 kHz

Todo som sai em mono, 48 kHz, sem nível definido: quem decide o volume é o `db` de Mesa.poe.
Mesmo `seed` = mesmo som. Nada aqui imita efeito de meme: são ruídos de coisas da cena.
"""
import numpy as np, subprocess, os, glob
from scipy import signal
SR=48000; tau=2*np.pi
FF='D:/ffmpeg/ffmpeg-8.0-full_build/bin/ffmpeg.exe'; LIB='D:/medieval/biblioteca/sfx/'
_c={}
def le(nome,canais=1):
    """lê um som (caminho completo ou nome dentro de biblioteca/sfx, com ou sem extensão)"""
    if (nome,canais) in _c: return _c[nome,canais].copy()
    a=nome if os.path.exists(nome) else next(iter(glob.glob(LIB+nome+'.*')+glob.glob(LIB+nome)),None)
    if a is None: raise FileNotFoundError(nome)
    r=subprocess.run([FF,'-v','error','-i',a,'-f','f32le','-ac',str(canais),'-ar',str(SR),'-'],capture_output=True).stdout; x=np.frombuffer(r,'<f4').astype(float); x=x if canais==1 else x.reshape(-1,canais); _c[nome,canais]=x; return x.copy()
# ------------------------------------------------------------------ utilidades
def rng(s): return np.random.default_rng(1000+int(s))
def T(d): return np.arange(int(d*SR))/SR
def corta(x,a,b=None): return x[int(a*SR):None if b is None else int(b*SR)].copy()
def borda(x,e=.003,s=.02):
    x=x.copy(); n=min(int(e*SR),len(x)); k=min(int(s*SR),len(x))
    if n: x[:n]*=np.linspace(0,1,n)
    if k: x[-k:]*=np.linspace(1,0,k)
    return x
def vel(x,r):
    """toca r vezes mais rápido (sobe o tom junto)"""
    n=int(len(x)/r); return np.interp(np.arange(n)*r,np.arange(len(x)),x)
def estica(x,r):
    """r vezes mais curto sem mudar o tom"""
    import librosa; return librosa.effects.time_stretch(x.astype('f4'),rate=r).astype(float)
def faixa(x,a=None,b=None,o=2):
    if a and b: s=signal.butter(o,[a,b],'band',fs=SR,output='sos')
    elif a: s=signal.butter(o,a,'high',fs=SR,output='sos')
    else: s=signal.butter(o,b,'low',fs=SR,output='sos')
    return signal.sosfilt(s,x)
def une(*p):
    """soma de (atraso em s, som, ganho)"""
    n=max(int(a*SR)+len(x) for a,x,_ in p); y=np.zeros(n)
    for a,x,g in p: i=int(a*SR); y[i:i+len(x)]+=x*g
    return y
def curva(t,*p):
    """interpola pontos (tempo, valor)"""
    return np.interp(t,[a for a,_ in p],[b for _,b in p])
def sopro(d,f,env,larg=.55,seed=0):
    """ruído com banda móvel: f(t) em Hz e env(t) são listas de pontos (fração 0–1, valor); larg em oitavas"""
    n=int(d*SR); r=rng(seed).standard_normal(n+2048); fr,tt,Z=signal.stft(r,SR,nperseg=1024,noverlap=768); u=np.clip(tt/d,0,1); fc=np.exp(np.interp(u,[a for a,_ in f],[np.log(b) for _,b in f])); G=np.exp(-.5*((np.log2(np.maximum(fr,20))[:,None]-np.log2(fc)[None])/larg)**2)/np.sqrt(fc)[None]; _,y=signal.istft(Z*G,SR,nperseg=1024,noverlap=768); y=y[:n]; y=np.pad(y,(0,n-len(y))); v=np.arange(n)/n; return y*np.interp(v,[a for a,_ in env],[b for _,b in env])*30
def modos(f,dec,amp,d=None,seed=0,ataque=.0006):
    """corpo que vibra: frequências, decaimentos (s até -60 dB / 6,9) e amplitudes"""
    d=d or max(dec)*6; t=T(d); g=rng(seed); y=sum(a*np.sin(tau*q*t+g.random()*tau)*np.exp(-t/k) for q,k,a in zip(f,dec,amp)); return y*np.minimum(1,t/ataque)
def grao(d,a,b,seed=0,k=5.):
    """estalo de ruído em banda, caindo rápido"""
    x=faixa(rng(seed).standard_normal(int(d*SR)+480),a,b)[480:]; return x*np.exp(-k*np.arange(len(x))/len(x))/ (np.abs(x).max()+1e-9)
# ------------------------------------------------------------------ passos e pancadas
def passo(chao='grama',s=0):
    g=rng(s); v=g.uniform(.9,1.12)
    if chao=='grama': return une((0,grao(.05,90,420,s,5),.9),(.004,grao(.085,1700*v,6500,s+1,4),.55),(.030+.01*g.random(),grao(.06,2400,8000,s+2,4),.35))
    if chao=='pedra': return une((0,modos([210*v,930*v,1760*v,2900*v],[.022,.014,.010,.006],[1,.6,.4,.25],.12,s),.8),(0,grao(.018,1500,7000,s,6),.6),(.05,grao(.03,2500,8000,s+3,5),.12))
    return une((0,modos([150*v,310*v],[.03,.018],[1,.5],.14,s),1.),(0,grao(.03,300,1800,s,6),.5))
def tum(f=110,d=.16,seco=.4,s=0):
    """pancada surda; seco = quanto de estalo"""
    t=T(d); return np.sin(tau*(f*t+f*.35*.03*(1-np.exp(-t/.03))))*np.exp(-t/(d/5))+seco*np.pad(grao(min(.05,d),250,2600,s,6),(0,max(0,len(t)-int(min(.05,d)*SR))))[:len(t)]
def pedra(s=0):
    g=rng(s); v=g.uniform(.85,1.15); return une((0,modos([480*v,1240*v,2150*v],[.020,.013,.008],[1,.6,.35],.1,s),.8),(0,grao(.03,900,6000,s,5),.7),(.02,grao(.07,2500,7500,s+1,4),.25))
def pedrinhas(d=.9,n=16,s=0):
    g=rng(s); return une(*[(d*g.random()**1.3,modos([g.uniform(1500,4200)],[.008],[1],.05,s+i),g.uniform(.2,1)) for i in range(n)])
def raspa(d=.45,f0=3200,f1=1500,s=0):
    """metal ou mão deslizando na pedra"""
    x=sopro(d,[(0,f0),(1,f1)],[(0,0),(.06,1),(.7,.7),(1,0)],.5,s); t=T(d); g=rng(s+7); am=faixa(g.standard_normal(len(t)),25,90); am=np.clip(.55+am/np.abs(am).max()*1.4,0,2); return x[:len(am)]*am[:len(x)]
# ------------------------------------------------------------------ metal, louça, madeira
def bigorna(s=0): return une((0,modos([1130,2620,4350,5540,7120],[.20,.14,.09,.06,.04],[1,.7,.5,.35,.2],1.0,s),1.),(0,grao(.012,2000,9000,s,6),.8))
def tinido(s=0,f=2600,d=.05):
    """peça pequena de armadura"""
    g=rng(s); q=f*g.uniform(.85,1.2); return une((0,modos([q,q*1.53,q*2.31],[d,d*.7,d*.5],[1,.6,.35],d*6,s),1.),(0,grao(.006,3000,9000,s,6),.5))
def placa(s=0):
    """nó dos dedos no peitoral"""
    g=rng(s); v=g.uniform(.96,1.05); return une((0,modos([330*v,742*v,1390*v,2380*v,3710*v],[.07,.085,.07,.045,.03],[1,.9,.7,.45,.3],.55,s),1.),(0,grao(.012,700,5000,s,6),.6))
def chocalho(d,hz=18,s=0,f=3000):
    g=rng(s); n=int(d*hz); return une(*[((i+.35*g.random())/hz,tinido(s+i*3,f*g.uniform(.8,1.4),.022),g.uniform(.35,1)) for i in range(n)])
def louca(s=0,f=2750):
    g=rng(s); v=g.uniform(.95,1.06); return une((0,modos([f*v,f*1.72*v,f*2.63*v],[.055,.035,.022],[1,.55,.3],.35,s),1.),(0,grao(.006,2500,9000,s,6),.35))
def fincar(s=0):
    """espada entra na terra e a lâmina fica vibrando"""
    t=T(.75); v=1+.06*(s%3-1); anel=modos([1320*v,3050*v,5210*v],[.16,.10,.06],[1,.6,.3],.75,s)*(.55+.45*np.sin(tau*18*t)); return une((0,tum(105,.17,.2,s),1.1),(0,grao(.09,700,4200,s,4),.8),(.004,anel,.45))
def madeira(s=0,f=430):
    g=rng(s); v=g.uniform(.94,1.07); return une((0,modos([f*v,f*2.05*v,f*3.3*v],[.030,.018,.010],[1,.5,.25],.2,s),1.),(0,grao(.01,600,4000,s,6),.45))
def casco(i=0):
    f=(690,575,720,600)[i%4]; return une((0,modos([f,f*1.83,f*2.7],[.026,.016,.009],[1,.6,.3],.16,i),1.),(0,grao(.008,900,5000,i,6),.4))
def corda(d=.4,r0=22,r1=46,s=0):
    """fibra esticando: soltadas cada vez mais rápidas"""
    g=rng(s); p=[]; t=0.
    while t<d: p.append((t,modos([g.uniform(430,520),g.uniform(820,980),1500],[.012,.008,.005],[1,.7,.3],.07,s+len(p)),.4+.6*np.sin(np.pi*t/d))); t+=1/(r0+(r1-r0)*t/d)*g.uniform(.7,1.35)
    return une(*p)
def pano(d=.36,n=3,s=0):
    g=rng(s); return une(*[(d*i/n,sopro(.16,[(0,900),(1,380)],[(0,0),(.12,1),(1,0)],.9,s+i),1-.22*i) for i in range(n)],(.02,grao(.05,1500,6000,s,5),.10))
def papel(d=.32,s=0):
    """página que vira: puxa, corre no ar e assenta"""
    g=rng(s); cr=une(*[(d*g.random(),grao(.008,2500,9500,s+i,5),g.uniform(.1,.5)) for i in range(22)]); return une((0,sopro(d,[(0,3600),(.6,5200),(1,2600)],[(0,0),(.15,.8),(.5,.45),(.85,.7),(1,0)],.6,s),1.),(0,cr,.45),(d*.94,sopro(.09,[(0,900),(1,500)],[(0,0),(.1,1),(1,0)],.8,s+5),.9))
# ------------------------------------------------------------------ bichos e boca
def farejo(s=0): return une((0,sopro(.105,[(0,1500),(1,3100)],[(0,0),(.35,1),(.8,.7),(1,0)],.45,s),1.),(.03,sopro(.07,[(0,5200),(1,6500)],[(0,0),(.4,1),(1,0)],.3,s+1),.25))
def mordida(s=0,d=.075,n=16,grave=1.):
    g=rng(s); return une((0,modos([410,820,1500],[.018,.012,.008],[1,.6,.35],.1,s),.8*grave),*[(d*g.random()**.8,grao(g.uniform(.005,.012),1600,g.uniform(4500,8500),s+i,5),g.uniform(.3,1)) for i in range(n)])
def mastiga(s=0): return faixa(mordida(s,.06,9,.5),None,3600)
def arroto(d=.24,f0=150,f1=95,s=0):
    """arrotinho de filhote"""
    t=T(d); g=rng(s); f=np.interp(t/d,[0,.25,1],[f0*.8,f0,f1])*(1+.05*np.interp(t,np.arange(0,d+.02,.01),g.standard_normal(len(np.arange(0,d+.02,.01))))); ph=np.cumsum(f)/SR; x=signal.sawtooth(tau*ph)*(1+.5*np.sin(tau*ph*.5)); y=sum(a*faixa(x,q*.85,q*1.18) for q,a in((620,1.),(1250,.6),(2500,.2))); return y*np.interp(t/d,[0,.06,.6,1],[0,1,.8,0])
def sorver(d=.34,s=0):
    """golinho de chá quente"""
    x=sopro(d,[(0,2300),(1,3700)],[(0,0),(.12,.6),(.75,1),(1,0)],.35,s); t=T(d); g=rng(s+3); am=faixa(g.standard_normal(len(t)),14,38); return x*np.clip(.5+1.5*am/np.abs(am).max(),0,2)[:len(x)]
def asa(s=0,f=520,d=.11): return sopro(d,[(0,f*1.5),(1,f*.7)],[(0,0),(.18,1),(.5,.45),(1,0)],.85,s)
def bate_asas(a,b,hz,f=520,s=0,env=None):
    """batidas de asa de a até b; devolve lista de (tempo, som, ganho) para une()"""
    g=rng(s); t=a; p=[]; k=0
    while t<b: p.append((t-a,asa(s+k,f*g.uniform(.9,1.12),.62/hz),(1. if env is None else float(np.interp((t-a)/(b-a),[q for q,_ in env],[w for _,w in env])))*g.uniform(.8,1.))); t+=1/hz; k+=1
    return une(*p)
def passarinho(tipo=0,s=0):
    """canto curto de pássaro por frequência modulada"""
    g=rng(s); p=[]; t=0
    if tipo==0:   # dois assobios descendo
        for f0,f1,d in((4300,3600,.16),(3700,3250,.22)): q=T(d); p.append((t,np.sin(tau*np.cumsum(np.linspace(f0,f1,len(q)))/SR)*np.sin(np.pi*q/d)**.7,1.)); t+=d+.05
    elif tipo==1: # trinado
        for i in range(g.integers(5,9)): q=T(.045); p.append((t,np.sin(tau*np.cumsum(np.linspace(5200+80*i,4100,len(q)))/SR)*np.sin(np.pi*q/.045),.6+.05*i)); t+=.066
    else:         # piado
        for i in range(3): q=T(.06); p.append((t,np.sin(tau*np.cumsum(3400+1500*np.sin(np.pi*q/.06))/SR)*np.sin(np.pi*q/.06),1.-.15*i)); t+=.13+.03*g.random()
    return une(*p)
def grilo(d,s=0,f=4350):
    """grilos do entardecer"""
    g=rng(s); t=T(d); y=np.zeros(len(t))
    for k,(q,per,fase) in enumerate(((f,.62,.0),(f*1.07,.71,.3),(f*.94,.57,.5))):
        u=((t/per+fase)%1)*per; y+=np.sin(tau*q*t)*np.clip(np.sin(tau*27*u),0,1)**2*(u<.111)*(.9-.2*k)
    return y
# ------------------------------------------------------------------ ar, água, fogo
def vento(d,f=420,s=0,larg=.7):
    g=rng(s); k=max(3,int(d*2.2)); return sopro(d,[(i/(k-1),f*g.uniform(.7,1.45)) for i in range(k)],[(i/(k-1),g.uniform(.45,1.)) for i in range(k)],larg,s)
def limpa_vidro(d=.16,sobe=True,s=0):
    """luva passando lama no vidro: esfrega e chia um pouco"""
    t=T(d); f=np.linspace(*((620,980) if sobe else (980,640)),len(t)); g=np.sin(tau*np.cumsum(f*(1+.03*np.sin(tau*31*t)))/SR)*np.sin(np.pi*t/d)**1.2; return une((0,sopro(d,[(0,1300),(1,2300)],[(0,0),(.2,1),(.8,.9),(1,0)],.7,s),1.),(0,g,.20))
def gota(f=1150,s=0): t=T(.11); return np.sin(tau*np.cumsum(f*(1-.35*t/.11+.9*np.exp(-t/.006)))/SR)*np.exp(-t/.022)
def formiguinhas(d,s=0):
    g=rng(s); n=int(d*34); return une(*[(d*g.random(),modos([g.uniform(2600,5200)],[.003],[1],.02,s+i),g.uniform(.2,1)) for i in range(n)])
# ------------------------------------------------------------------ níveis
_k=(np.array([1.53512485958697,-2.69169618940638,1.19839281085285]),np.array([1.,-1.69065929318241,.73248077421585])),(np.array([1.,-2.,1.]),np.array([1.,-1.99004745483398,.99007225036621]))
def pesa(x):
    for b,a in _k: x=signal.lfilter(b,a,x,axis=0)
    return x
def nivel(x,jan=.1):
    """maior volume percebido (dB, ponderação K) numa janela de 100 ms"""
    y=pesa(x if x.ndim==1 else x.mean(1)); n=int(jan*SR); y=np.pad(y,(n,n)); e=np.convolve(y**2,np.ones(n)/n,'same') if len(y)<400000 else signal.fftconvolve(y**2,np.ones(n)/n,'same'); return 10*np.log10(e.max()+1e-12)-.691
def ganho(db): return 10**(db/20)
def cauda(x,rt=1.0,seco=1.,molhado=.25,f=4200,s=5,pre=.012):
    """reverberação simples (salão de pedra), estéreo"""
    n=int(rt*SR); g=rng(s); ir=np.stack([faixa(g.standard_normal(n),180,f)*np.exp(-6.9*np.arange(n)/n) for _ in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); w=np.stack([signal.fftconvolve(x[:,c],ir[:,c]) for c in(0,1)],1); p=int(pre*SR); y=np.zeros((len(w)+p,2)); y[:len(x)]+=x*seco; y[p:p+len(w)]+=w*molhado; return y
class Mesa:
    """canal de efeitos: guarda cada evento com nome, tempo, nível e posição"""
    def __init__(s,dur): s.n=int(dur*SR); s.ev=[]; s.bus={}
    def poe(s,nome,t,x,db,pan=0.,bus='fx',pico=False,e=.002,f=.015):
        """t = começo do som; com pico=True o ponto mais forte cai em t"""
        x=borda(np.asarray(x,float),e,f)
        if pico: n=480; y=np.convolve(x**2,np.ones(n)/n,'same'); t=t-np.argmax(y)/SR
        x=x*ganho(db-nivel(x)); i=int(round(t*SR)); a=(np.clip(pan,-1,1)+1)*np.pi/4; st=np.stack([x*np.cos(a),x*np.sin(a)],1)*np.sqrt(2)*.5**.5*1.189
        B=s.bus.setdefault(bus,np.zeros((s.n,2))); j0,j1=max(0,i),min(s.n,i+len(x))
        if j1>j0: B[j0:j1]+=st[j0-i:j1-i]; s.ev.append((nome,j0/SR,j1/SR,db,bus,st[j0-i:j1-i]))
        return s
    def soma(s): return sum(s.bus.values())
def limitador(x,teto=-1.5,olha=.004,solta=.06):
    """limitador com antecipação, medido com sobreamostragem 4x"""
    c=ganho(teto); p=np.abs(signal.resample_poly(x,4,1,axis=0)).max(1); p=p[:len(x)*4].reshape(-1,4).max(1); g=np.minimum(1,c/np.maximum(p,1e-9)); n=int(olha*SR)|1; from scipy.ndimage import minimum_filter1d,uniform_filter1d
    g=minimum_filter1d(g,2*n+1); k=np.exp(-1/(solta*SR)); y=np.empty_like(g); v=1.
    for i,a in enumerate(g): v=a if a<v else a+(v-a)*k; y[i]=v
    y=uniform_filter1d(y,n); return x*np.minimum(y,1)[:,None]
