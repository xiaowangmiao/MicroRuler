param([string]$Python='python', [string]$Samples=(Join-Path $PSScriptRoot 'samples'), [string]$Output=(Join-Path $PSScriptRoot 'dist'))
$ErrorActionPreference='Stop'
$source=Join-Path $PSScriptRoot 'src'
$dist=Join-Path $Output 'MicroRuler'
if (Test-Path -LiteralPath $dist){throw "Choose an unused output directory. Found $dist"}
New-Item -ItemType Directory -Path $Output -Force | Out-Null
& $Python -m PyInstaller --onedir --windowed --noupx --name MicroRuler --icon "$source\scope.ico" --version-file "$PSScriptRoot\version.txt" --distpath $Output --workpath "$Output\build" --specpath $Output --add-data "$source\index.html;." --collect-data webview --collect-data pythonnet --collect-data clr_loader --hidden-import webview.platforms.edgechromium --hidden-import webview.platforms.winforms --exclude-module matplotlib --exclude-module pandas --exclude-module tkinter --exclude-module pytest --log-level WARN "$source\scope.py"
if ($LASTEXITCODE -ne 0){throw 'Build failed'}
Copy-Item -LiteralPath "$PSScriptRoot\THIRD-PARTY-NOTICES.txt","$PSScriptRoot\GUIDE.txt","$PSScriptRoot\PRIVACY.md" -Destination $dist
if (Test-Path -LiteralPath $Samples){
 New-Item -ItemType Directory -Path "$dist\samples" | Out-Null
 Copy-Item -Path "$Samples\*.tif" -Destination "$dist\samples"
}
Write-Output "$dist\MicroRuler.exe"
