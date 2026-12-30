# Gabbar Laptop Agent - Windows app install
# PowerShell me ye ek line chalao:
# irm https://raw.githubusercontent.com/mradityatripathi5056-sudo/gabbar-laptop-agent/main/install.ps1 | iex
#
# Is app ko system Python ki zaroorat nahi hai. Installer apna chhota
# bundled Python GabbarAgent folder ke andar rakhta hai, isliye Windows
# Store wala nakli "python" shortcut bhi dikkat nahi dega.
param(
    [string]$LocalSource = ""
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$repoZip = "https://github.com/mradityatripathi5056-sudo/gabbar-laptop-agent/archive/refs/heads/main.zip"
$pythonVersion = "3.12.10"
$pythonZipUrl = "https://www.python.org/ftp/python/$pythonVersion/python-$pythonVersion-embed-amd64.zip"
$dest = Join-Path $env:LOCALAPPDATA "GabbarAgent"
$pythonDir = Join-Path $dest "python"
$bundledPython = Join-Path $pythonDir "python.exe"
$bundledPythonw = Join-Path $pythonDir "pythonw.exe"
$agentScript = Join-Path $dest "GabbarAgent.py"
$iconPath = Join-Path $dest "Gabbar.ico"

function Write-Step($text) {
    Write-Host "  $text" -ForegroundColor Cyan
}

function Test-BundledPython {
    if (-not (Test-Path $bundledPython)) { return $false }
    if (-not (Test-Path $bundledPythonw)) { return $false }
    try {
        $version = & $bundledPython --version 2>&1
        return ($LASTEXITCODE -eq 0 -and "$version" -match "^Python 3\.")
    } catch {
        return $false
    }
}

function Test-RealSystemPython {
    # Sirf jaankari ke liye. WindowsApps wala stub asli Python nahi hota,
    # isliye use kabhi app chalane ke liye use nahi karte.
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $cmd) { return $false }
    if ($cmd.Source -like "*\Microsoft\WindowsApps\*") { return $false }
    try {
        $version = & $cmd.Source --version 2>&1
        return ($LASTEXITCODE -eq 0 -and "$version" -match "^Python 3\.")
    } catch {
        return $false
    }
}

Write-Host ""
Write-Host "  GABBAR LAPTOP AGENT app install ho raha hai..." -ForegroundColor Green
Write-Host ""

New-Item -ItemType Directory -Force -Path $dest | Out-Null

