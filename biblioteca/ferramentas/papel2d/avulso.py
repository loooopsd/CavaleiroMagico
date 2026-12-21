"""papel2d • avulso.py  (Python do sistema)
Objeto de papel de uma peca so (cavalo de pau, placa, bicho de pano) a partir de uma folha do Flow em fundo liso.
Uso: python avulso.py <imagem> <nome> <altura em metros> <px da pega> <py da pega> <pasta de saida>
Gera <nome>.png e <nome>.json; montar.avulso() cria o objeto com a origem na pega e a frente para -Y."""
import cv2,numpy as np,json,sys,os
import tracar as T
def avulso(arq,nome,altura,px,py,saida,tol=22):
    im=cv2.imread(arq); m=T.mascara(im,tol); fr=(m==0).astype('uint8')
    # vaos internos com a cor do fundo (entre redea e pescoco)
    lab=cv2.cvtColor(cv2.GaussianBlur(im,(5,5),0),cv2.COLOR_BGR2LAB).astype(int); d=np.abs(lab-np.median(lab[:12].reshape(-1,3),0)).sum(2); n,lb,st,_=cv2.connectedComponentsWithStats(((d<12)&(m>0)).astype('uint8'),connectivity=4)
    for k in range(1,n):
        if st[k,4]>240: m[cv2.dilate((lb==k).astype('uint8'),np.ones((3,3),np.uint8))>0]=0
    tex=T.sangria(im,m,3); ys=np.where(m.any(1))[0]; esc=altura/(ys.max()-ys.min()); H,W=im.shape[:2]; cv2.imwrite(os.path.join(saida,nome+'.png'),tex)
    json.dump(dict(nome=nome,w=W,h=H,esc=esc,pega=[px,py],lacos=T.contornos(m,erode=.6)),open(os.path.join(saida,nome+'.json'),'w')); print(nome,'escala',round(esc*1000,3),'mm/px | vaos',n-1)
if __name__=='__main__': avulso(sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),sys.argv[6])
