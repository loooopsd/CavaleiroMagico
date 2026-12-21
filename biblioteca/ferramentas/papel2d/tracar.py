"""papel2d • tracar.py  (Python do sistema, cv2)
Transforma uma folha do Google Flow (personagem de frente, pose em A, fundo liso) em pecas 2D de papel:
silhueta suavizada em subpixel, textura da propria referencia, membros vetoriais e rosto vetorial com expressoes.
Uso: python tracar.py <config.py> nome1 nome2 ...
Saida por personagem em trabalho/: <nome>.json, <nome>_cabeca.png, <nome>_corpo.png, <nome>_orig.png, <nome>_previa.png
Coordenadas em pixels da referencia. D = lado direito do personagem (esquerda da imagem)."""
import cv2,numpy as np,json,sys,os,runpy
INK=(22,20,33)  # BGR da tinta #211416

def mascara(im,tol=22,tudo=0):
    lab=cv2.cvtColor(cv2.GaussianBlur(im,(5,5),0),cv2.COLOR_BGR2LAB).astype(int)
    bordas=np.concatenate([lab[:20].reshape(-1,3),lab[-20:].reshape(-1,3),lab[:,:20].reshape(-1,3),lab[:,-20:].reshape(-1,3)])
    d=np.abs(lab-np.median(bordas,0)).sum(2)
    n,lb=cv2.connectedComponents((d<tol).astype('uint8'),connectivity=4)
    b=set(np.unique(np.concatenate([lb[0],lb[-1],lb[:,0],lb[:,-1]])))-{0}
    m=1-np.isin(lb,list(b)).astype('uint8')
    n,lb,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
    if tudo: return np.isin(lb,[k for k in range(1,n) if st[k,4]>tudo]).astype('uint8')
    return (lb==1+np.argmax(st[1:,4])).astype('uint8')

def poli(shape,pts):
    m=np.zeros(shape[:2],'uint8'); cv2.fillPoly(m,[np.int32(np.round(pts))],1); return m

