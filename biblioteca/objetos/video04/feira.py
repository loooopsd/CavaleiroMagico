grupo('04 • Alaúde')
perfil=[(0,.055),(.045,.115),(.13,.175),(.21,.184),(.30,.155),(.39,.097),(.455,.031)]
casco=torno('Caixa de ressonância',(0,0,0),perfil,madeira)
casco.scale.y=.68
tampo=forma('Tampo de cedro',[(x,z) for z,x in perfil]+[(-x,z) for z,x in reversed(perfil)],-.077,material('Cedro','CC9359'),.009)
oval('Roseta',0,.266,.054,.054,-.084,tinta,.004)
for j in range(8):
    a=j*tau/8
    fio('Renda da roseta',[(.040*cos(a),-.092,.266+.040*sin(a)),(.019*cos(a+.8),-.092,.266+.019*sin(a+.8)),(.04*cos(a+1.57),-.092,.266+.04*sin(a+1.57))],.0027,pano)
caixa('Braço',(0,-.061,.60),(.066,.056,.36),madeira,.008)
caixa('Espelho',(0,-.092,.60),(.069,.013,.34),tinta,.003)
caixa('Cavalete',(0,-.091,.121),(.137,.026,.023),madeira,.004)
peg=caixa('Cravelhal',(0,-.042,.824),(.081,.048,.145),madeira,.009);peg.rotation_euler.x=-.28
for i in range(6):
    x=(i-2.5)*.009
    corda=fio('Corda '+str(i+1),[(x*1.6,-.109,.121),(x*1.24,-.110,.435),(x,-.106,.775)],.0015,ouro)
    corda['vibracao']=0.
    bp=corda.data.splines[0].bezier_points[1]
    d=bp.driver_add('co',0).driver
    v=d.variables.new();v.name='a';v.targets[0].id=corda;v.targets[0].data_path='["vibracao"]'
    d.expression=f'{x*1.24}+a*.004*sin(frame*2.3)'
    bola('Cravelha',((1 if i%2 else -1)*.053,-.037,.78+i//2*.041),(.019,.012,.012),ouro)
for i in range(9):caixa('Traste',(0,-.101,.456+i*.036),(.063,.006,.003),ouro)
grupo('04 • Coroa')
perfil=[(0,.147),(.01,.163),(.025,.158),(.055,.157),(.066,.163),(.076,.159),(.076,.147),(.014,.143)]
torno('Aro cinzelado',(0,0,0),perfil,ouro,72)
v=[];f=[]
for i in range(64):
    a=i*tau/64
    alt=.080+.091*(max(0,cos(8*a))**1.4)
    for r,z in [(.158,.067),(.158+.023*(alt-.067)/.09,alt),(.15+.023*(alt-.067)/.09,alt),(.15,.067)]:
        v.append((r*cos(a),r*sin(a),z))
for i in range(64):
    for k in range(4):f.append((4*i+k,4*((i+1)%64)+k,4*((i+1)%64)+(k+1)%4,4*i+(k+1)%4))
bisel(malha('Pontas florais',v,f,ouro),.003)
for i in range(8):
    a=i*tau/8
    bola('Pérola',(.181*cos(a),.181*sin(a),.172),(.015,)*3,ouro)
    bola('Granada',(.16*cos(a),.16*sin(a),.048),(.018,.018,.022),material('Granada','B82D4E',.13,.31))
grupo('04 • Bolsa e vinte moedas')
torno('Bolsa de veludo',(0,0,0),[(0,.075),(.024,.11),(.078,.119),(.145,.071),(.163,.054),(.186,.076),(.197,.071),(.18,.052)],vinho)
anel('Cordão',0,0,.158,.062,.006,ouro)
for i in range(20):
    x=.145+(i%5)*.058+(i//5%2)*.014;y=-.11+i//5*.061
    torno('Moeda '+str(i+1),(x,y,0),[(0,.026),(.002,.029),(.009,.029),(.011,.026)],ouro,24)
    anel('Cunho',x,y,.011,.019,.0017,cobre)
grupo('04 • Buquê')
flor_src=cena_torre.objects['Flor']
def ramo(completo):
    for j in range(13):
        a=j*2.4
        r=.115*math.sqrt(j/12)
        x=r*cos(a);y=r*sin(a);z=.40+.055*cos(j*1.64)
        fio('Talo',[(0,0,.014),(x*.41,y*.41,.25),(x,y,z)],.005,folha)
        if j%3==0:
            ob=objeto('Folhas PH',flor_src.data,(x*.48,y*.48,.2))
            ob.scale=(.12,)*3;ob.rotation_euler.z=a
    torno('Papel do buquê',(0,0,.025),[(0,.017),(.02,.026),(.17,.049),(.25,.12),(.254,.115)],pano)
    anel('Laço',0,0,.18,.047,.009,vinho)
    if completo:flores(0,0,.118,1.02)
ramo(True)
grupo('04 • Buquê comido')
ramo(False)
grupo('04 • Banca de flores')
for x in [-.86,.86]:
    for y in [-.40,.40]:
        caixa('Pé da banca',(x,y,.48),(.085,.085,.96),madeira,.009)
    caixa('Pilar do toldo',(x,.39,1.35),(.075,.075,2.7),madeira,.01)
    haste=caixa('Suporte inclinado',(x,0,2.42),(.064,1.24,.062),madeira,.007);haste.rotation_euler.x=.31
for i in range(7):caixa('Tábua do balcão',(0,-.46+i*.15,.95),(1.95,.147,.079),madeira,.009)
for i in range(5):caixa('Frente do balcão',(0,-.44,.46+i*.095),(1.87,.065,.089),madeira,.009)
for i in range(15):
    x=(i-7)*.145
    for j in range(2):
        y=[-.16,.43][j];z=[2.38,2.57][j]
        t=caixa('Lona listrada',(x,y,z),(.147,.66,.024),lilas if i%2 else pano,.008);t.rotation_euler.x=.31
    caixa('Sanefa',(x,-.479,2.201),(.146,.032,.17),lilas if i%2 else pano,.011)
    bola('Recorte da sanefa',(x,-.48,2.124),(.073,.017,.053),lilas if i%2 else pano)
for j,(x,y,z,esc) in enumerate([(-.64,0,.995,1.18),(-.10,.18,.995,1.4),(.52,.02,.995,1.22),(-.99,-.51,0,1.54),(.99,-.51,0,1.22)]):
    vaso=inst('Arranjo na feira',colecoes['04 • Vaso'],(x,y,z),j*1.72,esc)
inst('Buquê à venda',colecoes['04 • Buquê'],(.12,-.30,.998),.4,.85)
grupo('04 • Formiga')
for y,r in [(-.016,.009),(0,.007),(.017,.012)]:
    bola('Segmento',(0,y,.013),(r,r*1.25,r),tinta)
for i in range(3):
    for side in [-1,1]:
        y=-.008+i*.007
        fio('Perna',[(0,y,.013),(side*.014,y+.004,.017),(side*.022,y+.008,.002)],.0017,tinta)
for side in [-1,1]:fio('Antena',[(side*.004,-.021,.015),(side*.009,-.028,.023),(side*.014,-.036,.024)],.0015,tinta)
grupo('04 • Trilha de formigas')
for i in range(22):inst('Operária',colecoes['04 • Formiga'],(i*.046,.047*sin(i*.43),0),-pi/2+.24*cos(i*.43),.57+.10*(i%3))
grupo('04 • Respingo')
m=D.materials['Lama molhada'].copy();m.name='Barro • gotas densas'
b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
b.inputs['Alpha'].default_value=.96;b.inputs['Transmission Weight'].default_value=.12
for j in range(26):
    a=tau*j/26
    r=.29+.27*rng.random();z=.12+.36*rng.random()
    o=bola('Gota de lama',(r*cos(a),r*sin(a),z),(.03,.027,.08),m)
    o.rotation_euler=Vector((cos(a)*.6,sin(a)*.6,1)).to_track_quat('Z','Y').to_euler()
v=[];f=[]
for i in range(96):
    a=i*tau/96
    for r,z in [( .25,.012),(.46,.064),(.53+.05*sin(5*a),.115+.17*max(0,cos(9*a))**3)]:
        v.append((r*cos(a),r*sin(a),z))
    for k in range(2):f.append((3*i+k,3*((i+1)%96)+k,3*((i+1)%96)+k+1,3*i+k+1))
malha('Coroa de impacto',v,f,m,liso=True)
grupo('04 • Três espadas')
for j,(largo,comprido) in enumerate([(.048,.86),(.063,.75),(.038,1.0)]):
    x=(j-1)*.23
    blade=malha('Lâmina '+str(j+1),[(x-largo,0,.19),(x,-.016,.19),(x+largo,0,.19),(x,.016,.19),(x-largo*.73,0,comprido),(x,-.012,comprido),(x+largo*.73,0,comprido),(x,.012,comprido),(x,0,comprido+.14)],[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]+[(4+i,4+(i+1)%4,8) for i in range(4)],material('Aço polido','B5CAD9',.22,.91))
    torno('Empunhadura',(x,0,0),[(0,.034),(.03,.027),(.17,.024),(.19,.038)],madeira,16)
    caixa('Guarda',(x,0,.19),(.194,.036,.035),ouro,.012)
    bola('Pomo',(x,0,0),(.038,.034,.037),ouro)
