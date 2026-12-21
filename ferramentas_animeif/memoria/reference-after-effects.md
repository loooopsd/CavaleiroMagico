---
name: reference-after-effects
description: "Como automatizar o After Effects 2026 (v26.3) no Anime IF — JSX via AfterFX -r, aerender, limites do GLB animado"
metadata:
  node_type: memory
  type: reference
  originSessionId: ff732df5-6027-4f84-81f1-a670883ada96
  modified: 2026-11-18T04:17:25.942Z
---

Medido em 18/11/2026 (teste de luta do vídeo 03, ver [[projeto-canal-anime-if]]):
- **Rodar script**: `AfterFX.exe -r arquivo.jsx` no After aberto funciona (a ponte MCP "higgsfield-use-after-effects" tem eval desligado). Embrulhar o JSX em try/catch que cria uma comp "ERRO L<linha> <msg>" para ler o erro pelo MCP (`blender/tools/ae_luta.py` faz isso).
- **Renderizar**: `aerender.exe -project x.aep -comp NOME -output y.mp4` (render.start e ae_render_frame do MCP não gravaram nada).
- Pegadinhas do JSX: adicionar o 2º efeito na mesma camada invalida a referência do 1º (buscar pelo nome depois); Shift Channels "Off" = 10; raio do CC Particle Systems II ≤ 1000; após app.project.close usar app.newProject().
- **GLB animado**: o esqueleto só toca depois de escolher à mão Animation Options > Name na camada (não é scriptável); shape keys (morph) NÃO tocam; modelo com esqueleto perde a POSIÇÃO do nó-raiz (mantém o giro) → posicionar pela camada; o After ignora backface culling → tirar a casca do contorno antes de exportar; visual vira 3D realista (sem toon/contorno). Escala: 1 m = 512 px; eixos AE = (X, −Z, Y)·512.
- Blender 5.2: shape key nova nasce com valor 1 (zerar ao criar).
