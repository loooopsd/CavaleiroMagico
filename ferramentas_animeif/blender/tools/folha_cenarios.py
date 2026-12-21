"""folha_cenarios.py: stills dos cenários do vídeo 09 com os personagens para dar a escala.

Uso:  blender -b --factory-startup -P blender/tools/folha_cenarios.py -- [id ...]     (sem id = todos)
      python -I blender/tools/folha_cenarios.py montar                              (junta as folhas com PIL)
Saída: renders/cenarios_09/<id>_<cam>.png e folha_NN.jpg. Também roda o zfight (superfícies coladas = pisca).
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAIDA = os.path.join(RAIZ, 'renders', 'cenarios_09')

ORDEM = ['deserto', 'sala', 'plantacao', 'plantacao_sol', 'galpao', 'lavanderia', 'estrada', 'navio', 'corte',
         'estacionamento', 'arena_u6', 'cha_u10', 'torneio', 'zeno', 'props']


def montar():
    from PIL import Image, ImageDraw
    nomes = []
    for i in ORDEM:
        quadros = [os.path.join(SAIDA, f'{i}_{k}.png') for k in range(3)]
        if all(os.path.exists(q) for q in quadros):
            nomes.append((i, quadros))
    w, h = 480, 270
    for n in range(0, len(nomes), 5):
        bloco = nomes[n:n + 5]
        folha = Image.new('RGB', (w * 3, h * len(bloco)), 'black')
        d = ImageDraw.Draw(folha)
        for lin, (i, quadros) in enumerate(bloco):
            for col, q in enumerate(quadros):
                folha.paste(Image.open(q).convert('RGB').resize((w, h)), (col * w, lin * h))
            d.rectangle((0, lin * h, 8 + 7 * len(i), lin * h + 16), fill='black')
            d.text((4, lin * h + 3), i, fill='white')
        destino = os.path.join(SAIDA, f'folha_{n // 5 + 1}.jpg')
        folha.save(destino, quality=88)
        print('folha:', destino)


def cenas():
    """id -> (montagem, [(posição da câmera, alvo, lente)] x 3)."""
    import math
    from lib import core, cast, zfight
    from lib import sets_v09 as A, sets_v09b as B

    def p(rec, loc, face=0.0, **kw):
        return cast.build(rec, f'{rec}_{len(rec)}_{loc[0]:.1f}_{loc[1]:.1f}', loc=loc, facing_deg=face, **kw)

    def deserto():
        d = A.build_deserto()
        B.folheto('folheto', (1.0, -0.5, 0.0))
        B.caixa_ovos('ovos', d['laje_ovos'])
        p('saitama', d['laje_saitama'])
        p('goku_ui', (-0.8, 0.2, 0))
        p('vegeta', (-3.6, 3.4, 0))
        p('beerus', (3.6, 4.0, 0))
        p('whis', (4.6, 4.2, 0))

    def sala():
        A.build_sala_saitama()
        p('saitama_inteiro', (0.9, -0.1, 0), 20)
        B.portal('portal', (-1.5, 0.1, 1.2), r=0.7)

    def plantacao(hora='dia'):
        d = A.build_plantacao(hora)
        p('goku_fazendeiro', (-1.4, 0.0, 0), 35)
        if hora == 'dia':
            p('saitama', (0, 0, -0.55))
        else:
            B.nave_monaka('nave', d['nave'], rot=25)
            B.caixa_entrega('caixa', (2.2, 0.4, 0.0), rot=-15)
            p('monaka', (3.0, 0.9, 0), -20)

    def galpao(lav=False):
        A.build_galpao(lav)
        if lav:
            p('goku', (0.7, -0.2, 0), -15)
        else:
            p('saitama', (-0.2, 0.1, 0))
            B.cartao_selos('cartao', 2, (1.9, 2.17, 1.45), s=1.6)

    def estrada():
        A.build_estrada_mercado()
        p('goku', (-0.2, 0.2, 0), 0)
        B.porta_bebe('pb', (-0.2, 0.62, 0.62))

    def navio():
        d = B.build_navio_festa()
        p('beerus', (-0.8, 0.6, 0), -25)
        p('saitama', (-1.9, 0.9, 0.8))
        p('bulma', (-3.4, -0.6, 0), 30)
        p('zoro', (3.2, 1.4, 0.28), -10)
        B.buraco_conves('buraco', d['buraco'])

    def corte():
        B.build_navio_corte()
        p('beerus', (0.0, 0.0, 2.9))

    def estacionamento():
        B.build_estacionamento()
        B.nave_freeza('nave', (4.6, 2.6, 0), s=0.8)
        B.caixa_ovos('ovos', (0.3, -0.3, 0.0), quebrada=True)
        p('saitama', (-0.8, 0.0, 0))
        p('frieza', (1.8, 0.2, 0), -30)

    def arena_u6():
        B.build_arena_u6()
        p('saitama', (-1.0, 0.0, 0))
        p('hit', (1.1, 0.0, 0), -25)

    def cha():
        B.build_cha_u10()
        p('zamasu', (-0.2, 1.35, 0))

    def torneio():
        B.build_torneio_poder()
        p('goku_ui_torneio', (-1.4, 0.0, 0), 20)
        p('jiren', (1.4, 0.4, 0), -20)

    def zeno():
        B.build_palacio_zeno()
        p('zeno', (-0.85, 4.35, 0.6))
        p('goku_blue', (0.0, 1.0, 0), 180)

    def props():
        core.world_gradient([(0.0, '#c8d8e8'), (1.0, '#8aa8c8')], name='CeuProps')
        A._box('chao', (30, 30, 0.2), A._m('props_chao', '#b8b4a8'), (0, 0, -0.1), outline=None)
        A.sol('dia')
        B.cartao_selos('c0', 0, (-1.5, 0, 0.6), s=2.0)
        B.cartao_selos('c6', 6, (-0.6, 0, 0.6), s=2.0)
        B.caixa_ovos('o1', (0.2, 0, 0.0))
        B.caixa_ovos('o2', (1.1, 0, 0.0), quebrada=True)
        B.folheto('f', (2.0, 0, 0.0))
        B.pudim('pu', (-0.2, -0.5, 0), s=2.0)
        B.porta_bebe('pb', (2.9, 0, 0.0))
        B.caixa_entrega('cx', (-2.4, 0, 0.0))

    return {
        'deserto': (deserto, [((0, -8.5, 2.0), (0, 1.0, 1.1), 32), ((7.5, -2.0, 1.2), (-1, 1.5, 1.4), 28),
                              ((-5, 7.5, 4.5), (0, -1, 0.5), 26)]),
        'sala': (sala, [((0.2, -3.7, 1.6), (0, 0.8, 0.9), 26), ((2.2, -2.4, 1.5), (-1.0, 1.2, 0.8), 28),
                        ((-2.1, -2.6, 1.7), (1.0, 1.4, 0.9), 28)]),
        'plantacao': (plantacao, [((0, -6.5, 2.4), (0, 1.5, 0.7), 28), ((1.6, -2.4, 1.0), (-0.4, 0.2, 0.55), 35),
                                  ((10, -8, 6.0), (-1, 5, 0.5), 28)]),
        'plantacao_sol': (lambda: plantacao('por_do_sol'),
                          [((0, -7.0, 2.2), (1.2, 2.0, 0.9), 28), ((-6, -3, 1.4), (3, 3, 1.2), 30),
                           ((6, -6, 3.0), (2.0, 3.0, 0.8), 30)]),
        'galpao': (galpao, [((0.1, -3.4, 1.6), (0, 1.0, 0.9), 26), ((1.9, -2.2, 1.4), (-1.1, 1.0, 0.6), 28),
                            ((-1.9, -2.2, 1.5), (1.2, 1.6, 1.0), 28)]),
        'lavanderia': (lambda: galpao(True), [((0.1, -3.5, 1.7), (0, 1.0, 1.1), 26), ((1.9, -2.4, 1.6), (-0.8, 0.8, 1.2), 28),
                                              ((-1.9, -2.4, 1.6), (0.9, 0.8, 1.0), 28)]),
        'estrada': (estrada, [((0, -5.5, 1.8), (0, 6, 1.2), 30), ((2.6, -2.0, 1.2), (-0.6, 1.2, 0.9), 35),
                              ((-6, 14, 4.0), (1, 38, 1.5), 30)]),
        'navio': (navio, [((0, -9.0, 3.4), (0, 2.0, 1.2), 28), ((-3.4, -3.6, 1.7), (-1.2, 1.0, 0.9), 32),
                          ((1.0, -4.6, 2.0), (4.0, 2.0, 1.1), 32)]),
        'corte': (corte, [((0, -15, 4.2), (0, 0, 3.9), 35), ((-3.4, -7, 6.4), (0, 0, 5.6), 32),
                          ((2.5, -7, 1.8), (-0.5, 0, 1.6), 32)]),
        'estacionamento': (estacionamento, [((0, -7.5, 2.0), (0.8, 2.0, 1.5), 28), ((-2.6, -3.0, 1.0), (2.4, 1.6, 1.4), 28),
                                            ((1.0, -1.0, 2.2), (-5.0, 6.0, 0.9), 32)]),
        'arena_u6': (arena_u6, [((0, -8.0, 2.4), (0, 3, 1.4), 28), ((3.5, -2.6, 1.0), (-0.6, 1.0, 1.0), 32),
                                ((-12, -12, 7.0), (0, 4, 0), 28)]),
        'cha_u10': (cha, [((0, -3.6, 1.7), (0, 1.4, 0.9), 30), ((2.4, -1.6, 1.4), (-0.4, 1.0, 0.9), 32),
                          ((-7, -9, 4.0), (0, 3, 1.0), 28)]),
        'torneio': (torneio, [((0, -8.0, 1.6), (0, 4, 2.4), 24), ((6, -3.5, 1.2), (-1.0, 1.0, 1.2), 30),
                              ((-30, -34, 22), (0, 4, -1), 28)]),
        'zeno': (zeno, [((0, -4.6, 2.2), (0, 4, 1.4), 30), ((3.0, 1.4, 1.5), (-0.6, 4.6, 1.2), 35),
                        ((-5.5, -0.5, 3.4), (0.2, 4.4, 1.2), 30)]),
        'props': (props, [((-1.0, -2.6, 1.3), (-1.0, 0, 0.35), 40), ((1.2, -2.4, 1.4), (1.2, 0, 0.1), 40),
                          ((4.4, -2.0, 1.3), (2.7, 0, 0.25), 45)]),
    }, zfight


def renderizar(ids):
    import bpy
    sys.path.insert(0, os.path.join(RAIZ, 'blender'))
    from lib import core
    os.makedirs(SAIDA, exist_ok=True)
    tabela, zfight = cenas()
    for i in ids or list(tabela):
        try:
            core.clear_scene()
            core._OUTLINE.clear()                      # o material do contorno some junto com a cena
            core.setup_render(res=(960, 540), samples=16)
            montar_cena, cams = tabela[i]
            montar_cena()
            sc = bpy.context.scene
            bpy.context.view_layer.update()
            zfight.checar(sc, tag=i, limite=6)
            for k, (pos, alvo, lente) in enumerate(cams):
                core.camera(f'cam{k}', pos, alvo, lens=lente)
                core.render_still(os.path.join(SAIDA, f'{i}_{k}.png'))
            print('[cenario] OK', i, flush=True)
        except Exception:
            import traceback
            print('[cenario] ERRO', i, flush=True)
            traceback.print_exc()


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if args[:1] == ['montar']:
        montar()
    else:
        renderizar(args)
