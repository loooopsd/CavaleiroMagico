# Renderiza em VERTICAL (9:16) só os quadros pedidos de cada seção -> renders/<sec>_v/f_####.png
# Uso: powershell -File blender/tools/render_vertical.ps1 -Plano producao/short01_plano.txt [-Pct 100]
# O plano tem uma linha por seção: <script>[:parte] <timeline> <faixas>   ex.: sec04 audio/sec04/timeline.json 25-122,187-295
# Seção dividida em partes (v04): sec01:b audio/sec01/timeline.json 1500-1600
param([string]$Plano, [int]$Pct = 100)
$bl = if ($env:BLENDER_EXE) { $env:BLENDER_EXE } else { "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" }
$ROOT = if ($env:ANIMEIF_ROOT) { $env:ANIMEIF_ROOT } else { (Resolve-Path "$PSScriptRoot\..\..").Path }
Set-Location $ROOT
$env:VERTICAL = '1'
$env:SEM_CARTAO = '1'
foreach ($ln in Get-Content $Plano) {
    if ($ln -match '^\s*#' -or $ln.Trim() -eq '') { continue }
    $p = $ln -split '\s+'
    $env:RENDER_FRAMES = $p[2]
    $env:VERT_SHIFT = if ($p.Count -gt 3) { $p[3] } else { '' }   # a-b:sx (janela 9:16 seguindo o assunto)
    $t0 = Get-Date
    $sp = $p[0] -split ':'
    $parte = if ($sp.Count -gt 1) { $sp[1] } else { $null }
    $argsP = @($p[1], 'render', $Pct) + $(if ($parte) { @($parte) } else { @() })
    & $bl -b --factory-startup -P "blender\secoes\$($sp[0]).py" -- @argsP 2>&1 | Select-String -Pattern "Error|Traceback|OK render|parte .* OK" | ForEach-Object { "[$($p[0])] $($_.Line)" }
    "[$($p[0])] {0:N1} min" -f ((Get-Date) - $t0).TotalMinutes
}
