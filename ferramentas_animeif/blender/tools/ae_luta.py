"""ae_luta.py: monta a luta de teste (vídeo 03, ação 5) no AFTER EFFECTS a partir do render do Blender.

Gera um .jsx que cria o projeto inteiro (camadas, efeitos nativos, keyframes) e roda no After aberto
(AfterFX.exe -r). Os efeitos seguem os pontos 3D do Blender projetados pela câmera do Blender quadro a quadro
(luta_dados.json), então o fogo, os anéis do Infinito e o brilho dos olhos ficam colados na cena.

Modos:
  D  híbrido: a cena é a sequência PNG renderizada no Blender (visual do canal).
  E  GLB: a cena é o 3D nativo do After (GLB do Gojo, Jogo, parque, vazio + câmera 3D convertida).

Uso: python -I blender/tools/ae_luta.py <D|E> <pasta_luta_ae> [saida.jsx]
"""
import json
import math
import os
import sys

MODO = sys.argv[1]
BASE = sys.argv[2]
JSX = sys.argv[3] if len(sys.argv) > 3 else os.path.join(BASE, f'monta_{MODO}.jsx')
DADOS = json.load(open(os.path.join(BASE, 'D' if MODO == 'D' else 'E', 'luta_dados.json')))
W, H, FPS = DADOS['w'], DADOS['h'], DADOS['fps']
FR = DADOS['frames']
N = len(FR)
DUR = N / FPS
AE = os.path.join(BASE, 'ae').replace('\\', '/')
CENA = f'{MODO}_cena'
FINAL = f'{MODO}_final'


# ------------------------------------------------------------------ projeção (câmera do Blender, sensor 36 mm horizontal)
def proj(fr, p):
    c = fr['cam']
    X, Y, Z, T = c[0], c[1], c[2], c[3]
    d = [p[i] - T[i] for i in range(3)]
    x = sum(d[i] * X[i] for i in range(3))
    y = sum(d[i] * Y[i] for i in range(3))
    z = sum(d[i] * Z[i] for i in range(3))
    if z > -0.02:
        return None
    k = fr['lens'] / 36.0 * W / (-z)
    return (W / 2 + k * x, H / 2 - k * y, k)


def track(nome, off=(0, 0, 0)):
    out = []
    for fr in FR:
        p = [fr[nome][i] + off[i] for i in range(3)]
        out.append(proj(fr, p))
    return out


def fill(seq, default=(-2000, -2000, 1.0)):
    """Quadros sem projeção (atrás da câmera) repetem o último válido."""
    out, last = [], default
    for v in seq:
        last = v if v is not None else last
        out.append(last)
    return out


# ------------------------------------------------------------------ JSX
L = []


def js(s):
    L.append(s)


def arr(v):
    if isinstance(v, (list, tuple)):
        return '[' + ','.join(arr(x) for x in v) + ']'
    if isinstance(v, float):
        return f'{v:.4f}'
    return str(v)


def keys(prop, times, values, hold=False):
    js(f'setK({prop}, {arr([round(t, 4) for t in times])}, {arr(values)}, {"true" if hold else "false"});')


T_ALL = [i / FPS for i in range(N)]

