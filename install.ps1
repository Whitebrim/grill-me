# Run from a permanent checkout. Re-running after git pull updates the plugin.
$ErrorActionPreference = 'Stop'
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$promptPath = Join-Path $root 'prompts/grill-me.md'
$source = Join-Path $PSScriptRoot 'prompts/grill-me.md'
$python = if ($env:OS -eq 'Windows_NT') { 'python' } else { 'python3' }

Get-Command codex, $python -CommandType Application | Out-Null
& $python -I -S -c 'import sys; sys.exit(sys.version_info < (3, 9))'
if ($LASTEXITCODE) { throw 'Python 3.9+ required.' }

function Invoke-GrillCodex {
    $result = & codex @args --json
    if ($LASTEXITCODE) { throw "codex $args failed." }
    $result | ConvertFrom-Json
}

# Do not replace unrelated commands or marketplace registrations.
if (Test-Path -LiteralPath $promptPath) {
    $current = [IO.File]::ReadAllText($promptPath).Trim().Replace("`r", '')
    $expected = [IO.File]::ReadAllText($source).Trim().Replace("`r", '')
    if ($current -notin @($expected, $expected.Replace('$grill-me:interview', '$grill-me'))) {
        throw "Custom command exists. Back it up first: $promptPath"
    }
}
$market = (Invoke-GrillCodex plugin marketplace list).marketplaces |
    Where-Object name -eq 'grill-local'
if ($market -and $market.root -ne $PSScriptRoot) {
    throw "grill-local is already registered at $($market.root). Update that checkout."
}
Invoke-GrillCodex plugin marketplace add $PSScriptRoot | Out-Null
$plugin = Invoke-GrillCodex plugin add 'grill-me@grill-local'
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath "$PSScriptRoot/plugins/grill-me/.codex-plugin/plugin.json" | ConvertFrom-Json
if ($plugin.version -ne $manifest.version) { throw 'Plugin version mismatch.' }

New-Item -ItemType Directory -Force -Path (Split-Path $promptPath) | Out-Null
Copy-Item -LiteralPath $source -Destination $promptPath -Force
& $python -I -S "$PSScriptRoot/check.py"
if ($LASTEXITCODE) { throw 'Codex integration check failed.' }
Write-Host "Grill-me $($plugin.version) installed. Restart Codex Desktop and type /gri."
