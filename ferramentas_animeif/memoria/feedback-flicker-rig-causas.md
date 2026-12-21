---
name: feedback-flicker-rig-causas
description: "Causas reais de flicker/membro no corpo com rig (v04, 22/11) e como evitar já na montagem; prévias aprovadas"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2d884837-df8a-4066-afe0-d6a86178c8d8
  modified: 2026-11-22T16:41:36.199Z
---

Aprendido nas correções das prévias com rig do v04 (o usuário respondeu "aprovado" às prévias 50% em 22/11/2026):
- Flicker = chave solta (`vivo`, `rot('head')`) gravada por cima de osso que o mocap escreve quadro a quadro. Quem tem
  cabeça dirigida à mão fica SEM 'cabeca' nas `partes` do mocap; `vivo` soma onda às chaves existentes.
- Raio que mede o corpo (ponto de luz, pouso) só no objeto `_body`: mão/braço na frente fazia o alvo pular 25 cm.
- Cotovelo no corpo com mãos à frente: polo do braço ao LADO (`polo_y` negativo em `secao.py`), não atrás; mãos
  calculadas pela elipse do tronco (`olho_rig._tronco`), ~7 cm à frente do peito.
- Personagem virado 180°: lado das mãos se soma no espaço do RIG (`Wi @ alvo + Vector((dx,0,0))`), não no mundo.
- Posição lida de objeto recém-criado: `view_layer.update()` antes (Chrome nascia na origem).
- Explainer em órbita: câmera ≥ 2,3 m do centro e giro que termina ANTES do personagem; nunca passar atrás dele.
- qa_piscar acusa câmera rápida/pulo de 4 personagens: conferir na tira densa antes de mexer.

**Why:** "pisca" e "atravessa" são as piores categorias do placar; cada uma custou 3–4 rodadas do olho.
**How to apply:** montar já assim em toda cena com rig; ver [[feedback-previas-rig-v04]] e [[feedback-portoes-automaticos]].
