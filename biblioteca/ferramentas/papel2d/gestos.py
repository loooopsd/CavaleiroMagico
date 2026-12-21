"""papel2d • gestos.py: atuação e efeitos prontos, com os números que o usuário aprovou no vídeo 04.
Carregado no fim de cena.py. Uso dentro de quadro(t) (gestos) e props(t,f) (efeitos). A = Ator, t e t0 em segundos."""
def pulso(t,a,d): u=(t-a)/d; return sin(pi*u)**.8 if 0<u<1 else 0.
def janela(t,a,b,sobe=.12,desce=.14,e='suave'): return tr(t,(a,0),(a+sobe,1,e),(max(a+sobe,b-desce),1),(b,0)) if b-desce>a+sobe else pulso(t,a,b-a)
def parado(A,t,sem=0,abre=.13):
    """apoio neutro vivo: respira, balança e fica de pé"""
    A.vivo(t,sem,.9); z=A.tornozelo('E')[1]; A.perna('D',-abre,z); A.perna('E',abre,z)
def susto(A,t,t0,dur=.9):
    """antecipa, estica para cima, olhos arregalados, volta com mola"""
    k=tr(t,(t0,0),(t0+.08,1,'sai'),(t0+dur*.7,.5),(t0+dur,0)); A.gira('torax',5*k).gira('cabeca',-4*k); A.estica('torax',1-.03*k,1+.07*k); A.vira(0,.5*k); A.rosto(Surpresa=1.15*k,sobr_Surpresa=1.3*k,olho_Surpresa=.6*k); return k
def medo(A,t,a,b):
    """joelho e mão tremem (9 Hz), cabeça afunda; some junto com suor()"""
    k=janela(t,a,b); x=.030*sin(tau*9*t)*k; z=A.tornozelo('E')[1]; A.perna('D',-.13+x,z,dobra=-1); A.perna('E',.13+x,z,dobra=1); A.p=A.p+V((.006*sin(tau*11*t)*k,0,0)); A.move('cabeca',0,-.045*k); A.vira(0,-.25*k); A.rosto(Triste=.9*k,sobr_Triste=.9*k,sobr_Surpresa=.9*k,OlharX=.8*sin(tau*2.2*t)*k); return k
def respira_fundo(A,t,a,b):
    """peito enche 13 % na largura e 7,5 % na altura, olhos fechados, solta de uma vez"""
    k=tr(t,(a,0),(b-.14,1,'suave2'),(b,1),(b+.14,-.25,'sai'),(b+.45,0)); A.estica('torax',1+.13*k,1+.075*k); A.move('quadril',0,.02*k); A.gira('cabeca',-4*k); A.rosto(Piscar=janela(t,a+.18,b,.18,.04)); return k
def canta(A,t,a,b):
    """boca larga em 2,6 Hz, corpo balança em 0,85 Hz, olhos felizes fechados"""
    k=janela(t,a,b); A.gira('torax',3.2*k*sin(tau*(t-a)*.85)).gira('cabeca',4.5*k*sin(tau*(t-a)*.85+.5)).gira('capa',5*k*sin(tau*(t-a)*.85-.8)); A.move('quadril',0,k*.012*abs(sin(tau*(t-a)*1.7))); A.rosto(Cantar=k*(.78+.22*sin(tau*(t-a)*2.6)),Feliz=k,sobr_Surpresa=k); return k
def boca_fala(t,v=1.): return lim(abs(sin(tau*3.05*t))*(.55+.45*sin(tau*1.23*t+1))+.12)*v       # A.rosto(Fala=boca_fala(t)) enquanto o personagem conversa
def cansa(A,t,k): A.gira('torax',5*k).gira('cabeca',9*k); A.estica('torax',1,1-.04*k); A.rosto(Tedio=.78*k,Reta=.6*k,Triste=.35*k)       # tédio da princesa na varanda (k 0..1)
def escorrega_e_para(A,t,t0,vem=-3.4,dur=.46):
    """entra no quadro derrapando: devolve o x a somar na posição; capa atrasada e poeira() no pouso"""
    x=tr(t,(t0,vem),(t0+dur,0,'sai')); k=tr(t,(t0,1),(t0+dur*.8,1),(t0+dur*1.15,0)); z=A.tornozelo('E')[1]; A.gira('torax',11*k).gira('capa',-16*k); A.move('quadril',0,-.05*k); A.perna('D',-.12+.16*k,z+.02*k,pe=14*k,dobra=-1); A.perna('E',.13+.30*k,z+.05*k,pe=20*k,dobra=1); return x
