# PKANGBAYI — compilation locale Windows 10 version 1607
# À exécuter depuis le dossier racine du dépôt, avec Windows PowerShell 5.1.
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = (Get-Location).Path
if (!(Test-Path (Join-Path $Root "main.py")) -or !(Test-Path (Join-Path $Root "requirements.txt"))) {
    throw "Ouvrez PowerShell dans le dossier racine PKANGBAYI (main.py et requirements.txt doivent être présents)."
}

$BuildRoot = Join-Path $env:LOCALAPPDATA "PKANGBAYI-BuildTools"
$PythonHome = Join-Path $BuildRoot "Python310"
$Python = Join-Path $PythonHome "python.exe"
$InnoHome = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6"
$ISCC = Join-Path $InnoHome "ISCC.exe"
if (!(Test-Path $ISCC)) { $ISCC = Join-Path $env:ProgramFiles "Inno Setup 6\\ISCC.exe" }
New-Item -ItemType Directory -Force -Path $BuildRoot, (Join-Path $Root "installer") | Out-Null

function Download-File([string]$Url, [string]$Destination) {
    Write-Host "Téléchargement : $Url"
    Invoke-WebRequest -Uri $Url -OutFile $Destination -UseBasicParsing
    if (!(Test-Path $Destination) -or (Get-Item $Destination).Length -lt 100000) {
        throw "Téléchargement incomplet : $Destination"
    }
}

# Python 3.10.11 est choisi pour la compatibilité avec les anciennes versions de Windows.
if (!(Test-Path $Python)) {
    $pyInstaller = Join-Path $BuildRoot "python-3.10.11-amd64.exe"
    Download-File "https://www.python.org/ftp/python/3.10.11/python-3.10.11-amd64.exe" $pyInstaller
    $p = Start-Process -FilePath $pyInstaller -ArgumentList @("/quiet", "InstallAllUsers=0", "TargetDir=$PythonHome", "Include_launcher=0", "Include_test=0", "PrependPath=0") -Wait -PassThru
    if ($p.ExitCode -ne 0 -or !(Test-Path $Python)) { throw "Installation de Python impossible. Code : $($p.ExitCode)" }
}

# Installer Inno Setup si le compilateur n'est pas déjà présent.
if (!(Test-Path $ISCC)) {
    $InnoInstaller = Join-Path $BuildRoot "innosetup.exe"
    Download-File "https://jrsoftware.org/download.php/is.exe" $InnoInstaller
    $p = Start-Process -FilePath $InnoInstaller -ArgumentList @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-") -Wait -PassThru
    if ($p.ExitCode -ne 0 -or !(Test-Path $ISCC)) {
        $candidate = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"
        if (Test-Path $candidate) { $ISCC = $candidate } else { throw "Installation d'Inno Setup impossible. Code : $($p.ExitCode)" }
    }
}

Write-Host "1/6 — Mise à jour de pip"
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Mise à jour de pip échouée." }

Write-Host "2/6 — Installation des dépendances"
& $Python -m pip install -r (Join-Path $Root "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Installation des dépendances échouée." }

Write-Host "3/6 — Tests automatisés"
& $Python -m pytest -q tests
if ($LASTEXITCODE -ne 0) { throw "Les tests ont échoué : aucun installateur ne sera publié." }

Write-Host "4/6 — Vérification de PySide2 et construction"
$mainSource = Get-Content (Join-Path $Root "main.py") -Raw
if ($mainSource -notmatch 'return app\.exec_\(\)') { throw "main.py doit utiliser app.exec_() avec PySide2." }
$qt6 = Get-ChildItem -Path (Join-Path $Root "app"), (Join-Path $Root "main.py") -Recurse -File -Filter *.py | Select-String -Pattern 'PySide6|shiboken6'
if ($qt6) { throw "Des imports Qt 6 subsistent ; construction annulée." }
& (Join-Path $PythonHome "Scripts\pyinstaller.exe") --noconfirm --clean --onedir --windowed --name PKANGBAYI --collect-all PySide2 --collect-all shiboken2 --add-data "app/database/migrations;app/database/migrations" (Join-Path $Root "main.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller a échoué." }

Write-Host "5/6 — Préparation du runtime Microsoft Visual C++"
$vcRuntime = Join-Path $Root "installer\vc_redist.x64.exe"
Download-File "https://aka.ms/vs/17/release/vc_redist.x64.exe" $vcRuntime

Write-Host "6/6 — Création et vérification de l'installateur"
& $ISCC (Join-Path $Root "installer\PKANGBAYI.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup a échoué." }
$installer = Join-Path $Root "dist-installer\PKANGBAYI-Setup-0.1.1.exe"
if (!(Test-Path $installer)) { throw "L'installateur attendu est introuvable." }

$target = Join-Path $BuildRoot "test-install"
$marker = Join-Path $BuildRoot "qt-self-test.txt"
Remove-Item $target -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item $marker -Force -ErrorAction SilentlyContinue
$p = Start-Process -FilePath $installer -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$target`"" -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "Installation de test échouée : $($p.ExitCode)" }
$exe = Join-Path $target "PKANGBAYI.exe"
if (!(Test-Path $exe)) { throw "PKANGBAYI.exe absent de l'installation." }
$t = Start-Process -FilePath $exe -ArgumentList "--self-test-qt `"$marker`"" -WorkingDirectory $target -Wait -PassThru
if (!(Test-Path $marker)) { throw "Le test Qt n'a produit aucun rapport. Code : $($t.ExitCode)" }
$report = Get-Content $marker -Raw
if ($t.ExitCode -ne 0 -or !$report.StartsWith("OK Qt")) { throw "Le test Qt a échoué : $report" }

Write-Host ""
Write-Host "SUCCÈS : tests, création de l'installateur et test Qt terminés."
Write-Host "Installateur : $installer"
