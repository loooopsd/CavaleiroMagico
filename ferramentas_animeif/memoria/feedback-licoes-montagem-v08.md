---
name: feedback-licoes-montagem-v08
description: "armadilhas técnicas da montagem das seções em sprites do v08 (andar, lente, prop na mão, calçada de Shibuya)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 58773bb2-5586-4637-bdad-ed5d9ea6def0
  modified: 2026-12-05T22:03:58.755Z
---

Lições da montagem sec02–07 do v08 (05/12/2026), valem para qualquer vídeo em sprites:
- `D.walk` é LOCAL ao holder (escalado): passar coordenada de mundo dobra o deslocamento. Usar `VC.andar` (blender/lib/v08c.py).
- Em `V.planos((t, cam, alvo, N, ...))` o 3º número é a LENTE em mm, não FOV: número menor = plano mais aberto (24 = aberto, 50 = fechado).
- Prop segurado precisa de malha no ponto da mão (alça), senão o olho acusa "flutua"; se atravessar o tronco, pôr no chão.
- Rua de Shibuya (sets_v08): calçada de 18 cm em y < -0.5; personagens e props em y > -0.4 (senão afundam ou ficam no meio-fio).
- Braços trocados em `arms=(esq, dir)` sumiram com taco e caderno: conferir de que lado o prop foi preso.

**Why:** cada um custou uma rodada de olho/stills nesta montagem.
**How to apply:** checar estes 5 pontos ao escrever cada parte nova; ver [[feedback-esconder-por-escala]].
