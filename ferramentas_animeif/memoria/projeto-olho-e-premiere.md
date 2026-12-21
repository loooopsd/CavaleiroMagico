---
name: projeto-olho-e-premiere
description: "O \"olho\" (verificação espacial no Blender) está PRONTO desde 07/11 — rodar em toda seção; próximo: estudar o sound design do usuário via XML do Premiere"
metadata:
  node_type: memory
  type: project
  originSessionId: 18a3958c-4cbf-4684-8261-2ab83d012ba4
  modified: 2026-11-08T21:21:51.707Z
---

Em 07/11 o usuário revisou o piloto v2 (já postável), apontou 17 pontos e pediu um "olho" (como o [[reference-biblioteca-som]] "ouvido") porque eu não tenho noção de espaço. Construí `blender/lib/olho.py` + modo `olho` no Runner (`... secXX.py -- timeline olho [passo] [partes|vistas]` → `renders/olho/secXX.txt`). Doc: `blender/OLHO.md`. Calibrado: pegou os 15 erros visuais do feedback.

**Why:** eu posicionava por coordenada chutada e conferia miniaturas de um ângulo; o Blender tem a geometria exata.
**How to apply:** rodar o olho em TODA seção antes do render final, corrigir sev3, declarar intenção nas cenas (`olho.olha_para`, `olho.contato`, `olho.permitir`). Convenção que eu errava: `facing_deg=+60` vira para +X (frente = −Y); usar `D.facing_to`, nunca chutar. Prop carregado: na mão ou apoiado por baixo. sec01/sec02 (pipeline antigo) ainda não rodam no olho. **Premiere (08/11): FEITO.** Li o .prproj direto (sem XML exportado) e estudei a edição de som dele. Ver
[[feedback-sound-design]] e [[reference-biblioteca-som]]. Em 08/11, com o OK dele, o `finalize.py` v3 ficou PRONTO:
- stems ambiente/pontual separados;
- pontual pela loudness contra a voz real (−2,5 dB);
- empilhamento compensado;
- sem compressor no pontual;
- avisos de pico e cauda;
- modo `--teste`.

Sobre os pedaços caribe que ele deixou em 0 dB: parte foi de propósito (audível perto da voz) e parte foi
esquecimento.

Ver [[feedback-qa-em-movimento]].
