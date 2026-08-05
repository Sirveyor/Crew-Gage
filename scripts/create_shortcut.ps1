# Creates a desktop shortcut for CrewGage.
# Run from the project root: .venv\Scripts\python -m scripts.create_shortcut
# OR: powershell -ExecutionPolicy Bypass -File scripts\create_shortcut.ps1

$projectRoot = Split-Path -Parent $PSScriptRoot
$launchBat   = Join-Path $projectRoot "launch.bat"
$iconPath    = Join-Path $projectRoot "assets\crewgage.ico"
$desktop     = [Environment]::GetFolderPath("Desktop")
$shortcut    = Join-Path $desktop "CrewGage.lnk"

# Step 1 – generate the icon
Write-Host "Generating icon..."
& (Join-Path $projectRoot ".venv\Scripts\python.exe") -m scripts.create_icon
if ($LASTEXITCODE -ne 0) { Write-Error "Icon generation failed."; exit 1 }

# Step 2 – create the .lnk shortcut
Write-Host "Creating desktop shortcut..."
$wsh = New-Object -ComObject WScript.Shell
$lnk = $wsh.CreateShortcut($shortcut)
$lnk.TargetPath       = $launchBat
$lnk.WorkingDirectory = $projectRoot
$lnk.Description      = "CrewGage - Crew Performance Tracker"
$lnk.IconLocation     = "$iconPath,0"
$lnk.WindowStyle      = 3   # maximised – best for TUI apps
$lnk.Save()

Write-Host "Shortcut created: $shortcut"