SUAVE=.85
def contornos(m,eps=.3,minarea=14,erode=.9):
    """mascara 0/1 -> laços suaves em subpixel (externos e furos)"""
    k=4; pad=6
    g=cv2.copyMakeBorder(m*255,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=0)
    g=cv2.resize(g,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)
    g=cv2.GaussianBlur(g,(0,0),k*SUAVE)
    dist=cv2.distanceTransform((g>127).astype('uint8'),cv2.DIST_L2,5)
    b=(dist>erode*k).astype('uint8')
    cs,h=cv2.findContours(b,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    out=[]
    if h is None: return out
    ext=[i for i in range(len(cs)) if h[0][i][3]<0 and cv2.contourArea(cs[i])>minarea*k*k]
    for i in ext:
        laco=[cs[i]]; j=h[0][i][2]
        while j>=0:
            if cv2.contourArea(cs[j])>minarea*k*k: laco.append(cs[j])
            j=h[0][j][0]
        grupo=[]
        for c in laco:
            p=cv2.approxPolyDP(c,eps*k,True)[:,0,:].astype(float)
            if len(p)>=3: grupo.append((((p+.5)/k)-pad).round(3).tolist())
        if grupo: out.append(grupo)
    return out

def sangria(im,m,dentro=3,fora=10):
    """leva a cor de dentro para fora da borda, some a franja clara do fundo"""
    e=cv2.erode(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*dentro+1,2*dentro+1)))
    d,lb=cv2.distanceTransformWithLabels(1-e,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.where(e>0); mapa=np.zeros((lb.max()+1,2),int); mapa[lb[ys,xs]]=np.c_[ys,xs]
    r=(e==0)&(d<dentro+fora); out=im.copy(); q=mapa[lb[r]]; out[r]=im[q[:,0],q[:,1]]
    return out

def elipse_cabeca(im,c,lim=95):
    """ajusta a elipse na borda interna do contorno do rosto, lado de baixo"""
    cx,cy,rx,ry=c; g=im.max(2); pts=[]
    for a in np.radians(np.arange(8,173,1.5)):
        dx,dy=np.cos(a),np.sin(a)
        for r in np.arange(.80,1.12,.002):
            x,y=cx+dx*rx*r,cy+dy*ry*r
            if g[int(round(y)),int(round(x))]<lim: pts.append((x,y)); break
    pts=np.float32(pts); e=cv2.fitEllipse(pts)
    for _ in range(3):
        (ex,ey),(A,B),an=e; t=np.radians(an); p=pts-[ex,ey]
        u=(p[:,0]*np.cos(t)+p[:,1]*np.sin(t))/(A/2); v=(-p[:,0]*np.sin(t)+p[:,1]*np.cos(t))/(B/2)
        ok=np.abs(np.hypot(u,v)-1)<.02
        if ok.sum()>20: e=cv2.fitEllipse(pts[ok])
    return e

def reamostra(p,n):
    p=np.asarray(p,float); q=np.vstack([p,p[:1]]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
    t=np.linspace(0,s[-1],n,endpoint=False)
    return np.c_[np.interp(t,s,q[:,0]),np.interp(t,s,q[:,1])]

def linha_boca(g,caixa,n=17,esp=(4.2,1.4)):
    x,y,X,Y=caixa; s=(g[y:Y,x:X]<110)
    cols=[i for i in range(X-x) if s[:,i].any()]
    xs=np.array(cols)+x; ys=np.array([np.where(s[:,i])[0].mean() for i in cols])+y
    t=np.linspace(0,1,n); px=np.interp(t,np.linspace(0,1,len(xs)),xs); py=np.interp(px,xs,ys)
    py=np.convolve(np.r_[py[0],py,py[-1]],[.25,.5,.25],'valid')
    return np.c_[px,py].round(2).tolist()

def tracar(nome,c,ref,saida):
    im=cv2.imread(os.path.join(ref,c.get('arquivo',nome+'.jpg'))); H,W=im.shape[:2]
    m=mascara(im,c.get('tol',22))
    if c.get('apagar_fundo'):
        for p in c['apagar_fundo']: m*=1-poli(im.shape,p)
    g=im.max(2); orig=sangria(im,m,3)
    g0=g
    R=dict(nome=nome,w=W,h=H,pecas=[],membros=[],rosto={},juntas={})
    # ---------- cabeca
    (ex,ey),(A,B),an=c['elipse'] if 'elipse' in c else elipse_cabeca(im,c['cabeca'],c.get('lim_elipse',95))   # 'elipse' fixa: barba, capuz ou rosto escuro
    ms=[]
    for a_ in np.radians(np.r_[np.arange(-4,30,2),np.arange(150,185,2)]):
        dx,dy=np.cos(a_),np.sin(a_); r=.86*A/2; ini=None
        while r<A/2*1.3:
            x,y=int(round(ex+dx*r)),int(round(ey+dy*r*B/A))
            if not m[y,x]: break
            if ini is None and g0[y,x]<95: ini=r
            r+=.25
        if ini: ms.append(r-ini)
    tinta=c.get('tinta') or float(np.median(ms))-.8; print('   contorno da cabeca',round(tinta,1),'px')
    el=np.zeros((H,W),'uint8'); cv2.ellipse(el,((ex,ey),(A+2*tinta,B+2*tinta),an),1,-1)
    R['elipse']=[ex,ey,A/2+tinta,B/2+tinta,an]
    acima=np.zeros((H,W),'uint8'); acima[:int(ey+c.get('corte',.45)*B/2)]=1
    cab=m*np.maximum(acima,el)
    if 'so_cabeca' in c:
        for pg in (c['so_cabeca'] if isinstance(c['so_cabeca'][0][0],(tuple,list)) else [c['so_cabeca']]): cab=np.maximum(cab,m*poli(im.shape,pg))
    fora=np.zeros((H,W),'uint8')
    for p in c.get('nao_cabeca',[]): cab*=1-poli(im.shape,p)
    # ---------- membros escuros
    escuro=((g<c.get('lim_tinta',72))&(m>0)).astype('uint8')
    ab=cv2.morphologyEx(escuro,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(c.get('abre',13),)*2))
    ab*=1-cab
    n,lb,st,ce=cv2.connectedComponentsWithStats(ab,connectivity=8)
    J=R['juntas']; corpo=m*(1-cab); tirar=np.zeros((H,W),'uint8')
    for L in 'DE':
        s=-1 if L=='D' else 1
        # braco: componente mais externo entre ombro e meio
        cfg=c['braco'][L]; S=np.array(cfg['ombro'],float)
        ks=[k for k in range(1,n) if st[k,4]>900 and c['faixa_braco'][0]<ce[k][1]<c['faixa_braco'][1] and s*(ce[k][0]-ex)>0]
        k=max(ks,key=lambda k:s*(ce[k][0]-ex)); a=(lb==k).astype('uint8')
        ys,xs=np.where(a>0); topo=ys.min(); T=np.array([xs[ys<topo+14].mean(),topo+4])
        # eixo: do topo para a mao; largura por distancia
        dt=cv2.distanceTransform(a,cv2.DIST_L2,5); rb=np.median([dt[y].max() for y in range(topo+14,topo+60)])
        yp=next(y for y in range(topo+40,ys.max()) if dt[y].max()>rb*1.28)-2
        xp=np.argmax(dt[yp]); P=np.array([xp,yp],float); d=(P-T)/np.hypot(*(P-T))
        E=T+d*cfg.get('cotovelo',10)
        mao=a.copy(); yy,xx=np.mgrid[:H,:W]; mao[((xx-P[0])*d[0]+(yy-P[1])*d[1])<-2]=0
        R['pecas'].append(dict(nome='Mao.'+L,osso='mao.'+L,z=12,tex='orig',lacos=contornos(mao,erode=.2)))
        ym,xm=np.where(mao>0); pm=np.c_[xm,ym]; alc=((pm-P)@d).max(); Mf=P+d*alc*.62
        R['membros']+= [dict(nome='Braco.'+L,osso='braco.'+L,a=S.tolist(),b=E.tolist(),r=float(rb),z=c.get('z_braco',5)),
                        dict(nome='Antebraco.'+L,osso='antebraco.'+L,a=E.tolist(),b=P.tolist(),r=float(rb),z=11)]
        J['braco.'+L]=[S.tolist(),E.tolist()]; J['antebraco.'+L]=[E.tolist(),P.tolist()]; J['mao.'+L]=[P.tolist(),Mf.tolist()]
        tirar|=cv2.dilate(a,np.ones((5,5),np.uint8)); 
        # perna
        ks=[k for k in range(1,n) if st[k,4]>900 and ce[k][1]>c['faixa_perna'] and s*(ce[k][0]-ex)>0]
        k=max(ks,key=lambda k:st[k,4]); a=(lb==k).astype('uint8'); ys,xs=np.where(a>0); topo=ys.min()
        dt=cv2.distanceTransform(a,cv2.DIST_L2,5); rp=np.median([dt[y].max() for y in range(topo+14,topo+70)])
        larg=[np.ptp(np.where(a[y])[0])+1 for y in range(topo+14,topo+70)]; lm=np.median(larg)
        yt=next(y for y in range(topo+50,ys.max()) if np.ptp(np.where(a[y])[0])+1>lm*1.5)
        Tq=np.array([np.where(a[topo+20])[0].mean(),topo+20]); Q=np.array([np.where(a[yt-6])[0].mean(),yt-4.]); d=(Q-Tq)/np.hypot(*(Q-Tq))
        comp=c.get('perna',270); Hp=Q-d*comp; K=Q-d*comp*.48
        pe=a.copy(); pe[:yt-4]=0
        yb,xb=np.where(pe>0); ponta=np.array([xb.min() if s<0 else xb.max(),ys.max()-8],float)
        R['pecas'].append(dict(nome='Sapato.'+L,osso='pe.'+L,z=2.5,tex='orig',lacos=contornos(pe,erode=.2)))
        R['membros']+=[dict(nome='Coxa.'+L,osso='coxa.'+L,a=Hp.tolist(),b=K.tolist(),r=float(rp),z=2),
                       dict(nome='Canela.'+L,osso='canela.'+L,a=K.tolist(),b=Q.tolist(),r=float(rp),z=2)]
        J['coxa.'+L]=[Hp.tolist(),K.tolist()]; J['canela.'+L]=[K.tolist(),Q.tolist()]; J['pe.'+L]=[Q.tolist(),ponta.tolist()]
        R['chao']=max(R.get('chao',0),float(ys.max()))
        tirar|=cv2.dilate(a,np.ones((5,5),np.uint8))
    tirar_membros=tirar*(1-cab)
    corpo[(tirar_membros>0)&(escuro>0)]=0
    corpo=cv2.morphologyEx(corpo,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    # ---------- mangas
    tex_corpo=orig.copy(); sem_manga=corpo.copy(); apaga=np.zeros((H,W),'uint8'); bordas=[]
    for L in 'DE':
        if 'manga' not in c['braco'][L]: continue
        pg=c['braco'][L]['manga']; mp=poli(im.shape,pg); S=c['braco'][L]['ombro']
        man=corpo*mp; tampa=np.zeros((H,W),'uint8'); cv2.circle(tampa,tuple(int(v) for v in S),c.get('tampa_m',17),1,-1)
        yy0,xx0=np.mgrid[:H,:W]; ex_=np.array(J['braco.'+L][1])-np.array(S); ex_=ex_/np.hypot(*ex_)
        proj=(xx0-S[0])*ex_[0]+(yy0-S[1])*ex_[1]; perto=(np.hypot(xx0-S[0],yy0-S[1])<c.get('ombro_r',46))
        lado_braco=((proj>0)|perto).astype('uint8')
        if not c.get('manga_atras'): man=man*lado_braco
        manga=np.maximum(man,corpo*tampa) if not c.get('manga_atras') else man
        if c.get('manga_atras'):
            ext=np.zeros((H,W),'uint8'); cm=c['braco'][L]['cor_manga']; a0=tuple(int(v) for v in S); b0=tuple(int(v) for v in cm[0]); rr=cm[1]
            e1=ext.copy(); cv2.line(e1,a0,b0,1,2*rr); e2=ext.copy(); cv2.line(e2,a0,b0,1,2*rr-14)
            orig[(e1>0)&(man==0)]=INK; px=np.median(im[(man>0)&(g>c.get('lim_tinta',72)+12)],0); orig[(e2>0)&(man==0)]=px; manga=np.maximum(man,e1)
        manga=cv2.morphologyEx(manga,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
        R['pecas'].append(dict(nome='Manga.'+L,osso='braco.'+L,z=c.get('z_manga',7),tex='orig',lacos=contornos(manga)))
        fica=np.zeros((H,W),'uint8'); cv2.circle(fica,tuple(int(v) for v in S),c.get('tampa',34)-2,1,-1)
        if c.get('manga_atras'): rem=man*(1-fica)
        else:
            fundo_m=cv2.dilate((corpo*(1-mp)).astype('uint8'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))
            rem=man*(1-fica)*(1-fundo_m)
            # fio de tinta na borda interna da manga, abaixo do ombro
            yy,xx=np.mgrid[:H,:W]; bd=cv2.dilate((corpo*(1-mp)).astype('uint8'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
            orig[(man>0)&(bd>0)&(yy>S[1]+c.get('tampa',34)*.9)]=INK
        sem_manga[rem>0]=0; apaga|=rem
    # tronco ganha contorno de tinta onde a manga saiu
    sem_manga=cv2.morphologyEx(sem_manga,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    viz=cv2.dilate(apaga,np.ones((13,13),np.uint8))*sem_manga
    dentro=cv2.distanceTransform(sem_manga,cv2.DIST_L2,5)
    # ---------- pintura por baixo da cabeca (pescoco e gola)
    faixa=np.zeros((H,W),'uint8'); faixa[int(ey+B/2*.62):]=1
    sob=el*faixa
    if c.get('manga_atras') is None or True:
        furo=cab.copy(); furo[:int(ey)]=1; 
        y0=int(ey+B/2*.5); fd=cv2.dilate(furo,np.ones((9,9),np.uint8)); fd[:y0+1]=0; sub=tex_corpo.copy(); sub[m==0]=0
        nd=((m==0)|(fd>0)); dd,lab2=cv2.distanceTransformWithLabels(nd.astype('uint8'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        ys,xs=np.where(~nd&(np.arange(H)[:,None]>ey+B/2*.8)); ok=np.zeros(lab2.max()+1,bool)
        # puxa verticalmente o primeiro pixel do corpo abaixo da borda da cabeca
        for x in range(W):
            col=np.where(fd[:,x]>0)[0]
            if len(col)==0: continue
            yb=min(col.max()+2,H-1); tex_corpo[col,x]=tex_corpo[yb,x]
        tex_corpo=np.where(fd[...,None]>0,cv2.GaussianBlur(tex_corpo,(1,9),0),tex_corpo)
        lim=np.zeros((H,W),'uint8'); x0,x1=c['pescoco']; lim[:, x0:x1]=1
        sem_manga=np.maximum(sem_manga,sob*lim)
    if viz.any():
        tex_corpo[(viz>0)&(dentro<c.get('fio',8))]=INK
    nn,l4,s4,_=cv2.connectedComponentsWithStats(sem_manga,connectivity=8)   # some com ilhas de tinta soltas
    for k_ in range(1,nn):
        if s4[k_,4]<c.get('ilha',260): sem_manga[l4==k_]=0
    # roupa continuada por baixo de barba ou capuz comprido: a cor do tecido vizinho e puxada para dentro do poligono
    for pg in c.get('sob',[]):
        alvo=poli(im.shape,pg); tinta_=cv2.dilate((tex_corpo.max(2)<95).astype('uint8'),np.ones((9,9),np.uint8))
        vale=cv2.erode(sem_manga,np.ones((5,5),np.uint8))*(1-tinta_)*(1-alvo)*(1-cv2.dilate(cab,np.ones((7,7),np.uint8)))
        dd,l3=cv2.distanceTransformWithLabels((vale==0).astype('uint8'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(vale>0); mp3=np.zeros((l3.max()+1,2),int); mp3[l3[ys,xs]]=np.c_[ys,xs]
        r=(alvo>0)&((sem_manga==0)|(cv2.dilate(cab,np.ones((9,9),np.uint8))>0)); q3=mp3[l3[r]]; t3=tex_corpo.copy(); t3[r]=tex_corpo[q3[:,0],q3[:,1]]
        tex_corpo=np.where(r[...,None],cv2.GaussianBlur(t3,(0,0),7),t3); sem_manga=np.maximum(sem_manga,alvo)
    R['pecas'].append(dict(nome='Corpo',osso='torax',z=c.get('z_corpo',4),tex='corpo',lacos=contornos(sem_manga)))
    # ---------- rosto: tira as feicoes da textura
    f=c['rosto']; ap=np.zeros((H,W),'uint8'); gg=g.copy()
    def some(caixa,lim=205,d=5):
        x,y,X,Y=caixa; q=np.zeros((H,W),'uint8'); q[y:Y,x:X]=(im[y:Y,x:X].min(2)<lim) if 'lim_some' not in c else (g[y:Y,x:X]<c['lim_some']); ap[:]=np.maximum(ap,cv2.dilate(q,np.ones((d,d),np.uint8))*poli(im.shape,[(x-3,y-3),(X+3,y-3),(X+3,Y+3),(x-3,Y+3)]))
    for L in 'DE':
        ox,oy,orx,ory=f['olho'][L]; bx=f['sobrancelha'][L]
        if isinstance(bx[0],(tuple,list)):   # sobrancelha dada por pontos (encosta no olho ou no capuz)
            cc=np.int32(np.round(reamostra(bx,90))); q=poli(im.shape,bx); q=q*(g<c.get('lim_tinta',72)).astype('uint8') if (q*(g<c.get('lim_tinta',72))).any() else q; bx=(0,0,W,H)
        else:
            sb=(g[bx[1]:bx[3],bx[0]:bx[2]]<f.get('lim_sobr',110)).astype('uint8')
            nn,l2,s2,_=cv2.connectedComponentsWithStats(sb,connectivity=8); q=(l2==1+np.argmax(s2[1:,4])).astype('uint8')
            cs,_=cv2.findContours(cv2.copyMakeBorder(q,2,2,2,2,cv2.BORDER_CONSTANT),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cc=max(cs,key=cv2.contourArea)[:,0,:]+[bx[0]-2,bx[1]-2]
        pts=reamostra(cc,36); pts=np.array([np.mean([pts[(i+j)%36] for j in(-1,0,0,1)],axis=0) for i in range(36)])
        cor=im[bx[1]:bx[3],bx[0]:bx[2]][q>0].mean(0)
        R['rosto']['sobrancelha.'+L]=dict(pts=pts.round(2).tolist(),cor=[float(v) for v in cor[::-1]])
        if f.get('sobr_miolo'):   # sobrancelha clara com contorno: guarda tambem o miolo
            e_=f['sobr_miolo']; mi=poli(im.shape,pts); mi=cv2.erode(cv2.resize(mi,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(8*e_)+1,)*2))
            cs,_=cv2.findContours(mi,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); p2=reamostra((max(cs,key=cv2.contourArea)[:,0,:]+.5)/4,36); R['rosto']['sobrancelha.'+L]['miolo']=p2.round(2).tolist(); R['rosto']['sobrancelha.'+L]['cor_miolo']=list(f.get('cor_miolo',(244,243,240)))
        R['rosto']['olho.'+L]=[ox,oy,orx,ory]
        qq=np.zeros((H,W),'uint8'); cv2.drawContours(qq,[cc.reshape(-1,1,2)],-1,1,-1); ap|=cv2.dilate(qq,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(c.get('borra_sobr',13),)*2)); some(f['apaga_olho'][L] if 'apaga_olho' in f else (int(ox-orx-9),int(oy-ory-9),int(ox+orx+9),int(oy+ory+9)),225)
    if isinstance(f['boca'][0],(tuple,list)):   # boca dada por pontos (dente ou barba junto da linha)
        P_=np.array(f['boca'],float); s_=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))]; t_=np.linspace(0,s_[-1],17); f['boca_pts']=np.c_[np.interp(t_,s_,P_[:,0]),np.interp(t_,s_,P_[:,1])].round(2).tolist()
        cv2.polylines(ap,[np.int32(P_)],False,1,f.get('boca_apaga',17))
    R['rosto']['boca']=f['boca_pts'] if 'boca_pts' in f else linha_boca(g,f['boca']); R['rosto']['boca_r']=f.get('boca_r',4.); R['rosto'].update({k:f[k] for k in('cilios',) if k in f}); 'boca_pts' in f or some(f['boca'],225)
    for q in f.get('apaga',[]): some(q,235)
    tex_cab=sangria(im,m,c['sangria']) if 'sangria' in c else orig.copy()
    if 'bigode' in f:
        x,y,X,Y=f['bigode']; q=np.zeros((H,W),'uint8'); q[y:Y,x:X]=((im[y:Y,x:X].max(2)<f.get('lim_bigode',190))).astype('uint8')
        q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); nn,l2,s2,_=cv2.connectedComponentsWithStats(q); q=(l2==1+np.argmax(s2[1:,4])).astype('uint8')
        cs,_=cv2.findContours(q,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); q=np.zeros_like(q); cv2.drawContours(q,cs,-1,1,-1)
        R['pecas'].append(dict(nome='Bigode',osso='cabeca',z=15.5,tex='orig',lacos=contornos(q,erode=.4)))
        ap|=cv2.dilate(q,np.ones((15,15),np.uint8)); tex_orig_bg=sangria(orig,q,1,6); orig=np.where(cv2.dilate(q,np.ones((13,13),np.uint8))[...,None]>0,tex_orig_bg,orig)
    if 'ap_dentro' in c: ap*=poli(im.shape,c['ap_dentro'])
    tex_cab=cv2.inpaint(tex_cab,ap,7,cv2.INPAINT_TELEA)
    if 'redesenha' in c:   # sobrancelha que cruzava o capuz: refaz pele, faixa de sombra e contorno
        rd=c['redesenha']; dn=poli(im.shape,c['ap_dentro'])*cv2.dilate(ap,np.ones((7,7),np.uint8)); b_=tex_cab.copy(); b_[:]=rd['pele']
        for pts_,cor_,esp_ in rd['dentro']: cv2.polylines(b_,[np.int32(np.array(pts_)*16)],False,cor_,esp_,cv2.LINE_AA,4)
        w_=cv2.GaussianBlur(dn.astype(float),(0,0),1.2)[...,None]*poli(im.shape,c['ap_dentro'])[...,None]; tex_cab=(tex_cab*(1-w_)+b_*w_).astype('uint8')
        for pts_,cor_,esp_ in rd['tinta']: cv2.polylines(tex_cab,[np.int32(np.array(pts_)*16)],False,cor_,esp_,cv2.LINE_AA,4)
    if 'lim_some' in c:   # pele colorida: alisa o remendo e devolve o grao do papel
        bl=cv2.GaussianBlur(tex_cab,(0,0),9); w=cv2.GaussianBlur(cv2.dilate(ap,np.ones((5,5),np.uint8)).astype(float),(0,0),2)[...,None]; gr=np.random.default_rng(3).normal(0,1.6,(H,W,1)); tex_cab=np.clip(tex_cab*(1-w)+(bl+gr)*w,0,255).astype('uint8')
    R['pecas'].append(dict(nome='Cabeca',osso='cabeca',z=9,tex='cabeca',lacos=contornos(cab,erode=c.get('erode_cab',.9))))
    q=R['elipse']; pesc=[ex,ey+q[3]*.93]
    J['torax']=[[ex,c['cintura']],pesc]; J['quadril']=[[ex,c['cintura']+60],[ex,c['cintura']]]; J['cabeca']=[pesc,[ex,ey-q[3]]]
    J['raiz']=[[ex,R['chao']],[ex,R['chao']-90]]; J['capa']=[[ex,pesc[1]+20],[ex,R['chao']-120]]
    R['altura']=c['altura']; R['topo']=float(np.where(m.any(1))[0].min()); R['cx']=float(c.get('cx',ex)); R['inicial']=c.get('inicial',{})
    R['tinta_rgb']=[float(v) for v in c.get('tinta_rgb',im[(ab>0)].mean(0)[::-1] if ab.any() else INK[::-1])]
    for t,a in [('orig',orig),('corpo',tex_corpo),('cabeca',tex_cab)]: cv2.imwrite(os.path.join(saida,f'{nome}_{t}.png'),a)
    json.dump(R,open(os.path.join(saida,nome+'.json'),'w'))
    previa(R,dict(orig=orig,corpo=tex_corpo,cabeca=tex_cab),os.path.join(saida,nome+'_previa.png'),im)
    print(nome,'ok | pecas',[(p['nome'],sum(len(l) for gr in p['lacos'] for l in gr)) for p in R['pecas']],'| r braco/perna',[round(x['r'],1) for x in R['membros'][:4]])

def previa(R,tex,arq,im):
    """recompoe na pose de origem e tambem explode as pecas, para conferir o recorte"""
    H,W=R['h'],R['w']; cv=np.full((H,W,3),(120,170,120),'uint8')
    cam=sorted([('p',p['z'],p) for p in R['pecas']]+[('m',q['z'],q) for q in R['membros']],key=lambda t:t[1]); ink=tuple(R['tinta_rgb'][::-1])
    def desenha(cv,alvo,off=(0,0)):
        for t,z,p in cam:
            if not alvo(p['nome']): continue
            if t=='m':
                cv2.line(cv,tuple(int(v+o) for v,o in zip(p['a'],off)),tuple(int(v+o) for v,o in zip(p['b'],off)),ink,int(round(2*p['r'])),cv2.LINE_AA)
            else:
                mm=np.zeros((H,W),'uint8')
                for gr in p['lacos']: cv2.fillPoly(mm,[np.int32(np.array(l)*16) for l in gr],255,cv2.LINE_AA,4)
                M=np.float32([[1,0,off[0]],[0,1,off[1]]]); mm=cv2.warpAffine(mm,M,(W,H))[...,None]/255.; tt=cv2.warpAffine(tex[p['tex']],M,(W,H))
                cv[:]=(tt*mm+cv*(1-mm)).astype('uint8')
    desenha(cv,lambda n:True)
    for L in 'DE':
        o=R['rosto']['olho.'+L]; cv2.ellipse(cv,((o[0],o[1]),(2*o[2],2*o[3]),0),ink,-1,cv2.LINE_AA)
        cv2.fillPoly(cv,[np.int32(np.array(R['rosto']['sobrancelha.'+L]['pts'])*16)],tuple(R['rosto']['sobrancelha.'+L]['cor'][::-1]),cv2.LINE_AA,4)
    cv2.polylines(cv,[np.int32(np.array(R['rosto']['boca'])*16)],False,ink,int(2*R['rosto']['boca_r']),cv2.LINE_AA,4)
    for k,(a,b) in R['juntas'].items(): pass
    ex=np.full((H,W,3),(120,170,120),'uint8')
    desenha(ex,lambda n:n=='Corpo',(0,60)); desenha(ex,lambda n:n in('Cabeca','Bigode'),(0,-60) if R['topo']>70 else (0,0))
    desenha(ex,lambda n:n=='Manga.D' or n=='Mao.D',(-60,0)); desenha(ex,lambda n:n=='Manga.E' or n=='Mao.E',(60,0)); desenha(ex,lambda n:n.startswith('Sapato'),(0,70))
    for k,(a,b) in R['juntas'].items():
        if k in('raiz','capa'): continue
        cv2.line(cv,tuple(int(v) for v in a),tuple(int(v) for v in b),(255,120,0),2,cv2.LINE_AA); cv2.circle(cv,tuple(int(v) for v in a),5,(0,0,255),-1)
    cv2.imwrite(arq,np.hstack([im,cv,ex]))

if __name__=='__main__':
    cfg=runpy.run_path(sys.argv[1]); C=cfg['PERSONAGENS']
    nomes=sys.argv[2:] or list(C)
    for n in nomes: tracar(n,C[n],C[n].get('pasta',cfg['REF']),cfg['SAIDA'])
