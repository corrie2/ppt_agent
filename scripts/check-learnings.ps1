$ErrorActionPreference = "Stop"

$requiredFiles = @(
    "AGENTS.md",
    ".learnings/LEARNINGS.md",
    ".learnings/ERRORS.md",
    ".learnings/FEATURE_REQUESTS.md"
)

foreach ($path in $requiredFiles) {
    if (-not (Test-Path $path)) {
        throw "Required self-improvement file is missing: $path"
    }
}

$agents = Get-Content -Raw -Path "AGENTS.md"
if ($agents -notmatch "Project-Local Self-Improvement Workflow") {
    throw "AGENTS.md must include the Project-Local Self-Improvement Workflow section."
}

$checks = @{
    ".learnings/LEARNINGS.md" = @("# Learnings", "## Purpose", "## Entry Template", "## Entries", "LRN-YYYYMMDD-001")
    ".learnings/ERRORS.md" = @("# Errors", "## Purpose", "## Entry Template", "## Entries", "ERR-YYYYMMDD-001")
    ".learnings/FEATURE_REQUESTS.md" = @("# Feature Requests", "## Purpose", "## Entry Template", "## Entries", "FEAT-YYYYMMDD-001")
}

foreach ($file in $checks.Keys) {
    $content = Get-Content -Raw -Path $file
    foreach ($needle in $checks[$file]) {
        if ($content -notmatch [regex]::Escape($needle)) {
            throw "$file is missing required marker: $needle"
        }
    }
}

Write-Output "Self-improvement workflow files look valid."
