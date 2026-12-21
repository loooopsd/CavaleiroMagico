# 08 — Ferramentas do GitHub para acelerar o pipeline (pesquisa de 12/11/2026)

Pesquisa feita na web e no GitHub. **Nada foi instalado.**

**Como ler os números:**
- **Estrelas** e **último push** foram lidos em 12/11/2026 pela API do GitHub ou pelo espelho ungh.cc. "Último push" é a data da última vez que alguém mandou código ao repositório, o que na prática equivale ao último commit.
- A **licença** só aparece quando eu a vi (pela API ou no README). "não conferida" quer dizer que eu não vi.
- ⚠ **ABANDONADO** = mais de 12 meses sem push, ou repositório arquivado (só leitura).

---

## TOP 10 (em ordem de impacto no nosso pipeline)

### 1. QA automático com filtros que o ffmpeg já tem, mais uma checagem de enquadramento dentro do Blender
- **O que é.** O ffmpeg já tem filtros que avisam sozinhos sobre problemas: `freezedetect` (imagem congelada), `blackdetect` (tela preta), `ebur128` (volume em LUFS e pico real) e `astats` (áudio estourado). Dentro do Blender, a função `bpy_extras.object_utils.world_to_camera_view` diz, quadro a quadro, se a cabeça ou as mãos de um personagem saíram do quadro.
- **O que melhora.** Troca a conferência manual de tiras de quadros por um relatório automático: "quadro 1234 congelado 0,8 s", "Naruto 30% fora do quadro em 2:14", "pico −0,3 dBTP". A tira de quadros continua, mas só para os trechos marcados. Estimativa: corta a maior parte do tempo de QA visual e pega erros da regra "nada congelado" (feedback-personagens-vivos) antes de você ver.
- **Instalação no Windows.** Nenhuma, porque o ffmpeg e o Blender já estão no PC. É só escrever um `qa_render.py`.
- **Riscos.** Nenhum. O `freezedetect` precisa de ajuste de sensibilidade (parâmetros `n` e `d`) para não acusar planos parados de propósito.

### 2. WhisperX — https://github.com/m-bain/whisperX
- **Números.** 25,2 mil estrelas, último push em 22/10/2026, licença BSD-2-Clause.
- **O que melhora.** Dá o tempo de cada palavra com precisão, alinhando o áudio a um modelo fonético (wav2vec2). Hoje o projeto usa `whisper-base.en` pelo `transformers` na CPU (em `audio/tts_tomadas.py` e `ouvido/conferir_falas.py`). O WhisperX roda na GPU (RTX 3060), via faster-whisper. Serve para três coisas:
  1. as legendas que aparecem palavra a palavra nos Shorts;
  2. ancorar SFX e cortes na palavra exata;
  3. conferir se o TTS falou o texto certo.
- **Instalação.** Média. Funciona no Python 3.10 a 3.13 (`requires-python >=3.10,<3.14`), mas exige `torch 2.8.x` com CUDA. Recomendo um ambiente separado (venv ou uv) para não mexer no torch-CPU do "ouvido".
- **Riscos.** Números e símbolos ("2014.", "£13") ficam sem tempo. O pyannote (que separa quem está falando) é opcional e pede token do Hugging Face, e para nós não é preciso.
- **Alternativa.** stable-ts tinha a melhor função `align()` com texto conhecido, mas foi ⚠ **ARQUIVADO em 30/05/2026**. Não usar.

