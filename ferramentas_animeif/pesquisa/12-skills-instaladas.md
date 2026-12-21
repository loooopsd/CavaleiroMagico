# 12 — Skills do Claude Code instaladas (12/11/2026)

> Pesquisa no GitHub de Agent Skills úteis para o motor do Anime IF: Blender por script, ffmpeg, TTS, Shorts,
> thumbs, títulos/SEO, roteiro e motion. As skills ficam no projeto, em `.claude/skills/<nome>/`, e entram
> sozinhas quando o pedido combina com a descrição delas. As nossas próprias (`animeif-*`) ficam na mesma pasta
> e não foram tocadas.

## Como foi feita a escolha
- Para cada candidata: estrelas, último commit, licença, o que faz e se roda scripts.
- Cada SKILL.md instalado foi lido inteiro antes da cópia. **Nenhuma das instaladas tem script**: são só
  texto (instruções e exemplos de código). Nenhuma baixa ou executa código remoto, envia dados ou pede senha/chave.
- Copiado só o `SKILL.md` + o `LICENSE` do repositório (Apache-2.0). O arquivo `_scores.json` de cada pasta
  (nota automática de qualidade do autor) não foi copiado, porque não faz parte da skill.
- Critério principal: servir ao **Blender 5.2** que usamos. A API mudou muito no 5.0 (ações em camadas,
  compositor como node group, Grease Pencil v3). As skills escolhidas foram testadas no 5.x e avisam o que
  quebrou, o que evita código de tutorial antigo.

