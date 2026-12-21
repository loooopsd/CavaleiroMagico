# Folha de contato dos stills de uma seção: .\grade.ps1 sec03 saida.png [colunas]
param([string]$sec, [string]$out, [int]$cols = 4)
$ROOT = if ($env:ANIMEIF_ROOT) { $env:ANIMEIF_ROOT } else { (Resolve-Path "$PSScriptRoot\..\..").Path }
$dir = "$ROOT\renders\$sec\stills"
$files = Get-ChildItem $dir -Filter *.png | Sort-Object Name
$in = @(); $fc = ''; $i = 0
foreach ($f in $files) {
    $in += '-i'; $in += $f.FullName
    $fc += "[$($i):v]scale=480:270,drawtext=fontfile='C\:/Windows/Fonts/arialbd.ttf':text='$($f.BaseName)':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6[v$i];"
    $i++
}
$n = $files.Count
$lay = @(); for ($k = 0; $k -lt $n; $k++) { $lay += "$(($k % $cols) * 480)_$([math]::Floor($k / $cols) * 270)" }
$l = ''; for ($k = 0; $k -lt $n; $k++) { $l += "[v$k]" }
$fc += $l + "xstack=inputs=$($n):layout=" + ($lay -join '|') + ":fill=black[o]"
ffmpeg -y -loglevel error @in -filter_complex $fc -map "[o]" $out
