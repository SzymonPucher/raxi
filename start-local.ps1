param(
    [switch]$Preview,
    [switch]$Lan
)

$ErrorActionPreference = 'Stop'

Push-Location $PSScriptRoot
try {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        Write-Error 'npm was not found on PATH. Please install Node.js (which includes npm) and try again.'
        exit 1
    }

    if (-not (Test-Path (Join-Path $PSScriptRoot 'node_modules'))) {
        Write-Host 'Installing dependencies...' -ForegroundColor Cyan
        npm install
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }
    }

    $viteArgs = @('--open')
    if ($Lan) {
        $viteArgs += '--host'
    }

    if ($Preview) {
        Write-Host 'Building production bundle...' -ForegroundColor Cyan
        npm run build
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }

        Write-Host 'Starting local preview server...' -ForegroundColor Green
        npm run preview -- @viteArgs
    }
    else {
        Write-Host 'Starting local dev server...' -ForegroundColor Green
        npm run dev -- @viteArgs
    }
}
finally {
    Pop-Location
}
