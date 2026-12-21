---
name: feedback-esconder-por-escala
description: Esconder/mostrar personagem SEMPRE com D.show (escala do root); D.vis na árvore religa todas as variantes de braço (luvas brotando)
metadata:
  node_type: memory
  type: feedback
  originSessionId: 80ee71f9-d3be-4a05-ac6d-d0cfc3b39b90
  modified: 2026-11-30T02:34:34.687Z
---

Hiding a character by calling `D.vis(D.tree(ch.holder), ...)` turns back on EVERY arm and face variant. In v06 (29/11) Zoro, Kuina, Tashigi, the hunters, Sanji and Mihawk showed up with a bunch of white arms and gloves in sec04, sec06 and sec07. The olho didn't see it, and I only caught it on the 1 frame/s strip.

**Why:** set_arm/set_expression control variant visibility. A vis() on the whole tree overrides them.

**How to apply:**
- In the section's `esconder()`, use `D.show(ch, t, on)`. At the end, set `ch.root.scale = (1,1,1)`, because `mundo(head_pivot)` reads the loose value: with the tiny scale, the head "goes into the floor" and the camera ends up inside the ground.
- Never mute fcurves to read a position. That makes Blender re-evaluate the animation and overwrites the loose values (Mihawk was out of frame).
- The olho now has a `bracos` sev3 check (more than one arm variant visible on the same side).
- Always look at a 1 frame/s strip of EVERY section before saying it's done (see [[feedback-conferir-no-quadro]]).
