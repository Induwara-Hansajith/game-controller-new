param(
    [switch]$SkipAndroid,
    [switch]$SkipPC
)

$ErrorActionPreference = "Stop"

$RepoRoot = $PSScriptRoot
$VersionFile = Join-Path $RepoRoot "VERSION"
if (-not (Test-Path $VersionFile)) {
    throw "VERSION file not found at $VersionFile"
}

$Version = (Get-Content -Path $VersionFile -Raw -Encoding UTF8).Trim()
if ([string]::IsNullOrWhiteSpace($Version)) {
    throw "VERSION file is empty."
}

$BuildsRoot = Join-Path $RepoRoot "builds"
$VersionDir = Join-Path $BuildsRoot $Version
New-Item -ItemType Directory -Force -Path $VersionDir | Out-Null

$BuiltArtifacts = @()

if (-not $SkipAndroid) {
    Write-Host "Building Android APK ($Version)..." -ForegroundColor Cyan
    & (Join-Path $RepoRoot "android\gradlew.bat") -p (Join-Path $RepoRoot "android") assembleDebug
    if ($LASTEXITCODE -ne 0) {
        throw "Android Gradle build failed with exit code $LASTEXITCODE"
    }

    $ApkSearchDir = Join-Path $RepoRoot "android\app\build\outputs\apk\debug"
    $ApkSource = Get-ChildItem -Path $ApkSearchDir -Filter "*.apk" |
        Sort-Object LastWriteTimeUtc -Descending |
        Select-Object -First 1
    if (-not $ApkSource) {
        throw "No APK found in $ApkSearchDir"
    }

    $ApkDestName = "PocketController-Android-$Version.apk"
    $ApkDestPath = Join-Path $VersionDir $ApkDestName
    Copy-Item -Path $ApkSource.FullName -Destination $ApkDestPath -Force
    $ApkHash = (Get-FileHash -Path $ApkDestPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $BuiltArtifacts += [ordered]@{
        platform = "android"
        file     = $ApkDestName
        path     = "builds/$Version/$ApkDestName"
        sizeBytes = (Get-Item $ApkDestPath).Length
        sha256   = $ApkHash
    }
}

if (-not $SkipPC) {
    Write-Host "Building Windows PC executable ($Version)..." -ForegroundColor Cyan
    & cmd.exe /c "`"$(Join-Path $RepoRoot 'pc\build.bat')`""
    if ($LASTEXITCODE -ne 0) {
        throw "Windows PC build failed with exit code $LASTEXITCODE"
    }

    $PcSource = Join-Path $RepoRoot "pc\dist\PocketController-PC-$Version.exe"
    if (-not (Test-Path $PcSource)) {
        throw "Expected PC executable not found at $PcSource"
    }

    $PcDestName = "PocketController-PC-$Version.exe"
    $PcDestPath = Join-Path $VersionDir $PcDestName
    Copy-Item -Path $PcSource -Destination $PcDestPath -Force
    $PcHash = (Get-FileHash -Path $PcDestPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $BuiltArtifacts += [ordered]@{
        platform  = "windows"
        file      = $PcDestName
        path      = "builds/$Version/$PcDestName"
        sizeBytes = (Get-Item $PcDestPath).Length
        sha256    = $PcHash
    }
}

if ($BuiltArtifacts.Count -eq 0) {
    throw "Both -SkipAndroid and -SkipPC were set; nothing was built."
}

$ShaLines = $BuiltArtifacts | ForEach-Object { "$($_.sha256) *$($_.file)" }
Set-Content -Path (Join-Path $VersionDir "SHA256SUMS.txt") -Value ($ShaLines -join [Environment]::NewLine) -Encoding UTF8

$GitCommit = $null
$GitDirty = $null
try {
    $GitCommit = (git -C $RepoRoot rev-parse --short HEAD 2>$null).Trim()
    $StatusLines = git -C $RepoRoot status --porcelain 2>$null
    $GitDirty = [bool]($StatusLines -and $StatusLines.Count -gt 0)
} catch {
    $GitCommit = $null
}

$BuildInfo = [ordered]@{
    version    = $Version
    builtAtUtc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    gitCommit  = $GitCommit
    gitDirty   = $GitDirty
    artifacts  = $BuiltArtifacts
}

$BuildInfoPath = Join-Path $VersionDir "build-info.json"
$BuildInfo | ConvertTo-Json -Depth 5 | Set-Content -Path $BuildInfoPath -Encoding UTF8
$BuildInfo | ConvertTo-Json -Depth 5 | Set-Content -Path (Join-Path $BuildsRoot "latest.json") -Encoding UTF8

$AllEntries = @()
Get-ChildItem -Path $BuildsRoot -Directory | ForEach-Object {
    $InfoFile = Join-Path $_.FullName "build-info.json"
    if (Test-Path $InfoFile) {
        $AllEntries += (Get-Content -Path $InfoFile -Raw -Encoding UTF8 | ConvertFrom-Json)
    }
}
$AllEntries = $AllEntries | Sort-Object -Property builtAtUtc -Descending

$Manifest = [ordered]@{
    latestVersion = $Version
    updatedAtUtc  = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    versions      = @($AllEntries)
}
$Manifest | ConvertTo-Json -Depth 6 | Set-Content -Path (Join-Path $BuildsRoot "manifest.json") -Encoding UTF8

Write-Host ""
Write-Host "Versioned builds ready in $VersionDir" -ForegroundColor Green
foreach ($Artifact in $BuiltArtifacts) {
    $SizeMb = [math]::Round($Artifact.sizeBytes / 1MB, 2)
    Write-Host ("  - {0} ({1} MB) sha256={2}" -f $Artifact.path, $SizeMb, $Artifact.sha256.Substring(0, 12))
}
Write-Host "Index updated: builds/latest.json and builds/manifest.json"
