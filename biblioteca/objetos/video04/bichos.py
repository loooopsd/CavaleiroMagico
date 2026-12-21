def ossos(lista):
    return {nome:((x,0,z),(xx,0,zz),pai) for nome,x,z,xx,zz,pai in lista}
grupo('04 • Filhote')
drag=bone_rig('Filhote • controles',ossos([
    ('raiz',0,0,0,.10,None),('tronco',0,.16,0,.46,'raiz'),('cabeca',.06,.42,.11,.72,'tronco'),
    ('mandibula',.16,.50,.30,.47,'cabeca'),('cauda',-.11,.20,-.36,.29,'tronco'),
    ('asa.E',-.09,.41,-.35,.48,'tronco'),('asa.D',.09,.41,.28,.49,'tronco'),
    ('pata.E',-.082,.17,-.12,.035,'tronco'),('pata.D',.12,.17,.17,.035,'tronco'),
    ('braco.E',-.068,.395,-.055,.285,'tronco'),('braco.D',.117,.39,.216,.30,'tronco')]))
def dr(bone,func,*args):return partes(drag,bone,func,*args)
dr('cauda',forma,'Cauda', [(-.075,.16),(-.22,.134),(-.33,.158),(-.433,.285),(-.473,.432),(-.392,.37),(-.317,.317),(-.25,.32),(-.117,.303)],.041,teal,.009)
for i in range(3):
    x=-.323+i*.061
    dr('cauda',forma,'Espinho',[(x,.30),(x-.023,.364),(x+.039,.311)],.05,jade,.005,False)
for side,key,y in [(1,'asa.D',.048),(-1,'asa.E',.025)]:
    pts=[(side*.08,.363),(side*.174,.515),(side*.318,.569),(side*.406,.543),(side*.39,.52),(side*.36,.426),(side*.31,.45),(side*.256,.378),(side*.198,.406),(side*.146,.342)]
    dr(key,forma,'Membrana coral',pts,y,laranja,.008,False)
    for tip in [(.36,.426),(.256,.378),(.146,.342)]:
        dr(key,fio,'Nervura da asa',[(side*.12,y-.009,.376),(side*.285,y-.009,.526),(side*tip[0],y-.009,tip[1])],.006,teal)
dr('tronco',forma,'Barriga de dragão',[(-.151,.15),(-.174,.26),(-.122,.422),(-.046,.486),(.089,.49),(.158,.387),(.193,.242),(.145,.132),(.032,.095)],0,teal,.013)
dr('tronco',oval,'Peito de damasco',.064,.291,.103,.149,-.017,laranja,.005)
for j in range(4):
    z=.203+j*.051
    dr('tronco',fio,'Placa ventral',[(-.014,-.025,z+.004),(.056,-.026,z-.008),(.138,-.025,z+.004)],.0035,cobre)
for side,key in [(-1,'pata.E'),(1,'pata.D')]:
    dr(key,oval,'Coxa',side*.106,.149,.071,.092,-.023,teal,.008)
    dr(key,oval,'Pata',side*.119+.016,.046,.083,.036,-.027,jade,.008)
    for j in range(2):dr(key,oval,'Unha',side*.12+.036+j*.019,.036,.009,.011,-.039,osso,.002)
for side,key in [(-1,'braco.E'),(1,'braco.D')]:
    dr(key,forma,'Mão de filhote',[(side*.094,.405),(side*.147,.39),(side*.197,.332),(side*.183,.308),(side*.144,.304),(side*.099,.339)],-.04,jade,.007)
for side in [-1,1]:
    dr('cabeca',forma,'Chifre de marfim',[(side*.117,.674),(side*.21,.716),(side*.23,.783),(side*.20,.849),(side*.14,.895),(side*.165,.809),(side*.129,.767),(side*.064,.748)],.011,osso,.009)
    dr('cabeca',fio,'Anel do chifre',[(side*.165,-.005,.747),(side*.189,-.005,.755),(side*.218,-.005,.762)],.004,cabelo)
dr('cabeca',forma,'Cabeça do filhote',[(-.162,.514),(-.209,.602),(-.185,.705),(-.113,.759),(.012,.782),(.147,.752),(.203,.671),(.214,.599),(.307,.573),(.322,.523),(.252,.476),(.101,.464),(-.049,.466)],-.046,teal,.012)
for j in range(3):
    x=-.096+j*.065
    dr('cabeca',forma,'Crista',[(x,.744),(x-.018,.802),(x+.046,.762)],-.042,jade,.003,False)
