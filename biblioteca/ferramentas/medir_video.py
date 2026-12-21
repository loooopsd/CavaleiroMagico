import cv2, numpy as np, sys
def medir(p):
    c=cv2.VideoCapture(p); fps=c.get(5); prev=None; hist=None
    L=[];S=[];dark=[];flow=[];cuts=[0.0];n=0
    while True:
        ok,f=c.read()
        if not ok: break
        s=cv2.resize(f,(180,320))
        # ignora faixa da legenda
        m=np.ones((320,180),bool); m[190:250,:]=False
        if n%3==0:
            lab=cv2.cvtColor(s,cv2.COLOR_BGR2LAB); hsv=cv2.cvtColor(s,cv2.COLOR_BGR2HSV)
            l=lab[...,0][m].astype(np.float32)*100/255; L.append(l.mean()); dark.append((l<25).mean()); S.append(hsv[...,1][m].mean()/2.55)
        g=cv2.cvtColor(s,cv2.COLOR_BGR2GRAY)
        h=cv2.calcHist([cv2.cvtColor(s,cv2.COLOR_BGR2HSV)],[0,1,2],None,[8,8,8],[0,180,0,256,0,256]); cv2.normalize(h,h)
        if prev is not None:
            fl=cv2.calcOpticalFlowFarneback(prev,g,None,0.5,3,15,3,5,1.2,0)
            flow.append(np.median(np.linalg.norm(fl,axis=2))/180*fps*100)
            if cv2.compareHist(hist,h,cv2.HISTCMP_CORREL)<0.6 and n/fps-cuts[-1]>0.6: cuts.append(n/fps)
        prev=g;hist=h;n+=1
    dur=n/fps; flow=np.array(flow); d=np.diff(cuts+[dur])
    print(f"{p.split('/')[-1][:30]:30s} dur {dur:5.1f}s | L* {np.mean(L):4.1f} | sat {np.mean(S):4.1f}% | pixels escuros {np.mean(dark)*100:4.1f}% | mov>2%/s {np.mean(flow>2)*100:3.0f}% | mov>10%/s {np.mean(flow>10)*100:3.0f}% | trocas de cena ~{len(cuts)} (media {np.mean(d):.1f}s)")
for p in sys.argv[1:]: medir(p)
