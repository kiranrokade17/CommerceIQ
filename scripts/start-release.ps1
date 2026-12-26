param([switch]$Build, [switch]$Check)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$python = Join-Path $PWD '.venv\Scripts\python.exe'
if ($Build -or !(Test-Path -LiteralPath 'frontend\dist\index.html')) {
    $env:Path = "$PWD\.tools\node-v24.24.0-win-x64;$env:Path"
    npm.cmd --prefix frontend run build
    if ($LASTEXITCODE) { throw 'Frontend build failed' }
}
$config = & $python -c "from backend.app.config import Settings; s=Settings(); print('external' if s.database_url else 'local'); print(s.replay_seconds if 'replay_seconds' in s.model_fields_set else 10)"
if ($LASTEXITCODE) { throw 'Invalid server configuration' }
if ($config[0] -eq 'local') {
    & $python scripts\local_postgres.py start
    if ($LASTEXITCODE) { throw 'PostgreSQL startup failed' }
}
& $python -c "from backend.app.database.connection import connect; c=connect(); c.execute('SELECT * FROM replay.sessions LIMIT 0'); assert c.execute('SELECT count(*) FROM warehouse.refresh_history').fetchone()[0]"
if ($LASTEXITCODE) { throw 'Run the migration and data setup in README.md first.' }
if ($Check) {
    Write-Output "Local release ready. Replay interval $($config[1]) seconds."
    return
}
$env:CIQ_REPLAY_SECONDS = $config[1]
& $python -m uvicorn app.release:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1 --no-access-log --no-proxy-headers --limit-concurrency 24
