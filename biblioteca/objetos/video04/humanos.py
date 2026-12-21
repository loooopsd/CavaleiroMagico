def ponto(p,y):
    return (p.x,y,p.z)
def corpo_humano(esqueleto=False):
    rig=bone_rig('Esqueleto • controles' if esqueleto else 'Princesa • controles',ossos_base)
    rig['origem']='HEROI_base / Heroi_na_Vila_v03.blend • pivôs do corpo e curvas da cabeça'
    for key,(a,b,parent) in ossos_base.items():
        if key.split('.')[0] not in ['braco','antebraco','mao','coxa','canela','pe']:continue
        y=-.095 if key.startswith(('braco','antebraco','mao')) else .05
        pts=[ponto(a,y),ponto((a+b)/2,y-.002),ponto(b,y)]
        raio=.024 if key.startswith(('mao','pe')) else .016
        partes(rig,key,fio,'Osso delineado' if esqueleto else 'Membro',pts,raio+.007,tinta)
        if esqueleto:
            partes(rig,key,fio,'Diáfise',[(x,y-.013,z) for x,y,z in pts],raio*.74,osso)
            for p in [a,b]:partes(rig,key,oval,'Junta',p.x,p.z,raio*1.14,raio*1.1,y-.022,osso,.004)
        if key.startswith('mao'):
            partes(rig,key,oval,'Mão',b.x,b.z,.034,.029,y-.023,osso if esqueleto else branco,.007)
        if key.startswith('pe'):
            partes(rig,key,oval,'Sapato' if not esqueleto else 'Pé',b.x*.85,.035,.083,.031,y-.008,osso if esqueleto else vinho,.006)
    data,m=cabeca_base['Cabeça • porcelana']
    off=.16 if esqueleto else .12
    for idx,(nome,cor) in enumerate([('Cabeça • silhueta • tinta',tinta),('Cabeça • porcelana',osso if esqueleto else branco)]):
        data,m=cabeca_base[nome];cu=data.copy();cu.materials.clear();cu.materials.append(cor)
        # Transposer les points et les poignées du dessin original dans le plan XZ.
        for sp in cu.splines:
            for bp in sp.bezier_points:
                coords=[m@vec-origem for vec in (bp.co.copy(),bp.handle_left.copy(),bp.handle_right.copy())]
                bp.handle_left_type=bp.handle_right_type='FREE'
                bp.co,bp.handle_left,bp.handle_right=[(v.x,v.z,0) for v in coords]
        ob=objeto(nome,cu,(0,-off-.01*idx,0));ob.rotation_euler.x=pi/2
        prender(ob,rig,'cabeca')
    return rig
def chave_curva(ob,nome,fn):
    if not ob.data.shape_keys:ob.shape_key_add(name='Neutro')
    k=ob.shape_key_add(name=nome)
    for pt in k.data:
        for attr in ['co','handle_left','handle_right']:
            if hasattr(pt,attr):setattr(pt,attr,fn(getattr(pt,attr).copy()))
    k.value=0
    return k
grupo('04 • Princesa')
prin=corpo_humano()
def princesa(bone,func,*args):return partes(prin,bone,func,*args)
princesa('quadril',forma,'Saia em sino',[(-.123,.76),(-.30,.61),(-.433,.30),(-.426,.22),(-.22,.165),(.09,.16),(.421,.216),(.44,.28),(.30,.61),(.129,.76)],-.036,lilas,.015)
princesa('quadril',forma,'Painel de seda',[(-.11,.73),(-.19,.55),(-.32,.29),(-.11,.247),(.15,.25),(.33,.291),(.18,.56),(.11,.73)],-.046,rosa,.006)
for side in [-1,1]:
    princesa('quadril',fio,'Fio de ouro',[(side*.108,-.061,.71),(side*.17,-.061,.52),(side*.31,-.061,.30)],.005,ouro)
princesa('torax',forma,'Corpete',[(-.156,1.058),(-.194,.973),(-.123,.80),(0,.712),(.13,.81),(.167,1.011),(.12,1.074),(0,1.036)],-.078,vinho,.012)
princesa('torax',forma,'Peitilho',[(-.10,1.021),(0,.985),(.105,1.026),(.076,.86),(0,.756),(-.079,.86)],-.091,lilas,.004)
for side,key in [(-1,'braco.E'),(1,'braco.D')]:
    princesa(key,oval,'Manga bufante',side*.19,1.011,.095,.111,-.108,rosa,.01)
    princesa(key,fio,'Punho dourado',[(side*.146,-.119,.935),(side*.205,-.122,.90),(side*.252,-.119,.926)],.008,ouro)
