---
name: feedback-acao-sem-audio
description: "Cenas de ação saem SEM áudio; sonorizo junto com as cenas normais nas mesmas faixas. Lições do Premiere do v03 (ambiente +6, whoosh nos cortes, vine boom)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: ff732df5-6027-4f84-81f1-a670883ada96
  modified: 2026-11-21T19:12:00.930Z
---

No vídeo 03 (21/11/2026) eu entreguei as lutas com o áudio já mesclado dentro do clipe de ação; no Premiere o
usuário não conseguiu separar. Do vídeo 04 em diante: **gerar as cenas de ação sem áudio** e sonorizar depois,
junto com as cenas tranquilas, para tudo cair nas MESMAS faixas (voz, sfx_ambiente, sfx_pontual, música).

Ele também elogiou ("vem errando cada vez menos no áudio", +2). O que ele mexeu no Premiere está em
`pesquisa/04-fontes-de-som.md` (seção vídeo 03): ambiente +6 dB no vídeo todo (+13 em lugar cheio), ~6 SFX
pontuais abaixados 5–13 dB, ~15 SFX acrescentados (whoosh em todo corte rápido, vine boom nas viradas cômicas, roupa
nos gestos, estrondo grave baixo por baixo de impacto), música −15 dB por 0,5 s antes de uma punchline.

Ele NÃO marca labels coloridas para me ensinar (caribe é só a cor padrão do Premiere): edita do jeito mais rápido
(duplica, corta, sobe/abaixa volume, acrescenta SFX). O aprendizado vem de comparar o .prproj com os meus stems.

**Why:** com tudo nas mesmas faixas ele mixa o vídeo inteiro de uma vez; áudio colado no clipe trava a edição.

**How to apply:** clipes de ação (`acaoN`) sem trilha; os cues de som da luta vão no `secXX_audio.py` da seção.
Já na montagem: ambiente +6 dB, whoosh em cada corte rápido, vine boom/gag na virada. Ver [[feedback-sound-design]],
[[feedback-cenas-acao]], [[projeto-olho-e-premiere]].

**v08 (06/12/2026, −2):** a luta de Shibuya (peça depois da sec06) saiu MUDA na prévia; eu li o "silêncio morto" do
qa_video como intencional. Silêncio ≥ 1,2 s NUNCA é intencional: luta sem áudio do Blender = eu sonorizo antes de
mostrar (modelo: producao/v08_luta_som.py). O montar.py agora reprova trecho mudo.
