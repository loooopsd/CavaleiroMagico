"""papel2d • recortar.py  (Python do sistema)
Para criaturas (dragao, esqueleto): cada peca vem de um poligono sobre a folha, com a cor estendida por baixo das vizinhas.
Gera o mesmo .json do tracar.py, entao montar.py e atuar.py servem para todos."""
import cv2,numpy as np,json,os,sys,runpy
import tracar as T
def estende(tex,vale,alvo):
    """pinta 'alvo' com a cor do pixel valido mais proximo"""
    d,lb=cv2.distanceTransformWithLabels((vale==0).astype('uint8'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.where(vale>0); mp=np.zeros((lb.max()+1,2),int); mp[lb[ys,xs]]=np.c_[ys,xs]; r=(alvo>0)&(vale==0); q=mp[lb[r]]; out=tex.copy(); out[r]=tex[q[:,0],q[:,1]]; return out
def recortar(nome,c,saida):
    im=cv2.imread(c['arquivo']); H,W=im.shape[:2]; T.SUAVE=c.get('suave',1.2); m=T.mascara(im,c.get('tol',70),c.get('tudo',0)); g=im.max(2)
    if c.get('vazados'):
        v=((im.min(2)>250)&(m>0)).astype('uint8'); v[:c['vazados']]=0; n,lb,st,_=cv2.connectedComponentsWithStats(v)
        for k in range(1,n):
            if st[k,4]>70: m[cv2.dilate((lb==k).astype('uint8'),np.ones((3,3),np.uint8))>0]=0
    R=dict(nome=nome,w=W,h=H,pecas=[],membros=[],rosto={},juntas={k:[list(map(float,a)),list(map(float,b))] for k,(a,b) in c['juntas'].items()},hier=c.get('hier',{}))
    tex0=T.sangria(im,m,2,8); texs={}; usado=np.zeros((H,W),'uint8'); pecas={}
    for p in c['pecas']:
        q=np.zeros((H,W),'uint8')
        for P in p['pol']: q|=T.poli(im.shape,P)
        if p.get('resto'): q=m*(1-usado)
        q=q*m
        if p.get('sub'): q=q*(1-usado)
        q=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
        if p.get('maior',True):
            n,lb,st,_=cv2.connectedComponentsWithStats(q); 
            if n>2: q=(lb==1+np.argmax(st[1:,4])).astype('uint8')
        if p.get('area'):
            n,lb,st,_=cv2.connectedComponentsWithStats(q); q=np.isin(lb,[k for k in range(1,n) if st[k,4]>p['area']]).astype('uint8')
        if not p.get('compartilha'): usado|=q
        pecas[p['nome']]=q; t=tex0.copy()
        for E in p.get('estende',[]):
            e=T.poli(im.shape,E); fonte=cv2.erode(q*(g>95).astype('uint8'),np.ones((7,7),np.uint8)) if q.any() else 1-e
            t=estende(t,fonte,e*(1-q)); t=np.where((e*(1-q))[...,None]>0,cv2.GaussianBlur(t,(0,0),3),t); q=np.maximum(q,e)
        for X in p.get('tinta',[]):   # traco de contorno refeito
            cv2.polylines(t,[np.int32(X['pts'])],X.get('fecha',False),tuple(int(v) for v in c['tinta'][::-1]),X.get('esp',8),cv2.LINE_AA)
        for X in p.get('cor',[]): cv2.fillPoly(t,[np.int32(X['pol'])],X['bgr'],cv2.LINE_AA)
        if 'some' in p:
            ap=np.zeros((H,W),'uint8')
            for x,y,X,Y,lim in p['some']: z=np.zeros((H,W),'uint8'); z[y:Y,x:X]=(g[y:Y,x:X]<lim); ap|=cv2.dilate(z,np.ones((7,7),np.uint8))
            t=cv2.inpaint(t,ap,9,cv2.INPAINT_TELEA)
        texs[p['nome']]=t; R['pecas'].append(dict(nome=p['nome'],osso=p['osso'],z=p['z'],tex=p['nome'].replace('.','_').replace(' ','_').lower(),lacos=T.contornos(q,erode=p.get('erode',.4)),grade=p.get('grade',0),deforma=p.get('deforma',{})))
    f=c['rosto']
    for L in 'DE':
        R['rosto']['olho.'+L]=list(f['olho'][L]); bx=f['sobrancelha'][L]; sb=(g[bx[1]:bx[3],bx[0]:bx[2]]<f.get('lim_sobr',80)).astype('uint8'); n,l2,s2,_=cv2.connectedComponentsWithStats(sb); q=(l2==1+np.argmax(s2[1:,4])).astype('uint8')
        cs,_=cv2.findContours(cv2.copyMakeBorder(q,2,2,2,2,cv2.BORDER_CONSTANT),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cc=max(cs,key=cv2.contourArea)[:,0,:]+[bx[0]-2,bx[1]-2]
        pts=T.reamostra(cc,40); pts=np.array([np.mean([pts[(i+j)%40] for j in(-1,0,0,1)],axis=0) for i in range(40)]); R['rosto']['sobrancelha.'+L]=dict(pts=pts.round(2).tolist(),cor=list(c['tinta']))
    if 'boca' in f: R['rosto']['boca']=T.linha_boca(g,f['boca']) if not isinstance(f['boca'][0],(list,tuple)) else [list(p) for p in f['boca']]; R['rosto']['boca_r']=f['boca_r']
    for k in('formas','presas','extra'): 
        if k in f: R['rosto'][k]=f[k]
    ys=np.where(m.any(1))[0]; R.update(elipse=c['elipse'],chao=float(c.get('chao',ys.max())),topo=float(ys.min()),altura=c['altura'],cx=float(c['cx']),inicial=c.get('inicial',{}),tinta_rgb=[float(v) for v in c['tinta']])
    for n,t in texs.items(): cv2.imwrite(os.path.join(saida,f"{nome}_{n.replace('.','_').replace(' ','_').lower()}.png"),t)
    json.dump(R,open(os.path.join(saida,nome+'.json'),'w'))
    cam=sorted(R['pecas'],key=lambda p:p['z']); cv=np.full((H,W,3),(120,170,120),'uint8'); ex=np.full((int(H*1.25),int(W*1.5),3),(120,170,120),'uint8'); cen=np.array([c['cx'],H*.55])
    for p in cam:
        t=texs[p['nome']]; mm=np.zeros((H,W),'uint8')
        for gr in p['lacos']: cv2.fillPoly(mm,[np.int32(np.array(l)*16) for l in gr],255,cv2.LINE_AA,4)
        a=mm[...,None]/255.; cv=(t*a+cv*(1-a)).astype('uint8'); yy,xx=np.where(mm>0); ce=np.array([xx.mean(),yy.mean()]); off=(ce-cen)*.34+[W*.25,H*.12]; M=np.float32([[1,0,off[0]],[0,1,off[1]]]); S=(ex.shape[1],ex.shape[0])
        a=cv2.warpAffine(mm,M,S)[...,None]/255.; tt=cv2.warpAffine(t,M,S); ex=(tt*a+ex*(1-a)).astype('uint8')
    for k,(a,b) in R['juntas'].items(): cv2.line(cv,tuple(int(v) for v in a),tuple(int(v) for v in b),(255,120,0),2,cv2.LINE_AA); cv2.circle(cv,tuple(int(v) for v in a),5,(0,0,255),-1)
    h=ex.shape[0]; pad=lambda i:cv2.copyMakeBorder(i,0,h-H,0,0,cv2.BORDER_CONSTANT,value=(120,170,120)); cv2.imwrite(os.path.join(saida,nome+'_previa.png'),np.hstack([pad(im),pad(cv),ex])); print(nome,'ok',[(p['nome'],len(p['lacos'])) for p in R['pecas']])
if __name__=='__main__':
    cfg=runpy.run_path(sys.argv[1])
    for n in sys.argv[2:] or list(cfg['CRIATURAS']): recortar(n,cfg['CRIATURAS'][n],cfg['SAIDA'])