js('''// gerado por blender/tools/ae_luta.py — não editar à mão
app.beginUndoGroup("luta");
function setK(p, ts, vs, hold){ p.setValuesAtTimes(ts, vs);
  if(hold){ for(var i=1;i<=p.numKeys;i++){ p.setInterpolationTypeAtKey(i, KeyframeInterpolationType.HOLD); } } }
function eff(l, mn){ return l.property("ADBE Effect Parade").addProperty(mn); }
function ep(e, i){ return e.property(i); }
function circleShape(cx, cy, r){ var k=0.5523*r; var s=new Shape();
  s.vertices=[[cx,cy-r],[cx+r,cy],[cx,cy+r],[cx-r,cy]];
  s.inTangents=[[-k,0],[0,-k],[k,0],[0,k]]; s.outTangents=[[k,0],[0,k],[-k,0],[0,-k]]; s.closed=true; return s; }
function addMaskEllipse(l, cx, cy, r, feather, inv){ var m=l.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
  m.property("ADBE Mask Shape").setValue(circleShape(cx,cy,r)); m.property("ADBE Mask Feather").setValue([feather,feather]);
  if(inv){ m.inverted=true; } return m; }
function solid(c, rgb, nome, w, h){ return c.layers.addSolid(rgb, nome, w||c.width, h||c.height, 1, c.duration); }
function adj(c, nome){ var l=solid(c,[1,1,1],nome); l.adjustmentLayer=true; return l; }
function onlyFrames(l, t0, t1){ l.inPoint=t0; l.outPoint=t1; }
function shapeLayer(c, nome){ var l=c.layers.addShape(); l.name=nome; return l; }
function grp(l){ return l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group"); }
function gc(g){ return g.property("ADBE Vectors Group"); }
function ellipse(g, w, h){ var e=gc(g).addProperty("ADBE Vector Shape - Ellipse"); e.property("ADBE Vector Ellipse Size").setValue([w,h]); return e; }
function stroke(g, rgb, w){ var s=gc(g).addProperty("ADBE Vector Graphic - Stroke"); s.property("ADBE Vector Stroke Color").setValue(rgb); s.property("ADBE Vector Stroke Width").setValue(w); return s; }
function fillc(g, rgb){ var f=gc(g).addProperty("ADBE Vector Graphic - Fill"); f.property("ADBE Vector Fill Color").setValue(rgb); return f; }
function path(g, verts){ var p=gc(g).addProperty("ADBE Vector Shape - Group"); var s=new Shape(); s.vertices=verts; s.closed=true; p.property("ADBE Vector Shape").setValue(s); return p; }
function repeater(g, n, rot){ var r=gc(g).addProperty("ADBE Vector Filter - Repeater"); r.property("ADBE Vector Repeater Copies").setValue(n);
  r.property("ADBE Vector Repeater Transform").property("ADBE Vector Repeater Rotation").setValue(rot);
  r.property("ADBE Vector Repeater Transform").property("ADBE Vector Repeater Position").setValue([0,0]); return r; }
function imp(path, seq){ var io=new ImportOptions(File(path)); if(seq){ io.sequence=true; io.forceAlphabetical=true; } return app.project.importFile(io); }
''')
js('app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES); app.newProject();')
js('app.project.bitsPerChannel = 8;')
js(f'var cena = app.project.items.addComp("{CENA}", {W}, {H}, 1, {DUR}, {FPS});')
js('cena.bgColor=[0,0,0];')

# ------------------------------------------------------------------ 1) a cena
if MODO == 'D':
    js(f'var seq = imp("{BASE}/D/base_0001.png".replace(/\\\\/g,"/"), true); seq.mainSource.conformFrameRate={FPS};')
    js('var base = cena.layers.add(seq); base.name="BLENDER_render";')
