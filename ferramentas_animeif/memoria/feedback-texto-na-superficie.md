---
name: feedback-texto-na-superficie
description: "Texto/desenho em lousa, parede ou placa: inclinar só no plano da superfície e descolar alguns mm; giro fora do plano corta letras"
metadata:
  node_type: memory
  type: feedback
  originSessionId: aaf2f4c5-153a-4a2e-9a50-a851ccf2c8e9
  modified: 2026-12-03T19:06:19.351Z
---

Lousa da sec01 do v07: o "N" de MUZAN (e o "DE" de DEMON KING) sumiam dentro do quadro. O texto estava girado 2–3° em Z,
FORA do plano da lousa, e a ponta da palavra entrava ~1,5 cm na superfície. Corrigido em `blender/lib/sets_v07_sala.py`.

**Why:** o usuário notou a letra cortada num print. Foi o único erro que ele mandou corrigir nas prévias de 03/12. O resto
estava passável e ele elogiou ("ficou muito bom, parabéns").

**How to apply:** em qualquer anime, texto, giz, cartaz ou adesivo sobre uma superfície plana deve ser inclinado só em torno
da normal da superfície (com rotation (90°, θ, 0) quando o texto fica de pé em XZ), nunca em Z. Também deve ficar ≥ 5 mm à
frente dela (ver [[feedback-erros-v03]]: nada coplanar, nada atravessa). Conferir pela geometria: todos os vértices do lado de
fora. Outros pontos do mesmo feedback: a corrida "dura", sem animação expressiva, está passável. Só caprichar se o canal
crescer ([[feedback-modo-economia]]).