### 3. Render mais rápido sem comprar nada: várias instâncias do Blender e cache por plano
- **Render em paralelo.** Várias fontes de fórum relatam que o Eevee rende mais com 2 ou 3 Blenders headless ao mesmo tempo na mesma GPU, cada um com uma faixa de quadros. Isso usa as opções de saída "sem sobrescrever" e "placeholder", para um processo não pegar o quadro que outro já está fazendo. O ganho é relatado por usuários e não foi verificado. Precisa medir no nosso PC, porque 12 GB de VRAM limitam quantas instâncias cabem.
- **Cache por plano.** Guardar um hash do código e dos dados de cada plano e só re-renderizar os planos cujo hash mudou. Isso resolve a dor de "re-renderizar a seção inteira por um ajuste pequeno". É código nosso, sem dependências.
- **Rascunho rápido para QA.** Usar `bpy.ops.render.opengl` (render do viewport) ou Workbench em baixa resolução. Leva segundos por plano, em vez de ~1 s por quadro.
- **Opcional: Flamenco.** É o gerenciador de render oficial da Blender (https://projects.blender.org/studio/flamenco), com 49 estrelas no projects.blender.org e atualizado em 29/10/2026. Licença GPL (aberta). Dá fila de jobs e retomada. Num PC só, é exagero; o script de instâncias resolve.
- **Riscos.** "Persistent Data" acelera, mas tem histórico de bugs com armaduras e motion blur (issues #125594 e #96822). Só ligar depois de um teste.

### 4. MCP oficial do Blender (Blender Lab) — https://projects.blender.org/lab/blender_mcp
- **Números.** 37 estrelas no projects.blender.org, último commit em 29/09/2026, versão v1.0.3 de 11/09/2026, licença GPL-3.0-or-later. É feito pelos desenvolvedores do Blender e foi lançado junto com o conector Blender do Claude em 28/04/2026.
- **O que melhora.** Deixa o Claude Code inspecionar a cena: objetos, poses, modificadores e erros. Seis ferramentas têm versão "_for_cli", que abre um .blend num Blender em segundo plano. Isso serve para auditar um .blend nosso sem a interface aberta, por exemplo para descobrir por que um personagem atravessa a parede, sem reconstruir tudo por script.
- **Instalação.** Fácil (um add-on mais a configuração do MCP). Exige Blender 5.1 ou mais novo; temos o 5.2.
- **Riscos.** O código escrito pelo modelo roda "sem proteções" dentro do Blender. Salvar antes de usar.
- **Alternativa da comunidade.** `ahujasid/blender-mcp`, hoje "MCP for Blender": https://github.com/ahujasid/mcp-for-blender. Tem 34,1 mil estrelas, push hoje (12/11/2026), licença MIT. Os pontos contra:
  - 4 CVEs publicados em 2026;
  - o socket não tem senha;
  - telemetria anônima ligada por padrão (desliga com `DISABLE_TELEMETRY=true`);
  - o foco dele é gerar e baixar assets, coisa de que não precisamos.

  Prefira o oficial.

### 5. Upload e agendamento automático no YouTube
- **CLI: porjo/youtubeuploader** — https://github.com/porjo/youtubeuploader. 894 estrelas, último push em 07/08/2026, licença Apache-2.0. Tem binário pronto para Windows. Sobe o vídeo com título, descrição e tags vindos de um JSON (`-metaJSON`), agenda pela chave `publishAt`, e também envia thumbnail (`-thumbnail`), legenda (`-caption`) e playlist. Isso automatiza todo o fim do pipeline: vídeo, 3 Shorts, capítulos na descrição e agendamento.
- **MCP: anwerj/youtube-uploader-mcp** — https://github.com/anwerj/youtube-uploader-mcp. 68 estrelas, último push em 31/10/2026, licença MIT. É um .exe para Windows. Tem as ferramentas `upload_video` (com agendamento) e `update_video` (thumbnail, legenda, playlist, visibilidade e a marcação de "conteúdo sintético").
- **Riscos importantes:**
  - Um projeto da API do Google que não passou por auditoria sobe os vídeos **travados como privados**, como avisa o README do porjo. É preciso pedir a auditoria gratuita da API do YouTube, ou subir como privado e liberar à mão.
  - Cota padrão: ~6 uploads por dia (1.600 unidades cada, de 10.000).
  - Os dois pedem um `client_secret.json` do Google Cloud.
  - O instalador "one-liner" do anwerj roda um script baixado com `-ExecutionPolicy Bypass`. Prefira baixar o .exe da página de Releases.
  - O MCP tem poucos usuários e guarda o token de acesso ao canal.
- **Antes de instalar.** O MCP do vidIQ que já usamos tem `vidiq_video_upload`, `vidiq_update_video`, `vidiq_update_video_thumbnail` e `vidiq_generate_video_chapters`. Vale conferir se essas ferramentas gastam créditos; se não gastarem, pode nem precisar de outra coisa.

### 6. Pesquisa de tema e título sem gastar créditos do vidIQ
- **kirbah/mcp-youtube** — https://github.com/kirbah/mcp-youtube. 33 estrelas, último push em 01/11/2026, licença MIT. É um MCP sobre a API oficial do YouTube. Detalhes, estatísticas de canal e vídeos em alta custam 1 unidade de cota (são 10.000 grátis por dia), e a transcrição custa 0. Pede uma chave da API do YouTube, que é gratuita.
- **yt-dlp** — https://github.com/yt-dlp/yt-dlp. 207 mil estrelas, push em 04/11/2026, licença Unlicense. Já usamos.
- **youtube-transcript-api** — https://github.com/jdepoix/youtube-transcript-api. 8,6 mil estrelas, push em 09/11/2026, licença MIT. Pega legendas de concorrentes sem browser.
- **O que melhora.** Reserva os 150 créditos do vidIQ para o que só ele tem (outliers, score de título) e faz o garimpo grosso de graça.
- **Riscos.** As transcrições usam caminho não oficial, então podem limitar ou bloquear em uso pesado. O pytrends (Google Trends) está ⚠ **ABANDONADO** (push em 08/2024).

### 7. Thumbnails locais e consistentes: ComfyUI + Qwen-Image-Edit-2511 + comfyui-mcp-server
- **ComfyUI** — https://github.com/Comfy-Org/ComfyUI. 146 mil estrelas, push hoje, licença GPL-3.0. Tem versão portátil para Windows.
- **Qwen-Image / Qwen-Image-Edit** — https://github.com/QwenLM/Qwen-Image. 8,5 mil estrelas, push em 10/02/2026, licença Apache-2.0, ou seja, uso comercial liberado. A versão **Edit-2511** aceita várias imagens de referência e melhorou muito a "consistência de personagem". Dá para passar a THUMB01_FINAL_APROVADA como referência do estilo do stickman.
- **joenorton/comfyui-mcp-server** — https://github.com/joenorton/comfyui-mcp-server. 413 estrelas, push em 17/02/2026, licença Apache-2.0. Liga o Claude Code ao ComfyUI.
- **Ideia forte para o nosso caso.** Renderizar no Blender a pose real dos personagens (já temos os modelos), em alta resolução, e usar o Edit só para estilizar e montar o fundo. A composição deixa de ser sorte e passa a ser controlada.
- **O que melhora.** Acaba com a loteria das muitas tentativas no Flow: as gerações são ilimitadas e grátis, e a referência é sempre a mesma.
- **Instalação.** Média para alta. Os modelos são grandes, e na RTX 3060 de 12 GB é preciso versão quantizada (FP8, GGUF ou Nunchaku 4-bit: https://github.com/nunchaku-tech/nunchaku, 4,0 mil estrelas, push em 09/2026).
- **Riscos.** O README do Qwen não informa VRAM oficial. Cada imagem é bem mais lenta que no Flow. O Flow continua como plano B.

### 8. OpenTimelineIO — https://github.com/AcademySoftwareFoundation/OpenTimelineIO
- **Números.** 2,1 mil estrelas, push em 10/11/2026, licença Apache-2.0. Para o Premiere, usa o adaptador `otio-fcp-adapter` (formato FCP7 XML), que é o caminho que a Adobe recomenda.
- **O que melhora.** O `finalize.py` passaria a gerar também uma **sequência pronta para o Premiere**: trilha de voz, de SFX pontuais, de ambiente e de música, cada clipe no lugar certo e com marcadores nos cues. Você abriria a mixagem já montada, em vez de remontar à mão. No caminho de volta, o mesmo formato permite ler a sua mixagem final.
- **Instalação.** Fácil (pip). Nada roda dentro do Premiere.
- **Riscos.** Os ganhos de volume por clipe podem não passar 100% pelo XML. É preciso testar com um vídeo.
- **Alternativa mais poderosa e mais arriscada.** Os MCPs de Premiere:
  - `hetpatel-11/Adobe_Premiere_Pro_MCP` (858 estrelas, push em 02/11/2026, licença MIT): 283 ferramentas, incluindo volume e keyframes de áudio, ducking e importação de XML. Mas no Windows só tem "teste de fumaça" (o que é validado de verdade é o macOS), a telemetria vem ligada, o painel CEP é autoassinado e a API de scripts do Premiere está sendo descontinuada.
  - `leancoderkavy/premiere-pro-mcp` (518 estrelas, push hoje, licença MIT).

### 9. pycaps — https://github.com/francozanardi/pycaps
- **Números.** 231 estrelas, push em 30/09/2026, licença MIT.
- **O que melhora.** Legendas com estilo em CSS e animação por palavra (pop, fade, slide), com templates prontos. Aceita os tempos que já temos (`--transcript` em `whisper_json`), então junta direto com o WhisperX do item 2. Substitui ou simplifica a legenda pop-in feita à mão em `producao/short_montar.py`.
- **Instalação.** Média. O README pede Python 3.10 a 3.12 (não o 3.13, então precisa de ambiente separado), ffmpeg e Playwright com Chromium. O README não fala de Windows.
- **Riscos.** Projeto pequeno. Se travar, a nossa legenda atual continua funcionando.

### 10. Kinocut (ex-mcp-video) — https://github.com/KyaniteLabs/kinocut
- **Números.** 267 estrelas, push hoje (12/11/2026), licença Apache-2.0.
- **O que é.** Um MCP local de edição em ffmpeg (versão 2.0.1). Tem checagens de qualidade (loudness, tela preta, silêncio e um relatório de "pode publicar ou não"), Shorts verticais, mixagem com ducking e legendas. O README diz: "tudo roda na sua máquina, sem conta, sem upload, sem créditos". Funciona no Windows.
- **O que melhora.** Dá ao Claude Code ferramentas de vídeo prontas e testadas, em vez de montar comandos ffmpeg na mão a cada vez. A parte mais útil é o `release-checkpoint` como portão final antes de entregar o vídeo.
- **Instalação.** Fácil: `uvx --from kinocut==2.0.1 kino --mcp`. Pede Python 3.11 ou mais novo e ffmpeg no PATH.
- **Riscos.** Foi renomeado em 07/2026 e muda rápido. O README não fala de telemetria. Sobrepõe-se ao que o nosso `finalize.py` já faz, então usar só as partes de QA.

---

## Tabela completa (agrupada por etapa do pipeline)

A coluna "Abandonado?" usa como regra mais de 12 meses sem push ou repositório arquivado.

### Pesquisa de tema / títulos

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos / Abandonado? |
|---|---|---|---|---|---|---|---|
| kirbah/mcp-youtube | github.com/kirbah/mcp-youtube | 33 | 01/11/2026 | MIT | Busca, estatísticas e transcrições pela API oficial (1 unidade de cota) | Fácil (npx), chave API grátis | Projeto pequeno |
| anaisbetts/mcp-youtube | github.com/anaisbetts/mcp-youtube | 552 | 16/08/2026 | MIT | Só transcrições (via yt-dlp) | Fácil | Escopo pequeno |
| mrsknetwork/ytmcp | github.com/mrsknetwork/ytmcp | 6 | 23/07/2026 | não conferida | Transcrições sem chave | Fácil | Muito pequeno |
| labeveryday/youtube-mcp-server-enhanced | github.com/labeveryday/youtube-mcp-server-enhanced | 6 | 24/08/2025 | não conferida | Métricas e transcrições sem chave | Fácil | ⚠ ABANDONADO |
| i1s-abhishek/youtube-studio-mcp | github.com/i1s-abhishek/youtube-studio-mcp | 20 | 20/04/2026 | não conferida | Analytics do próprio canal (OAuth): retenção etc. | Média (OAuth) | Pequeno. O CTR pode não vir pela API pública |
| youtube-transcript-api | github.com/jdepoix/youtube-transcript-api | 8,6 mil | 09/11/2026 | MIT | Legendas de concorrentes | Fácil (pip) | Caminho não oficial, pode bloquear |
| yt-dlp | github.com/yt-dlp/yt-dlp | 207 mil | 04/11/2026 | Unlicense | Busca e metadados (já usado) | Já instalado | — |
| pytrends | github.com/GeneralMills/pytrends | 3,7 mil | 10/08/2024 | não conferida | Google Trends | Fácil | ⚠ ABANDONADO |
| Test & Compare (YouTube Studio) | recurso nativo | — | — | grátis | A/B de até 3 thumbs e, desde o fim de 2025, de títulos | Nenhuma | Liberação gradual por canal. O "A/B de thumbnail" do pedido se resolve aqui, sem ferramenta externa |

### Roteiro / Claude Code skills e agentes

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| digitalsamba/claude-code-video-toolkit | github.com/digitalsamba/claude-code-video-toolkit | 2,5 mil | 11/11/2026 | MIT | Fonte de **ideias** para copiar: `qc` (congelamento, loudness, layout), `sync_check` (SFX x movimento), `contact_sheet`, `youtube_upload`, `sfx_search` | Média (Node 22+) | Baseado em Remotion. Várias ferramentas usam serviços pagos (ElevenLabs, Modal). Não serve inteiro para Blender |
| remotion-dev/remotion (+ skill oficial) | github.com/remotion-dev/remotion | 72,7 mil | 12/11/2026 | própria (NOASSERTION) | Motion graphics e legendas em React | Média | Licença própria: grátis para pessoa física e times pequenos, conferir antes |
| hkuds/cli-anything (skill cli-anything-blender) | github.com/hkuds/cli-anything | 58,4 mil | 22/09/2026 | não conferida | Transforma programas (Blender incluído) em CLI para agentes | Média | Genérico, pouco ganho sobre os nossos scripts |
| kevinbadi/blender-skills | github.com/kevinbadi/blender-skills | 271 | 04/04/2026 | não conferida | Skills de Blender (produto, câmera) | Fácil | Depende do blender-mcp, foco em produto 3D |
| Dev-GOM/claude-code-marketplace (blender-toolkit) | github.com/Dev-GOM/claude-code-marketplace | 97 | 17/01/2026 | não conferida | Plugin com animação em bpy | Fácil | Pequeno. Ler o SKILL.md antes, porque roda Python |
| op7418/Youtube-clipper-skill | github.com/op7418/Youtube-clipper-skill | 2,3 mil | 22/01/2026 | MIT | Corta vídeos longos em clipes | Fácil | Feito para vídeo gravado, não nos serve muito |
| agricidaniel/claude-video | github.com/agricidaniel/claude-video | 34 | 06/04/2026 | não conferida | Suíte de vídeo para o Claude Code (shortform, legendas) | Média | Pequeno, usa Veo (pago) |

### Personagens / cena no Blender

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| Blender Lab MCP (oficial) | projects.blender.org/lab/blender_mcp | 37 | 29/09/2026 | GPL-3.0+ | Inspecionar e depurar cenas, ferramentas `_for_cli` em segundo plano | Fácil | Código roda sem proteções |
| MCP for Blender (ex-ahujasid/blender-mcp) | github.com/ahujasid/mcp-for-blender | 34,1 mil | 12/11/2026 | MIT | Controle ao vivo, assets externos | Fácil | 4 CVEs em 2026, socket sem senha, telemetria ligada por padrão |
| sandraschi/blender-mcp | github.com/sandraschi/blender-mcp | 66 | 29/10/2026 | MIT | MCP headless (renders, VSE) | Média | Pequeno, uma pessoa só |

### Render (velocidade)

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| Várias instâncias + placeholder/no-overwrite + cache por plano | (técnica, código nosso) | — | — | — | Paralelizar e não refazer o que não mudou | Script nosso | Ganho do paralelo precisa ser medido (VRAM) |
| Flamenco | projects.blender.org/studio/flamenco | 49 | 29/10/2026 | GPL | Fila de render e retomada | Média | Exagero para 1 PC |
| renamedquery/blender-multi-instance-rendering | github.com/renamedquery/blender-multi-instance-rendering | 6 | 19/08/2022 | não conferida | Script de multi-instância | Fácil | ⚠ ABANDONADO. Copiar a ideia, não o código |
| Pseudo Rendering Farm (add-on) | extensions.blender.org/add-ons/pseudo-rendering-farm | — | — | não conferida | Abre vários Blenders em paralelo | Fácil | Não conferido |

### QA dos renders

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| Filtros ffmpeg: freezedetect, blackdetect, ebur128, astats | ffmpeg.org/ffmpeg-filters.html | — | — | LGPL/GPL | Congelado, tela preta, LUFS, clipping | Nenhuma | Ajustar a sensibilidade |
| world_to_camera_view (bpy) | API do Blender | — | — | GPL | Personagem fora do quadro, mãos fora | Nenhuma | — |
| PySceneDetect | github.com/Breakthrough/PySceneDetect | 5,4 mil | 10/11/2026 | BSD-3 | Lista de cortes, plano que durou demais | Fácil (pip) | — |
| Kinocut (ex-mcp-video) | github.com/KyaniteLabs/kinocut | 267 | 12/11/2026 | Apache-2.0 | `video_qc_ops` e `release-checkpoint` | Fácil (uvx) | Muda rápido |
| ffmpeg-quality-metrics | github.com/slhck/ffmpeg-quality-metrics | 562 | 25/10/2026 | não conferida | Comparar versão nova x antiga (SSIM/VMAF) para achar só o que mudou | Fácil | — |
| Netflix/vmaf | github.com/Netflix/vmaf | 5,6 mil | 02/11/2026 | não conferida | Qualidade da compressão | Média | Pouco ganho para nós |

### Voz / tempo das palavras / legendas

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| WhisperX | github.com/m-bain/whisperX | 25,2 mil | 22/10/2026 | BSD-2 | Tempo por palavra na GPU | Média (torch 2.8 CUDA) | Números sem tempo |
| faster-whisper | github.com/SYSTRAN/faster-whisper | 26,7 mil | 12/11/2026 | MIT | Transcrição 4x+ mais rápida, base do WhisperX | Fácil | — |
| ctc-forced-aligner | github.com/MahmoudAshraf97/ctc-forced-aligner | 575 | 07/09/2026 | BSD-2 | Alinha o **texto exato do roteiro** ao áudio | Fácil | ⚠ Modelo padrão é CC-BY-NC (sem uso comercial). Trocar o modelo |
| stable-ts | github.com/jianfch/stable-ts | 2,3 mil | 30/05/2026 | MIT | `align()` com texto conhecido | Fácil | ⚠ ARQUIVADO em 30/05/2026 |
| whisper-timestamped | github.com/linto-ai/whisper-timestamped | 2,9 mil | 28/09/2026 | AGPL-3.0 | Tempo por palavra | Fácil | AGPL (copyleft forte) |
| Montreal Forced Aligner | github.com/MontrealCorpusTools/Montreal-Forced-Aligner | 1,9 mil | 22/10/2026 | não conferida | Alinhamento fonético muito preciso | Alta (conda/Kaldi) | Pesado demais para nós |
| aeneas | github.com/readbeyond/aeneas | 2,9 mil | 25/07/2026 | não conferida | Alinhamento texto x áudio clássico | Alta no Windows | Tecnologia antiga |
| silero-vad | github.com/snakers4/silero-vad | 10,6 mil | 22/10/2026 | não conferida | Achar pausas e silêncios (cortar respiros, medir a pausa da punchline) | Fácil | — |
| pycaps | github.com/francozanardi/pycaps | 231 | 30/09/2026 | MIT | Legendas pop-in com CSS para Shorts | Média (Py ≤3.12, Playwright) | Windows não citado |
| subsai | github.com/absadiki/subsai | 1,7 mil | 20/04/2026 | não conferida | Interface para gerar SRT | Fácil | Pouco ganho |
| openai/whisper | github.com/openai/whisper | 112 mil | 31/08/2026 | não conferida | (é o que usamos hoje, via transformers) | — | Lento na CPU |

### TTS local (alternativa ao modelo grátis da Fish Audio)

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| fish-speech | github.com/fishaudio/fish-speech | 33,7 mil | 11/11/2026 | Fish Audio Community License (pesos S2-Pro: Research License) | Rodar o modelo da Fish localmente | Alta | **Uso comercial não claro**, conferir o LICENSE |
| chatterbox | github.com/resemble-ai/chatterbox | 27,8 mil | 04/11/2026 | não conferida | TTS local com clonagem | Média | Conferir a licença |
| kokoro | github.com/hexgrad/kokoro | 10,1 mil | 06/08/2025 | não conferida | TTS leve e rápido | Fácil | ⚠ ABANDONADO (o repositório; o modelo está no Hugging Face) |
| Zonos | github.com/Zyphra/Zonos | 7,2 mil | 05/03/2025 | não conferida | TTS expressivo | Média | ⚠ ABANDONADO |

### Som: SFX, música, loudness

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| CLAP (LAION) | github.com/LAION-AI/CLAP | 2,3 mil | 15/05/2025 | CC0-1.0 | (já usamos no "ouvido", via transformers) | — | ⚠ repositório ABANDONADO, mas os modelos no HF funcionam |
| microsoft/CLAP | github.com/microsoft/CLAP | 679 | 18/09/2024 | MIT | Outro CLAP | — | ⚠ ARQUIVADO |
| panns_inference | github.com/qiuqiangkong/panns_inference | 276 | 05/03/2024 | não conferida | Etiquetar sons | Fácil | ⚠ ABANDONADO. O AST que já usamos cobre isso |
| Demucs (fork mantido) | github.com/adefossez/demucs | 3,5 mil | 26/10/2026 | MIT | Separar a música em stems (bateria, baixo etc.) para cortar e encaixar o clímax melhor, ou tirar vocal de faixa | Média (torch) | O original facebookresearch/demucs está ⚠ ARQUIVADO (push em 04/2024) |
| python-audio-separator | github.com/nomadkaraoke/python-audio-separator | 1,5 mil | 29/10/2026 | MIT | CLI com vários modelos de separação (MDX, Roformer, Demucs) | Média | Licença de cada modelo varia |
| Ultimate Vocal Remover GUI | github.com/Anjok07/ultimatevocalremovergui | 27,1 mil | 06/10/2026 | não conferida | Mesma coisa, com interface | Fácil (instalador) | — |
| pyloudnorm | github.com/csteinmetz1/pyloudnorm | 792 | 04/01/2026 | MIT | Medir LUFS em Python | Fácil | — |
| ffmpeg-normalize | github.com/slhck/ffmpeg-normalize | 1,5 mil | 09/11/2026 | NOASSERTION | Normalização em 2 passadas | Fácil | Nosso finalize já faz ganho fixo |
| freesound-python | github.com/MTG/freesound-python | 159 | 22/10/2026 | não conferida | Buscar SFX CC0/CC-BY pela API do Freesound | Fácil | Chave grátis, conferir licença de cada som |
| MMAudio | github.com/hkchengrex/MMAudio | 2,3 mil | 23/02/2026 | MIT (código) | Gera foley a partir do vídeo | Média | Pesos com licença à parte (conferir) |
| HunyuanVideo-Foley | github.com/Tencent-Hunyuan/HunyuanVideo-Foley | 1,1 mil | 28/09/2025 | NOASSERTION (licença Tencent) | Foley a partir do vídeo | Alta (VRAM) | ⚠ ABANDONADO e com licença restritiva |
| stable-audio-tools | github.com/Stability-AI/stable-audio-tools | 3,9 mil | 01/11/2026 | não conferida | Gerar SFX a partir de texto | Média | Pesos com licença comunitária Stability |
| foley (PyPI) | pypi.org/project/foley | — | — | MIT | LLM separa a cena em eventos sonoros e busca com CLAP. **Mesma ideia do nosso cue script automático**; o posicionamento ainda está "no futuro" | Fácil | Repositório não encontrado, sem estrelas visíveis |

**Observação sobre SFX automático.** Não achei nenhuma ferramenta pronta que faça "ler o roteiro, achar o som certo e colocar no quadro certo" bem o bastante. O caminho mais curto é juntar peças que já temos ou que estão nesta lista:
1. tempo das palavras (WhisperX);
2. busca no "ouvido" com CLAP, que já temos;
3. os eventos de animação que o próprio script do Blender conhece (contato do pé, impacto);
4. as regras de nível do `feedback-sound-design`.

Com isso, o cue script passa a ser gerado e não escrito à mão.

### Edição / montagem / Premiere

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| OpenTimelineIO (+ otio-fcp-adapter) | github.com/AcademySoftwareFoundation/OpenTimelineIO | 2,1 mil | 10/11/2026 | Apache-2.0 | Sequência pronta para o Premiere (FCP7 XML) | Fácil | Testar se o volume dos clipes passa |
| hetpatel-11/Adobe_Premiere_Pro_MCP | github.com/hetpatel-11/Adobe_Premiere_Pro_MCP | 858 | 02/11/2026 | MIT | 283 ferramentas, incluindo áudio e keyframes | Média | Windows pouco testado, telemetria ligada, CEP autoassinado, API em descontinuação |
| leancoderkavy/premiere-pro-mcp | github.com/leancoderkavy/premiere-pro-mcp | 518 | 12/11/2026 | MIT | Controle do Premiere | Média | Não oficial |
| antipaster/Adobe-Premiere-Pro-MCP | github.com/antipaster/Adobe-Premiere-Pro-MCP | 44 | 29/10/2026 | não conferida | 170+ ferramentas, foco Windows | Média | Pequeno |
| Adobe for Creativity (conector oficial) | conector hospedado da Adobe (desde 28/04/2026) | — | — | serviço Adobe | Photoshop, Express, Firefly e parte do Premiere | Fácil (conector) | Profundidade no Premiere incerta, conta Adobe |
| Kinocut (ex-mcp-video) | github.com/KyaniteLabs/kinocut | 267 | 12/11/2026 | Apache-2.0 | ffmpeg via MCP, Shorts, QC | Fácil | Muda rápido |
| misbahsy/video-audio-mcp | github.com/misbahsy/video-audio-mcp | 90 | 24/05/2025 | MIT | ffmpeg via MCP | Fácil | ⚠ ABANDONADO |
| MoviePy | github.com/Zulko/moviepy | 15,1 mil | 26/08/2026 | MIT | Montagem em Python | Fácil | Mais lento que ffmpeg puro |
| PyAV | github.com/PyAV-Org/PyAV | 3,3 mil | 08/11/2026 | não conferida | Ler e escrever quadros sem subprocesso (QA mais rápido) | Fácil | — |
| auto-editor | github.com/WyattBlue/auto-editor | 5,9 mil | 12/11/2026 | Unlicense | Corta silêncios automaticamente | Fácil | Pouco uso para nós (a voz é TTS) |

### Shorts

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| pycaps | (ver acima) | 231 | 30/09/2026 | MIT | Legenda palavra a palavra | Média | — |
| Kinocut `video_shorts` | (ver acima) | 267 | 12/11/2026 | Apache-2.0 | Vertical em uma chamada | Fácil | O nosso re-render vertical no Blender é melhor que um crop |

### Thumbnails / imagem

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| ComfyUI | github.com/Comfy-Org/ComfyUI | 146 mil | 12/11/2026 | GPL-3.0 | Geração local ilimitada | Média (portátil) | Modelos grandes |
| Qwen-Image / Edit-2511 | github.com/QwenLM/Qwen-Image | 8,5 mil | 10/02/2026 | Apache-2.0 | Editar com várias referências e personagem consistente | Média | VRAM oficial não informada, precisa de quantização |
| nunchaku | github.com/nunchaku-tech/nunchaku | 4,0 mil | 06/09/2026 | não conferida | Modelos em 4 bits (cabem nos 12 GB) | Média | — |
| joenorton/comfyui-mcp-server | github.com/joenorton/comfyui-mcp-server | 413 | 17/02/2026 | Apache-2.0 | Claude Code controla o ComfyUI | Fácil | — |
| alecc08/comfyui-mcp | github.com/alecc08/comfyui-mcp | 17 | 15/04/2026 | não conferida | Idem, mais simples | Fácil | Pequeno |
| ComfyUI_IPAdapter_plus | github.com/cubiq/ComfyUI_IPAdapter_plus | 6,2 mil | 14/04/2025 | não conferida | Referência de estilo | Média | ⚠ ABANDONADO |
| ostris/ai-toolkit | github.com/ostris/ai-toolkit | 12,6 mil | 10/11/2026 | não conferida | Treinar uma LoRA do "stickman Anime IF" com as thumbs aprovadas | Alta | Treino pesado em 12 GB |
| diffusers | github.com/huggingface/diffusers | 34,9 mil | 11/11/2026 | não conferida | Gerar por script Python, sem interface | Média | — |
| Forge | github.com/lllyasviel/stable-diffusion-webui-forge | 13,1 mil | 31/07/2025 | não conferida | Interface SD | Média | ⚠ ABANDONADO |
| rembg | github.com/danielgatis/rembg | 25,4 mil | 06/11/2026 | MIT | Recortar personagem e tirar fundo da thumb | Fácil (pip) | — |
| BiRefNet | github.com/ZhengPeng7/BiRefNet | 4,4 mil | 25/10/2026 | MIT | Recorte de alta qualidade (dá para usar dentro do rembg) | Média | — |
| Upscayl | github.com/upscayl/upscayl | 52,3 mil | 05/10/2026 | AGPL-3.0 | Ampliar thumb (programa com instalador) | Fácil | — |
| chaiNNer | github.com/chaiNNer-org/chaiNNer | 6,2 mil | 02/11/2026 | GPL-3.0 | Ampliação e tratamento em lote, por nós | Fácil | — |
| Real-ESRGAN | github.com/xinntao/Real-ESRGAN | 37,5 mil | 06/08/2024 | BSD-3 | Ampliação | Fácil | ⚠ ABANDONADO (use via Upscayl ou chaiNNer) |

### Upload / agendamento / metadados

| Ferramenta | Link | Estrelas | Último push | Licença | O que melhora | Instalação | Riscos |
|---|---|---|---|---|---|---|---|
| porjo/youtubeuploader | github.com/porjo/youtubeuploader | 894 | 07/08/2026 | Apache-2.0 | Upload, publishAt, thumb, legenda, playlist | Fácil (.exe) | Projeto da API sem auditoria = vídeo travado em privado. ~6 uploads/dia |
| anwerj/youtube-uploader-mcp | github.com/anwerj/youtube-uploader-mcp | 68 | 31/10/2026 | MIT | O mesmo via MCP, mais a marcação de mídia sintética | Fácil (.exe) | Não usar o instalador "one-liner". Projeto pequeno guardando o token do canal |
| vamsi-kodimela/maagpi-youtube-mcp | github.com/vamsi-kodimela/maagpi-youtube-mcp | 3 | 30/04/2026 | MIT | Upload e agendamento via npx | Fácil | Muito pequeno |
| tokland/youtube-upload | github.com/tokland/youtube-upload | 2,2 mil | 25/04/2024 | sem licença declarada | Upload via Python | — | ⚠ ABANDONADO |
| MCP do vidIQ (já instalado) | — | — | — | serviço | Tem upload, update, thumbnail e capítulos | Já instalado | Conferir se gasta créditos |

### Arquivo / organização

Não achei nada que valha a pena instalar. O fechamento por pasta "NN- nome/" com limpeza por script, que já fazemos, é melhor que um gerenciador de assets genérico para um PC só.

---

## O que evitar

- **stable-ts, facebookresearch/demucs, microsoft/CLAP**: arquivados. Use WhisperX, adefossez/demucs e o LAION CLAP que já está em uso.
- **ctc-forced-aligner com o modelo padrão**: a licença do modelo é CC-BY-NC (não comercial).
- **Instaladores "curl | sh" ou "irm | iex"** (MCP for Blender, youtube-uploader-mcp): baixar o binário da página de Releases e ler antes.
- **MCPs de Premiere**: são poderosos, mas não oficiais, pouco testados no Windows e vêm com telemetria ligada. Prefira o OpenTimelineIO.
- **Licenças de modelos de IA** (TTS da Fish, Stable Audio, HunyuanVideo-Foley): o código pode ser livre e os pesos não. Conferir antes de usar em vídeo monetizado.

## Fontes principais
- Páginas e API dos repositórios listados (github.com, api.github.com, ungh.cc, projects.blender.org/api).
- Comparação dos MCPs de Blender: https://www.strayspark.studio/blog/official-blender-mcp-server-comparison-2026
- Conector Blender do Claude: https://claude.com/resources/tutorials/using-the-blender-connector-in-claude
- Adaptador FCP do OTIO: https://pypi.org/project/otio-fcp-adapter
- Test & Compare do YouTube: https://thumbnailtest.com/guides/types-of-youtube-testing/
- Render em várias instâncias: https://flamenco.blender.org/faq/ e https://blenderartists.org/t/eevee-renders-faster-with-multiple-sessions-open-on-the-same-pc-cant-it-be-a-feature/1380613
