---
name: feedback-cortes-e-invisiveis
description: "v06 30/11 (-18): personagem invisível por D.vis de chave única; câmera trocando de plano a cada 0,5–1 s; objeto que anda sozinho; personagem parado no ar no fim de um arco; Zeus = só nuvem"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7cac1fa1-8d87-4a86-a644-1124df65405d
  modified: 2026-11-30T15:59:05.747Z
---

Feedback do v06 a 50% (30/11, −18):
- Corpo invisível (clientes do Baratie, Tenryuubito, Big Mom): `D.vis(D.tree(...), t, False)` com UMA chave só esconde o tempo todo. Corrigido na raiz em `director.vis` (grava o estado atual no quadro 1 antes). Para personagem inteiro, usar `D.show` (ver [[feedback-esconder-por-escala]]).
- Câmera "frenética": no máximo 2–3 cortes por cena de ~10 s; o resto é deslize lento no mesmo plano. Nunca ir e voltar entre dois sujeitos (Franky ↔ navio): plano aberto com os dois + 1 close.
- Objeto que acompanha personagem (bicicleta) ou fica preso na mão ou fica parado; nunca desliza sozinho.
- Personagem arremessado: o arco acaba onde ele SOME (brilho no horizonte, splash), nunca parado no ar.
- Criatura que não é gente (Zeus = nuvem) não ganha braços/pernas: esconder o corpo pela escala das peças e montar a forma certa.

**Why:** o usuário viu tudo isso no vídeo montado; invisíveis = grave.
**How to apply:** ao montar cena, contar os cortes por cena; ao esconder algo, `D.show`; checar em quadros seguidos o fim de todo `D.hop`.
