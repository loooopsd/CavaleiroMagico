---
name: feedback-conferir-no-quadro
description: "v05 (26/11) 4 correções \"feitas\" voltaram como não corrigidas — conferir cada correção num quadro do próprio trecho antes de dizer que foi feita"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 20080115-d2bb-4656-99b4-1bf83329a22b
  modified: 2026-11-26T20:25:44.029Z
---

No v05 eu disse que tinha corrigido 4 erros apontados (texto do contador cortado, Minato/Kushina andando em sentidos
opostos + bebê flutuando, linha no Sharingan do Itachi, cenário vazio no monumento), e eles voltaram no feedback do
100% (−8, "não corrigiu").

**Why:** eu corrigi a causa que eu achava que era, sem ver o quadro. Por exemplo, mexi no decal, mas o traço vinha do olho
'half', que é mais largo. Mexi na caminhada, mas o tempo morto era 5 s de telhado vazio. A placa ficou mais larga, mas o
corte era embaixo.

**How to apply:**
- Toda correção de feedback passa pela `previa_trecho.py` do trecho exato, e eu olho o recorte do problema ampliado
  antes de dizer "corrigido". Desde 26/11 a prévia também funciona nas seções do runner (v05).
- Sharingan/decal no olho: expressão SEMPRE com `eyes: 'open'`. Os outros olhos são traços que vazam do disco.
- Texto em placa: medir com textbbox. O `v05_compor.placa` agora tem assert.
- Cenário "vazio": encher o que a câmera vê (topo do monte, céu), não o chão fora do quadro.
- Caminhada de dois personagens em holders girados dá errado; no modo economia, prefira cena parada.
Ver [[feedback-modo-economia]] e [[feedback-qa-em-movimento]].
