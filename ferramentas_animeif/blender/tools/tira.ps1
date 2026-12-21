# QA em movimento: tiras de quadros seguidos (a cada 0,5 s) de uma seção final, com o tempo carimbado.
# Uso: powershell -File tira.ps1 sec01   -> renders/lookdev/v2/tiras/sec01_NN.png (8x6 quadros = 24 s por folha)
param([string]$Sec, [double]$Fps = 2)
$ROOT = if ($env:ANIMEIF_ROOT) { $env:ANIMEIF_ROOT } else { (Resolve-Path "$PSScriptRoot\..\..").Path }
$src = "$ROOT\renders\final\$Sec.mp4"
$out = "$ROOT\renders\lookdev\v2\tiras"
New-Item -ItemType Directory -Force $out | Out-Null
Remove-Item "$out\${Sec}_*.png" -ErrorAction SilentlyContinue
$vf = "fps=$Fps,scale=320:-1,drawtext=fontfile='C\:/Windows/Fonts/arialbd.ttf':text='%{pts\:hms}':fontcolor=yellow:fontsize=18:box=1:boxcolor=black@0.6:x=4:y=4,tile=8x6"
ffmpeg -y -loglevel error -i $src -vf $vf "$out\${Sec}_%02d.png"
Get-ChildItem "$out\${Sec}_*.png" | ForEach-Object FullName
