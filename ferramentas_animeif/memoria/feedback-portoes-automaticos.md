---
name: feedback-portoes-automaticos
description: Desde 20/11 as 4 categorias que mais tiram ponto têm checagem automática no pipeline; regra escrita sem checagem não conta
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7607f4d3-6a6d-4fda-a7c2-e03529c53b72
  modified: 2026-11-20T19:11:43.313Z
---

(20/11/2026) O usuário pediu que as verificações virassem automáticas no pipeline. Minha autoanálise: eu repetia
erros conhecidos porque a regra existia só como texto (ex.: a skill já mandava conferir nomes à mão e eu não fazia).
Portões, todos na skill animeif-render-secao:
- Pronúncia: `audio/conferir_pronuncia.py secXX` (Whisper em cada fala; REFAZER/ouvir/MUDA; código 1 = não renderizar).
- SFX: `producao/conferir_sfx.py` chamado no salvar() da base de som; `tela=` obrigatório, LITERAL, EXCESSO; vídeo 04+ com `V.ESTRITO = True`.
- Colisão: olho_rig mede TODO o cenário sólido (antes a lista de obstáculos era vazia nas lutas); só ator em quadro.
- Pisca: `qa_video` com filtro photosensitivity (≥8 reprova, 5–8 avisa), rodar já na prévia.

Desde 20/11 também: `producao/portoes.py secXX` (skill animeif-portoes) junta tudo; hooks em `.claude/settings.json`
(portao_render bloqueia render sem pronúncia do vídeo 04 em diante; sem_busca_renders); `CLAUDE.md` na raiz;
subagente `.claude/agents/revisor.md` (sonnet, só a pedido).

**Why:** atravessa −14, pisca −10, sfx_literal −10, pronúncia −6 no v03 v1 ([[feedback-pontuacao]], [[feedback-erros-v03]]).
**How to apply:** todo erro novo que o usuário apontar duas vezes vira checagem em código, não só linha em regra.
Ver [[feedback-metricas-na-montagem]], [[feedback-olho-ouvido-sempre]].
