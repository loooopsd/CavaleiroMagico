for side,x in [('D',131),('E',231)]:
 part('olho.'+side,'cabeca',box(x-9,205,x+9,237),True,9)
part('Sobrancelha.D','cabeca',box(92,181,155,205),True,9)
part('Sobrancelha.E','cabeca',box(195,175,273,205),True,9)
part('Boca','cabeca',box(158,257,264,294),True,9)
part('Cabeca e chifres','cabeca',[(0,0),(400,0),(400,306),(249,336),(211,340),(159,338),(0,305)],False,7)
for side,F in [('D',lambda p:p),('E',lambda p:[(400-x,y) for x,y in p])]:
 part('Asa.'+side,'asa.'+side,F([(0,300),(151,340),(149,353),(119,386),(110,394),(90,417),(77,450),(0,450)]),False,1)
 part('Garras.'+side,'mao.'+side,F(box(77,433,121,466)),False,6)
 part('Pata.'+side,'braco.'+side,F([(67,425),(133,366),(151,357),(123,424),(121,449),(69,450)]),False,5)
 part('Perna.'+side,'coxa.'+side,F([(120,466),(145,485),(181,505),(184,545),(120,547)]),False,3)
part('Cauda','capa',[(276,454),(380,455),(380,550),(265,550),(261,516)],False,1)
part('Barriga','torax',depth=4)
