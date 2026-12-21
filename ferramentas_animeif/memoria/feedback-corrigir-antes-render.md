---
name: feedback-corrigir-antes-render
description: Ordem certa: olho com câmera -> prévia só do trecho -> 100% numa rodada; nunca descobrir erro no render final
metadata:
  type: feedback
---
Corrigir o máximo ANTES de renderizar. Em 23/11 a sec05 do v04 levou 3 renders 100% seguidos (câmera dentro da casa,
depois colada, depois Ruri tapando o Senku) porque apliquei a correção "de cabeça" e só olhei no vídeo final.

**Why:** o usuário quer rapidez e qualidade; cada 100% custa 1–2 h de máquina e o olho não media a câmera.
**How to apply:** depois de qualquer mudança de cena: olho (agora mede câmera: `olho_rig.camera`) -> `blender/tools/previa_trecho.py`
dos trechos mexidos -> conferir a folha -> só então 100%. O render 100% é bloqueado em código se o olho tiver sev3.
Relacionado: [[feedback-camera-nuca]], [[feedback-portoes-automaticos]].
