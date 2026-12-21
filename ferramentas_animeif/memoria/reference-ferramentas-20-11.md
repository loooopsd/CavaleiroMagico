---
name: reference-ferramentas-20-11
description: "Onde ficaram as ferramentas instaladas em 20/11 (rea-video, headroom, curvas do anime.js, ritmo do ouvido, claude-code-setup) e cuidados de cada uma"
metadata:
  node_type: memory
  type: reference
  originSessionId: 7607f4d3-6a6d-4fda-a7c2-e03529c53b72
  modified: 2026-11-20T18:13:34.446Z
---

Instalado a pedido do usuário em 20/11/2026, depois da análise dos 16 links:
- **rea-video:** `C:\Users\user\tools\rea-video\venv\Scripts\rea-video.exe` (ambiente próprio, só ferramentas, offline;
  precisa `PYTHONUTF8=1`). Skill curta do projeto: `animeif-referencia`. A coluna de "origem" do plano não serve para o
  nosso toon; cortes/câmera/áudio servem. Nunca `--vlm` (pago, manda vídeo para a nuvem).
- **headroom:** `C:\Users\user\tools\headroom\venv`, registrado SÓ como MCP no `D:\animeif\.mcp.json` (ferramentas
  `mcp__headroom__*`), telemetria off, `HEADROOM_OFFLINE=1`, `HEADROOM_PROXY_URL` na porta 8797 porque a 8787 é do
  flow-mcp. Sem proxy e sem `headroom wrap`. Usar `headroom_compress` em saída grande (JSON de timeline: −53%).
- **Curvas (anime.js em Python):** `blender/tools/curvas.py` (POP, ENTRADA, SAIDA, CHICOTE, QUIQUE, IMPACTO, MOLA,
  SUAVE, `curva('outBack(2)')`, `stagger`, `chaves`). As edits antigas ainda têm ease próprio; as novas usam este.
- **Ouvido + librosa:** `audio/ouvido/ritmo.py` -> `ouvido.py ataques | batidas | sincronia secXX`.
- **claude-code-setup:** plugin oficial, oferecido pelo cartão do app (o usuário ativa com um clique).
Ver [[feedback-portoes-automaticos]], [[reference-biblioteca-som]], [[reference-flow-mcp]].
