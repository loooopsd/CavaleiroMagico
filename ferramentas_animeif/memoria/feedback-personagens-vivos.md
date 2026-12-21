---
name: feedback-personagens-vivos
description: Personagens nunca congelados; olham para quem fala/ação; andam com passada para a frente; nada flutua nem atravessa; mãos sempre visíveis; objeto na mão
metadata:
  node_type: memory
  type: feedback
  originSessionId: 18a3958c-4cbf-4684-8261-2ab83d012ba4
  modified: 2026-11-05T19:08:13.351Z
---

O erro mais repetido do piloto foi personagem "travado": pose dura, olhando para o nada ou de costas, andando de ré ou de lado, surgindo do nada. Junto vieram os erros de física: objetos e cabelo flutuando, coisas atravessando corpos/mesas/árvores, mãos sumindo (7 cenas), objetos segurados sem mão, escrita surgindo inteira, reação atrasada ao impacto, personagens colados demais.

**Why:** o usuário aponta isso como erro grave; o vídeo parece amador quando o corpo não reage à cena.
**How to apply:** tornar padrão na biblioteca, não esforço cena a cena: respiração/balanço/piscada em todo personagem, olhar dirigido (`look_at`) para quem fala ou para a ação, ciclo de passada com a frente na direção do movimento, objeto preso (parent) à mão, cabelo/peças nascendo dentro do corpo, escala só uniforme, entrada/saída visível (fumaça, pulo, andando). Pose dura só como piada intencional. Regras em `D:\animeif\pesquisa\03-regras-de-estilo.md` (seções 2–4). Ver [[feedback-qa-em-movimento]].