else:
    # ---- E: 3D nativo do After. Conversão Blender (Z para cima, metros) -> After (Y para baixo, px):
    # AE = (X*S, -Z*S, SY*Y*S), S = 512 px/m (medido no import do GLB: âncora do teste = centro * 512).
    S = float(os.environ.get('AE_S', '512'))
    SY = float(os.environ.get('AE_SY', '1'))
    SR = float(os.environ.get('AE_SROLL', '1'))

    def ae(p):
        return [p[0] * S, -p[2] * S, SY * p[1] * S]

    def aev(v):
        return [v[0], -v[2], SY * v[1]]
    E = os.path.join(BASE, 'E').replace('\\', '/')
    js(f'''var c3 = app.project.items.addComp("E_3d", {W}, {H}, 1, {DUR}, {FPS});
try{{ c3.renderer = "ADBE Calder"; }}catch(er){{}}
var ceu = solid(c3, [1,1,1], "CEU"); var rp = eff(ceu, "ADBE Ramp");
rp.property(1).setValue([{W / 2},0]); rp.property(2).setValue([0.31,0.64,0.89]); rp.property(3).setValue([{W / 2},{H}]); rp.property(4).setValue([0.85,0.93,0.97]);
var vzBg = solid(c3, [0.04,0.06,0.19], "FUNDO_VAZIO");
var glbs = {{}};
var nomes = ["parque","gojo","jogo","vazio"];
for(var q=0;q<nomes.length;q++){{ var it = imp("{E}/"+nomes[q]+".glb", false); var gl = c3.layers.add(it); gl.name = "GLB_"+nomes[q];
  gl.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([0,0,0]);
  gl.property("ADBE Transform Group").property("ADBE Position").setValue([0,0,0]); glbs[nomes[q]] = gl; }}
var sol = c3.layers.addLight("SOL", [{W / 2},{H / 2}]); sol.lightType = LightType.PARALLEL;
sol.property("ADBE Transform Group").property("ADBE Position").setValue({arr(ae((3 * 3, -6 * 3, 9 * 3)))});
sol.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([0,0,0]);
sol.property("ADBE Light Options Group").property("ADBE Light Intensity").setValue(95);
try{{ sol.property("ADBE Light Options Group").property("ADBE Light Casts Shadows").setValue(1); }}catch(er){{}}
var amb = c3.layers.addLight("AMBIENTE", [{W / 2},{H / 2}]); amb.lightType = LightType.AMBIENT;
amb.property("ADBE Light Options Group").property("ADBE Light Intensity").setValue(55);
var cam3 = c3.layers.addCamera("CAM_BLENDER", [{W / 2},{H / 2}]);''')
    # medido no After 26.3: modelo com esqueleto perde a POSIÇÃO do nó-raiz (nasce na origem) mas mantém o GIRO
    for nome, p, face in (('gojo', (-2.2, 0, 0), 90), ('jogo', (2.4, 0, 0), -90)):
        ry = float(os.environ.get(f'AE_RY_{nome}', 0))
        js(f'''glbs["{nome}"].property("ADBE Transform Group").property("ADBE Position").setValue({arr(ae(p))});
glbs["{nome}"].property("ADBE Transform Group").property("ADBE Rotate Y").setValue({ry});''')
    vc = ae((-2.2, 0, 1.2))
    js(f'''glbs["vazio"].property("ADBE Transform Group").property("ADBE Anchor Point").setValue({arr(vc)});
glbs["vazio"].property("ADBE Transform Group").property("ADBE Position").setValue({arr(vc)});''')
    vt = [0, 2.72, 2.8, 2.9, 3.0, 3.08]
    vs = [0.1, 0.1, 40, 300, 2000, 9000]
    keys('glbs["vazio"].property("ADBE Transform Group").property("ADBE Scale")', vt, [[v, v, v] for v in vs])
    keys('glbs["parque"].property("ADBE Transform Group").property("ADBE Opacity")', [0, 3.0, 3.02], [100, 100, 0], hold=True)
    keys('ceu.property("ADBE Transform Group").property("ADBE Opacity")', [0, 3.0, 3.02], [100, 100, 0], hold=True)
    cp, cpoi, cz, cr = [], [], [], []
    for fr in FR:
        c = fr['cam']
        X, Y, Z, T = c[0], c[1], c[2], c[3]
        fwd = [-Z[0], -Z[1], -Z[2]]
        pos = ae(T)
        poi = ae([T[i] + fwd[i] * 3.0 for i in range(3)])
        # roll: ângulo entre o "para cima" sem roll e o Y da câmera, em volta da direção de visão
        up0 = [0, 0, 1]
        d = sum(up0[i] * fwd[i] for i in range(3))
        u0 = [up0[i] - d * fwd[i] for i in range(3)]
        n0 = math.sqrt(sum(x * x for x in u0)) or 1
        u0 = [x / n0 for x in u0]
        cr_ = [u0[1] * Y[2] - u0[2] * Y[1], u0[2] * Y[0] - u0[0] * Y[2], u0[0] * Y[1] - u0[1] * Y[0]]
        sinr = sum(cr_[i] * fwd[i] for i in range(3))
        cosr = sum(u0[i] * Y[i] for i in range(3))
        roll = math.degrees(math.atan2(sinr, cosr))
        cp.append(pos)
        cpoi.append(poi)
        cz.append(fr['lens'] / 36.0 * W)
        cr.append(SR * roll)
    keys('cam3.property("ADBE Transform Group").property("ADBE Position")', T_ALL, cp, hold=True)
    keys('cam3.property("ADBE Transform Group").property("ADBE Anchor Point")', T_ALL, cpoi, hold=True)
    keys('cam3.property("ADBE Camera Options Group").property("ADBE Camera Zoom")', T_ALL, cz, hold=True)
    keys('cam3.property("ADBE Transform Group").property("ADBE Rotate Z")', T_ALL, cr, hold=True)
    keys('vzBg.property("ADBE Transform Group").property("ADBE Opacity")', [0, 2.9, 3.02], [0, 0, 100], hold=True)
    js('vzBg.moveAfter(ceu);')
    js('var base = cena.layers.add(c3); base.name="AFTER_3D_glb";')

