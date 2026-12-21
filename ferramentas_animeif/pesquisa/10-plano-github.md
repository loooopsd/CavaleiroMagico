# Plano: o motor do Anime IF num repositório privado do GitHub

> Escrito em 12/11/2026. **Só plano: nada foi movido, apagado ou alterado, e o git não foi rodado.** Os números
> vêm de uma leitura da pasta `D:\animeif` nesta data (sem `01- narutoreborn/`, `renders/` e `roteiros/`).
> O `.env.local` não foi aberto.

## 0. Resumo em 6 linhas
- Hoje: **~2.236 MB** em 548 arquivos (fora o vídeo 01, renders e roteiros). **2.017 MB (90%) são 4 modelos de IA**
  do `audio/ouvido/modelos/` (de 330 a 740 MB cada; os quatro passam do limite de 100 MB do GitHub).
- Depois das exclusões: **~15 MB no git normal + ~72 MB no Git LFS** (personagens `.blend` + fichas PNG).
- Fora do repositório: modelos (baixar de novo por script), FluidSynth (baixar por script), thumbs/quadros de
  outros canais, fatias da biblioteca de som, caches/índices `.npz`, `__pycache__`, `.pid`, e o `.env.local`.
- Segredos: **nenhuma chave escrita no código**. 7 scripts leem o `.env.local` (certo, é o jeito seguro).
- Caminhos fixos: **268 ocorrências em 52 arquivos**; tirando o `qualidade.json` (157, é dado), sobram **94 linhas
  em 51 arquivos** (80 linhas em 43 scripts `.py`/`.ps1`, 13 em 7 `.md`, 1 no `.mcp.json`).
