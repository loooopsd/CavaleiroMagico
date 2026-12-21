# 11 — MCPs e CLIs instalados (12/11/2026)

Base: pesquisa em `08-ferramentas-github.md`. Tudo fica em `C:\Users\user\mcp\<nome>` (fora do repo). Nenhuma chave foi escrita em arquivo.

| Nome no `.mcp.json` | O que é | Onde | Versão | Teste |
|---|---|---|---|---|
| `video` | Kinocut (ex-mcp-video), KyaniteLabs/kinocut, Apache-2.0 | `C:\Users\user\mcp\kinocut\venv` (venv Python 3.13, `pip install kinocut==2.0.1` do PyPI) | 2.0.1 (release 10/11/2026) | `initialize` + `tools/list` OK: 18 ferramentas. `kino doctor` = OK (ffmpeg 8.0 achado) |
| `youtube` | kirbah/mcp-youtube, MIT | `C:\Users\user\mcp\mcp-youtube` (`npm install --ignore-scripts @kirbah/mcp-youtube@1.1.16`, versão travada) | 1.1.16 | Sem chave: 1 ferramenta (`getTranscripts`). Com chave: 8 ferramentas |
| — (CLI, não é MCP) | porjo/youtubeuploader, Apache-2.0 | `C:\Users\user\mcp\youtubeuploader\youtubeuploader.exe` | 1.25.5 (último release, 14/08/2025) | `-help` e `-version` OK. SHA-256 do zip conferido com o `checksums.txt` oficial. Nenhum upload feito |

Os servidores `flow` e `blender` continuam iguais. Para os novos aparecerem, é preciso **reiniciar o Claude Code** e aprovar os servidores do projeto.

## 1. `video` — Kinocut

- **Ferramentas padrão (18):** `video_info`, `video_trim`, `video_merge`, `video_add_text`, `video_add_audio`, `video_extract_frame`, `video_shorts`, `video_doctor`, `list_operations`, `describe_operation` e 8 famílias (`video_edit_ops`, `video_effects_ops`, `audio_ops`, `video_ai_ops`, `image_ops`, `video_qc_ops`, `video_plan_ops`, `platform_ops`). As outras ~190 operações ficam dentro das famílias (`list_operations` mostra). `KINOCUT_TOOLS=all` lista tudo, mas pesa muito no contexto — não usar.
- **Caminhos sempre absolutos.** Ele nunca sobrescreve arquivo sem `overwrite`.
- **Rede:** o código só usa a internet em recursos opcionais (download de modelos de IA, fontes, Hyperframes/Revideo). Telemetria do Hyperframes/Revideo vem **desligada** por padrão (`defaults.py`).
- **Instalado só o núcleo.** Extras (`[image]`, `[ai]` com whisper/torch) não foram instalados; `kino doctor` mostra o que falta se um dia precisar.
- **No nosso pipeline:** usar **só como portão de QA** no fim (etapa de fechamento), sem trocar o `finalize.py`:
  - `video_qc_ops` → loudness, tela preta, silêncio;
  - `kino release-checkpoint <mp4>` (CLI: `C:\Users\user\mcp\kinocut\venv\Scripts\kino.exe`) → thumbnail, storyboard e relatório "pode publicar / não pode" ao lado do vídeo.
  - `video_shorts` só como rascunho rápido; o Short final continua sendo re-render vertical no Blender.

## 2. `youtube` — kirbah/mcp-youtube

- **Sem chave:** só `getTranscripts` (custo 0) — já serve para ler roteiro de concorrente sem browser.
- **Com chave:** `getVideoDetails`, `getChannelStatistics`, `getTrendingVideos`, `getVideoCategories` (1 unidade cada), `getVideoComments` (1+), `searchVideos` (100) e `getChannelTopVideos` (101). Cota grátis: 10.000 unidades/dia. Evitar as duas de busca quando der.
- A chave é lida da variável de ambiente do Windows: no `.mcp.json` está `"YOUTUBE_API_KEY": "${YOUTUBE_API_KEY:-}"` (se não existir, fica vazio e o servidor sobe no modo só-transcrição). **Nada de chave dentro do repo.**
- MongoDB (cache / `findConsistentOutlierChannels`) não configurado — opcional.
- **No pipeline:** etapa de pesquisa de tema/título (números de concorrentes sem gastar crédito do vidIQ) e transcrições de referência.