# ------------------------------------------------------------------ 2) fogo (precomp com Fractal Noise + Turbulent Displace + Tritone + Glow)
js(f'''var fogoC = app.project.items.addComp("FOGO_bola", 320, 320, 1, {DUR}, {FPS});
var fn = solid(fogoC, [0,0,0], "chama");
var e = eff(fn, "ADBE Fractal Noise"); e.property("ADBE Fractal Noise-0002").setValue(4);
e.property("ADBE Fractal Noise-0004").setValue(170); e.property("ADBE Fractal Noise-0005").setValue(10);
e.property("ADBE Fractal Noise-0010").setValue(38); e.property("ADBE Fractal Noise-0015").setValue(5);
e.property("ADBE Fractal Noise-0023").expression = "time*720";
e.property("ADBE Fractal Noise-0013").expression = "[160, 160 + time*-420]";
addMaskEllipse(fn, 160, 165, 92, 70, false);
var td = eff(fn, "ADBE Turbulent Displace"); td.property("ADBE Turbulent Displace-0002").setValue(55);
td.property("ADBE Turbulent Displace-0003").setValue(34); td.property("ADBE Turbulent Displace-0006").expression="time*540";
var tt = eff(fn, "ADBE Tritone"); tt.property("ADBE Tritone-0001").setValue([1,0.97,0.72]);
tt.property("ADBE Tritone-0002").setValue([1,0.45,0.08]); tt.property("ADBE Tritone-0003").setValue([0.45,0.04,0.0]);
var gl = eff(fn, "ADBE Glo2"); gl.property("ADBE Glo2-0002").setValue(45); gl.property("ADBE Glo2-0003").setValue(28);
gl.property("ADBE Glo2-0004").setValue(1.6);
var nucleo = shapeLayer(fogoC, "nucleo"); var gN=grp(nucleo); ellipse(gN, 92, 92); fillc(gN, [1,0.98,0.85]);
nucleo.property("ADBE Transform Group").property("ADBE Position").setValue([160,168]);
var gb = eff(nucleo, "ADBE Gaussian Blur 2"); gb.property(1).setValue(18);
nucleo.blendingMode = BlendingMode.ADD;''')
fogo = track('fogo')
fogo_ok = fill(fogo)
R_FOGO = 0.14
pos_f, scl_f, op_f = [], [], []
for i, fr in enumerate(FR):
    t = fr['t']
    x, y, k = fogo_ok[i]
    base_s = R_FOGO * k / 92.0 * 100
    if t < 0.08:
        g = 0.0
    elif t < 0.42:
        g = 0.25 + 0.75 * ((t - 0.08) / 0.34) ** 1.5           # nasce e cresce na mão
    elif t < 2.2:
        g = 1.0
    else:
        g = 0.0                                                 # o clarão dos Seis Olhos desfaz o fogo
    if fogo[i] is None:
        g = 0.0
    pos_f.append([x, y])
    scl_f.append([base_s * g, base_s * g])
    op_f.append(100 if g > 0 else 0)
js('var fogoL = cena.layers.add(fogoC); fogoL.name="FOGO";')
keys('fogoL.property("ADBE Transform Group").property("ADBE Position")', T_ALL, pos_f)
keys('fogoL.property("ADBE Transform Group").property("ADBE Scale")', T_ALL, scl_f)
keys('fogoL.property("ADBE Transform Group").property("ADBE Opacity")', T_ALL, op_f, hold=True)