- Recomendação: o próprio `D:\animeif` vira a cópia de trabalho do repositório (assim a memória do Claude, que é
  ligada a esse caminho, continua valendo), e os vídeos prontos saem para `D:\animeif-videos\NN- nome\`.

---

## 1. Inventário

### 1.1 Tamanho por pasta (sem `01- narutoreborn`, `renders`, `roteiros`)
| Pasta | MB | Arquivos | O que tem |
|---|---:|---:|---|
| `audio/` | 2.040,2 | 213 | 2.017 MB de modelos + scripts + `biblioteca/` (sfx e músicas geradas) + `ouvido/` |
| `blender/` | 73,2 | 138 | `lib/` (10 .py), `tools/` (7 .py + 10 .ps1), `lookdev/` (8 .py + 4 .blend), `assets/personagens/` (42 .blend + 42 PNG) |
| `pesquisa/` | 31,5 | 136 | 7 .md + `thumbs_referencias/` (thumbs de outros canais) + `referencias-visuais/` |
| `tools/` | 8,7 | 33 | FluidSynth 2.6.2 (zip **e** pasta extraída), 3 .ps1, 1 .pid |
| `canal/` | 2,1 | 9 | avatar, banner, `banner.py`, fonte Comic Neue (OFL) |
| `producao/` | 0,04 | 11 | 11 .py |
| raiz | 0,6 | 8 | `FORMULA_MESTRE.md`, `ESTADO_DO_PROJETO.md`, `.gitignore`, `.mcp.json`, `requirements.txt`, `.env.local`, `pfpzoro.jpg`, `pfpshorts.jpg` |

### 1.2 Por tipo de arquivo
| Tipo | Qtde | MB | Tipo | Qtde | MB |
|---|---:|---:|---|---:|---:|
| .safetensors | 4 | 2.016,8 | .wav | 50 | 10,0 |
| .png | 66 | 67,7 | .json | 24 | 7,1 (6,9 são tokenizers dos modelos) |
| .jpg | 111 | 25,2 | .dll/.exe/.lib/.h/.cmake/.pc/.zip | 29 | 8,5 (FluidSynth) |
| .blend | 46 | 13,3 | .npz | 5 | 2,1 |
| .mp3 | 90 | 4,1 | .py | 69 | 0,6 |
| .pyc | 14 | 0,6 | .md / .ps1 / .html / .txt / .ttf | 13 / 13 / 3 / 7 / 1 | 0,4 |

### 1.3 (a) Código e documentos para versionar (git normal)
- Raiz: `FORMULA_MESTRE.md`, `ESTADO_DO_PROJETO.md`, `requirements.txt` (hoje só tem `elevenlabs` e
  `python-dotenv`: **completar** com numpy, scipy, soundfile, librosa, mido, torch, transformers, Pillow, opencv
  etc.), `.gitignore`, `.mcp.json` (não tem chave; só o caminho do flow-mcp).
- `blender/lib/*.py`, `blender/tools/*.py|*.ps1`, `blender/lookdev/*.py`, `blender/OLHO.md`,
  `blender/assets/personagens/README.md`.
- `audio/*.py`, `audio/*.json` (vozes candidatas/escolhidas/fish, narrador), `audio/*.html` (páginas de escolha).
- `audio/ouvido/*.py`, `README.md`, `consultas_v2.txt`, `memoria.json`, `memoria_musica.json`,
  `musicas_loudness.json`, `vibe_check.json`, `qualidade.json` (**este com caminhos absolutos: converter para
  relativo**, ver 2.3); `audio/ouvido/premiere/*`.
- `producao/*.py`, `tools/*.ps1` (menos o `.pid`), `pesquisa/*.md`, `canal/` inteiro (avatar e banner são do
  canal; a fonte é OFL e o `OFL.txt` está junto, o que a licença pede).
- Listas `pesquisa/thumbs_referencias/*_lista.txt` (só IDs e títulos públicos de vídeos: podem ficar).
- Imagens **nossas** de referência de estilo (geradas no Flow): `estilo_aprovado.png`, `estilo_rosto_naruto.png`,
  `stickman_aprovado_naruto.png`, `rosto_madara_cartoon.png` (2,7 MB). Sugestão: mover para `canal/padroes/` junto
  com uma cópia de `THUMB01_FINAL_APROVADA.jpg` (373 KB), que hoje o fluxo lê de dentro do arquivo do vídeo 01.
- Sons **nossos**: `audio/biblioteca/sfx/*.mp3` (89, 4,1 MB, gerados no ElevenLabs pela conta dele, "pagos uma vez")
  e `audio/biblioteca/musica/*.wav` (4,6 MB, compostos por código em `trilha_sintetica.py`). Podem ficar: o repo é
  privado e regerar gasta crédito. (`drama_abertura.mp3` tem 0 byte: apagar ou ignorar.)

### 1.4 (b) Arquivos grandes e pesos de modelo (NÃO vão para o git normal)
| Arquivo | MB | Proposta |
|---|---:|---|
| `audio/ouvido/modelos/laion_larger_clap_music_and_speech/model.safetensors` | 740,4 | **script de download** |
| `audio/ouvido/modelos/laion_clap-htsat-unfused/model.safetensors` | 586,0 | script de download |
| `audio/ouvido/modelos/wav2vec2-base-960h/model.safetensors` | 360,1 | script de download |
| `audio/ouvido/modelos/MIT_ast-finetuned-audioset-10-10-0.4593/model.safetensors` | 330,4 | script de download |
- Todos passam de 100 MB (o GitHub recusa o push) e são públicos no HuggingFace, então LFS ou "release asset"
  seriam desperdício (o LFS grátis tem cota pequena e um release aceita no máximo 2 GB por arquivo).
  **Já existe** `audio/ouvido/salvar_modelos.py`, que baixa e grava em `modelos/`. Falta só o **wav2vec2**
  (`facebook/wav2vec2-base-960h`, usado no alinhamento de fala): acrescentar ao script. Ignorar `modelos/` inteiro
  (inclusive os `tokenizer.json` de 3,4 MB).
- Nenhum outro arquivo passa de 50 MB. O maior que fica é `zoro_ficha.png` (4,1 MB).
- **Git LFS** só para o que é binário, nosso e muda de versão: `*.blend` (46, 13,3 MB) e as fichas PNG/JPG de
  `blender/assets/personagens/` (~58 MB). Motivo: cada novo anime soma ~70 MB e cada re-salvamento de um `.blend`
  guarda uma cópia inteira no histórico. Conferir a cota grátis de LFS da conta (Settings → Billing) antes.
  Alternativa sem LFS: versionar normal e aceitar ~70 MB por anime (aguenta uns 10 animes antes de pesar).

### 1.5 (c) Material de terceiros: o que excluir
| O quê | Onde | MB | Decisão |
|---|---|---:|---|
| Thumbs e folhas de thumbs de outros canais (IFOLOGY, Historically, Shinobi) | `pesquisa/thumbs_referencias/ifology/`, `historically/`, `shinobi/`, `ifo_folha*.jpg`, `hist_*.jpg`, `shinobi_folha.jpg`, `ww2_base.png`, `ww2_began.jpg` | ~22,8 | **excluir** (direito autoral de terceiros; dá para rebaixar pelas listas `*_lista.txt`) |
| Grades de quadros de vídeos de outros canais | `pesquisa/referencias-visuais/` (cinematica_*, toonpop_*, thumbnails_ifology.jpg) | 5,8 | **excluir** |
| Fatias de sons da biblioteca comprada/baixada | `audio/ouvido/fatias/` (48 .wav cortados de `D:\animeifmusic\sfx\pacotes`) | 5,4 | **excluir**; regerar com `ouvido.py fatiar`. Melhor ainda: passar a gravar em `D:\animeifmusic\sfx\_fatias` |
| Índices/caches de embeddings da biblioteca | `audio/ouvido/indice_*.npz`, `cache_*.npz` | 2,1 | **excluir**; guardam caminhos `D:\animeifmusic\...` de 159 sons; regerar com `ouvido.py indexar` |
| FluidSynth (binário LGPL-2.1, baixado do GitHub) | `tools/fluidsynth/` (zip 2,6 + pasta 6,1) | 8,7 | **excluir**; criar `tools/instalar_fluidsynth.ps1` que baixa o zip v2.6.2 da página de releases e extrai |
| Soundfont GeneralUser-GS | fica em `D:\animeifmusic\_gerador\soundfonts` | 30,8 | já está fora; continua fora |
| Fonte Comic Neue | `canal/fontes/` | 0,06 | **pode ficar** (OFL permite redistribuir com o `OFL.txt`) |
| Fonte KOMIKAX e fontes do Windows | lidas de `%LOCALAPPDATA%\Microsoft\Windows\Fonts` por `short_montar.py` e `motion_naruto.py` | – | já fora; anotar no README como dependência |
- **Conferência com `D:\animeifmusic`:** os 140 arquivos de áudio candidatos (.mp3/.wav) foram comparados por nome
  e por tamanho com os 188 arquivos da biblioteca: **nenhum é cópia**. A única coisa derivada da biblioteca são as
  `fatias/` e os `.npz` (excluídos acima). Os JSON (`qualidade.json`, `musicas_loudness.json`, `memoria*.json`) só
  têm nomes e medidas, não o som: podem ir.
- Observação: em `D:\animeifmusic\_gerador\` há **código do motor** (`engine.py`, `tracks.py`, `render*.py`,
  `sf2.py`, `calibrar_clap.py`...). Sugestão: trazer esses `.py` para `audio/gerador/` no repo e deixar lá só o `.sf2`.

### 1.6 (d) Segredos
- Busca por padrões de chave (`sk_`, `sk-`, `AIza`, `ghp_`, `hf_`, `api_key = "..."`, `token = "..."`,
  `Authorization: ...` com valor literal) em 116 arquivos de texto: **nenhum resultado**.
- Arquivos que leem o `.env.local` (via `load_dotenv(os.path.join(ROOT, '.env.local'))`):
  `audio/efeitos.py` (ELEVENLABS_API_KEY), `audio/narracao.py` (ELEVENLABS_API_KEY), `audio/vozes.py`,
  `audio/fish.py`, `audio/fish_busca4.py`, `audio/fish_busca_kushina.py`, `audio/menu_fish.py` (FISH_API_KEY).
  Docs que citam o nome do arquivo (sem valor): `ESTADO_DO_PROJETO.md` linha 112, `.gitignore`.
- O `.gitignore` atual já tem `/.env.local`. Manter, e acrescentar `.env*` com exceção `!.env.example`.
- Criar `.env.example` só com os nomes: `FISH_API_KEY=` e `ELEVENLABS_API_KEY=`.
- Antes do primeiro push, rodar `git status --ignored` e `git ls-files | findstr /i env` para ver que o
  `.env.local` está na lista de ignorados e não na de rastreados.
- Fora do repo e fora deste plano: os cookies/sessão do Google Flow ficam em `C:\Users\user\flow-mcp` (não entra).

---

## 2. Caminhos fixos

### 2.1 Contagem (padrões `D:\animeif`, `D:/animeif`, `animeifmusic`, `C:\Users`, `Program Files`)
- **268 ocorrências, 251 linhas, 52 arquivos.** Por tipo de caminho: `D:\animeif` 239 linhas, `animeifmusic` 126
  (as duas se sobrepõem), `Program Files` (Blender) 10, `C:\Users` 4.

| Arquivo | Linhas | O que é fixo |
|---|---:|---|
| `audio/ouvido/qualidade.json` | 157 | chaves `D:\animeifmusic\sfx\...` (dado) |
| `blender/tools/fila_v2.ps1` | 6 | Blender, ROOT, renders |
| `blender/tools/fila2.ps1`, `fila_fix1.ps1`, `fila_fix3.ps1` | 4 cada | Blender, ROOT |
| `blender/tools/finalize.py` | 4 | ROOT, `animeifmusic\sfx` |
| `audio/ouvido/premiere/alinhar.py` | 4 | renders/final, audio/sec01 |
| `ESTADO_DO_PROJETO.md` | 4 | doc |
| `blender/tools/fila.ps1`, `fila_fix2.ps1` | 3 cada | Blender, ROOT |
| `audio/ouvido/premiere/analise.py`, `rank_teste.py` | 3 cada | ROOT, sfx, fatias |
| `canal/banner.py` | 3 | fonte e saídas |
| `producao/pipeline.py` | 2 | ROOT e Blender |
| `producao/short_montar.py` | 2 | ROOT e `animeifmusic` |
| `blender/tools/tira.ps1`, `render_vertical.ps1` | 2 cada | renders / Blender |
| `audio/ouvido/ouvido.py`, `teste_fala.py`, `premiere/analise_paths.py` | 2 cada | sfx, renders, audio |
| `audio/ouvido/README.md`, `FORMULA_MESTRE.md`, `pesquisa/03-regras-de-estilo.md` | 2 cada | doc |
| 1 linha cada (código): `blender/lib/runner.py`, `blender/tools/montar.py`, `make_sheets.py`, `salvar_elenco.py`, `salvar_personagem.py`, `grade.ps1`, `quadros.ps1`, `blender/lookdev/elenco.py`, `lookdev_01.py`, `lookdev_02.py`, `teste_cabelo.py`, `teste_kakashi_cabelo.py`, `teste_sec02.py`, `teste_v2.py`, `zoro_ficha.py`, `audio/fish_busca4.py`, `fish_busca_kushina.py`, `audio/ouvido/bench_ast.py`, `bench_clap.py`, `conferir_falas.py`, `premiere/associar.py`, `premiere/memoria_build.py`, `producao/short_narracao.py`, `tools/limpar_video01.ps1`, `organizar_video01.ps1` | 1 | ROOT, `sys.path`, sfx |
| 1 linha cada (outros): `.mcp.json` (`C:\Users\user\flow-mcp`), `pesquisa/02`, `04`, `07` | 1 | doc/config |

- Também dependem do PC (não são `D:\`): `%LOCALAPPDATA%\...\Fonts` (2 scripts) e o `ffmpeg` no PATH.
- Os 7 scripts de `audio/` que já usam `ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))` estão
  certos e servem de modelo.

### 2.2 Proposta mínima e portátil
Um módulo só, `animeif_cfg.py` na raiz do repo, e três variáveis de ambiente opcionais (com o valor de hoje como
padrão, então **nada quebra neste PC** mesmo sem configurar nada):

```python
# animeif_cfg.py
import os
ROOT    = os.environ.get('ANIMEIF_ROOT')   or os.path.dirname(os.path.abspath(__file__))
MUSIC   = os.environ.get('ANIMEIF_MUSIC')  or r'D:\animeifmusic'
SFX     = os.path.join(MUSIC, 'sfx')
VIDEOS  = os.environ.get('ANIMEIF_VIDEOS') or r'D:\animeif-videos'
BLENDER = os.environ.get('BLENDER_EXE')    or r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
RENDERS = os.path.join(ROOT, 'renders')
```
- Cada script troca a linha fixa por um "bootstrap" de 2 linhas (funciona com `python -I`, que ignora `PYTHONPATH`
  mas não as variáveis `ANIMEIF_*`, e no Blender com `-P`, que define `__file__`):
  ```python
  import os, sys; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))  # nº de '..' = profundidade
  from animeif_cfg import ROOT, MUSIC, SFX, BLENDER
  ```
- PowerShell: no topo de cada `.ps1`,
  `$ROOT = if ($env:ANIMEIF_ROOT) { $env:ANIMEIF_ROOT } else { (Resolve-Path "$PSScriptRoot\..\..").Path }` e
  `$BL = if ($env:BLENDER_EXE) { $env:BLENDER_EXE } else { 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' }`.
- Dados: gravar caminhos **relativos a `SFX`** em `qualidade.json` e nos `.npz` (o `finalize.py` linha 260 já
  aceita caminho relativo). Conversão única: um script de 10 linhas que tira o prefixo `D:\animeifmusic\sfx\`.
- Docs (`.md`): trocar `D:\animeif` por "a pasta do repo" e `D:\animeifmusic` por "`ANIMEIF_MUSIC` (hoje
  `D:\animeifmusic`)". Não é obrigatório para funcionar.

### 2.3 Arquivos que precisariam de edição
**Obrigatórios (motor que se repete em todo vídeo, 19):**
`blender/lib/runner.py`, `blender/tools/finalize.py`, `montar.py`, `make_sheets.py`, `salvar_elenco.py`,
`salvar_personagem.py`, `grade.ps1`, `quadros.ps1`, `tira.ps1`, `render_vertical.ps1`, `producao/pipeline.py`,
`short_montar.py`, `short_narracao.py`, `audio/ouvido/ouvido.py`, `conferir_falas.py`, `premiere/analise.py`,
`premiere/analise_paths.py`, `premiere/memoria_build.py`, `canal/banner.py`; mais o dado `audio/ouvido/qualidade.json`.

**Opcionais / decidir se ficam (24, são testes, filas pontuais ou específicos do vídeo 01):**
`blender/tools/fila.ps1`, `fila2.ps1`, `fila_v2.ps1`, `fila_fix1.ps1`, `fila_fix2.ps1`, `fila_fix3.ps1`
(sugestão: manter só uma `fila.ps1` genérica com parâmetros e apagar as outras, que ficam no histórico);
`blender/lookdev/elenco.py`, `lookdev_01.py`, `lookdev_02.py`, `teste_cabelo.py`, `teste_kakashi_cabelo.py`,
`teste_sec02.py`, `teste_v2.py`, `zoro_ficha.py`; `audio/fish_busca4.py`, `fish_busca_kushina.py`;
`audio/ouvido/bench_ast.py`, `bench_clap.py`, `teste_fala.py`, `premiere/alinhar.py`, `premiere/associar.py`,
`premiere/rank_teste.py`; `tools/organizar_video01.ps1`, `limpar_video01.ps1` (viram modelos genéricos
`organizar_video.ps1 -N 02 -Nome xxx`).

---

## 3. Estrutura do repositório, `.gitignore` e rotina

### 3.1 Onde fica cada coisa no PC (recomendado)
```
D:\animeif\            <- cópia de trabalho do repo "animeif-motor" (privado)
D:\animeif-videos\     <- arquivo dos vídeos prontos (SÓ no PC + backup externo)
    01- narutoreborn\  (final, edicao, roteiro, producao, usuario)
D:\animeifmusic\       <- biblioteca de música/SFX (SÓ no PC + backup externo)
```
Por que tirar os vídeos de dentro de `D:\animeif`: um `git clean -xdf` (comando comum para "limpar o repo") apaga
tudo o que é ignorado, inclusive vários GB de vídeo pronto. Fora da pasta, o risco some. Se ele preferir manter os
vídeos dentro, funciona (estão no `.gitignore` abaixo), mas fica a regra: **nunca usar `git clean -x`**.
Mover o vídeo 01 é tarefa para depois, com autorização, e exige atualizar a `FORMULA_MESTRE` e a memória.

### 3.2 Layout do repositório
```
animeif-motor/
  README.md                 como instalar (Python, Blender, ffmpeg, variáveis, scripts de download)
  FORMULA_MESTRE.md  ESTADO_DO_PROJETO.md  APRENDIZADOS.md (novo)
  animeif_cfg.py            caminhos (seção 2.2)
  requirements.txt  .env.example  .gitignore  .gitattributes  .mcp.json
  blender/  lib/ tools/ lookdev/ OLHO.md  assets/personagens/<anime>/ (LFS)
  audio/    *.py *.json *.html  biblioteca/ (sfx e músicas nossas)  ouvido/ (código + json; sem modelos/fatias/npz)  gerador/ (opcional, vindo de animeifmusic/_gerador)
  producao/ *.py
  pesquisa/ *.md  thumbs_referencias/*_lista.txt
  canal/    avatar, banner, banner.py, fontes/ (OFL), padroes/ (thumb-padrão e estilos aprovados)
  tools/    *.ps1  instalar_fluidsynth.ps1 (novo)  baixar_modelos -> audio/ouvido/salvar_modelos.py
  renders/.gitkeep  roteiros/.gitkeep   (bancadas vazias)
```

### 3.3 `.gitignore` completo
```gitignore
# ---- segredos ----
.env
.env.*
!.env.example
*.key
*.pem

# ---- vídeos prontos e bancadas (só no PC) ----
/[0-9][0-9]- */
/renders/*
!/renders/.gitkeep
/roteiros/*
!/roteiros/.gitkeep
# bancadas por vídeo que o motor lê (FORMULA_MESTRE: "re-renderizar um vídeo antigo")
/blender/secoes/
/producao/sec[0-9]*.json
/producao/sec[0-9]*_audio.py
/producao/short[0-9]*
/audio/sec[0-9]*/
/audio/testes_fish/
/audio/ouvido/fatias/

