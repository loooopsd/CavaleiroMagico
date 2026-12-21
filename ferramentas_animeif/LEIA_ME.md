# Ferramentas herdadas do Anime IF (canal encerrado em 19/12/2026)

O Anime IF fazia vídeos de what-if de anime em Blender (cenas 3D, personagens "stickman", lutas com rig e mocap).
Como o Cavaleiro Mágico também é Blender com boneco 2D de cabeça branca, o motor 3D e os fiscais de qualidade
vieram para cá. Tudo foi **movido** (não copiado). Os scripts foram escritos para `D:\animeif` e não foram testados aqui.
Ajustar os caminhos fixos e o `animeif_cfg.py` antes de usar. Os personagens e cenários de anime foram apagados de propósito
(nada disso serve ao canal medieval). O boneco aprovado do canal continua sendo o `HEROI_base` do `CLAUDE.md` daqui.

## O que tem aqui
| Pasta | Conteúdo |
|---|---|
| `blender/lib/` | `core.py`, `director.py` (câmera e cortes), `rig.py`, `mocap.py`, `anim.py`, `acao.py`, `runner.py`, `secao.py`, **`olho_rig.py` e `olho.py`** (fiscais: câmera dentro de parede, nuca, personagem que flutua ou atravessa), `zfight.py` (superfícies que piscam), `luta_v09.py`, `fx_v09.py` (aura, tremor, impact frame, faíscas), `destroco_v09.py` (golpe grande destrói cenário) |
| `blender/tools/` | `curvas.py` (curvas de animação, nunca linear), `previa_trecho.py` (prévia barata só do trecho), `olho_design.py`, `finalize.py` (mp4 + stems para o Premiere), `montar.py`, `tira.ps1` (tira de quadros seguidos), `grade.ps1`, `render_vertical.*`, `luta_edit.py`, `luta_rig_edit.py`, `analisar_acao.py`, filas de render (`fila.ps1`, `gpu_fila.py`), `exportar_premiere.py`, `ae_luta.py` |
| `blender/OLHO.md` | como o "olho espacial" funciona |
| `blender/assets/mocap/` | clipes da Mixamo (soco, chute, esquiva, corrida, pulo, rugido, voo) + Quaternius e um `INDICE.md` com o momento-chave de cada um. Para espada, usar `power_slash` e `jump_attack` como base e ajustar. |
| `elementos_flow/` | elementos de efeito em fundo preto (chuva, brasas, detritos, domo de luz) gerados no Flow, prontos para somar |
| `producao/` | `portoes.py` (roda todas as checagens), `pipeline.py`, `recorte_verde.py` (recorta o fundo verde do Flow), `folha_*.py` (folhas de contato) |
| `pesquisa/` | `02-pipeline-blender`, `13-coreografia-acao` (como coreografar luta), `ref_acao`, e os registros de GitHub/MCPs/skills |
| `memoria/` | os feedbacks do dono sobre câmera, nada atravessar, nada flutuar, cenário e luz, prévia antes do render, luta e destruição, flicker do rig |

As skills `blender-animation`, `blender-compositing`, `blender-grease-pencil`, `blender-render-automation` e `blender-scripting`
foram para `D:\medieval\.claude\skills\`. O MCP do Blender já existe na máquina.

## Regras que mais custaram ponto no Anime IF (valem para qualquer Blender de vídeo)
1. **Nada pisca** (risco de epilepsia): sem superfícies coplanares (subir ≥ 1 cm), clarões espaçados.
2. **Nada atravessa nada e nada flutua**: pés no chão, corpo fora de cadeira e parede, objetos na mão com `hold`.
3. **Nunca câmera na nuca** num diálogo; personagem nunca aparece do nada (entra andando ou já está antes do corte).
4. Esconder por **escala** (`D.show`), nunca ocultar a árvore inteira com chave solta (corpo invisível).
5. Fluxo de correção: olho espacial → `previa_trecho.py` (50%, só o trecho) → render 100% numa rodada só.
6. Conferir **no quadro** antes de dizer que corrigiu (recorte ampliado), nunca de memória.

## Fora desta pasta
- `C:\Users\user\tools\animeif_compartilhado\`: pontuação de feedback, hooks de economia de tokens, QA de pisca (`qa_video.py`), `uso_tokens.py`, `yt_analytics.py`, a `FORMULA_MESTRE.md` (o fluxo de 11 etapas do Anime IF, como modelo).
- `D:\animeifmusic\_ferramentas_animeif\`: `ouvido` (busca de SFX por texto, batidas da música), conferência de SFX, geradores de som.
