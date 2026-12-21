# elenco.py — figurantes do canal (video 02 em diante), mesmo boneco do heroi aprovado.
# Refs: biblioteca\refs\video02_flow\elenco_A.png (sabio, guarda, vendedor, cozinheira, taverneiro)
#       biblioteca\refs\video02_flow\elenco_B_familia.png (pai, mae, filho, ferreiro, aldeao, velha)
# Regra modular: <nome>_base (rig + boneco nu + rosto com shape keys)  >  FIG_<nome> (roupa)  >  ACC_<nome>_* (objetos de mao)
# Nomes de objeto com prefixo '<nome>_' (ex. 'sabio_olho.R'); heroi_anim.set_expressao(..., pref='sabio_').
# Coordenadas em px no mesmo quadro da ref do heroi (cabeca c=(345,188), pes em y=530); proporcao por escala do rig.
import bpy, math, sys, importlib
from mathutils import Vector
sys.path.insert(0, r'D:\medieval\biblioteca\ferramentas')
import build_heroi as BH
importlib.reload(BH)
P, PS, L, OX = BH.P, BH.PS, BH.L, BH.OX
chaikin, ellipse, capsule, bez, stroke, widths3 = BH.chaikin, BH.ellipse, BH.capsule, BH.bez, BH.stroke, BH.widths3

def H(pts):
    """Poligono simetrico a partir da metade esquerda da tela (lado R do boneco): comeca e termina em x=345."""
    return pts + [(2 * OX - x, y) for x, y in reversed(pts[1:-1])]
def M(pts): return [(2 * OX - x, y) for x, y in pts]

