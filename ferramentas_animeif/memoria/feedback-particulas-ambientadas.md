---
name: feedback-particulas-ambientadas
description: "Partículas têm que nascer DENTRO da cena (3D, luz e profundidade do cenário), nunca overlay 2D por cima do render"
metadata:
  node_type: memory
  type: feedback
  originSessionId: ff732df5-6027-4f84-81f1-a670883ada96
  modified: 2026-11-21T03:21:18.108Z
---

No vídeo 03 v2 (21/11/2026) as partículas que coloquei na edição (círculos suaves em modo tela, `particulas()` em
`blender/tools/v03_secao_edit.py`) ficaram "horríveis, parecendo overlay genérico de CapCut colocado depois do
render". As dos vídeos de One Piece e Naruto eram AMBIENTADAS: dentro da cena, com a cor/luz do lugar, profundidade e
movimento do ambiente (poeira, folhas, brasas, neve). Pontuado −2 em `pesquisa/pontuacao.json` (categoria particulas_overlay).

**Why:** overlay 2D chapado não pertence ao mundo da cena e denuncia a edição; o usuário compara com os vídeos 01–02.

**How to apply:** partículas sempre no Blender (sistema de partículas/objetos na cena, afetados pela luz e pelo
desfoque), com tipo ligado ao lugar. O overlay de edição fica desligado (`E['particulas']=0` ou `PARTICULAS=0`).
Para tirar do v03 sem render 3D: `producao/sem_particulas.ps1`. Ver [[feedback-primeira-secao]], [[feedback-cenario-luz]].

Junto veio: ~metade do feedback v1 não foi aplicado no v2 (sessão cortada por tokens) — ao retomar um feedback,
manter uma lista item a item com status e só declarar "aplicado" o que foi conferido.