# rastro e brasas: CC Particle Systems II seguindo o fogo
js('''var pt = solid(cena, [0,0,0], "BRASAS"); var pe = eff(pt, "CC Particle Systems II");
pe.property("CC Particle Systems II-0002").setValue(0.55);
pe.property("CC Particle Systems II-0010").setValue(0.35); pe.property("CC Particle Systems II-0012").setValue(-0.25);
pe.property("CC Particle Systems II-0018").setValue(5);
pe.property("CC Particle Systems II-0019").setValue(0.22); pe.property("CC Particle Systems II-0020").setValue(0.0);
pe.property("CC Particle Systems II-0025").setValue([1,0.85,0.35]); pe.property("CC Particle Systems II-0026").setValue([0.9,0.15,0.0]);
pt.blendingMode = BlendingMode.ADD;''')
birth = []
for i, fr in enumerate(FR):
    t = fr['t']
    if fogo[i] is None or t < 0.1 or t > 2.2:
        birth.append(0.0)
    elif t < 0.42:
        birth.append(1.2)
    elif t < 0.97:
        birth.append(6.0)                                   # rastro durante o voo
    else:
        birth.append(0.9)
keys('pe.property("CC Particle Systems II-0004")', T_ALL, [p for p in pos_f])
keys('pe.property("CC Particle Systems II-0001")', T_ALL, birth)
keys('pe.property("CC Particle Systems II-0005")', T_ALL, [min(300.0, max(4.0, s[0] * 0.5)) for s in scl_f])
keys('pe.property("CC Particle Systems II-0006")', T_ALL, [min(300.0, max(4.0, s[0] * 0.5)) for s in scl_f])

# ------------------------------------------------------------------ 3) Infinito: anéis + ondulação no ponto onde o fogo parou
T_PARA = 0.95
fim = FR[-1]['fogo']
js('var aneisC = [];')
for n_anel, t0 in enumerate([0.95, 1.17, 1.39, 1.61, 1.83, 2.02]):
    js(f'''var an = shapeLayer(cena, "ANEL_{n_anel}"); var ga = grp(an); ellipse(ga, 100, 100); stroke(ga, [0.48,0.85,1.0], 5);
var ag = eff(an, "ADBE Glo2"); ag.property("ADBE Glo2-0003").setValue(18); ag.property("ADBE Glo2-0004").setValue(1.4);
an.blendingMode = BlendingMode.ADD; onlyFrames(an, {t0 - 0.01:.3f}, {t0 + 0.55:.3f});''')
    ts, ps, ss, rs, os_ = [], [], [], [], []
    for i, fr in enumerate(FR):
        t = fr['t']
        if t < t0 - 0.02 or t > t0 + 0.56:
            continue
        c = [fr['fogo'][0] - 0.12, fr['fogo'][1], fr['fogo'][2]]
        pc = proj(fr, c)
        py = proj(fr, [c[0], c[1] + 0.3, c[2]])
        pz = proj(fr, [c[0], c[1], c[2] + 0.3])
        if not (pc and py and pz):
            continue
        u = min(1.0, max(0.0, (t - t0) / 0.55))
        grow = 0.3 + 1.25 * (1 - (1 - u) ** 2)
        wy = math.hypot(py[0] - pc[0], py[1] - pc[1]) * 2
        wz = math.hypot(pz[0] - pc[0], pz[1] - pc[1]) * 2
        ang = math.degrees(math.atan2(pz[1] - pc[1], pz[0] - pc[0])) + 90
        ts.append(t)
        ps.append([pc[0], pc[1]])
        ss.append([wy * grow, wz * grow])
        rs.append(ang)
        os_.append(100 * (1 - u) ** 1.3)
    if ts:
        tg = 'an.property("ADBE Transform Group")'
        keys(f'{tg}.property("ADBE Position")', ts, ps)
        keys(f'{tg}.property("ADBE Scale")', ts, ss)
        keys(f'{tg}.property("ADBE Rotate Z")', ts, rs)
        keys(f'{tg}.property("ADBE Opacity")', ts, os_)

js('var ond = adj(cena, "ONDULACAO_infinito"); var bg = eff(ond, "ADBE Bulge");')
bc, bh, br = [], [], []
for i, fr in enumerate(FR):
    t = fr['t']
    p = proj(fr, [fr['fogo'][0] - 0.1, fr['fogo'][1], fr['fogo'][2]])
    p = p or (-2000, -2000, 1)
    bc.append([p[0], p[1]])
    on = 1.0 if T_PARA <= t <= 2.2 else 0.0
    bh.append(on * (0.55 * math.sin((t - T_PARA) * 26) + (1.3 * max(0, 1 - (t - T_PARA) / 0.2) if t >= T_PARA else 0)))
    br.append(min(900.0, max(30.0, 0.55 * p[2])))
