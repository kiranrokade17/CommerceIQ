# Dot-source in each PowerShell session to prefer project-local tools.
$tools = Join-Path (Split-Path $PSScriptRoot -Parent) '.tools'
foreach ($folder in 'node-v24.24.0-win-x64', 'git\cmd') {
    $bin = Join-Path $tools $folder
    if ((Test-Path -LiteralPath $bin) -and ($env:Path -split ';' -notcontains $bin)) {
        $env:Path = "$bin;$env:Path"
    }
}
