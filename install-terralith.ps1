param(
    [Parameter(Mandatory)][string]$InstanceDir,
    [string]$HorizonPortPackExe = "",
    [string]$VanillaBiomesJson = ""
)
$ErrorActionPreference = "Stop"

$url = "https://cdn.modrinth.com/data/8oi3bsk5/versions/IY93YaEe/Terralith_1.21.1_v2.6.2_Neoforge.jar"
$expectedSha512 = "35298f1682567f63dc16658b04cee5498b30819f1c05f9712b4480d7f5eb17059db3b13ab14f81a05fe257149d11ced2cce2030d3727c1747edd8657c53e2a85"

if (-not $HorizonPortPackExe) {
    $candidates = Get-ChildItem "$env:APPDATA\horizon-launcher\native\source\*\target\release\horizon-port-pack.exe" -ErrorAction SilentlyContinue
    if ($candidates) { $HorizonPortPackExe = $candidates[0].FullName }
}
if (-not $HorizonPortPackExe -or -not (Test-Path $HorizonPortPackExe)) {
    throw "Could not locate horizon-port-pack.exe. Build it with: cargo build --release -p horizon-port-pack-cli"
}

if (-not $VanillaBiomesJson) {
    $bc = Get-ChildItem "$env:APPDATA\horizon-launcher\versions\*\.local\horizon-client\*\worldgen\biomes.json" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending
    if ($bc) { $VanillaBiomesJson = $bc[0].FullName }
}

$jarsDir = Join-Path $InstanceDir "jars"
New-Item -ItemType Directory -Path $jarsDir -Force | Out-Null
$jarPath = Join-Path $jarsDir "$expectedSha512.jar"

if (-not (Test-Path $jarPath)) {
    Write-Host "Downloading official unmodified Terralith 2.6.2 from Modrinth..."
    Invoke-WebRequest -Uri $url -OutFile $jarPath -UserAgent "horizon-terralith-installer/1.0"
}
$actual = (Get-FileHash -Path $jarPath -Algorithm SHA512).Hash.ToLowerInvariant()
if ($actual -ne $expectedSha512) {
    Remove-Item $jarPath -Force
    throw "SHA-512 mismatch for downloaded Terralith jar ($actual != $expectedSha512)"
}

$dst = Join-Path $InstanceDir "new-world-datapacks\terralith"
Remove-Item $dst -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path (Split-Path $dst -Parent) -Force | Out-Null

Write-Host "Upgrading Terralith locally via horizon-port-pack..."
& $HorizonPortPackExe upgrade-datapack $jarPath $dst
if ($LASTEXITCODE -ne 0) { throw "horizon-port-pack upgrade-datapack failed" }

Write-Host "Finalizing 26.4.1 biome feature order, predicates, loot tables, and recipes locally..."
python (Join-Path $PSScriptRoot "upgrade_terralith.py") $dst $VanillaBiomesJson
if ($LASTEXITCODE -ne 0) { throw "upgrade_terralith.py failed" }

Write-Host "Done! Installed upgraded Terralith into $dst"