keys('bg.property("ADBE Bulge-0003")', T_ALL, bc)
keys('bg.property("ADBE Bulge-0004")', T_ALL, bh)
keys('bg.property("ADBE Bulge-0001")', T_ALL, br)
keys('bg.property("ADBE Bulge-0002")', T_ALL, br)

# ------------------------------------------------------------------ 4) Seis Olhos: brilho azul na revelação
js('''var ol = shapeLayer(cena, "BRILHO_seis_olhos"); var go = grp(ol); ellipse(go, 100, 30); fillc(go, [0.45,0.85,1.0]);
var ob = eff(ol, "ADBE Gaussian Blur 2"); ob.property(1).setValue(40); ol.blendingMode = BlendingMode.ADD;''')
olhos = fill(track('olhos_gojo', (0, 0, -0.02)))
op = []
for fr in FR:
    t = fr['t']
    op.append(0 if t < 2.2 or t >= 2.6 else 100 * (0.35 + 0.35 * max(0, 1 - (t - 2.2) / 0.25)))
keys('ol.property("ADBE Transform Group").property("ADBE Position")', T_ALL, [[p[0], p[1]] for p in olhos])
keys('ol.property("ADBE Transform Group").property("ADBE Scale")', T_ALL, [[p[2] * 0.28, p[2] * 0.09] for p in olhos])
keys('ol.property("ADBE Transform Group").property("ADBE Opacity")', T_ALL, op)
js('''var glAdj = adj(cena, "GLOW_ciano"); var gg = eff(glAdj, "ADBE Glo2"); gg.property("ADBE Glo2-0002").setValue(82);
gg.property("ADBE Glo2-0003").setValue(40);''')
keys('gg.property("ADBE Glo2-0004")', [0, 2.19, 2.2, 2.6, 2.62, 2.72, 2.8, 3.08, 3.3, 4.99],
     [0, 0, 0.12, 0.05, 0, 0, 0.6, 0.35, 0.0, 0.0])

# ------------------------------------------------------------------ 5) Domínio: linhas de foco, borrão radial, textos
vz = fill(track('centro_vazio'))
js('''var lf = shapeLayer(cena, "LINHAS_foco");
var seeds=[[0,1.0],[2.1,1.25],[3.7,0.85]];
for(var q=0;q<3;q++){ var g=grp(lf); path(g, [[-4,-280*seeds[q][1]],[4,-280*seeds[q][1]],[0,-1500]]); fillc(g,[0,0,0]);
  var r=repeater(g, 40, 9); g.property("ADBE Vector Transform Group").property("ADBE Vector Rotation").setValue(seeds[q][0]*3); }
lf.property("ADBE Transform Group").property("ADBE Rotate Z").expression = "Math.floor(time*30)*17";''')
lf_op = []
for fr in FR:
    t = fr['t']
    on = (0.95 <= t < 1.12) or (2.72 <= t < 2.95)
    lf_op.append(85 if on else 0)
keys('lf.property("ADBE Transform Group").property("ADBE Opacity")', T_ALL, lf_op, hold=True)
lfp = []
for i, fr in enumerate(FR):
    t = fr['t']
    if t < 2:
        p = fogo_ok[i]
    else:
        p = proj(fr, [fr['centro_vazio'][0] + 0.2, 0, 1.25]) or vz[i]
    lfp.append([p[0], p[1]])
keys('lf.property("ADBE Transform Group").property("ADBE Position")', T_ALL, lfp)

js('''var rb = adj(cena, "BORRAO_radial"); var rbe = eff(rb, "CC Radial Fast Blur");''')
keys('rbe.property("CC Radial Fast Blur-0001")', T_ALL, lfp)
keys('rbe.property("CC Radial Fast Blur-0002")', [0, 2.19, 2.2, 2.27, 2.59, 2.6, 2.66, 2.71, 2.72, 2.9, 3.08, 3.09, 3.2, 4.99],
     [0, 0, 70, 0, 0, 55, 0, 0, 80, 35, 60, 60, 0, 0])