class Boneco:
    def __init__(self, pre, parent):
        self.pre = pre
        self.C = bpy.data.collections.new(pre.upper()); parent.children.link(self.C)
        self.C_BASE = self._coll(f'{pre}_base', self.C); self.C_ROSTO = self._coll(f'{pre}_rosto', self.C_BASE)
        self.C_FIG = self._coll(f'FIG_{pre}', self.C)
        self._accs = {}

    def _coll(self, n, p):
        c = bpy.data.collections.new(n); p.children.link(c); return c

    def n(self, s): return f'{self.pre}_{s}'

    def par(self, obs, bone):
        bpy.context.view_layer.update()
        for ob in (obs if isinstance(obs, (list, tuple)) else [obs]):
            mw = ob.matrix_world.copy()
            ob.parent = self.rig; ob.parent_type = 'BONE'; ob.parent_bone = bone
            bpy.context.view_layer.update(); ob.matrix_world = mw
        return obs

    def coll_acc(self, nome):
        if nome not in self._accs: self._accs[nome] = self._coll(f'ACC_{self.pre}_{nome}', self.C)
        return self._accs[nome]

    # ---------- base: rig + boneco nu + rosto (identico ao HEROI_base) ----------
    def base(self):
        sc = bpy.context.scene; pre = self.pre
        M_LIMB = BH.mat('membros', '#1E1512', 0.8); M_SKIN = BH.mat('pele_cabeca', '#FCF7F4', 0.55)
        M_BODY = BH.mat('corpo_nu', '#E6DED1', 0.7); M_WHITE = BH.mat('olho_branco', '#FFFFFF', 0.4)
        ad = bpy.data.armatures.new(self.n('rig')); rig = bpy.data.objects.new(self.n('rig'), ad); self.C_BASE.objects.link(rig)
        ad.display_type = 'STICK'; rig.show_in_front = True; self.rig = rig
        for o in list(sc.objects): o.select_set(False)
        bpy.context.view_layer.objects.active = rig; rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
        def B(name, h, t, parent=None, connect=False, deform=True):
            b = eb.new(name); hx, hz = P(*h); tx, tz = P(*t)
            b.head = (hx, 0, hz); b.tail = (tx, 0, tz); b.align_roll(Vector((0, -1, 0)))
            if parent: b.parent = eb[parent]; b.use_connect = connect
            b.use_deform = deform; return b
        B('root', (345, 530), (345, 490), deform=False)
        B('hips', (345, 440), (345, 420), 'root'); B('spine', (345, 420), (345, 245), 'hips', True)
        B('head', (345, 245), (345, 120), 'spine', True)
        B('capa_1', (345, 246), (345, 319), 'spine'); B('capa_2', (345, 319), (345, 392), 'capa_1', True); B('capa_3', (345, 392), (345, 465), 'capa_2', True)
        for side in ('R', 'L'):
            X = (lambda x: x) if side == 'R' else (lambda x: 2 * OX - x)
            B('upper_arm.' + side, (X(303), 262), (X(283), 318), 'spine'); B('forearm.' + side, (X(283), 318), (X(270), 372), 'upper_arm.' + side, True)
            B('hand.' + side, (X(270), 372), (X(266), 392), 'forearm.' + side, True)
            B('thigh.' + side, (X(327), 438), (X(325), 480), 'hips'); B('shin.' + side, (X(325), 480), (X(323), 518), 'thigh.' + side, True)
            B('foot.' + side, (X(323), 518), (X(303), 524), 'shin.' + side, True)
            B('IK_hand.' + side, (X(270), 372), (X(266), 392), 'root', deform=False); B('pole_arm.' + side, (X(245), 318), (X(245), 300), 'root', deform=False)
            B('IK_foot.' + side, (X(323), 518), (X(303), 524), 'root', deform=False); B('pole_leg.' + side, (X(300), 480), (X(300), 462), 'root', deform=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
        def add_ik(bone, target, pole):
            pb = rig.pose.bones[bone]; rb = ad.bones[bone]
            c = pb.constraints.new('IK'); c.target = rig; c.subtarget = target; c.pole_target = rig; c.pole_subtarget = pole; c.chain_count = 2
            best = None
            for ang in (0, 90, -90, 180):
                c.pole_angle = math.radians(ang); bpy.context.view_layer.update()
                err = (pb.head - rb.head_local).length + (pb.tail - rb.tail_local).length
                if best is None or err < best[0]: best = (err, ang)
            c.pole_angle = math.radians(best[1]); bpy.context.view_layer.update()
        for s in ('R', 'L'):
            add_ik('forearm.' + s, 'IK_hand.' + s, 'pole_arm.' + s); add_ik('shin.' + s, 'IK_foot.' + s, 'pole_leg.' + s)
            for b, t in (('hand.' + s, 'IK_hand.' + s), ('foot.' + s, 'IK_foot.' + s)):
                cr = rig.pose.bones[b].constraints.new('COPY_ROTATION'); cr.target = rig; cr.subtarget = t
        bpy.context.view_layer.update()
        S = BH.S; CB = self.C_BASE
        hc = P(345, 188); hrx, hrz = 62 * S, 64 * S
        self.par(BH.mk(self.n('cabeca'), ellipse(hc, hrx, hrz, 64, lowerx=1.03), L(12), M_SKIN, CB, rings=6, normals=BH.sphere_normals(hc, hrx, hrz)), 'head')
        bc = P(345, 340)
        self.par(BH.mk(self.n('corpo'), BH.superellipse(bc, 47 * S, 102 * S, 3.2), L(2), M_BODY, CB, rings=5, normals=BH.cyl_normals(bc[0], 47 * S)), 'spine')
        for s in ('R', 'L'):
            X = (lambda x: x) if s == 'R' else (lambda x: 2 * OX - x)
            for bone, a, b, w0, w1, lay in [('upper_arm', (303, 262), (283, 318), 9, 8, 8), ('forearm', (283, 318), (270, 372), 8, 7, 8),
                                            ('thigh', (327, 438), (325, 480), 10, 9, 1), ('shin', (325, 480), (323, 518), 9, 8, 1)]:
                self.par(BH.mk(self.n(f'{bone}.{s}'), capsule(P(X(a[0]), a[1]), P(X(b[0]), b[1]), w0 * S, w1 * S), L(lay), M_LIMB, CB, ink=False), f'{bone}.{s}')
            self.par(BH.mk(self.n(f'mao.{s}'), ellipse(P(X(268), 381), 11 * S, 11 * S, 24), L(10.5), M_LIMB, CB, ink=False), f'hand.{s}')
            foot = chaikin([(331, 511), (332, 531), (297, 531), (295, 525), (306, 519)], 1)
            if s == 'L': foot = M(foot)
            self.par(BH.mk(self.n(f'pe.{s}'), PS(foot), L(1), M_LIMB, CB, ink=False), f'foot.{s}')
        yf = L(13)
        for s, c in (('R', (322, 190)), ('L', (368, 190))):
            self.par([BH.face_part(self.n(f'olho.{s}'), BH.eye_shapes(c), yf, [BH.MAT_INK, M_WHITE], [0, 1, 0], [0.005, 0.0, -0.005], self.C_ROSTO)], 'head')
            self.par([BH.face_part(self.n(f'sobrancelha.{s}'), BH.brow_shapes(s), yf, [BH.MAT_INK], [0], [0.0], self.C_ROSTO)], 'head')
        self.par([BH.face_part(self.n('boca'), BH.mouth_shapes(), yf, [BH.MAT_INK], [0], [0.0], self.C_ROSTO)], 'head')
        return rig

    # ---------- pecas de figurino ----------
    def peca(self, nome, pts, layer, m, depth, bone, perfil='parabola', it=1, n=96, ink=True, coll=None, rings=8):
        pts = chaikin(pts, it) if it else pts
        obs = BH.mk3d(self.n(nome), PS(pts), L(layer), m, coll or self.C_FIG, depth, rings=rings, n=n, perfil=perfil, ink=ink)
        return self.par(obs, bone)

    def par_lados(self, nome, fn, layer, m, depth, bone, **kw):
        """fn(X) -> pontos px; cria .R (X=id) e .L (espelhado) presos a bone.R/.L"""
        for s in ('R', 'L'):
            X = (lambda x: x) if s == 'R' else (lambda x: 2 * OX - x)
            self.peca(f'{nome}.{s}', fn(X), layer, m, depth, f'{bone}.{s}', **kw)

    def manga(self, nome, m, w_up, w_lo=None, layer=8.6, ate='upper_arm', punho=None):
        """Manga 3D por cima do braco (capsula no osso). ate='forearm' faz manga comprida."""
        S = BH.S
        for s in ('R', 'L'):
            X = (lambda x: x) if s == 'R' else (lambda x: 2 * OX - x)
            up = capsule(P(X(303), 260), P(X(284), 320), w_up * S, (w_lo or w_up) * S, 8)
            self.par(BH.mk3d(self.n(f'{nome}_sup.{s}'), up, L(layer), m, self.C_FIG, 0.012, rings=6, n=64), f'upper_arm.{s}')
            if ate == 'forearm':
                lo = capsule(P(X(283), 318), P(X(271), 368), (w_lo or w_up) * S, (punho or w_lo or w_up) * S, 8)
                self.par(BH.mk3d(self.n(f'{nome}_inf.{s}'), lo, L(layer), m, self.C_FIG, 0.012, rings=6, n=64), f'forearm.{s}')

    def cinto(self, m, y0=362, y1=376, x0=290, layer=6, fivela=None):
        self.peca('cinto', [(x0, y0), (2 * OX - x0, y0 + 2), (2 * OX - x0, y1 + 2), (x0, y1)], layer, m, 0.008, 'spine', perfil='plato', it=0, n=64)
        if fivela: self.peca('fivela', [(339, y0 - 1), (353, y0 - 1), (353, y1 + 3), (339, y1 + 3)], layer + 2, fivela, 0.008, 'spine', perfil='plato', it=0, n=40)

    def acc(self, acc_nome, nome, pts, layer, m, depth, bone, perfil='parabola', it=1, n=64, ink=True):
        return self.peca(nome, pts, layer, m, depth, bone, perfil=perfil, it=it, n=n, ink=ink, coll=self.coll_acc(acc_nome))

    def vara(self, acc_nome, nome, a, b, w0, w1, layer, m, bone, depth=0.012):
        S = BH.S
        obs = BH.mk3d(self.n(nome), capsule(P(*a), P(*b), w0 * S, w1 * S, 8), L(layer), m, self.coll_acc(acc_nome), depth, rings=5, n=48)
        return self.par(obs, bone)

    def bola(self, acc_nome, nome, c, r, layer, m, bone, depth=None):
        S = BH.S
        obs = BH.mk3d(self.n(nome), ellipse(P(*c), r * S, r * S, 32), L(layer), m, self.coll_acc(acc_nome), depth or r * S * 0.9, rings=6, n=40, perfil='esfera')
        return self.par(obs, bone)

# ================= MATERIAIS COMUNS =================
def mats():
    F, Le, Me = BH.fabric_mat, BH.leather_mat, BH.metal_mat
    return dict(
        madeira=Le('el_madeira', '#7A4E2C', 0.7), madeira_clara=Le('el_madeira_clara', '#A0703F', 0.7),
        aco=Me('el_aco', '#B9BEC4', 0.18, 0.3, 0.6), aco_esc=Me('el_aco_escuro', '#7E848B', 0.25, 0.35, 0.5),
        malha=Me('el_cota_malha', '#8C9097', 0.42, 0.9, 0.3, 300, 10), couro=Le('el_couro', '#6B4426'), couro_esc=Le('el_couro_escuro', '#2F2A27', 0.5),
        corda=F('el_corda', '#A88A5A', 0.9, 0.2, 160), juta=F('el_juta', '#B79E6E', 0.95, 0.2, 140), latao=Me('el_latao', '#D9B45A', 0.2, 0.2, 0.4, 70, 30),
        cabelo_branco=F('el_cabelo_branco', '#ECEAE4', 0.7, 0.6, 90), cabelo_ruivo=F('el_cabelo_ruivo', '#B8432C', 0.7, 0.5, 90),
        cabelo_castanho=F('el_cabelo_castanho', '#7A4A26', 0.7, 0.5, 90),
    )

def bigode(b, m, layer=13.6):
    b.peca('bigode', H([(345, 205), (330, 199), (312, 201), (298, 214), (306, 213), (322, 210), (345, 211)]), layer, m, 0.012, 'head', it=2)

# ================= PERSONAGENS =================
def sabio(b, K):
    azul = BH.fabric_mat('el_sabio_manto', '#3B5AA0'); roxo = BH.fabric_mat('el_sabio_chapeu', '#5B3F8E', 0.8, 0.45, 200)
    roxo_esc = BH.fabric_mat('el_sabio_faixa', '#3E2A63')
    b.peca('manto', H([(345, 238), (304, 243), (290, 262), (286, 330), (276, 440), (262, 520), (300, 524), (345, 522)]), 3, azul, 0.016, 'spine')
    b.manga('manga', azul, 22, 30, ate='forearm', punho=34)
    b.peca('cabelo', H([(345, 140), (300, 146), (276, 186), (272, 262), (286, 300), (345, 298)]), 11.5, K['cabelo_branco'], 0.01, 'head', it=2)
    b.peca('barba', H([(345, 222), (330, 224), (314, 214), (300, 198), (292, 214), (296, 262), (312, 304), (330, 336), (345, 350)]), 13.5, K['cabelo_branco'], 0.014, 'head', it=2)
    b.peca('chapeu_aba', ellipse((345, 146), 100, 15, 64), 15, roxo, 0.016, 'head', perfil='plato', it=0, n=120)
    b.peca('chapeu_faixa', [(298, 140), (392, 140), (388, 126), (302, 126)], 14.8, roxo_esc, 0.02, 'head', it=1)
    b.peca('chapeu_cone', [(292, 142), (398, 142), (386, 104), (366, 70), (338, 46), (300, 30), (268, 34), (300, 50), (316, 72), (306, 104)], 14.6, roxo, 0.045, 'head', perfil='esfera', it=2, n=120)
    b.vara('vareta', 'vareta', (268, 392), (318, 250), 4, 3, 10.8, K['madeira'], 'hand.R')

def guarda(b, K):
    verm = BH.fabric_mat('el_guarda_vermelho', '#C0392B'); amar = BH.fabric_mat('el_guarda_amarelo', '#E8B630')
    b.peca('cota', H([(345, 240), (300, 244), (288, 262), (290, 448), (345, 452)]), 3, K['malha'], 0.012, 'spine')
    b.manga('cota_manga', K['malha'], 20, 18)
    b.peca('cota_pescoco', H([(345, 236), (316, 234), (294, 250), (296, 266), (345, 270)]), 3.6, K['malha'], 0.012, 'spine', it=1)   # atras da cabeca: nao cobre o rosto
    for nm, (x0, x1, y0, y1, m) in {'tabardo_1': (304, 345, 262, 357, verm), 'tabardo_2': (345, 386, 262, 357, amar),
                                    'tabardo_3': (304, 345, 357, 452, amar), 'tabardo_4': (345, 386, 357, 452, verm)}.items():
        b.peca(nm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 4, m, 0.008, 'spine', perfil='plato', it=0, n=64)
    b.cinto(K['couro'], 364, 377, 300, 6, K['latao'])
    b.peca('elmo_cupula', H([(345, 104), (310, 108), (290, 124), (282, 150), (345, 152)]), 14.5, K['aco'], 0.05, 'head', perfil='esfera', it=2, n=120)
    b.peca('elmo_aba', [(252, 156), (300, 146), (345, 144), (390, 146), (438, 156), (440, 166), (345, 160), (250, 166)], 18, K['aco_esc'], 0.018, 'head', perfil='plato', it=1, n=120)
    xl = 2 * OX - 268
    b.vara('lanca', 'lanca_haste', (xl, 528), (xl, 70), 6, 5, 9.2, K['madeira'], 'hand.L')
    b.acc('lanca', 'lanca_ponta', [(xl - 9, 78), (xl, 20), (xl + 9, 78), (xl, 86)], 9.4, K['aco'], 0.01, 'hand.L', it=0)

def vendedor(b, K):
    marrom = BH.fabric_mat('el_vend_tunica', '#7A5638'); verde = BH.fabric_mat('el_vend_avental', '#4E7D3A'); bone = BH.fabric_mat('el_vend_gorro', '#6B4A2E', 0.85, 0.3, 180)
    b.peca('tunica', H([(345, 238), (298, 243), (284, 262), (280, 330), (284, 450), (345, 454)]), 3, marrom, 0.016, 'spine')
    b.par_lados('manga_bufante', lambda X: ellipse((X(301), 272), 15, 13, 40), 8.6, marrom, 0.026, 'upper_arm', perfil='esfera', it=0)   # ombro curto (capsula no braco parecia alca de mochila)
    b.peca('avental', H([(345, 258), (310, 258), (300, 280), (290, 310), (286, 466), (298, 478), (312, 470), (324, 480), (334, 470), (345, 478)]), 5, verde, 0.01, 'spine', it=1)
    b.cinto(K['corda'], 330, 340, 296, 6)
    b.peca('gorro', ellipse((345, 132), 70, 20, 64), 14.6, bone, 0.04, 'head', perfil='esfera', it=0, n=96)
    b.peca('gorro_aba', [(286, 140), (404, 140), (400, 150), (290, 150)], 15, bone, 0.012, 'head', it=1)
    xl = 2 * OX - 300
    b.acc('saco_sal', 'saco', chaikin([(xl - 10, 238), (xl + 40, 232), (xl + 70, 262), (xl + 64, 320), (xl + 20, 336), (xl - 14, 300)], 2), 1.5, K['juta'], 0.05, 'spine', perfil='esfera', it=0)
    b.acc('saco_sal', 'saco_boca', [(xl + 50, 236), (xl + 78, 222), (xl + 84, 236), (xl + 64, 250)], 1.6, K['juta'], 0.02, 'spine')

def cozinheira(b, K):
    lar = BH.fabric_mat('el_coz_vestido', '#E07A2B'); bra = BH.fabric_mat('el_coz_avental', '#F1ECE2'); lenco = BH.fabric_mat('el_coz_lenco', '#F5F2EC', 0.85, 0.3, 200)
    b.peca('vestido', H([(345, 240), (300, 244), (288, 262), (292, 330), (272, 420), (250, 506), (300, 514), (345, 514)]), 3, lar, 0.02, 'spine')
    b.par_lados('manga_bufante', lambda X: ellipse((X(301), 274), 19, 16, 40), 8.6, lar, 0.03, 'upper_arm', perfil='esfera', it=0)
    b.peca('avental', H([(345, 270), (320, 270), (318, 330), (294, 344), (288, 492), (345, 498)]), 5, bra, 0.012, 'spine')
    b.peca('franja', H([(345, 136), (306, 142), (288, 168), (298, 174), (320, 156), (345, 154)]), 13.2, K['cabelo_castanho'], 0.008, 'head', it=2)
    b.peca('lenco', H([(345, 104), (316, 108), (290, 126), (280, 168), (296, 160), (322, 144), (345, 142)]), 14, lenco, 0.035, 'head', perfil='esfera', it=2)
    b.peca('lenco_no', [(404, 186), (432, 170), (444, 196), (424, 214), (406, 204)], 14.2, lenco, 0.02, 'head')
    xl = 2 * OX - 268
    b.vara('concha', 'concha_cabo', (xl, 392), (xl - 70, 330), 6, 5, 10.8, K['madeira_clara'], 'hand.L')
    b.acc('concha', 'concha_bacia', ellipse((xl - 84, 318), 22, 14, 32), 10.9, K['madeira_clara'], 0.03, 'hand.L', perfil='esfera', it=0)

def taverneiro(b, K):
    cam = BH.fabric_mat('el_tav_camisa', '#EDE6DA'); colete = BH.fabric_mat('el_tav_colete', '#3C3836', 0.8, 0.3, 220)
    b.peca('camisa', H([(345, 238), (296, 243), (284, 262), (286, 440), (345, 444)]), 3, cam, 0.016, 'spine')
    b.par_lados('manga_bufante', lambda X: ellipse((X(301), 272), 17, 14, 40), 8.6, cam, 0.028, 'upper_arm', perfil='esfera', it=0)   # ombro bufante (capsula parecia tubo branco)
    for s in ('R', 'L'):
        X = (lambda x: x) if s == 'R' else (lambda x: 2 * OX - x)
        b.peca(f'colete.{s}', [(X(332), 262), (X(306), 250), (X(290), 266), (X(290), 440), (X(337), 446), (X(339), 300)], 4, colete, 0.012, 'spine')
    b.cinto(K['couro'], 400, 414, 288, 6, K['latao'])
    bigode(b, K['cabelo_castanho'])
    xl = 2 * OX - 268
    b.acc('caneca', 'caneca', [(xl - 26, 352), (xl + 18, 352), (xl + 16, 410), (xl - 24, 410)], 10.8, K['madeira'], 0.035, 'hand.L', it=1)
    b.acc('caneca', 'caneca_espuma', ellipse((xl - 4, 350), 26, 10, 32), 11, BH.fabric_mat('el_espuma', '#FFF6E0', 0.6, 0.2, 80), 0.02, 'hand.L', perfil='esfera', it=0)
    for i, y in enumerate((364, 396)):
        b.acc('caneca', f'caneca_aro{i}', [(xl - 27, y), (xl + 19, y), (xl + 19, y + 5), (xl - 27, y + 5)], 11.2, K['aco_esc'], 0.006, 'hand.L', it=0, ink=False)

def pai(b, K):
    mostarda = BH.fabric_mat('el_pai_capuz', '#C08A2E'); marrom = BH.fabric_mat('el_pai_tunica', '#6E5238')
    b.peca('tunica', H([(345, 240), (300, 244), (288, 262), (290, 450), (300, 462), (310, 450), (320, 464), (330, 452), (345, 460)]), 3, marrom, 0.014, 'spine')
    b.peca('capuz_tras', H([(345, 104), (300, 112), (272, 150), (266, 232), (262, 262), (345, 266)]), 11.0, mostarda, 0.012, 'head', it=2)
    b.peca('capuz_ombros', H([(345, 246), (300, 244), (276, 262), (266, 300), (282, 296), (292, 306), (304, 296), (320, 304), (345, 298)]), 9, mostarda, 0.016, 'spine', it=1)
    inner = bez((278, 236), (345, 60), (412, 236), 24)
    outer = [(345 + 74 * math.cos(a), 188 - 78 * math.sin(a)) for a in [math.pi * k / 23 for k in range(24)]]   # 0 -> pi: direita -> esquerda por cima
    b.peca('capuz_frente', inner + outer, 13.8, mostarda, 0.02, 'head', perfil='esfera', it=0, n=140)
    b.cinto(K['corda'], 380, 388, 292, 6)
    b.vara('garfo', 'garfo_cabo', (268, 392), (268, 300), 6, 5, 10.8, K['madeira'], 'hand.R')
    b.acc('garfo', 'garfo_dentes', [(254, 300), (282, 300), (282, 262), (277, 262), (277, 290), (270, 290), (270, 258), (266, 258), (266, 290), (259, 290), (259, 262), (254, 262)], 10.9, K['aco'], 0.006, 'hand.R', it=0)

def mae(b, K):
    teal = BH.fabric_mat('el_mae_vestido', '#2F7F86')
    b.peca('vestido', H([(345, 240), (302, 244), (292, 262), (294, 330), (280, 440), (268, 515), (345, 518)]), 3, teal, 0.016, 'spine')
    b.cinto(K['corda'], 352, 360, 294, 6)
    b.peca('cabelo', H([(345, 118), (306, 126), (286, 150), (282, 182), (292, 172), (320, 146), (345, 140)]), 13.2, K['cabelo_ruivo'], 0.014, 'head', it=2)
    b.peca('coque', ellipse((345, 102), 32, 26, 48), 11.8, K['cabelo_ruivo'], 0.04, 'head', perfil='esfera', it=0)

def filho(b, K):
    marrom = BH.fabric_mat('el_filho_tunica', '#7A5B3C'); verde = BH.fabric_mat('el_filho_gorro', '#3E7D3A')
    b.peca('tunica', H([(345, 238), (298, 244), (286, 262), (284, 470), (345, 474)]), 3, marrom, 0.014, 'spine')
    b.manga('manga', marrom, 20, 18)
    b.peca('gorro', [(276, 172), (282, 130), (316, 104), (360, 98), (404, 112), (430, 146), (448, 186), (440, 214), (420, 200), (412, 168), (404, 160), (412, 172), (345, 150)], 14.5, verde, 0.04, 'head', perfil='esfera', it=2, n=120)

def ferreiro(b, K):
    cinza = BH.fabric_mat('el_ferr_camisa', '#7B7F80'); band = BH.fabric_mat('el_ferr_bandana', '#3A3A3C')
    b.peca('camisa', H([(345, 238), (294, 243), (282, 262), (284, 444), (345, 448)]), 3, cinza, 0.016, 'spine')
    b.manga('manga', cinza, 28, 26)
    b.peca('avental', H([(345, 276), (314, 276), (308, 318), (292, 334), (292, 474), (345, 478)]), 5, K['couro_esc'], 0.012, 'spine')
    for s in ('R', 'L'):
        X = (lambda x: x) if s == 'R' else (lambda x: 2 * OX - x)
        b.peca(f'alca.{s}', stroke([(X(318), 282), (X(312), 262), (X(304), 246)], [7, 7, 7]), 5.2, K['couro_esc'], 0.006, 'spine', it=0)
    b.cinto(K['corda'], 340, 348, 292, 5.5)
    b.peca('bandana', H([(345, 116), (306, 122), (286, 148), (284, 166), (345, 158)]), 14, band, 0.03, 'head', perfil='esfera', it=2)
    b.peca('bandana_no', [(400, 136), (436, 126), (440, 150), (412, 152)], 14.2, band, 0.015, 'head')
    for i, (x, y, r) in enumerate(((310, 222, 7), (382, 214, 6), (300, 196, 5))):   # fuligem no rosto
        b.peca(f'fuligem{i}', ellipse((x, y), r, r * 0.8, 20), 13.05, BH.mat('el_fuligem', '#4A4440', 0.95), 0.001, 'head', it=0, ink=False)
    b.vara('martelo', 'martelo_cabo', (268, 396), (268, 290), 7, 6, 10.8, K['madeira'], 'hand.R')
    b.acc('martelo', 'martelo_cabeca', [(244, 272), (296, 272), (296, 300), (244, 300)], 11, K['aco_esc'], 0.03, 'hand.R', it=1)

def aldeao(b, K):
    azul = BH.fabric_mat('el_ald_camisa', '#3F6EA8'); rem = BH.fabric_mat('el_ald_remendo', '#7C98BE'); palha = BH.fabric_mat('el_ald_palha', '#D9B56A', 0.9, 0.2, 120)
    b.peca('camisa', H([(345, 238), (298, 243), (286, 262), (288, 450), (345, 454)]), 3, azul, 0.014, 'spine')
    b.manga('manga', azul, 22, 20)
    b.peca('remendo1', [(304, 296), (324, 294), (325, 314), (305, 316)], 3.5, rem, 0.003, 'spine', it=0)
    b.peca('remendo2', [(368, 400), (386, 401), (385, 420), (367, 418)], 3.5, rem, 0.003, 'spine', it=0)
    b.cinto(K['couro'], 372, 384, 290, 6, K['latao'])
    b.peca('chapeu_copa', H([(345, 104), (318, 108), (306, 140), (345, 142)]), 14.5, palha, 0.04, 'head', perfil='esfera', it=2)
    b.peca('chapeu_aba', ellipse((345, 145), 100, 14, 64), 18, palha, 0.016, 'head', perfil='plato', it=0, n=120)
    b.peca('chapeu_fita', [(310, 132), (380, 132), (382, 141), (308, 141)], 14.9, K['couro'], 0.01, 'head', it=0)
    xl = 2 * OX - 268
    b.acc('cesto', 'cesto', chaikin([(xl - 38, 392), (xl + 38, 392), (xl + 30, 440), (xl - 30, 440)], 1), 10.8, palha, 0.04, 'hand.L', it=0)
    b.acc('cesto', 'cesto_alca', stroke(bez((xl - 34, 394), (xl, 340), (xl + 34, 394), 16), [5] * 16), 10.6, palha, 0.008, 'hand.L', it=0)
    vm = BH.metal_mat('el_maca', '#C8202A', 0.35, 0.05, 0.6, 20, 5)
    for i, x in enumerate((-18, 2, 20)): b.bola('cesto', f'maca{i}', (xl + x, 386), 11, 10.7, vm, 'hand.L')

def velha(b, K):
    roxo = BH.fabric_mat('el_velha_xale', '#6B3A6E'); cinza = BH.fabric_mat('el_velha_saia', '#7D7F92')
    b.peca('vestido', H([(345, 240), (302, 244), (292, 262), (292, 340), (282, 440), (274, 515), (345, 518)]), 3, cinza, 0.016, 'spine')
    b.peca('xale', H([(345, 246), (302, 244), (280, 262), (272, 330), (300, 340), (345, 352)]), 9, roxo, 0.016, 'spine', it=1)
    for i, y in enumerate((150, 160)):   # rugas
        b.peca(f'ruga{i}', stroke(bez((322, y), (345, y - 4), (368, y), 10), [2.2] * 10), 13.1, BH.MAT_INK, 0.0, 'head', it=0, ink=False)
    b.vara('bengala', 'bengala', (266, 392), (262, 528), 7, 6, 10.8, K['madeira'], 'hand.R')
    b.acc('bengala', 'bengala_curva', stroke(bez((266, 392), (262, 352), (292, 360), 14), [8] * 14), 10.9, K['madeira'], 0.01, 'hand.R', it=0)

ELENCO = [  # nome, funcao, escala (x, z), escala da cabeca, expressao da folha
    ('sabio', sabio, (1.0, 1.04), 1.0, 'feliz'), ('guarda', guarda, (1.0, 1.05), 1.0, 'cansado'),
    ('vendedor', vendedor, (1.08, 0.9), 1.0, 'maroto'), ('cozinheira', cozinheira, (1.1, 0.97), 1.0, 'feliz'),
    ('taverneiro', taverneiro, (1.16, 1.03), 1.0, 'bravo'), ('pai', pai, (0.95, 1.0), 1.0, 'triste'),
    ('mae', mae, (1.0, 1.0), 1.0, 'feliz'), ('filho', filho, (0.62, 0.62), 1.22, 'surpreso'),
    ('ferreiro', ferreiro, (1.18, 1.05), 1.0, 'determinado'), ('aldeao', aldeao, (1.0, 1.02), 1.0, 'neutro'),
    ('velha', velha, (0.95, 0.94), 1.0, 'cansado'),
]

def build(nomes=None, espaco=1.25):
    sc = bpy.context.scene
    BH.MATS.clear()
    BH.MAT_INK = BH.mat('tinta', '#2A1B16', 0.9)
    K = mats()
    C = bpy.data.collections.get('ELENCO') or bpy.data.collections.new('ELENCO')
    if C.name not in sc.collection.children: sc.collection.children.link(C)
    rigs = []
    lista = [e for e in ELENCO if not nomes or e[0] in nomes]
    for i, (nome, fn, (sx, sz), sh, expr) in enumerate(lista):
        b = Boneco(nome, C); rig = b.base(); fn(b, K)
        rig.scale = (sx, sx, sz)
        if sh != 1.0: rig.pose.bones['head'].scale = (sh, sh, sh)
        rig.location.x = (i - (len(lista) - 1) / 2) * espaco
        rig['elenco'] = nome; rig['expressao_folha'] = expr
        rigs.append(rig)
    bpy.context.view_layer.update()
    return rigs

def _put(rig, b, px, py):
    pb = rig.pose.bones[b]; m = pb.matrix.copy(); x, z = P(px, py); m.translation = Vector((x, 0, z)); pb.matrix = m
    bpy.context.view_layer.update()

def poses_folha(rigs):
    """Pose de folha: quem segura algo levanta a mao como na ref; expressao da folha aplicada no quadro atual."""
    import heroi_anim as HA
    f = bpy.context.scene.frame_current
    for rig in rigs:
        nome = rig['elenco']
        if nome == 'sabio': _put(rig, 'IK_hand.R', 250, 330)
        if nome == 'ferreiro': _put(rig, 'IK_hand.R', 250, 300)
        if nome == 'pai': _put(rig, 'IK_hand.R', 262, 350)
        if nome in ('cozinheira', 'taverneiro'): _put(rig, 'IK_hand.L', 410, 360)
        HA.set_expressao(rig['expressao_folha'], f, dur=1, antecipa=False, pref=nome + '_')
    bpy.context.scene.frame_set(f + 1)

def cena_preview(rigs, out_png, largura=1920, altura=820):
    sc = bpy.context.scene
    C = bpy.data.collections.get('CENA_preview') or bpy.data.collections.new('CENA_preview')
    if C.name not in sc.collection.children: sc.collection.children.link(C)
    n = len(rigs); xs = [r.location.x for r in rigs]; cx = (min(xs) + max(xs)) / 2; span = max(xs) - min(xs) + 1.4
    me = bpy.data.meshes.new('chao'); h = 40
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [[0, 1, 2, 3]]); me.materials.append(BH.mat('cena_chao', '#D3CCC1', 0.85))
    ob = bpy.data.objects.new('chao', me); C.objects.link(ob)
    me2 = bpy.data.meshes.new('fundo'); me2.from_pydata([(-h, 0, 0), (h, 0, 0), (h, 0, 2 * h), (-h, 0, 2 * h)], [], [[0, 1, 2, 3]]); me2.materials.append(BH.mat('cena_fundo', '#DDD6CB', 0.9))
    ob2 = bpy.data.objects.new('fundo', me2); ob2.location = (0, 6, 0); C.objects.link(ob2)
    cd = bpy.data.cameras.new('CAM_elenco'); cd.type = 'ORTHO'; cd.ortho_scale = span
    cam = bpy.data.objects.new('CAM_elenco', cd); C.objects.link(cam); cam.location = (cx, -8, 1.0); cam.rotation_euler = (math.pi / 2, 0, 0); sc.camera = cam
    sd = bpy.data.lights.new('SOL', 'SUN'); sd.energy = 3.2; sd.angle = math.radians(3); sd.color = (1.0, 0.95, 0.88)
    sun = bpy.data.objects.new('SOL', sd); C.objects.link(sun)
    sun.rotation_euler = Vector((0.55, 0.75, -0.9)).normalized().to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('mundo'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.75, 0.8, 0.88, 1); bg.inputs[1].default_value = 0.9
    # camera ortografica: sem Locked Track (o giro em x desalinha as camadas 2.5D); em cena com perspectiva, usar o Locked Track
    r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x = largura; r.resolution_y = altura; r.resolution_percentage = 100
    cd.ortho_scale = max(span, span * altura / largura)
    for a, v in (('use_raytracing', True), ('taa_render_samples', 32), ('use_shadows', True)):
        try: setattr(sc.eevee, a, v)
        except Exception: pass
    sc.view_settings.view_transform = 'Standard'
    r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'PNG'; r.filepath = out_png
    return cam