princesa('cabeca',oval,'Coque',-.11,1.745,.158,.149,-.11,cabelo,.014)
princesa('cabeca',forma,'Franja',[(-.274,1.44),(-.275,1.58),(-.207,1.69),(-.085,1.727),(.033,1.694),(.168,1.688),(.263,1.591),(.274,1.523),(.18,1.549),(.058,1.616),(-.01,1.636),(-.13,1.543)],-.16,cabelo,.01)
for pts in [[(-.245,1.55),(-.16,1.62),(-.055,1.687)],[(-.222,1.754),(-.14,1.838),(-.043,1.846)],[(.094,1.636),(.173,1.607),(.236,1.566)]]:
    princesa('cabeca',fio,'Mecha acobreada',[(x,-.175,z) for x,z in pts],.006,cobre)
princesa('cabeca',forma,'Tiara',[(-.127,1.69),(-.155,1.774),(-.083,1.737),(-.044,1.816),(-.002,1.745),(.057,1.785),(.047,1.705)],-.186,ouro,.006,False)
princesa('cabeca',oval,'Joia da tiara',-.048,1.747,.019,.028,-.195,rosa,.003)
for side in [-1,1]:
    x=.127*side
    olho=princesa('cabeca',oval,'Olho da princesa',x,1.416,.022,.027,-.165,tinta,0)
    chave_curva(olho,'Piscar',lambda p:Vector((p.x,1.416+(p.y-1.416)*.09,p.z)))
    chave_curva(olho,'Olhar de lado',lambda p:Vector((p.x+.025,p.y,p.z)))
    sobr=princesa('cabeca',forma,'Sobrancelha',[(x-.047,1.482),(x+.045,1.479),(x+.039,1.465),(x-.049,1.469)],-.165,cabelo,.002,False)
    chave_curva(sobr,'Tédio',lambda p:Vector((p.x,p.y-.015,p.z)))
boca=princesa('cabeca',oval,'Boca da princesa',.041,1.292,.029,.005,-.171,tinta,0)
chave_curva(boca,'Bocejo',lambda p:Vector((.041+(p.x-.041)*.85,1.281+(p.y-1.292)*9,p.z)))
chave_curva(boca,'Sorriso',lambda p:Vector((p.x,p.y+(abs(p.x-.041)/.029)**2*.015,p.z)))
grupo('04 • Esqueleto')
esq=corpo_humano(True)
def cran(bone,func,*args):return partes(esq,bone,func,*args)
cran('quadril',forma,'Bacia',[(-.158,.605),(-.114,.491),(-.047,.498),(0,.47),(.10,.49),(.155,.61),(.072,.629),(0,.585),(-.082,.63)],-.065,osso,.014)
cran('torax',fio,'Coluna',[(0,0,.56),(0,0,.83),(0,0,1.17)],.025,osso)
for j in range(4):
    z=.80+j*.067;w=.105+j*.021
    for side in [-1,1]:
        pts=[(0,-.068,z+.026),(side*w*.61,-.072,z+.047),(side*w,-.058,z+.027),(side*w*.56,-.09,z-.018),(side*.023,-.094,z-.029)]
        cran('torax',fio,'Contorno da costela',pts,.023,tinta)
        cran('torax',fio,'Costela',[(x,y-.018,z) for x,y,z in pts],.017,osso)
for side in [-1,1]:
    cran('cabeca',oval,'Órbita',side*.115,1.42,.082,.079,-.196,tinta,.006)
    cran('cabeca',oval,'Luz na órbita',side*.115+.014,1.431,.017,.021,-.203,laranja,0)
    cran('cabeca',forma,'Sobrancelha óssea',[(side*.034,1.482),(side*.178,1.522),(side*.184,1.507),(side*.046,1.457)],-.212,osso,.006,False)
cran('cabeca',forma,'Cavidade nasal',[(-.031,1.32),(0,1.366),(.033,1.32)],-.197,tinta,0,False)
for j in range(5):
    cran('cabeca',oval,'Dente',-.112+j*.055,1.195+.025*abs(j-2),.035,.049,-.191,osso,.005)
cran('cabeca',forma,'Elmo de ferro antigo',[(-.305,1.524),(-.278,1.704),(-.171,1.814),(-.016,1.85),(.156,1.814),(.264,1.7),(.291,1.534),(.17,1.565),(0,1.58),(-.177,1.565)],-.214,cobre,.014)
cran('cabeca',fio,'Nervura do elmo',[(0,-.23,1.84),(-.039,-.23,1.72),(-.036,-.23,1.59)],.012,ouro)
for side in [-1,1]:
    cran('cabeca',forma,'Guarda lateral',[(side*.24,1.56),(side*.294,1.57),(side*.321,1.301),(side*.257,1.273)],-.222,cobre,.009,False)
    cran('cabeca',oval,'Rebite',side*.25,1.569,.015,.015,-.238,ouro,0)