js(f'''var txD = imp("{AE}/txt_domain.png", false); var tdL = cena.layers.add(txD); tdL.name="TXT_DOMAIN_EXPANSION";
onlyFrames(tdL, 2.72, 3.12); tdL.property("ADBE Transform Group").property("ADBE Position").setValue([{W / 2}, {H * 0.2}]);
tdL.property("ADBE Transform Group").property("ADBE Position").expression = "var a=linear(time, 2.72, 3.1, 18, 4); value + [random(-a,a), random(-a,a)]";
var txV = imp("{AE}/txt_void.png", false); var tvL = cena.layers.add(txV); tvL.name="TXT_UNLIMITED_VOID";
onlyFrames(tvL, 3.3, 4.85); tvL.property("ADBE Transform Group").property("ADBE Position").setValue([{W / 2}, {H * 0.13}]);''')
sd = 0.62 * W / 1364 * 100
keys('tdL.property("ADBE Transform Group").property("ADBE Scale")', [2.72, 2.78, 2.82, 3.1],
     [[sd * 2.6, sd * 2.6], [sd * 0.94, sd * 0.94], [sd, sd], [sd * 1.06, sd * 1.06]])
keys('tdL.property("ADBE Transform Group").property("ADBE Opacity")', [2.72, 2.74, 3.04, 3.1], [0, 100, 100, 0])
sv = 0.5 * W / 866 * 100
keys('tvL.property("ADBE Transform Group").property("ADBE Scale")', [3.3, 4.85], [[sv * 0.92, sv * 0.92], [sv * 1.04, sv * 1.04]])
keys('tvL.property("ADBE Transform Group").property("ADBE Opacity")', [3.3, 3.55, 4.6, 4.85], [0, 100, 100, 0])

# ------------------------------------------------------------------ 6) impact frames (2 tons + negativo) e clarões
js('''function impacto(nome, t, inv){ var a=adj(cena, nome); var th=eff(a,"ADBE Threshold2"); th.property(1).setValue(168);
  if(inv){ eff(a,"ADBE Invert"); } onlyFrames(a, t, t+1/30); return a; }''')
for nome, t, inv in (('IMPACTO_1a', 29 / FPS, False), ('IMPACTO_1b', 30 / FPS, True), ('IMPACTO_2a', 82 / FPS, False),
                     ('IMPACTO_2b', 83 / FPS, True)):
    js(f'impacto("{nome}", {t:.4f}, {"true" if inv else "false"});')
js('var fl = solid(cena, [1,1,1], "CLARAO"); fl.blendingMode = BlendingMode.ADD;')
keys('fl.property("ADBE Transform Group").property("ADBE Opacity")',
     [0, 0.4, 0.42, 0.5, 2.18, 2.2, 2.27, 2.95, 3.06, 3.09, 3.24],
     [0, 0, 70, 0, 0, 85, 0, 0, 100, 100, 0])
js('''var fl2 = solid(cena, [0.55,0.85,1], "CLARAO_azul"); fl2.blendingMode = BlendingMode.ADD;''')
keys('fl2.property("ADBE Transform Group").property("ADBE Opacity")', [0, 2.7, 2.72, 2.8, 2.9], [0, 0, 60, 20, 0])
# vinheta
js(f'''var vg = solid(cena, [0,0,0], "VINHETA"); addMaskEllipse(vg, {W / 2}, {H / 2}, {W * 0.62}, {W * 0.35}, true);
vg.property("ADBE Transform Group").property("ADBE Opacity").setValue(45);''')

