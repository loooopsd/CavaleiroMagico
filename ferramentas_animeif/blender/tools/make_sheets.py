"""Monta folhas de personagem/expressões com rótulos (ffmpeg). Uso: python -I make_sheets.py"""
import os
import subprocess
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))  # raiz do repo
from animeif_cfg import ROOT  # noqa: E402

R = os.path.join(ROOT, 'renders', 'lookdev02')
FONT = "C\\:/Windows/Fonts/Montserrat-Black.ttf"
LABEL = ("drawtext=fontfile='{f}':text='{t}':x=22:y=16:fontsize={s}:fontcolor=white:"
         "borderw=6:bordercolor=black")

NAMES = {
    'naruto': 'NARUTO (12)', 'sasuke': 'SASUKE (12)', 'kakashi': 'KAKASHI', 'jiraiya': 'JIRAIYA',
    'hokage': 'NARUTO HOKAGE (mindscape)',
}
EXPRS = {
    'naruto': ['grin', 'smug', 'ouch'], 'sasuke': ['scowl', 'smug', 'shock'], 'kakashi': ['bored', 'laugh', 'shock'],
    'jiraiya': ['grin', 'blush', 'shock'], 'hokage': ['grin', 'smug', 'sad'],
}


def ff(args):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + args, check=True)


def lab(t, s=34):
    return LABEL.format(f=FONT, t=t.upper(), s=s)


def char_sheet(c):
    ins = []
    for v in ('a_front', 'b_34', 'c_side'):
        ins += ['-i', os.path.join(R, f'sheet_{c}_{v}.png')]
    for e in EXPRS[c]:
        ins += ['-i', os.path.join(R, f'sheet_{c}_expr_{e}.png')]
    fc = []
    for i in range(3):
        fc.append(f'[{i}]scale=640:720[b{i}]')
    for i, e in enumerate(EXPRS[c]):
        fc.append(f'[{i + 3}]{lab(e, 30)}[e{i}]')
    fc.append('[b0][b1][b2]hstack=inputs=3[top]')
    fc.append('[e0][e1][e2]hstack=inputs=3[bot]')
    fc.append(f'[top][bot]vstack=inputs=2,{lab(NAMES[c], 44)}[out]')
    ff(ins + ['-filter_complex', ';'.join(fc), '-map', '[out]', os.path.join(R, f'FICHA_{c}.png')])


def expr_grid():
    ex = ['neutral', 'grin', 'smug', 'shock', 'angry', 'sad', 'laugh', 'nervous', 'ouch']
    ins = []
    for e in ex:
        ins += ['-i', os.path.join(R, f'expr_naruto_{e}.png')]
    fc = [f'[{i}]{lab(e, 32)}[l{i}]' for i, e in enumerate(ex)]
    fc.append(''.join(f'[l{i}]' for i in range(9)) +
              'xstack=inputs=9:layout=0_0|w0_0|w0+w1_0|0_h0|w0_h0|w0+w1_h0|0_h0+h1|w0_h0+h1|w0+w1_h0+h1[out]')
    ff(ins + ['-filter_complex', ';'.join(fc), '-map', '[out]', os.path.join(R, 'FICHA_naruto_expressoes.png')])


if __name__ == '__main__':
    expr_grid()
    for c in NAMES:
        char_sheet(c)
    print('ok')
