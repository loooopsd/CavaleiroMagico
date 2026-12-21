"""Esqueleto comum das seções: lê argumentos, monta/renderiza cada parte (cenário) sozinha, picks de stills.

Uso dentro de secoes/secXX.py:
    R = runner.Runner('sec03')          # lê <timeline> <render|blend|stills> [pct] [picks] da linha de comando
    ... def part_A(): sc = R.setup(); ...; return sc
    R.run([('A', part_A, t0, t1), ...], picks={...}, post={...})
Os intervalos são em SEGUNDOS (t1 exclusivo); a mesma função pode aparecer em vários intervalos (volta ao cenário).
"""
import os
import sys
import json
import bpy
from . import core, characters as C, director as D, olho

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))  # raiz do repo
from animeif_cfg import ROOT  # noqa: E402


def vertical_shift(sc):
    """Shorts (VERTICAL=1): VERT_SHIFT="a-b:sx,..." desloca a janela 9:16 na horizontal (shift_x da câmera) nesses
    quadros, para seguir o assunto que no 16:9 estava fora do centro. sx em unidades da altura; ±0,22 = a borda do 16:9."""
    vs = os.environ.get('VERT_SHIFT')
    if os.environ.get('VERTICAL') != '1' or not vs or not sc.camera:
        return
    cd = sc.camera.data
    pts = []
    for it in vs.split(','):
        fx, sx = it.split(':')
        a, b = (int(v) for v in fx.split('-'))
        pts.append((a, b, float(sx)))
    base = cd.shift_x
    chaves = {1: base}
    for a, b, sx in sorted(pts):
        chaves.setdefault(b + 1, base)                    # fora das faixas a janela volta ao centro
    for a, b, sx in sorted(pts):
        chaves[a] = sx
        chaves[b] = sx
    for fr, v in sorted(chaves.items()):
        cd.shift_x = v
        cd.keyframe_insert('shift_x', frame=fr)
    for fc in D._fcurves(cd.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'
    print('[vertical] shift_x', pts)


class Runner:
    def __init__(self, sec):
        argv = sys.argv[sys.argv.index('--') + 1:]
        self.sec = sec
        self.TL = D.Timeline(argv[0])
        self.MODE = argv[1] if len(argv) > 1 else 'blend'
        self.PCT = int(argv[2]) if len(argv) > 2 else 100
        self.PICKS = argv[3].split(',') if len(argv) > 3 and argv[3] else None
        self.OUT = os.path.join(ROOT, 'renders', sec)
        self.W = self.TL.word
        self.END = self.TL.end

    def setup(self, samples=32):
        core.clear_scene()
        olho.reset()
        C._MAT_CACHE.clear()
        core._OUTLINE.clear()
        core.setup_render(samples=samples, percent=self.PCT)
        sc = bpy.context.scene
        sc.render.use_motion_blur = True
        sc.render.motion_blur_shutter = 0.35
        try:
            sc.render.motion_blur_position = 'START'
        except (AttributeError, TypeError):
            pass
        return sc

    def run(self, parts, picks, post=None):
        F = D.F
        os.makedirs(self.OUT, exist_ok=True)
        post = dict(post or {})
        post.setdefault('fb_frames', [0, -1])
        post.setdefault('fps', D.FPS)
        post['end_frame'] = F(self.END)
        json.dump(post, open(os.path.join(ROOT, 'audio', self.sec, 'post.json'), 'w'))
        if self.PICKS and self.MODE == 'stills':
            picks = {k: v for k, v in picks.items() if k in self.PICKS}
        if self.MODE == 'olho':
            return self.run_olho(parts)
        for tag, fn, t0, t1 in parts:
            if self.PICKS and self.MODE == 'render' and tag not in self.PICKS:     # render só das partes pedidas
                continue
            extra = tag.startswith('X')     # cena EXTRA (só dos shorts), depois do fim da seção: nunca no render normal
            if extra and not (os.environ.get('RENDER_FRAMES') or os.environ.get('EXTRA') == '1'):
                continue
            f0, f1 = F(t0), (F(t1) - 1 if extra else min(F(t1) - 1, F(self.END)))
            mine = {k: t for k, t in picks.items() if f0 <= F(t) <= f1}
            if self.MODE == 'stills' and not mine:
                continue
            sc = fn()
            sc.frame_start, sc.frame_end = f0, f1
            vertical_shift(sc)
            if os.environ.get('SEM_ZFIGHT') != '1':                  # pisca-pisca = erro mais grave (15/11)
                from lib import zfight
                sc.frame_set(f0)
                zfight.checar(sc, f'{self.sec}/{tag}')
            if self.MODE == 'blend':
                bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'blender', 'secoes', f'{self.sec}_{tag}.blend'))
            elif self.MODE == 'stills':
                os.makedirs(os.path.join(self.OUT, 'stills'), exist_ok=True)
                for k, t in mine.items():
                    sc.frame_set(F(t))
                    core.render_still(os.path.join(self.OUT, 'stills', f'{k}.png'))
            elif self.MODE == 'render':
                # RENDER_FRAMES / VERTICAL: tratados em core.render_animation
                if os.environ.get('RENDER_FRAMES'):
                    alvo = [tuple(int(v) for v in fx.split('-')) for fx in os.environ['RENDER_FRAMES'].split(',')]
                    if not any(a <= f1 and b >= f0 for a, b in alvo):
                        print(f'[{self.sec}] parte {tag}: nenhum quadro pedido, pulando')
                        continue
                # (26/11) prévia de trecho: pasta própria + passo (antes pisava nos quadros 100% do render final)
                sc.frame_step = int(os.environ.get('RENDER_PASSO', '1'))
                core.render_animation(os.path.join(os.environ.get('RENDER_OUT') or self.OUT, 'f_'), f0, f1)
            print(f'[{self.sec}] parte {tag} OK frames {f0}-{f1}')
        print(f'[{self.sec}] OK', self.MODE, 'frames', F(self.END))

    # ------------------------------------------------------------------ o OLHO (verificação espacial)
    def run_olho(self, parts):
        """Modo 'olho': monta cada parte e mede a cena quadro a quadro (passo = 3º argumento, em quadros;
        padrão 6 = 0,2 s). 4º argumento: partes (A,B) e/ou 'vistas' para gerar as vistas dos problemas."""
        import time
        F = D.F
        step = self.PCT if self.PCT != 100 else 6
        picks = set(self.PICKS or [])
        want_views = 'vistas' in picks
        picks.discard('vistas')
        out_dir = os.path.join(ROOT, 'renders', 'olho')
        os.makedirs(out_dir, exist_ok=True)
        off = _chapter_offset(self.sec)
        allx = []
        for tag, fn, t0, t1 in parts:
            if picks and tag not in picks:
                continue
            tic = time.time()
            sc = fn()
            f0, f1 = F(t0), min(F(t1) - 1, F(self.END))
            insp = olho.Inspector(sc, lambda f: (f - 1) / D.FPS)
            first = True
            for f in list(range(f0, f1 + 1, step)) + ([f1] if (f1 - f0) % step else []):
                insp.frame(f)
                if first:
                    insp.hair_once()
                    first = False
            iss = olho.merge(insp.finish())
            # pulo/hop: personagem no ar por menos de 0,5 s não é "flutuando"
            iss = [i for i in iss if not (i['kind'] == 'apoio' and i['objs'][0].endswith('_ROOT')
                                          and i['t1'] - i['t0'] < 0.5)]
            for i in iss:
                i['parte'] = tag
                i['global'] = _fmt(off + i['t0']) if off is not None else None
                if want_views:
                    i['vista'] = _views(sc, i, out_dir, self.sec, tag)
            allx += iss
            print(f'[olho] {self.sec} parte {tag}: {len(iss)} alertas em {time.time() - tic:.0f}s')
        allx.sort(key=lambda i: i['t0'])
        tag_s = '_' + '_'.join(sorted(picks)) if picks else ''
        json.dump(allx, open(os.path.join(out_dir, f'{self.sec}{tag_s}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        with open(os.path.join(out_dir, f'{self.sec}{tag_s}.txt'), 'w', encoding='utf-8') as fh:
            low = [i for i in allx if i['sev'] < 2]
            fh.write(f'OLHO {self.sec}: {len(allx) - len(low)} alertas (sev 3 = grave, sev 2 = conferir); '
                     f'{len(low)} informativos (sev 1, só no .json)\n\n== RESUMO (agrupado por problema) ==\n')
            for ln in _resumo(allx, off):
                fh.write(ln + '\n')
            fh.write('\n== DETALHE ==\n')
            for i in allx:
                if i['sev'] < 2:
                    continue
                g = f"[{i['global']}] " if i.get('global') else ''
                dur = f"{i['t0']:.1f}-{i['t1']:.1f}s" if i['t1'] > i['t0'] else f"{i['t0']:.1f}s"
                fh.write(f"{g}{dur:>12s} parte {i['parte']:4s} sev{i['sev']} {i['kind']:10s} {i['msg']}\n")
        print(f'[olho] {self.sec}: {len(allx)} alertas -> renders/olho/{self.sec}{tag_s}.txt')


def _cat(name):
    import re
    n = name.lower()
    for pat, c in ((r'(hair|spike|bang|tail|pony|bun|nightcap)', 'cabelo'), (r'_head$|haircap|_face', 'cabeça'),
                   (r'(hand|arm|thumb)', 'mão/braço'), (r'(shoe|leg|shin|thigh|foot|boot)', 'pé/perna'),
                   (r'(torso|collar|robe|cloak|shirt|yoke)', 'corpo'), (r'_root$', 'corpo inteiro')):
        if re.search(pat, n):
            return c
    return None


def _resumo(items, off):
    """Uma linha por problema: quem (personagem + parte do corpo) x o quê, em quais trechos, pior valor."""
    import re
    groups = {}
    for i in items:
        if i['sev'] < 2:
            continue
        a = i['objs'][0]
        cat = _cat(a)
        actor = a.split('_')[0] if cat else re.sub(r'\d+', '#', a)
        other = re.sub(r'\d+', '#', i['objs'][-1]) if len(i['objs']) > 1 and i['kind'] in ('penetracao', 'apoio', 'rosto', 'cabelo', 'camera') else ''
        key = (i['kind'], actor, cat or '', other)
        g = groups.setdefault(key, dict(sev=0, spans=[], val=0.0, msg=i['msg']))
        g['sev'] = max(g['sev'], i['sev'])
        g['spans'].append((i['t0'], i['t1']))
        if i['val'] >= g['val']:
            g['val'], g['msg'] = i['val'], i['msg']
    out = []
    for (kind, actor, cat, other), g in sorted(groups.items(), key=lambda kv: (-kv[1]['sev'], min(s[0] for s in kv[1]['spans']))):
        spans = sorted(g['spans'])
        merged = []
        for s in spans:
            if merged and s[0] - merged[-1][1] <= 1.0:
                merged[-1][1] = max(merged[-1][1], s[1])
            else:
                merged.append([s[0], s[1]])
        tl = ', '.join((_fmt(off + a) if off is not None else f'{a:.1f}s') + (f'–{b - a:.1f}s' if b > a else '')
                       for a, b in merged[:6]) + (' …' if len(merged) > 6 else '')
        who = f'{actor} ({cat})' if cat else actor
        out.append(f"sev{g['sev']} {kind.upper():10s} {who}{' × ' + other if other else ''} — {len(merged)} trecho(s): {tl}\n"
                   f"      pior: {g['msg']}")
    return out


def _chapter_offset(sec):
    p = os.path.join(ROOT, 'renders', 'final', 'video_completo_capitulos.txt')
    if not os.path.exists(p):
        return None
    for ln in open(p, encoding='utf-8'):
        parts = ln.split()
        if len(parts) >= 2 and parts[1] == sec:
            m, s = parts[0].split(':')
            return int(m) * 60 + float(s)
    return None


def _fmt(t):
    return f'{int(t // 60)}:{t % 60:05.2f}'


def _views(sc, issue, out_dir, sec, tag):
    """Vistas de conferência de um alerta: câmera do plano + frente + lado + cima (Workbench, objetos do alerta em
    vermelho, o resto em cinza). Um ângulo só esconde profundidade; três mostram."""
    import subprocess
    from mathutils import Vector
    vdir = os.path.join(out_dir, 'vistas')
    os.makedirs(vdir, exist_ok=True)
    f = issue['frame'] or D.F(issue['t0'])
    sc.frame_set(f)
    objs = [sc.objects.get(n) for n in issue['objs'] if sc.objects.get(n)]
    pts = []
    for o in objs:
        targets = [o] + [c for c in o.children_recursive if c.type == 'MESH']
        for t in targets:
            if t.type == 'MESH':
                pts += [t.matrix_world @ Vector(c) for c in t.bound_box]
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr, size = (lo + hi) / 2, max((hi - lo).length, 0.6)
    red = set()
    for o in objs:
        red |= {o} | set(o.children_recursive)
    old = dict(engine=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y,
               pct=sc.render.resolution_percentage, cam=sc.camera, path=sc.render.filepath)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type = 'STUDIO', 'OBJECT'
    sh.show_shadows = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 360, 100
    cols = {}
    for o in sc.objects:
        if o.type in ('MESH', 'CURVE', 'FONT'):
            cols[o] = tuple(o.color)
            o.color = (0.95, 0.12, 0.1, 1) if o in red else (0.62, 0.64, 0.68, 1)
    base = f"{sec}_{tag}_{issue['t0']:.1f}_{issue['kind']}"
    files = []
    views = [('camera', None)] + [(n, d) for n, d in (('frente', Vector((0, -1, 0.15))), ('lado', Vector((1, 0, 0.15))),
                                                       ('cima', Vector((0, -0.001, 1))))]
    tmp_cams = []
    for name, d in views:
        if d is None:
            if old['cam'] is None:
                continue
            sc.camera = old['cam']
        else:
            cd = bpy.data.cameras.new('OLHO_' + name)
            cd.type = 'ORTHO'
            cd.ortho_scale = size * 1.6
            co = bpy.data.objects.new('OLHO_' + name, cd)
            sc.collection.objects.link(co)
            co.location = ctr + d.normalized() * (size * 4 + 2)
            co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
            cd.clip_end = size * 10 + 10
            sc.camera = co
            tmp_cams.append(co)
        p = os.path.join(vdir, f'{base}_{name}.png')
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        files.append((p, name))
    for o, c in cols.items():
        o.color = c
    for co in tmp_cams:
        bpy.data.objects.remove(co, do_unlink=True)
    sc.render.engine, sc.camera = old['engine'], old['cam']
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = old['rx'], old['ry'], old['pct']
    sc.render.filepath = old['path']
    sheet = os.path.join(vdir, f'{base}.png')
    ins = []
    for p, _ in files:
        ins += ['-i', p]
    lab = [f"[{k}]drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='{n}':fontcolor=yellow:fontsize=22:"
           f"box=1:boxcolor=black@0.6:x=6:y=6[v{k}]" for k, (_, n) in enumerate(files)]
    n = len(files)
    stack = ''.join(f'[v{k}]' for k in range(n)) + (f'xstack=inputs={n}:layout=0_0|w0_0|0_h0|w0_h0' if n == 4 else f'hstack={n}')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', ';'.join(lab) + ';' + stack, sheet])
    for p, _ in files:
        try:
            os.remove(p)
        except OSError:
            pass
    return sheet


def energy(light_obj, t, v):
    light_obj.data.energy = v
    light_obj.data.keyframe_insert('energy', frame=D.F(t))


def run_shots(cam, tgt, shots, handheld=0.01):
    shots.sort(key=lambda s: s[0])
    for t, p, l, lens in shots:
        D.cam(cam, tgt, t, p, l, lens)
    D.ease_all(cam)
    D.ease_all(tgt)
    if handheld:
        D.handheld(cam, strength=handheld)


def holder(ch, loc=(0, 0, 0), scale=1.0, rot=(0, 0, 0)):
    """Põe o personagem dentro de um 'holder' (para escalar/girar/mover o corpo todo sem brigar com D.show)."""
    import math
    h = core.empty(f'{ch.name}_HOLDER', loc)
    h.rotation_mode = 'XYZ'
    h.rotation_euler = tuple(math.radians(a) for a in rot)
    h.scale = (scale, scale, scale)
    ch.root.parent = h
    ch.root.location = (0, 0, 0)
    ch.holder = h
    return h