# 1) App ki files lao: ZIP se chalaya hai to wahi se, warna GitHub se.
$sourceDir = $null
if ($LocalSource) { $LocalSource = $LocalSource.Trim().Trim('"').TrimEnd('\') }
$localOk = $false
try { $localOk = [bool]($LocalSource -and (Test-Path -LiteralPath (Join-Path $LocalSource "GabbarAgent.py"))) } catch { $localOk = $false }
if ($localOk) {
    $sourceDir = (Resolve-Path $LocalSource).Path
    Write-Step "Local package se files le raha hoon..."
} else {
    Write-Step "GitHub se Gabbar ki latest files la raha hoon..."
    $tmpZip = Join-Path $env:TEMP "gabbar-laptop-agent.zip"
    $extractRoot = Join-Path $env:TEMP "gabbar-laptop-agent-main"
    Invoke-WebRequest -Uri $repoZip -OutFile $tmpZip -UseBasicParsing
    if (Test-Path $extractRoot) { Remove-Item $extractRoot -Recurse -Force }
    Expand-Archive -Path $tmpZip -DestinationPath $env:TEMP -Force
    $sourceDir = $extractRoot
}

$appFiles = @(
    "GabbarAgent.py", "gabbar_brain.py", "gabbar_playbooks.json", "gabbar_ui.html", "Gabbar_Logo.svg", "Gabbar.ico",
    "README_Pehle_Ye_Padho.txt", "SKILLS.md", "install.ps1",
    "1_Install_Gabbar.bat", "2_Start_Gabbar.bat",
    "3_Stop_Gabbar.bat", "4_Uninstall_Gabbar.bat"
)
foreach ($file in $appFiles) {
    $src = Join-Path $sourceDir $file
    if (Test-Path $src) { Copy-Item $src (Join-Path $dest $file) -Force }
}
if (-not (Test-Path $agentScript)) {
    throw "GabbarAgent.py nahi mili. Internet check karke install dobara chalao."
}
# Purani config (pairing code / API key) overwrite nahi hoti.

# 2) Bundled Python: system Python ho ya na ho, app isi se chalega.
if (Test-BundledPython) {
    Write-Step "Bundled Python pehle se hai, wahi use hoga."
} else {
    if (Test-RealSystemPython) {
        Write-Step "System Python mila, phir bhi app ke liye bundled Python laga raha hoon taaki baad me dikkat na aaye..."
    } else {
        Write-Step "Asli Python nahi mila (Windows Store shortcut asli Python nahi hai). Bundled Python download kar raha hoon..."
    }
    $pythonZip = Join-Path $env:TEMP "gabbar-python-embed.zip"
    Invoke-WebRequest -Uri $pythonZipUrl -OutFile $pythonZip -UseBasicParsing
    if (Test-Path $pythonDir) { Remove-Item $pythonDir -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $pythonDir | Out-Null
    Expand-Archive -Path $pythonZip -DestinationPath $pythonDir -Force
    if (-not (Test-BundledPython)) {
        throw "Bundled Python download hua lekin chala nahi. Internet/antivirus check karke dobara chalao."
    }
    Write-Step "Bundled Python taiyaar hai."
}

# 3) App shortcuts: Desktop + Start Menu + Startup, Gabbar icon ke saath.
Write-Step "Desktop, Start Menu aur Startup shortcuts bana raha hoon..."
$ws = New-Object -ComObject WScript.Shell
$shortcutDirs = @(
    [Environment]::GetFolderPath("Desktop"),
    (Join-Path ([Environment]::GetFolderPath("Programs")) ""),
    [Environment]::GetFolderPath("Startup")
)
foreach ($dir in $shortcutDirs) {
    if (-not $dir) { continue }
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $shortcut = $ws.CreateShortcut((Join-Path $dir "Gabbar Laptop Agent.lnk"))
    $shortcut.TargetPath = $bundledPythonw
    $shortcut.Arguments = '"' + $agentScript + '" --open'
    $shortcut.WorkingDirectory = $dest
    $shortcut.Description = "Gabbar Laptop Agent"
    if (Test-Path $iconPath) { $shortcut.IconLocation = $iconPath }
    $shortcut.Save()
}

# 4) Phone se connect ke liye firewall (ek baar Yes dabana pad sakta hai).
try {
    Start-Process netsh -ArgumentList 'advfirewall firewall add rule name="Gabbar Laptop Agent" dir=in action=allow protocol=TCP localport=8765' -Verb RunAs -Wait -ErrorAction Stop | Out-Null
} catch {
    Write-Host "  Firewall wala Yes nahi hua to phone connect me dikkat aa sakti hai; laptop par app phir bhi chalega." -ForegroundColor Yellow
}

# 5) Purana Gabbar band karo, naya bundled Python se chalao.
Get-CimInstance Win32_Process |
    Where-Object { $_.Name -like "python*" -and $_.CommandLine -like "*GabbarAgent.py*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1

Write-Step "Gabbar chalu kar raha hoon..."
$proc = Start-Process $bundledPythonw -ArgumentList ('"' + $agentScript + '"') -WorkingDirectory $dest -PassThru

# 6) Sach me chalu hua ya nahi, port par check karke hi success bolo.
$ready = $false
for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Milliseconds 800
    if ($proc.HasExited) { break }
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:8765/api/status" -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) { $ready = $true; break }
    } catch {}
}

Write-Host ""
if ($ready) {
    Start-Process "http://127.0.0.1:8765"
    Write-Host "  HO GAYA BHAI! Gabbar laptop par chalu hai, check karke bola hai." -ForegroundColor Green
    Write-Host "  Browser me Gabbar khul gaya hoga. Phone ka address aur"
    Write-Host "  pairing code wahi page par neeche dikhega."
    Write-Host "  Desktop par 'Gabbar Laptop Agent' app shortcut bhi ban gaya hai."
} else {
    Write-Host "  Gabbar chalu nahi ho paya bhai, jhooth nahi bolunga." -ForegroundColor Red
    Write-Host "  Log file dekho: $dest\gabbar.log"
    Write-Host "  Ya PowerShell me ye chalakar error ki photo bhej do:"
    Write-Host "  & `"$bundledPython`" `"$agentScript`""
    throw "Gabbar server port 8765 par jawab nahi de raha."
}
Write-Host ""
