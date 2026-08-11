<#
Simple script PowerShell pour démarrer le projet en local avec SQLite.
Usage :
  .\start-local.ps1

Ce script :
  - crée un environnement virtuel si nécessaire
  - installe les dépendances si besoin
  - copie .env.example vers .env si .env est absent
  - force l'utilisation de SQLite
  - exécute seed.py puis run.py
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

function Get-RealPython {
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        $source = $pythonCmd.Source
        if ($source -and $source -notmatch 'WindowsApps') {
            return $source
        }
    }

    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "C:\Program Files\Python312\python.exe",
        "C:\Program Files\Python311\python.exe"
    )

    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }

    return $null
}

$pythonExe = Get-RealPython
if (-not $pythonExe) {
    Write-Error "Impossible de trouver un exécutable Python valide. Installe Python 3 et ajoute-le au PATH."
    exit 1
}

Write-Host "Python trouvé : $pythonExe"

if (-not (Test-Path .\venv)) {
    Write-Host 'Création de l environnement virtuel...'
    & $pythonExe -m venv .\venv
}

$venvPython = Join-Path $projectRoot 'venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    Write-Error "L'environnement virtuel est introuvable ou n'a pas pu être créé : $venvPython"
    exit 1
}

if (-not (Test-Path .\.env)) {
    Write-Host 'Copie de .env.example en .env...'
    Copy-Item -Path .\.env.example -Destination .\.env -Force
}

function Get-OllamaPath {
    $candidate = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
    if (Test-Path $candidate) {
        return $candidate
    }
    return $null
}

Write-Host 'Installation des dépendances (si nécessaire)...'
& $venvPython -m pip install -r requirements.txt

Write-Host 'Initialisation de la base de données SQLite...'
Set-Item Env:USE_SQLITE '1'
Set-Item Env:SECRET_KEY 'dev-secret-key'
Set-Item Env:USE_OLLAMA '1'
Set-Item Env:OLLAMA_MODEL 'llama2'
Set-Item Env:OLLAMA_TIMEOUT '30'
$ollamaPath = Get-OllamaPath
if ($ollamaPath) {
    Write-Host "Ollama détecté : $ollamaPath"
    Set-Item Env:OLLAMA_PATH $ollamaPath
}
& $venvPython seed.py

Write-Host 'Démarrage du serveur Flask sur http://127.0.0.1:8000'
& $venvPython run.py