# ------------------------------------------------------------------ 7) final: câmera 2D viva por cima + aberração cromática + som
js(f'''var fin = app.project.items.addComp("{FINAL}", {W}, {H}, 1, {DUR}, {FPS});
var preto = solid(fin, [0,0,0], "fundo_preto");
var ctrl = fin.layers.addNull(); ctrl.name="CTRL";
var sTr = eff(ctrl, "ADBE Slider Control"); sTr.name="Tremor";
var sAb = eff(ctrl, "ADBE Slider Control"); sAb.name="Aberracao";
var cam2 = fin.layers.addNull(); cam2.name="CAMERA_2D";
cam2.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([0,0]);
cam2.property("ADBE Transform Group").property("ADBE Position").setValue([{W / 2},{H / 2}]);
cam2.property("ADBE Transform Group").property("ADBE Position").expression = 'var a=thisComp.layer("CTRL").effect("Tremor")(1); wiggle(26, a)';
var cores = [[2,10,10],[10,3,10],[10,10,4]];
var nomes = ["R","G","B"];
var cps = [];
for(var q=0;q<3;q++){{ var c = fin.layers.add(cena); c.name = "CENA_"+nomes[q];
  var sc = eff(c, "ADBE Shift Channels"); sc.property(2).setValue(cores[q][0]); sc.property(3).setValue(cores[q][1]); sc.property(4).setValue(cores[q][2]);
  c.parent = cam2; c.property("ADBE Transform Group").property("ADBE Position").setValue([0,0]);
  c.property("ADBE Transform Group").property("ADBE Anchor Point").setValue([{W / 2},{H / 2}]);
  var sx = (q==0)?-1:((q==2)?1:0);
  c.property("ADBE Transform Group").property("ADBE Position").expression = 'var a=thisComp.layer("CTRL").effect("Aberracao")(1); value + ['+sx+'*a, 0]';
  if(q>0){{ c.blendingMode = BlendingMode.ADD; }} cps.push(c); }}
var dirB = adj(fin, "BORRAO_chicote"); var db = eff(dirB, "ADBE Motion Blur"); db.property(1).setValue(90);
var som = imp("{AE}/sfx.wav", false); var somL = fin.layers.add(som); somL.name="SFX";''')
# câmera 2D: zoom-soco, chicotes de rotação, base 106% para o tremor não mostrar borda
cam_t = [0, 0.40, 0.42, 0.50, 0.93, 0.95, 0.99, 1.08, 1.4, 2.18, 2.2, 2.3, 2.58, 2.6, 2.66, 2.7, 2.72, 2.76, 2.82, 3.06,
         3.08, 3.2, 4.0, 4.99]
cam_s = [106, 108, 114, 106, 106, 128, 112, 116, 110, 112, 124, 108, 108, 118, 106, 106, 132, 104, 112, 118, 108, 106, 109, 116]
cam_r = [-3, -1, -7, 2, 0, 3, -2, 0, 0, 0, -4, 0, 0, 6, -1, 0, -5, 2, 0, 0, -3, 0, 0, 0]
keys('cam2.property("ADBE Transform Group").property("ADBE Scale")', cam_t, [[s, s] for s in cam_s])
keys('cam2.property("ADBE Transform Group").property("ADBE Rotate Z")', cam_t, cam_r)
keys('ctrl.property("ADBE Effect Parade").property("Tremor").property(1)', [0, 0.4, 0.42, 0.55, 0.95, 0.98, 1.3, 2.2, 2.4, 2.72, 2.75, 3.1, 3.3, 4.99],
     [2, 3, 14, 5, 3, 30, 4, 22, 5, 36, 30, 20, 5, 5])
keys('ctrl.property("ADBE Effect Parade").property("Aberracao").property(1)', [0, 0.42, 0.5, 0.95, 0.97, 1.2, 2.2, 2.25, 2.6, 2.72, 2.8, 3.1, 3.3, 3.8, 4.3, 4.99],
     [0, 4, 1, 1, 12, 2, 10, 6, 2, 14, 8, 6, 3, 6, 3, 5])
keys('db.property(2)', [0, 0.44, 0.47, 0.7, 0.93, 0.95, 2.19, 2.2, 2.23, 2.59, 2.6, 2.63, 3.07, 3.08, 3.11],
     [0, 0, 26, 38, 12, 0, 0, 30, 0, 0, 40, 0, 0, 30, 0])
js('''for(var q=0;q<3;q++){ cps[q].motionBlur = true; }
fin.motionBlur = true; fin.shutterAngle = 220;
var rq = app.project.renderQueue.items.add(fin);''')
js(f'app.project.save(File("{BASE}/luta_{MODO}.aep".replace(/\\\\/g,"/")));')
js('app.endUndoGroup();')

corpo = '\n'.join(L).replace(BASE.replace('/', '\\'), BASE.replace('\\', '/'))
corpo = ('function __main(){\n' + corpo + '\n}\ntry{ __main(); }catch(err){ try{app.endUndoGroup();}catch(e2){}\n'
         '  app.project.items.addComp("ERRO L" + err.line + " " + String(err).substring(0,180), 100, 100, 1, 1, 30); }\n')
with open(JSX, 'w', encoding='utf-8') as fh:
    fh.write(corpo)
print('[ae_luta] jsx:', JSX, len(L), 'blocos')
