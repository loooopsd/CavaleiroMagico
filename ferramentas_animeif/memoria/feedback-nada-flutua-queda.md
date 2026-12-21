---
name: feedback-nada-flutua-queda
description: Personagem que cai/deita/morre tem que encostar no chão; mocap de queda no chibi deixa o corpo no ar (Zabuza v05, 25/11)
metadata:
  type: feedback
---
Todo personagem que cai, deita, morre ou senta no chão (mocap Death/Knockback/Sit) tem que ENCOSTAR no chão. No chibi o mocap de queda deixa o corpo deitado no ar (Zabuza na ação 2 do v05, 25/11, −2, categoria flutua).

**Why:** a regra "nada flutua" já existia, mas a checagem só via pé ABAIXO do chão, nunca corpo ACIMA.

**How to apply:** depois de todo mocap/trajeto, chamar `c.assentar(ch, t_pouso, t_fim, margem=0.05)` (lib/acao.py; começar quando ele já está no chão, antes de deitar). O olho do rig tem agora `sev2 flutua` (>12 cm acima do chão por ≥0,4 s): ler esse aviso em toda cena; voo de propósito (Pain, alguém pendurado) é a única exceção. Relacionado: [[feedback-personagens-vivos]], [[feedback-portoes-automaticos]].