## Instaladas (7)
Todas vêm do mesmo repositório: **TerminalSkills/skills**
(https://github.com/TerminalSkills/skills), commit `42289059901710441bfa8081c08c3a9f36b93f9c`, licença
**Apache-2.0**, 199 estrelas, último push em 08/11/2026, 1.147 skills no total.

| Skill | Pasta de origem | Para que serve no nosso fluxo |
|---|---|---|
| `blender-animation` | `skills/blender-animation` | Etapas 3 e 5: keyframes, armature/IK, shape keys (rosto), F-Curves, NLA, drivers. Explica a API nova do 5.0 (`channelbag` no lugar de `action.fcurves`), que é onde scripts antigos quebram. |
| `blender-scripting` | `skills/blender-scripting` | Base de `bpy` por linha de comando: `-b --factory-startup --python-exit-code 1`, bmesh, modificadores, curvas, materiais no 5.x. Ajuda em `blender/lib` (sets, characters). |
| `blender-render-automation` | `skills/blender-render-automation` | Etapa 5 (render): EEVEE/Cycles, nome do motor por versão, `media_type` do 5.0, render em sequência PNG, câmera com Track-To, render em lote. |
| `blender-compositing` | `skills/blender-compositing` | Pós no próprio Blender: glare/bloom, color balance, vinheta, alpha over, tabela de migração 4.x → 5.x do compositor (`scene.compositing_node_group`). Útil para brilho de golpes e o "look" do anime. |
| `blender-grease-pencil` | `skills/blender-grease-pencil` | Motion e efeitos 2D dentro da cena: traços por script (API v3), modificador Build para "escrita se revelando" (pergaminho, letreiros), ruído de traço à mão. Cita os tipos Line Art (contorno toon), mas sem receita completa. |
| `ffmpeg` | `skills/ffmpeg` | Etapas 5, 8 e 10: corte com precisão de quadro, concat, `loudnorm` em duas passadas, legenda queimada (ASS), aceleração (`setpts`/`atempo`) para a voz dos Shorts, quadros de thumb, grade de contato para QA. |
| `yt-dlp` | `skills/yt-dlp` | Etapa 1 (pesquisa sem crédito do vidIQ): metadados, views e legendas de vídeos do nicho sem baixar o vídeo (`--dump-json`, `--flat-playlist`, `--skip-download --write-auto-subs`). Lembra que o YouTube agora exige um runtime JS (deno). |

Observações:
- Os exemplos das skills usam bash e caminhos de Linux (`/tmp`). No nosso Windows, trocar pelo caminho do
  `animeif_cfg.py` e pelo `blender.exe` do 5.2. As nossas regras (`FORMULA_MESTRE`, `03-regras-de-estilo`)
  continuam mandando. As skills só ensinam a API.
- A `ffmpeg` usa −16 LUFS como exemplo. O nosso padrão continua **−14 LUFS e true peak ≤ −1 dBTP** (QA em `producao/qa_video.py`).

## Recusadas
| Candidata | Dados | Motivo |
|---|---|---|
| anthropics/skills (oficial) | 193 mil estrelas, push 06/11/2026 | Nada de vídeo/Blender. `skill-creator` já está disponível como skill global (`anthropic-skills:skill-creator`). `algorithmic-art`, `canvas-design` e `slack-gif-creator` ficam fora do fluxo. |
| remotion-dev/skills (oficial do Remotion) | 6,9 mil estrelas, push 11/11/2026 | O fluxo não usa Remotion/React. O motion é feito em Blender/Python (`motion_naruto.py`). Instalar só faria sentido se migrássemos o motion para Remotion. |
| TerminalSkills `remotion-video-toolkit` | Apache-2.0 | Mesmo motivo. Além disso, baixa o Chrome Headless Shell no primeiro render. |
| TMHSDigital/Blender-Developer-Tools | 20 estrelas, push 03/11/2026 | Licença **CC BY-NC-ND 4.0**, que proíbe uso comercial e o canal é monetizado. |
| AgriciDaniel/claude-youtube | 751 estrelas, MIT, último commit 10/04/2026 | Os scripts pedem `YOUTUBE_API_KEY`/OAuth (credenciais). Os gatilhos são amplos demais ("video", "script", "channel", "shorts") e tomariam conta de quase todo pedido do projeto, inclusive das skills `animeif-*`. O vidIQ MCP e `pesquisa/05`–`07` já cobrem SEO, títulos e thumbs. |
| kenneth-liao/ai-launchpad-marketplace (`title`, `hook`, `thumbnail`) | 127 estrelas | **Sem licença** (todos os direitos reservados). |
| charlie947/social-media-skills `youtube-thumbnail` | 4,7 mil estrelas, MIT | Feita para thumb com foto do criador + 3–5 palavras de texto via Gemini. Contraria o nosso padrão (stickman da THUMB01, **sem texto**, Google Flow). |
| digitalsamba/claude-code-video-toolkit (`ffmpeg`, `moviepy`, `elevenlabs`…) | 2,5 mil estrelas, MIT | Voltado a projetos Remotion. As skills de IA (ElevenLabs, LTX2, Qwen) pedem chave de API ou GPU na nuvem. A `ffmpeg` da TerminalSkills é mais completa. |
| curiositech/some_claude_skills `video-processing-editing` | 268 estrelas, MIT | Traz 7 scripts Python (~170 KB) que repetem o que já temos (`finalize.py`, `qa_video.py`, `short_montar.py`). A `sound-engineer` é áudio de games (Wwise/FMOD) e usa a ferramenta do ElevenLabs. |
| OpenMontage | 80 mil estrelas | Licença AGPL-3.0, e é um framework inteiro, não uma skill avulsa. |
| sundial-org/awesome-openclaw-skills `ffmpeg-video-editor` | 674 estrelas | Sem licença, feita para OpenClaw e parada desde 03/2026. |
| TerminalSkills `whisper` | Apache-2.0 | Redundante: o WhisperX já está configurado e documentado (`audio/alinhar_palavras.py`). |
| TerminalSkills `blender-vse-pipeline` | Apache-2.0 | A montagem é feita por ffmpeg + Premiere, não pelo VSE do Blender. |
| TerminalSkills `youtube-marketing` | Apache-2.0 | Genérica, com foco em upload via API (OAuth). Sem ganho sobre as regras D1–D12 e o vidIQ. |
| ahujasid/blender-mcp | 34 mil estrelas | É um MCP, não uma skill, e já usamos o MCP oficial do Blender (`pesquisa/11`). |
| travisvn/awesome-claude-skills, ComposioHQ/awesome-claude-skills | listas | Só listas. Serviram para achar candidatas. |

## Como atualizar
Repetir a cópia a partir de um clone novo do TerminalSkills/skills, ler o diff do `SKILL.md` antes de
substituir e atualizar o commit nesta página.