def entra_pela_borda(t,t0,fora,dur=.74):
    """personagem NUNCA aparece do nada: distância lateral que zera aos poucos enquanto a câmera fecha em outro assunto. Some ao eixo lateral da posição"""
    return trilho(t,(t0,fora),(t0+.30*dur,.60*fora),(t0+.57*dur,.27*fora),(t0+.77*dur,.12*fora),(t0+dur,0.),ini=1,fim=0)
def na_frente_de(A,y,xs=(-.45,.45),zs=(.2,1.0,1.95)):
    """câmera alta deita o papel e o corpo fura o balcão: aproxima o ator da lente pela linha do olhar (a imagem não muda). Plano do balcão em y, câmera do lado -Y. Chamar no fim do quadro(t), depois dos braços. Adereço que deve ficar ATRÁS de outro objeto volta pela mesma linha (ver c03.py do vídeo 04)"""
    A.encara(A._camq); C=A._camp; k=1.
    for x in xs:
        for z in zs: w=A.mundo(x,z).y; k=min(k,(y-C.y)/(w-C.y)) if w>y else k
    A.k=k; A.p=C+(A.p-C)*k; A.esc=(A.esc[0]*k,A.esc[1]*k); return k
# ---- efeitos desenhados: cria uma vez em monta(), anima em props(t,f)
def cria_suor(n=6):
    az=mats_papel('Papel • suor',(150,214,244),.55); L=[]
    for i in range(n): r=vazio(f'Gota.{i}'); chapa(f'gota{i}',[(0,.075),(-.018,.03),(-.030,-.005),(-.026,-.03),(-.010,-.045),(.010,-.045),(.026,-.03),(.030,-.005),(.018,.03)],az,r,0,borda=.009); L.append(r)
    return L
def suor(L,A,t,f,ligado,per=.62):
    """a ponta FINA aponta para a cabeça e a gorda vai na frente (pedido do usuário em 20/12/2026)"""
    for i,o in enumerate(L):
        k=(t/per+i/len(L))%1; ve(o,ligado,f)
        if ligado: sg=1 if i%3 else -1; na_mao(o,A,f,(sg*(.30+.34*k),1.62+.20*k-.55*k*k+.05*(i%2)),ang=180-sg*(50+60*k),prof=.05,esc=(.7+.3*(i%2))*tr(k,(0,.1),(.2,1),(.8,1),(1,.1)),fino=1)
def cria_poeira(n=7):
    po=mats_papel('Papel • poeira',(246,228,204),.62); L=[]
    for i in range(n): r=vazio(f'Poeira.{i}'); chapa(f'poeira{i}',[((.11+.022*sin(5*a+i)+.012*sin(3*a+2*i))*cos(a)*1.25,(.11+.022*sin(5*a+i))*sin(a)*.85) for a in [tau*k/26 for k in range(26)]],po,r,0,borda=.008); L.append(r)
    return L
def poeira(L,A,t,f,t0,lado=1,dur=.62):
    for i,o in enumerate(L):
        u=(t-(t0+.05*i))/dur; ve(o,0<=u<1,f)
        if 0<=u<1: na_mao(o,A,f,(lado*(.16+.085*i*(.5+u)+.10*u),.05+.16*u+.035*(i%3)),prof=.03+.01*i,esc=max(.02,sin(pi*u**.6))*(.62+.14*(i%3)),fino=1,ang=40*i+30*u)
def z_do_sono(L,A,t,f,a,b,p=(.36,1.72)):
    for i,r in enumerate(L):
        k=((t-a)/1.15+i/len(L))%1; z=a<t<b; ve(r,z,f)
        if z: na_mao(r,A,f,(p[0]+.16*k+.03*sin(7*k),p[1]+.62*k),ang=-12+18*sin(6*k),prof=.05,esc=(.5+.9*k)*tr(k,(0,0),(.12,1),(.85,1),(1,0)),fino=1)
def brilho_em(o,A,t,f,t0,p,tam=.17):
    """estrela() que acende e some em 0,3 s: aço sacado, ouro tocado"""
    k=tr(t,(t0,0),(t0+.08,1,'sai'),(t0+.30,0)); ve(o,k>.02,f)
    if k>.02: na_mao(o,A,f,p,ang=60*(t-t0),prof=.08,esc=tam*k,fino=1)
def olhos_no_escuro(L,t,f,fim):
    """cada par r tem r['t'] (quando acende) e r['e'] (tamanho)"""
    for i,r in enumerate(L):
        k=tr(t,(r['t'],0),(r['t']+.10,1,'pulo')); z=0<k and t<fim; ve(r,z,f)
        if z: chave(r,'scale',(r['e']*k,1,max(.04,r['e']*k*(1-.95*pisca(t,r['t']+.42+.05*(i%3),dur=.13)))),f)
