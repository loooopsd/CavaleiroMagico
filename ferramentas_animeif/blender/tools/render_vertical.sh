#!/bin/bash
# Igual ao render_vertical.ps1 (para quando a política do PowerShell bloqueia .ps1).
# Uso: bash blender/tools/render_vertical.sh producao/short01_teste.txt [pct=100]
cd /d/animeif
BL='/c/Program Files/Blender Foundation/Blender 5.2/blender.exe'
PCT=${2:-100}
export VERTICAL=1 SEM_CARTAO=1
grep -v '^\s*#' "$1" | while read -r scr tl fx sh; do
  [ -z "$scr" ] && continue
  base=${scr%%:*}; parte=""; [ "$scr" != "$base" ] && parte=${scr#*:}
  export RENDER_FRAMES="$fx" VERT_SHIFT="$sh"
  t0=$(date +%s)
  "$BL" -b --factory-startup -P blender/secoes/$base.py -- $tl render $PCT $parte 2>&1 | grep -E "Error|Traceback|OK render|parte .* OK|BLOQUEADO|^  sev3" | sed "s/^/[$scr] /"
  echo "[$scr] $(( ($(date +%s)-t0)/60 )) min"
done
