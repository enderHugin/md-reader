# probar.ps1 - firma el paquete de md-reader con un certificado de prueba, lo instala y comprueba que vive bien dentro
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Foto($n) { $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height; [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0, 0, 0, 0, $i.Size); $i.Save("$pwd\$n.png") }
function Bien($c, $t) { if ($c) { "ok    $t" } else { "FALLO $t"; $script:mal++ } }
function Ventana($que) { Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "*$que*" } }
$script:mal = 0
$doc = "$env:USERPROFILE\prueba-store.md"
Set-Content $doc "# Prueba de la tienda`n`nTexto **negrita** y *cursiva*.`n`n- [x] hecho`n" -Encoding UTF8
# 1) la carpeta tal cual, sin instalar: el Python de dentro tiene Tk y las librerias
& "$pwd\paquete\python\python.exe" -c "import tkinter, markdown_it, PIL, sys; r = tkinter.Tk(); r.withdraw(); print('Tk', tkinter.TkVersion, 'Python', sys.version.split()[0]); sys.path.insert(0, r'$pwd\paquete\app'); import md_reader; print('STORE', md_reader.STORE, 'version', md_reader.APP_VERSION)" 2>&1 | Tee-Object -Variable sal
Bien ("$sal" -match 'Tk 8\.6' -and "$sal" -match 'STORE True') 'el Python del paquete trae Tk, markdown-it y Pillow, y md-reader se sabe de la tienda'
$d = Start-Process "$pwd\paquete\python\python.exe" -ArgumentList '-X', 'faulthandler', "$pwd\paquete\app\md_reader.py", "`"$doc`"" -PassThru -RedirectStandardOutput suelto-out.log -RedirectStandardError suelto-err.log
Start-Sleep 12; Foto 'suelto'; Bien (-not $d.HasExited) "sin instalar: se abre y sigue abierto ($($d.ExitCode))"
Get-Content suelto-out.log, suelto-err.log | Select-Object -Last 20
if (-not $d.HasExited) { Stop-Process $d -Force }
# 2) firmar con un certificado de prueba e instalar
$id = Get-Content tools\store\identidad.json -Raw | ConvertFrom-Json
$c = New-SelfSignedCertificate -Type Custom -Subject $id.editor -KeyUsage DigitalSignature -CertStoreLocation Cert:\CurrentUser\My -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')
Export-Certificate -Cert $c -FilePath prueba.cer | Out-Null; Import-Certificate -FilePath prueba.cer -CertStoreLocation Cert:\LocalMachine\TrustedPeople | Out-Null
Copy-Item md-reader.msix firmado.msix; & "$env:KIT\signtool.exe" sign /fd SHA256 /sha1 $c.Thumbprint firmado.msix | Select-Object -Last 2
$t = Get-Date; Add-AppxPackage firmado.msix; $p = Get-AppxPackage $id.nombre
Bien ($null -ne $p) "instalado en $([int]((Get-Date) - $t).TotalSeconds) s: $($p.PackageFullName)"
if (-not $p) { Get-AppxLastError; exit 1 }
$antes = (Get-ChildItem -Recurse -File $p.InstallLocation | Measure-Object).Count
# 3) abrirlo desde el menu Inicio
Start-Process "shell:AppsFolder\$($p.PackageFamilyName)!App"
Start-Sleep 15; Foto 'store-1'
$pr = Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like "$($p.InstallLocation)*" }
$pr | Select-Object ProcessId, Name, CommandLine | Format-Table -Wrap | Out-String -Width 220
Bien ($pr | Where-Object Name -eq 'pythonw.exe') 'desde el menu Inicio: se abre y sigue abierto'
Bien (Ventana 'md-reader') "con su ventana: $((Get-Process pythonw -ErrorAction SilentlyContinue).MainWindowTitle -join ' | ')"
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2
# 4) un .md como lo abre Windows con doble clic: el paquete lo recibe como archivo
Invoke-CommandInDesktopPackage -PackageFamilyName $p.PackageFamilyName -AppId App -Command "$($p.InstallLocation)\md-reader.exe" -Args "`"$doc`""
Start-Sleep 15; Foto 'store-2'
Bien (Ventana 'prueba-store.md') "abre el archivo recibido: $((Get-Process pythonw -ErrorAction SilentlyContinue).MainWindowTitle -join ' | ')"
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2
# 5) dentro del paquete: sin actualizador ni registro, y Windows le da identidad de paquete
@'
import ctypes, os, sys
sys.path.insert(0, sys.argv[1])
import md_reader
n = ctypes.c_uint32(0)
print('identidad', ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(n), None) != 15700)
print('STORE', md_reader.STORE)
print('configuracion', md_reader.config_dir())
'@ | Set-Content "$env:USERPROFILE\dentro.py"
Invoke-CommandInDesktopPackage -PackageFamilyName $p.PackageFamilyName -AppId App -Command cmd.exe -Args "/c `"`"$($p.InstallLocation)\python\python.exe`" `"$env:USERPROFILE\dentro.py`" `"$($p.InstallLocation)\app`" > `"$env:USERPROFILE\dentro.log`" 2>&1`""
Start-Sleep 8; $dl = Get-Content "$env:USERPROFILE\dentro.log" -Raw; $dl
Bien ($dl -match 'identidad True' -and $dl -match 'STORE True') 'dentro del paquete: identidad de paquete y modo tienda'
# 6) asociaciones declaradas en el paquete
$mf = [xml](Get-Content "$($p.InstallLocation)\AppxManifest.xml")
$tipos = $mf.SelectNodes("//*[local-name()='FileType']") | ForEach-Object { $_.InnerText }
Bien (($tipos -contains '.md') -and ($tipos -contains '.srt') -and ($tipos -contains '.mdtema')) "tipos de archivo: $($tipos -join ' ')"
# 7) nada se escribe en la carpeta del programa
$despues = (Get-ChildItem -Recurse -File $p.InstallLocation | Measure-Object).Count
Bien ($antes -eq $despues) "la carpeta del programa no cambia ($antes archivos)"
Bien (-not (Test-Path "$($p.InstallLocation)\app\__pycache__")) 'sin __pycache__ en la carpeta del programa'
# 8) reabrir y desinstalar
Start-Process "shell:AppsFolder\$($p.PackageFamilyName)!App"; Start-Sleep 12; Foto 'store-3'
Bien (Get-Process pythonw -ErrorAction SilentlyContinue) 'se vuelve a abrir'
Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2
Remove-AppxPackage $p.PackageFullName; Bien (-not (Get-AppxPackage $id.nombre)) 'se desinstala'
Bien (Test-Path $doc) 'al desinstalar, los documentos se quedan'
"fallos: $script:mal"; if ($script:mal) { exit 1 }
exit 0
