---
name: feedback-acao-primeiro
description: Desde 18/11/2026 as cenas de ação vêm ANTES das normais (etapa 3.5); sem storyboard para aprovar; biblioteca do Flow e da Mixamo; sem crédito no Flow = avisar
metadata:
  type: feedback
---

Regras do usuário (18/11/2026, depois de aprovar a AÇÃO 8 do vídeo 03):
1. Etapa nova no fluxo (FORMULA_MESTRE 3.5): gerar TODAS as cenas de ação com rig + Mixamo + Flow + edit em Python
   ANTES das cenas normais.
2. Não mandar mais storyboard para aprovação: ir direto ao render (o storyboard pode existir só para mim).
3. Todo elemento do Flow vai para `D:\animeif\biblioteca\flow\` com linha no `INDICE.md`; procurar lá antes de gerar.
4. Todo clipe baixado da Mixamo fica em `blender/assets/mocap/mixamo/` com linha no `INDICE.md` (busca, duração,
   momento-chave medido).
5. Se o crédito do Flow acabar nas DUAS contas: AVISAR o usuário e trabalhar em outra seção enquanto recarrega.
   NUNCA substituir o elemento por um efeito feito em Python.

**Why:** ele quer reaproveitar assets entre vídeos e não quer perder qualidade por falta de crédito; o storyboard já
provou o método.
**How to apply:** ver [[feedback-flow-elementos-realistas]], [[feedback-cenas-acao]], [[reference-flow-mcp]];
pipeline modelo = blender/secoes/acao8.py + blender/tools/acao8_edit.py + producao/acao8_audio.py; pesquisa/13.

6. (18/11, erro do vídeo 03) ANTES de animar qualquer ação: listar cada [AÇÃO N] do roteiro com cenário + elenco
   necessários (do canon, não só do cabeçalho do roteiro) e conferir se existem; o que faltar é criado e mandado
   para aprovação (quadro do cenário / folha do personagem) ANTES de animar. Movimento de corpo = preset da
   Mixamo (andar, levantar, cair, arremessar, estocar...), nunca passos/golpes feitos à mão.
