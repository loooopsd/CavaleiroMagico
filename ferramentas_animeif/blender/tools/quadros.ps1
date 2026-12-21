# Folha de quadros de um mp4 final: .\quadros.ps1 sec03 saida.png 12
param([string]$sec, [string]$out, [int]$n = 12, [int]$cols = 4)
$ROOT = if ($env:ANIMEIF_ROOT) { $env:ANIMEIF_ROOT } else { (Resolve-Path "$PSScriptRoot\..\..").Path }
$mp4 = "$ROOT\renders\final\$sec.mp4"
$dur = [double](ffprobe -v error -show_entries format=duration -of csv=p=0 $mp4)
$in = @(); $tmp = Join-Path $env:TEMP "q_$sec"; New-Item -ItemType Directory -Force $tmp | Out-Null
for ($i = 0; $i -lt $n; $i++) {
    $t = [math]::Round(($i + 0.5) * $dur / $n, 2)
    ffmpeg -y -loglevel error -ss $t -i $mp4 -frames:v 1 -vf "scale=480:270,drawtext=fontfile='C\:/Windows/Fonts/arialbd.ttf':text='$t s':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6" "$tmp\q$i.png"
    $in += '-i'; $in += "$tmp\q$i.png"
}
$lay = @(); for ($k = 0; $k -lt $n; $k++) { $lay += "$(($k % $cols) * 480)_$([math]::Floor($k / $cols) * 270)" }
$l = ''; for ($k = 0; $k -lt $n; $k++) { $l += "[$($k):v]" }
ffmpeg -y -loglevel error @in -filter_complex ($l + "xstack=inputs=$($n):layout=" + ($lay -join '|') + "[o]") -map "[o]" $out
