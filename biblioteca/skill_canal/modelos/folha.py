import sys,glob,cv2,numpy as np
o,col,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); F=sys.argv[4:]; I=[]
for p in F:
    im=cv2.imread(p); h=int(im.shape[0]*w/im.shape[1]); im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA); cv2.putText(im,p[-8:-4],(4,18),0,.55,(0,255,255),2); I.append(im)
while len(I)%col: I.append(np.zeros_like(I[0]))
cv2.imwrite(o,np.vstack([np.hstack(I[i:i+col]) for i in range(0,len(I),col)]),[1,88])
