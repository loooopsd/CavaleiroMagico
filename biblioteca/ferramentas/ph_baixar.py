# ph_baixar.py — baixa modelos do Poly Haven (CC0) para biblioteca\modelos\polyhaven\<id>\ (blend + texturas).
#   python ph_baixar.py <res> <id> [<id> ...]      ex.: python ph_baixar.py 1k planter_pot_clay periwinkle_plant
import json, os, sys, urllib.request

BASE = r'D:\medieval\biblioteca\modelos\polyhaven'
UA = {'User-Agent': 'medieval-asset-fetch/1.0'}


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def baixar(aid, res='1k'):
    files = json.loads(_get(f'https://api.polyhaven.com/files/{aid}'))
    bl = files['blend'].get(res) or files['blend'][sorted(files['blend'])[0]]
    b = bl['blend']; pasta = os.path.join(BASE, aid); os.makedirs(pasta, exist_ok=True)
    alvo = os.path.join(pasta, os.path.basename(b['url']))
    n = 0
    if not os.path.exists(alvo): open(alvo, 'wb').write(_get(b['url'])); n += 1
    for rel, inc in b.get('include', {}).items():
        p = os.path.join(pasta, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p): open(p, 'wb').write(_get(inc['url'])); n += 1
    return alvo, n


if __name__ == '__main__':
    res = sys.argv[1]
    for aid in sys.argv[2:]:
        try: print(aid, *baixar(aid, res))
        except Exception as e: print(aid, 'ERRO', e)
