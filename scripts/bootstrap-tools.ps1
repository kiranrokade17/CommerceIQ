# Portable tools stay under the repository and never alter the machine PATH.
$ErrorActionPreference = 'Stop'
$tools = Join-Path (Split-Path $PSScriptRoot -Parent) '.tools'
New-Item -Path $tools -ItemType Directory -Force | Out-Null

function Install-VerifiedArchive {
    param([string]$Uri, [string]$Sha256, [string]$Destination, [string]$Executable)
    if (Test-Path -LiteralPath (Join-Path $tools $Executable) -PathType Leaf) { return }
    $archive = Join-Path $tools (Split-Path $Uri -Leaf)
    if (-not (Test-Path -LiteralPath $archive) -or (Get-FileHash -LiteralPath $archive).Hash -ne $Sha256) {
        Write-Host "Downloading $Uri"
        curl.exe --fail --location --retry 3 --silent --show-error --output $archive $Uri
        if ($LASTEXITCODE -ne 0) { throw "Download failed for $Uri" }
    }
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $Sha256) {
        throw "SHA-256 mismatch for $archive. Extraction stopped."
    }
    $target = Join-Path $tools $Destination
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    tar.exe -xf $archive -C $target
    if ($LASTEXITCODE -ne 0) { throw "Could not extract $archive" }
}

Install-VerifiedArchive 'https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip' '97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc' '.' 'node-v24.24.0-win-x64/node.exe'
Install-VerifiedArchive 'https://github.com/git-for-windows/git/releases/download/v2.56.1.windows.2/MinGit-2.56.1.2-64-bit.zip' 'e9a9cad9be796c049d2bf709aadb728d85615011675b8e0c67548bda66f30d28' 'git' 'git/cmd/git.exe'
. "$PSScriptRoot\use-tools.ps1"
node.exe --version
npm.cmd --version
git.exe --version