def folhas_preview(out_dir):
    """Monta as duas fileiras (folhas A e B) e renderiza preview_A.png e preview_B.png."""
    import os
    rigs = sorted([o for o in bpy.data.objects if o.type == 'ARMATURE' and 'elenco' in o], key=lambda r: [e[0] for e in ELENCO].index(r['elenco']))
    A, B = rigs[:5], rigs[5:]
    for i, r in enumerate(A): r.location = ((i - 2) * 1.3, 0, 0)
    for i, r in enumerate(B): r.location = ((i - 2.5) * 1.25, 0, 0)
    bpy.context.view_layer.update(); poses_folha(rigs)
    cam = bpy.data.objects.get('CAM_elenco') or cena_preview(A, os.path.join(out_dir, 'preview_A.png'), 1920, 760)
    cam.data.ortho_scale = 7.6; cam.location = (0, -8, 1.12)
    sc = bpy.context.scene
    for nome_png, mostrar in (('preview_A.png', A), ('preview_B.png', B)):
        for r in rigs: bpy.data.collections[r['elenco'].upper()].hide_render = r not in mostrar
        sc.render.filepath = os.path.join(out_dir, nome_png); bpy.ops.render.render(write_still=True)
    for r in rigs: bpy.data.collections[r['elenco'].upper()].hide_render = False