### O que o usuário precisa fazer (chave da API, ~5 min, grátis)
1. Abrir https://console.cloud.google.com e entrar com a conta Google.
2. No topo, **Selecionar projeto → Novo projeto** (ex.: "Anime IF"). Criar e selecioná-lo.
3. Menu ☰ → **APIs e serviços → Biblioteca** → procurar **YouTube Data API v3** → **Ativar**.
4. **APIs e serviços → Credenciais → + Criar credenciais → Chave de API.** Copiar a chave.
5. Clicar na chave → **Restrições de API → Restringir chave → marcar só "YouTube Data API v3"** → Salvar.
6. No Windows, abrir o PowerShell e rodar (trocando pelo valor real):
   `setx YOUTUBE_API_KEY "COLE_A_CHAVE_AQUI"`
7. Fechar e abrir de novo o Claude Code. Pronto: as 8 ferramentas aparecem.

## 3. youtubeuploader (CLI de upload)

- Sobe vídeo com título/descrição/tags por JSON (`-metaJSON`), agenda com `publishAt`, manda thumbnail (`-thumbnail`), legenda (`-caption`), playlist, idioma e a marcação `containsSyntheticMedia`.
- Exemplo (não rodado):
  `C:\Users\user\mcp\youtubeuploader\youtubeuploader.exe -secrets C:\Users\user\mcp\youtubeuploader\client_secrets.json -cache C:\Users\user\mcp\youtubeuploader\request.token -filename "D:\animeif\NN- nome\final.mp4" -metaJSON "D:\animeif\NN- nome\meta.json" -thumbnail "D:\animeif\NN- nome\thumb.jpg"`
- `client_secrets.json` e `request.token` são **senhas do canal**: ficam só em `C:\Users\user\mcp\youtubeuploader\`, nunca em `D:\animeif`.
- **No pipeline:** última etapa — vídeo principal + 3 Shorts, com capítulos na descrição e horário agendado, tudo saindo de um `meta.json` por vídeo.

### O que o usuário precisa fazer (OAuth, ~15 min, grátis)
1. Em https://console.cloud.google.com, usar o mesmo projeto do passo anterior (ou criar um).
2. **APIs e serviços → Biblioteca → YouTube Data API v3 → Ativar** (se ainda não estiver).
3. **APIs e serviços → Tela de consentimento OAuth** (ou "Google Auth Platform"): tipo **Externo**, nome do app (ex.: "Anime IF Uploader"), seu e-mail de suporte e de contato. Salvar.
4. Em **Público-alvo → Usuários de teste → + Adicionar usuários**: colocar o e-mail da conta Google **dona do canal**.
5. **APIs e serviços → Credenciais → + Criar credenciais → ID do cliente OAuth** → Tipo **Aplicativo da Web**.
   Em **URIs de redirecionamento autorizados** adicionar exatamente: `http://localhost:8080/oauth2callback`. Criar.
6. Clicar no ícone de **download (JSON)** do cliente criado e salvar como
   `C:\Users\user\mcp\youtubeuploader\client_secrets.json`.
7. Me avisar. No primeiro upload o programa abre o navegador para você autorizar o canal (eu não digito senha); ele guarda o `request.token` na mesma pasta.

### Limites importantes (do README oficial)
- **Projeto novo não verificado = vídeo fica PRIVADO.** O Google trava em privado todo upload por API de projeto sem auditoria. Para publicar/agendar como público é preciso pedir a auditoria de conformidade da API do YouTube (formulário do Google). Até lá: subir privado e mudar para público/agendar à mão no YouTube Studio.
- **Cota:** ~6 uploads por dia (cada upload custa ~1.600 de 10.000 unidades). Vídeo + 3 Shorts = 4 → cabe em 1 dia, mas não sobra para refazer muito.
- Com o app em modo "Teste", o Google pode expirar a autorização após ~7 dias; aí basta autorizar de novo no navegador.

## Pendências
- [ ] Usuário: criar a chave da API e rodar `setx YOUTUBE_API_KEY ...` (seção 2).
- [ ] Usuário: criar o OAuth e salvar `client_secrets.json` (seção 3).
- [ ] Usuário: (depois) pedir a auditoria da API para uploads saírem públicos.
- [ ] Reiniciar o Claude Code e aprovar `video` e `youtube`.
