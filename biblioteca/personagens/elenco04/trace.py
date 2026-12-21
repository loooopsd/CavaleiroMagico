import cv2 as v,numpy as np,json,sys
name=sys.argv[1]
im=v.imread(name+'.jpg')
h,w=im.shape[:2];scale=np.array([w/400,h/600])
bg=(im.min(2)>205).astype('uint8')
v.floodFill(bg,None,(0,0),2)
mask=(bg!=2).astype('uint8')
full=mask.copy();layers=[]
def poly(points):
 m=np.zeros_like(mask);v.fillPoly(m,[np.int32(np.array(points)*scale)],1);return m
def part(label,bone,points=None,feature=False,depth=0):
 m=mask.copy() if points is None else mask*poly(points)
 if feature:
  m*=np.uint8(im.max(2)<125)
  m=v.dilate(m,np.ones((3,3),np.uint8))
 if not feature: m=v.dilate(m,np.ones((4,4),np.uint8))*full if points is not None else m
 contours,_=v.findContours(m,v.RETR_LIST,v.CHAIN_APPROX_SIMPLE)
 loops=[(v.approxPolyDP(c,.65,True)[:,0,:]/scale).round(3).tolist() for c in contours if abs(v.contourArea(c))>7]
 if name!="princesa":
  loops=[]
  for y,row in enumerate(m):
   for x,x2 in np.where(np.diff(np.r_[0,row,0]))[0].reshape(-1,2):
    loops.append((np.array([[x,y],[x2,y],[x2,y+1],[x,y+1]])/scale).round(4).tolist())
 if loops:layers.append([label,bone,depth,loops])
 if feature:im[m>0]=(152,165,83) if name=="dragao" else (246,249,253)
 elif points is not None:mask[poly(points)>0]=0
def box(x,y,X,Y):return [(x,y),(X,y),(X,Y),(x,Y)]
def flip(pts):return [(402-x,y) for x,y in pts]
if name=='princesa':
 for side,x in [('D',146),('E',209)]:
  part('Sobrancelha.'+side,'cabeca',box(x,151,x+43,168),True,9)
  part('Cilios e olho.'+side,'cabeca',box(x+3,168,x+37,196),True,9)
 part('Boca','cabeca',box(185,199,229,220),True,9)
 part('Coroa','cabeca',[(175,61),(201,48),(230,61),(224,89),(201,93),(178,89)],False,8)
 part('Coque','cabeca',[(100,0),(300,0),(300,97),(247,93),(223,88),(179,88),(147,94),(100,100)],False,3)
 part('Rosto e cabelo','cabeca',[(0,0),(400,0),(400,219),(249,231),(232,241),(212,247),(189,247),(167,241),(151,231),(0,219)],False,6)
 for side,F in [('D',lambda p:p),('E',flip)]:
  def limb(k,b,p,d):part(k+'.'+side,b+'.'+side,F(p),False,d)
  limb('Mao','mao',box(45,339,89,378),4)
  limb('Pulso','antebraco',[(30,315),(113,315),(119,326),(91,364),(30,364)],3)
  limb('Braco','braco',[(50,263),(133,263),(156,287),(112,335),(50,340)],2)
  limb('Manga','braco',[(120,225),(176,234),(168,265),(170,293),(122,293)],5)
  limb('Sapato','pe',box(142,537,196,580),2)
  limb('Perna','canela',[(146,487),(195,491),(195,545),(168,542)],1)
 part('Vestido','torax',depth=4)
else:exec(open(name+'.py',encoding='utf-8-sig').read())
edge=v.dilate((1-full),np.ones((3,3),np.uint8));im[edge>0]=(28,25,40)
v.imwrite(name+'_cor.png',im)
json.dump(layers,open(name+'.json','w'))
print([l[0] for l in layers])




