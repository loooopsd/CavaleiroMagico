# Fila de render: espera o Blender que estiver rodando terminar e renderiza + finaliza cada seção, em ordem.
# Uso: powershell -File fila.ps1 sec04 sec05 ...
$BL = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
Set-Location D:\animeif
while (Get-Process blender -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
foreach ($sec in $args) {
    $t0 = Get-Date
    Remove-Item "renders\$sec\f_*.png" -ErrorAction SilentlyContinue
    & $BL -b --factory-startup -P "blender\secoes\$sec.py" -- "D:\animeif\audio\$sec\timeline.json" render 2>&1 |
        Select-String -Pattern 'Traceback|Error|\] OK|parte' | ForEach-Object { "[$sec] $_" }
    python -I blender\tools\finalize.py $sec 2>&1 | Select-String -Pattern 'final|Traceback|Error' | ForEach-Object { "[$sec] $_" }
    "[$sec] pronto em $([int]((Get-Date) - $t0).TotalMinutes) min"
}
