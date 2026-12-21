"""Medidas lidas nas folhas do Flow (pixels da referencia, 832x1248). D = esquerda da imagem."""
REF='D:/medieval/biblioteca/personagens/elenco_2d/ref/'
SAIDA='D:/medieval/biblioteca/personagens/elenco_2d/trabalho/'
def esp(p,cx=416): return [(2*cx-x,y) for x,y in p]
v=[(300,468),(250,476),(165,600),(165,700),(262,702),(271,648),(278,600),(290,552),(302,520),(316,486)]
f=[(314,476),(268,484),(185,600),(190,655),(238,676),(292,676),(292,630),(300,580),(308,540),(320,500)]
t=[(320,472),(288,478),(176,600),(176,655),(222,682),(271,684),(274,640),(284,610),(300,570),(312,520)]
c=[(324,468),(280,464),(210,530),(210,602),(268,628),(283,613),(291,575),(305,535),(323,500),(334,482)]
P_=[(322,484),(278,498),(268,560),(276,614),(332,614),(354,599),(365,596),(369,560),(365,520),(352,495)]
PERSONAGENS={
 'vendedor':dict(altura=1.80,cabeca=(415.5,322,170,168),cintura=780,pescoco=(318,514),faixa_braco=(660,880),faixa_perna=1040,
   braco=dict(D=dict(ombro=(284,538),manga=v),E=dict(ombro=(548,538),manga=esp(v))),
   rosto=dict(olho=dict(D=(346.5,336.5,16.5,29.5),E=(482.5,336.5,16.5,29.5)),sobrancelha=dict(D=(292,248,386,292),E=(444,276,538,312)),boca=(380,392,480,430),apaga=[(428,286,446,314)])),
 'ferreiro':dict(altura=1.82,cabeca=(415,340,160,150),cintura=740,pescoco=(322,512),faixa_braco=(650,850),faixa_perna=990,
   braco=dict(D=dict(ombro=(300,536),manga=f),E=dict(ombro=(532,536),manga=esp(f))),
   rosto=dict(olho=dict(D=(350.5,346,15.5,27.5),E=(479,346,15.5,27.5)),sobrancelha=dict(D=(302,282,384,322),E=(448,282,530,322)),boca=(388,424,446,438))),
 'taverneiro':dict(altura=1.86,cabeca=(414,304,176,178),cintura=770,pescoco=(318,514),faixa_braco=(640,870),faixa_perna=1000,
   braco=dict(D=dict(ombro=(298,536),manga=t),E=dict(ombro=(532,536),manga=esp(t,415))),
   rosto=dict(olho=dict(D=(343,320,17,30),E=(483.5,320,17,30)),sobrancelha=dict(D=(288,248,380,292),E=(446,248,538,292)),boca=(386,405,442,424),bigode=(290,346,540,412),apaga=[(380,268,396,292),(434,268,448,292)])),
 'velha':dict(altura=1.60,cabeca=(415.5,340,148,154),cintura=700,pescoco=(345,487),faixa_braco=(650,810),faixa_perna=1010,abre=11,manga_atras=True,z_manga=3,z_braco=2.8,corte=.62,
   fio=3,sangria=1,erode_cab=.35,
   braco=dict(D=dict(ombro=(298,562),cor_manga=((281,636),25),manga=[(250,621),(262,622),(280,628),(300,632),(309,634),(309,645),(303,660),(299,674),(255,674),(238,640)]),
              E=dict(ombro=(533,562),cor_manga=((551,636),25),manga=[(583,621),(570,622),(552,628),(532,632),(523,634),(524,645),(529,660),(533,674),(577,674),(594,640)])),
   rosto=dict(olho=dict(D=(357,360,13.5,23),E=(474.5,360,13.5,23)),sobrancelha=dict(D=(318,304,380,332),E=(448,304,514,332)),lim_sobr=175,boca=(394,434,438,446),apaga_olho=dict(D=(330,345,378,384),E=(454,345,502,384)),apaga=[(440,304,450,324),(376,304,386,322)]),inicial={'Tedio':.75}),
 'cozinheira':dict(altura=1.68,cabeca=(416.5,345,146,143),cintura=670,pescoco=(345,487),faixa_braco=(600,800),faixa_perna=1040,abre=11,
   braco=dict(D=dict(ombro=(302,528),manga=c),E=dict(ombro=(530,528),manga=esp(c))),
   rosto=dict(olho=dict(D=(357,349,14,24.5),E=(474,349,14,24.5)),sobrancelha=dict(D=(318,280,378,310),E=(454,280,512,310)),boca=(382,404,450,430))),
 # ---- folhas geradas pelo GPT em 18/12 (elenco04), mesmas imagens
 'princesa':dict(pasta='D:/medieval/biblioteca/personagens/elenco04/',altura=1.86,tol=70,cabeca=(427,365,142,142),cintura=655,pescoco=(375,480),faixa_braco=(590,790),faixa_perna=1040,abre=11,corte=.40,tampa=26,tampa_m=12,ombro_r=90,
   braco=dict(D=dict(ombro=(348,540),manga=P_),E=dict(ombro=(506,540),manga=esp(P_,427))),
   rosto=dict(olho=dict(D=(367.5,380,14,24.5),E=(481,380,14,24.5)),apaga_olho=dict(D=(336,350,386,408),E=(463,350,513,408)),sobrancelha=dict(D=(316,314,404,354),E=(446,314,530,354)),boca=(400,426,478,456),boca_r=3.6,cilios=[(40,15,2.7),(13,15,2.7)]),inicial={}),
}