dr('mandibula',forma,'Maxilar',[(-.006,.505),(.10,.48),(.286,.516),(.316,.492),(.259,.459),(.124,.439),(.029,.45)],-.06,jade,.006)
for x in [.005,.147]:
    dr('cabeca',oval,'Olho de dragão',x,.628,.044,.056,-.067,osso,.007)
    dr('cabeca',oval,'Íris de dragão',x+.015,.627,.019,.034,-.078,tinta,.002)
    dr('cabeca',oval,'Brilho do olho',x+.018,.642,.006,.008,-.082,branco,0)
    dr('cabeca',fio,'Sobrancelha do filhote',[(x-.041,-.085,.68),(x,-.085,.693),(x+.036,-.085,.681)],.009,teal)
dr('cabeca',oval,'Narina',.279,.551,.012,.007,-.065,tinta,0)
dr('mandibula',forma,'Dentinho',[(.197,.49),(.217,.462),(.231,.496)],-.08,osso,.003,False)
grupo('04 • Filhote com flores')
inst('Filhote',colecoes['04 • Filhote'],(0,0,0))
# Um pequeno ramo atravessa o canto da boca.
ram=inst('Flores mordidas',colecoes['04 • Buquê'],(.19,-.09,.482),0,.36)
ram.rotation_euler.y=.96
grupo('04 • Fumaça e chama curta')
fumaca=material('Fumaça lilás','B8A9BA')
for j in range(5):
    o=bola('Sopro',(.045+j*.062,.004,.018+j*j*.008),(.054+j*.008,.039,.049+j*.009),fumaca)
    o.hide_render=False
chama=forma('Labareda',[(0,.005),(.064,.058),(.131,.045),(.227,.099),(.192,.023),(.26,.002),(.166,-.038),(.061,-.028)],-.064,laranja,.003)
grupo('04 • Corvo')
def ave(pombo=False,leve=False):
    esc=material('Plumas ardósia','536476') if not pombo else material('Plumas de pomba','A7A0A2')
    costa=material('Plumas noturnas','293947') if not pombo else material('Gola de pombo','827297')
    luz=material('Bordas de pena','70899D') if not pombo else osso
    pes=material('Patas de pombo','BD7B76') if pombo else tinta
    rig=bone_rig(('Pombo' if pombo else 'Corvo')+' • controles',ossos([
        ('raiz',0,0,0,.06,None),('peito',0,.09,.035,.26,'raiz'),('cabeca',.049,.225,.085,.335,'peito'),
        ('asa',-.014,.217,-.163,.145,'peito'),('pata.E',-.058,.121,-.063,.011,'raiz'),
        ('pata.D',.052,.127,.061,.012,'raiz')]))
    def av(k,fn,*args):return partes(rig,k,fn,*args)
    for x,k in [(-.054,'pata.E'),(.05,'pata.D')]:
        av(k,fio,'Tarso',[(x,-.002,.14),(x-.014,-.005,.068),(x+.004,-.01,.018)],.008,pes)
        for j in [-1,1]:av(k,fio,'Garra',[(x+.004,-.01,.018),(x+j*.034,-.016,.01),(x+j*.051,-.017,.004)],.005,pes)
    av('peito',forma,'Cauda de penas',[(-.086,.184),(-.206,.161),(-.278,.129),(-.287,.109),(-.225,.108),(-.251,.088),(-.145,.096),(-.068,.126)],.018,costa,.006,False)
    av('peito',forma,'Peito',[(-.174,.154),(-.148,.216),(-.043,.26),(.041,.287),(.108,.256),(.133,.186),(.091,.121),(.007,.097),(-.092,.115)],0,esc,.008)
    av('cabeca',oval,'Cabeça da ave',.073,.278,.072,.075,-.012,costa,.007)
    av('cabeca',forma,'Bico',[(.123,.299),(.172,.292),(.22 if not pombo else .185,.264),(.166,.265),(.121,.273)],-.023,pes if pombo else esc,.004,False)
    av('cabeca',oval,'Olho da ave',.109,.305,.012,.013,-.027,tinta,.003)
    av('cabeca',oval,'Luz na pupila',.112,.31,.0038,.004,-.032,branco,0)
    av('asa',forma,'Asa dobrada',[(-.15,.138),(-.176,.129),(-.128,.181),(-.069,.223),(.011,.233),(.037,.204),(-.027,.158),(-.09,.134)],-.034,costa,.006)
    if not leve:
        for j in range(4):
            x=-.128+j*.031
            av('asa',fio,'Barba de pena',[(x,-.044,.148+j*.004),(x+.035,-.044,.172+j*.005),(x+.054,-.044,.189+j*.004)],.0028,luz)
    return rig
corvo=ave()
grupo('04 • Corvo leve')
ave(leve=True)
grupo('04 • Pombo')
pombo=ave(True)
grupo('04 • Bando de treze corvos')
for j in range(13):
    inst('Corvo '+str(j+1),colecoes['04 • Corvo' if j==0 else '04 • Corvo leve'],((j%5-2)*.42,(j//5)*.40,0),-.24+.15*(j%4))
