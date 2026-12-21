# Biblioteca de MOVIMENTOS (mocap) do canal

Regra (18/11/2026): corpo dos personagens SEMPRE com preset daqui (nunca passos/golpes feitos à mão). Antes de baixar,
procurar aqui. Licença precisa permitir uso COMERCIAL (o canal é monetizado).
Uso no motor: `c.mocap(ch, [(t0, t1, 'NOME', ini_s, velocidade[, espelhar])])` em blender/lib/acao.py
- Mixamo: 'fast_run' -> blender/assets/mocap/mixamo/<nome>.fbx (índice próprio: mixamo/INDICE.md)
- Quaternius: 'q:Sword_Dash' -> UAL1/UAL2 (GLB com dezenas de ações no mesmo esqueleto; mocap.QUATERNIUS mapeia os ossos)

## Fontes
| fonte | licença | onde | como chega |
|---|---|---|---|
| Mixamo (Adobe) | livre p/ uso comercial | mixamo/ | navegador embutido (login do usuário), FBX Without Skin 30 fps |
| Quaternius Universal Animation Library 1 e 2 | **CC0** (domínio público) | quaternius/ual1, quaternius/ual2 | itch.io, "No thanks, just take me to the downloads" (grátis) |
| Rokoko Vision (vídeo -> mocap) | plano grátis, FBX | (a conectar) | o usuário grava o movimento; login dele |
| NÃO usar | Bandai Namco Research (CC BY-NC), MMD/VRoid (licenças por autor, quase sempre não-comercial), DeepMotion grátis (pessoal) | — | — |

## Quaternius (86 ações) — as mais úteis para luta de anime
| ação | duração | uso |
|---|---|---|
| Walk_Loop / Walk_Formal_Loop | 1,07 s | andar (Gojo no Vazio, em Shibuya) |
| Jog_Fwd_Loop / Sprint_Loop | 0,75 / 0,53 s | correr |
| Sword_Dash | 1,25 s | investida com lâmina (estocada do Toji) |
| Sword_Regular_A/B/C (+_Rec), Sword_Regular_Combo, Sword_Heavy_Combo | 0,35–3,5 s | golpes de espada, combos |
| Punch_Jab / Punch_Cross / Melee_Hook (+_Rec) | 0,37–0,8 s | socos |
| Hit_Chest / Hit_Head / Hit_Knockback | 0,27–0,67 s | levar golpe, ser arremessado |
| Death01 | 1,92 s | cair (de costas) |
| LayToIdle | 1,23 s | levantar do chão |
| OverhandThrow | 1,07 s | arremessar (bola de fogo do Jogo) |
| Spell_Simple_Enter/Idle/Shoot/Exit | 0,35–1,7 s | lançar poder (Roxo, técnica) |
| NinjaJump_Start/Idle/Land | 0,77–1,6 s | salto ninja (pular de galho em galho) |
| Roll / Slide_Start/Loop/Exit | 0,4–1,6 s | rolar, deslizar, desviar |
| Jump_Start/Loop/Land | 1–2 s | pular |
| Idle_FoldArms_Loop | 2 s | braços cruzados |
| Idle_Loop / Idle_Talking_Loop / Yes / Idle_No_Loop | 2–2,35 s | parado vivo, falar, concordar, negar |
| Crouch_Idle_Loop / Crouch_Fwd_Loop | 1,6–2,35 s | agachado |
| Sitting_* , Driving_Loop, PickUp_Table, Interact, Consume | — | cenas normais |
Testado no rig (blender/lookdev/teste_quaternius.py): andar, investida, queda e levantar ok; abrir cotovelos
(pole_arm) nos golpes porque o tronco chibi é largo.
