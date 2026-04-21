param(
    [Parameter(Mandatory = $true)]
    [string]$Area,

    [Parameter(Mandatory = $true)]
    [string]$Summary,

    [Parameter(Mandatory = $true)]
    [string]$Error,

    [string]$Context = "",
    [string]$SuggestedFix = "",
    [string]$Priority = "medium",
    [string]$Status = "open",
    [ValidateSet("yes", "no", "partial")]
    [string]$Reproducible = "partial",
    [string]$RelatedFiles = "",
    [string]$SeeAlso = ""
)

$date = Get-Date -Format "yyyy-MM-dd"
$dateId = Get-Date -Format "yyyyMMdd"
$target = Join-Path $PSScriptRoot "..\\.learnings\\ERRORS.md"

if (-not (Test-Path $target)) {
    throw "Missing file: $target"
}

$content = Get-Content -Raw -Path $target
$matches = [regex]::Matches($content, "## ERR-$dateId-(\d{3})")
$next = if ($matches.Count -gt 0) {
    ([int]$matches[$matches.Count - 1].Groups[1].Value + 1).ToString("000")
} else {
    "001"
}

$entry = @"

## ERR-$dateId-$next
- Logged: $date
- Priority: $Priority
- Status: $Status
- Area: $Area
- Summary: $Summary
- Error: $Error
- Context: $Context
- Suggested Fix: $SuggestedFix
- Metadata:
  - Reproducible: $Reproducible
  - Related Files: $RelatedFiles
  - See Also: $SeeAlso
- Resolution:
"@

Add-Content -Path $target -Value $entry -Encoding utf8
Write-Output "Appended error entry ERR-$dateId-$next to $target"