# ---- modelos e caches regeneráveis ----
/audio/ouvido/modelos/
/audio/ouvido/*.npz
*.safetensors
*.ckpt
*.bin
*.onnx

# ---- terceiros ----
/tools/fluidsynth/
*.sf2
*.sf3
/pesquisa/thumbs_referencias/ifology/
/pesquisa/thumbs_referencias/historically/
/pesquisa/thumbs_referencias/shinobi/
/pesquisa/thumbs_referencias/*.jpg
/pesquisa/thumbs_referencias/ww2_*
/pesquisa/referencias-visuais/

# ---- mídia pesada que nunca é do motor ----
*.mp4
*.mov
*.mkv
*.psd
*.prproj
*.m4a
*.blend1
*.blend2

# ---- lixo de execução ----
__pycache__/
*.pyc
*.pid
*.log
*.tmp
Thumbs.db
desktop.ini
.vscode/
.idea/
```
Observações: `*.jpg` em `thumbs_referencias/` some com as folhas de terceiros; as 4 PNG nossas ficam (ou vão para
`canal/padroes/`). Os `.wav`/`.mp3` de `audio/biblioteca/` continuam rastreados de propósito.

`.gitattributes` (Git LFS):
```gitattributes
*.blend filter=lfs diff=lfs merge=lfs -text
blender/assets/**/*.png filter=lfs diff=lfs merge=lfs -text
blender/assets/**/*.jpg filter=lfs diff=lfs merge=lfs -text
*.ps1 text eol=crlf
*.py  text eol=lf
*.md  text eol=lf
```

### 3.4 Pasta de cada vídeo no PC (`D:\animeif-videos\NN- nome\`, igual ao padrão atual)
```
NN- nome/
  final/      vídeo publicado, shorts/ (mp4 + _thumb.jpg), thumb/ (jpg final, PSD, PNGs transparentes)
  edicao/     master video_completo.mp4 + stems _voz/_sfx/_musica.wav + capítulos
  roteiro/    roteiros, feedbacks, publicacao.md, projeto do Premiere
  producao/   cenas_blender/secoes/*.py, secXX.json, secXX_audio.py, shortNN*, audio/secXX
  usuario/    o que ele fez à mão
  MOTOR.txt   hash do commit do motor usado (git rev-parse HEAD) -> permite re-renderizar igual depois
```

### 3.5 Passo a passo

**A. Primeiro push (uma vez só; tudo com `-n`/listagem antes, nada apagado)**
1. Fazer as edições da seção 2 (ou pelo menos `runner.py`, `finalize.py`, `pipeline.py`, `short_montar.py`) e
   testar uma seção curta de render.
2. Completar `requirements.txt`; criar `.env.example`, `README.md`, `APRENDIZADOS.md`, `animeif_cfg.py`,
   `tools/instalar_fluidsynth.ps1`; acrescentar o wav2vec2 ao `salvar_modelos.py`.
3. Trocar o `.gitignore` pelo da 3.3 e criar o `.gitattributes`.
4. `git lfs install` → `git init -b main` em `D:\animeif`.
5. `git add -n .` (só lista) e conferir: **não pode aparecer** `.env.local`, `modelos/`, `01- narutoreborn/`,
   `fatias/`, `.npz`, `fluidsynth/`, thumbs de terceiros. `git status --ignored` para confirmar o contrário.
6. `git add .` → `git lfs ls-files` (deve listar os .blend e as fichas) → `git commit -m "motor: versão inicial após o vídeo 01"`.
7. Criar o repositório **privado** no GitHub (`gh repo create animeif-motor --private --source . --push`, ou pelo site
   e `git remote add origin ...` + `git push -u origin main`).
8. `git tag v01-narutoreborn` e `git push --tags`.

**B. Trabalhar no vídeo N**
1. Neste PC: `git pull`. Em PC novo: `git clone` → `pip install -r requirements.txt` →
   `python -I audio/ouvido/salvar_modelos.py` → `tools/instalar_fluidsynth.ps1` → copiar `.env.local` à mão →
   definir `ANIMEIF_MUSIC`/`BLENDER_EXE` se os caminhos forem outros → `python -I audio/ouvido/ouvido.py fatiar`
   e `indexar`.
2. Criar um ramo: `git switch -c video-NN-nome`.
3. Trabalhar nas bancadas (`roteiros/`, `renders/`, `blender/secoes/`, `producao/secXX.json`, `audio/secXX/`),
   que são ignoradas. Melhorias no motor (lib, tools, regras) vão em commits pequenos no ramo, na hora em que
   surgem.
4. Personagens novos: `salvar_elenco.py` → `blender/assets/personagens/<anime>/` (vai pelo LFS).

**C. Fechamento do vídeo N**
1. Etapa 11 da FORMULA como hoje, mas com destino `D:\animeif-videos\NN- nome\` e gravando `MOTOR.txt` com o
   `git rev-parse HEAD`.
2. Atualizar `FORMULA_MESTRE.md`, `ESTADO_DO_PROJETO.md`, regras em `pesquisa/` e uma entrada nova no topo de
   `APRENDIZADOS.md`:
   ```
   ## Vídeo NN — <nome> (dd/mm/aaaa)
   - Acertos que viraram regra: ...
   - Erros que viraram regra: ...
   - Mudanças no motor: arquivo -> o que mudou
   - Elenco salvo: <anime> (ids)
   ```
3. `git status` (as bancadas não podem aparecer) → `git add .` → commit → `git switch main` →
   `git merge --no-ff video-NN-nome` → `git tag vNN-nome` → `git push --follow-tags`.

**Convenção de mensagem de commit:** `<área>: <o que mudou, no presente>`, com área em
`motor` (lib/tools), `som`, `elenco`, `regra` (docs de regras/FORMULA), `canal`, `config`, `fix`.
Ex.: `som: pontual 2,5 dB abaixo da voz no finalize`, `elenco: salvar elenco de One Piece (12 ids)`,
`regra: corte seco depois da piada (aprendizado do vídeo 02)`. Uma tag por vídeo (`v02-...`).

**Proteções:** nunca `git add -f` em coisa ignorada; nunca `git clean -x`; antes de cada push,
`git diff --cached --name-only` e olhar se apareceu `.env`, `.mp4`, `.safetensors`. Se um segredo for commitado
por engano: trocar a chave no site (Fish/ElevenLabs) **antes** de limpar o histórico.

---

## 4. Tamanho estimado do repositório
| Parte | MB | Onde |
|---|---:|---|
| Docs da raiz + `pesquisa/*.md` + listas | ~0,2 | git |
| Código (`.py`, `.ps1`, `.html`) | ~0,7 | git |
| JSON de dados (vozes, memória, qualidade, loudness) | ~0,3 | git |
| `audio/biblioteca/` (sfx ElevenLabs + músicas sintéticas) | ~8,7 | git |
| `canal/` + `pfpshorts.jpg` (o `pfpzoro.jpg` é cópia idêntica do `canal/avatar_zoro.jpg`: não precisa) | ~2,2 | git |
| Estilos aprovados + thumb-padrão (`canal/padroes/`) | ~3,1 | git |
| **Subtotal git normal** | **~15** | |
| `.blend` (lookdev 1,9 + personagens 11,4) + fichas PNG/JPG (~58) | ~72 | **LFS** |
| **Total** | **~87 MB** | contra ~2.236 MB hoje (−96%) |
| Fica só no PC | modelos 2.017 + FluidSynth 8,7 + terceiros 28,6 + fatias/npz 7,5 + pyc/pid 0,6 + vídeo 01 2.999 + renders 10 | |

Crescimento esperado: ~70 MB de LFS por anime novo (elenco) e menos de 1 MB de código/docs por vídeo.
