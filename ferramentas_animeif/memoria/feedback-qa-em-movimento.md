---
name: feedback-qa-em-movimento
description: "Conferir cada plano EM MOVIMENTO (tiras de quadros seguidos/preview), não só stills; checklist por plano antes do render final"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 18a3958c-4cbf-4684-8261-2ab83d012ba4
  modified: 2026-11-06T22:47:43.488Z
---

No piloto conferi só stills e quadros espalhados, e o usuário achou ~75 erros que eu deixei passar. A maioria só aparece em movimento: andar travado, reação atrasada, onda de água piscando, mão sumindo em alguns quadros, texto surgindo de uma vez, personagem aparecendo do nada.

**Why:** still pega composição e câmera dentro de objeto, mas não pega timing nem continuidade.
**Ferramentas (v2, 06/11):** `blender/tools/tira.ps1 secXX` gera folhas com um quadro a cada 0,5 s e o tempo carimbado, a partir do mp4 final. Foi assim que achei o livro do Kakashi no chão, que os stills não mostraram. Para props na mão, usar SEMPRE `C.hold()`: objeto filho de mão de pose escondida continua visível e fica flutuando. Posição de mão (`parts['hand_*'].location`) agora é relativa ao pivô do ombro.
**Erro nº1 achado nas tiras da v2 (06/11):** câmera ATRAVESSANDO personagem em transições (Raiz, Sasuke no píer, Naruto na torre) e objeto/figurante tampando a lente. O helper `cuts()` põe CONSTANT na chave = segura DEPOIS dela; o trecho antes continua deslizando. Corte seco de verdade exige uma chave extra em t-0,04 com a posição antiga + CONSTANT. Prop de easter egg/protagonista: conferir se não está atrás da cabeça de outro.
**How to apply:** antes do render final de cada plano, gerar uma tira de quadros seguidos (~0,3 s) ou um preview em baixa resolução e passar o checklist de 11 itens de `D:\animeif\pesquisa\03-regras-de-estilo.md` (seção 9). Encenar a partir da CENA (quem olha para quem, o que toca no quê, o que a câmera vê atrás), não da frase do narrador. Ver [[feedback-generalizar-feedback]], [[feedback-personagens-vivos]].
