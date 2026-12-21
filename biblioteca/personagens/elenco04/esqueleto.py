for x,y in [(103,364),(298,359)]:
 i,j=np.int32(np.array([x,y])*scale)
 if im[j,i].min()>250:
  white=np.uint8(im.min(2)>249);v.floodFill(white,None,(i,j),2)
  if (white==2).sum()<50000:mask[white==2]=0;full[white==2]=0
for side,F in [('D',lambda p:p),('E',flip)]:
 def limb(k,b,p,d):part(k+'.'+side,b+'.'+side,F(p),False,d)
 part('Sobrancelha.'+side,'cabeca',F(box(132,111,191,136)),True,9)
 part('olho.'+side,'cabeca',F(box(154,136,185,174)),True,9)
 limb('Dedos','mao',box(63,395,131,456),5)
 limb('Radio e ulna','antebraco',box(68,327,128,400),2)
 limb('Umero','braco',[(60,244),(145,244),(159,267),(132,338),(66,338)],4)
 limb('Pe','pe',box(110,553,191,588),4)
 limb('Tibia','canela',box(138,477,189,558),2)
 limb('Femur','coxa',[(126,388),(179,390),(182,413),(185,487),(144,485)],3)
part('Mandibula','cabeca',[(141,194),(166,196),(175,212),(225,212),(237,196),(255,193),(255,236),(141,236)],False,4)
part('Cranio','cabeca',box(90,15,309,237),False,6)
part('Bacia','quadril',box(146,363,258,419),False,3)
part('Costelas e coluna','torax',depth=1)

