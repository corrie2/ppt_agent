$ErrorActionPreference = "Stop"

git config core.hooksPath .githooks
Write-Output "Configured core.hooksPath to .githooks"
Write-Output "The repository will now run the self-improvement pre-commit check before commits."
