param(
    [Parameter(Mandatory = $true)]
    [string]$Area,

    [Parameter(Mandatory = $true)]
    [string]$Summary,

    [string]$Details = "",
    [string]$SuggestedAction = "",
    [string]$Priority = "medium",
    [string]$Status = "open",
    [string]$Source = "manual",
    [string]$RelatedFiles = "",
    [string]$Tags = "",
    [string]$SeeAlso = "",
    [string]$PatternKey = "",
    [int]$RecurrenceCount = 1
)

$date = Get-Date -Format "yyyy-MM-dd"
$dateId = Get-Date -Format "yyyyMMdd"
$target = Join-Path $PSScriptRoot "..\\.learnings\\LEARNINGS.md"

if (-not (Test-Path $target)) {
    throw "Missing file: $target"
}

$content = Get-Content -Raw -Path $target
$matches = [regex]::Matches($content, "## LRN-$dateId-(\d{3})")
$next = if ($matches.Count -gt 0) {
    ([int]$matches[$matches.Count - 1].Groups[1].Value + 1).ToString("000")
} else {
    "001"
}

$entry = @"

## LRN-$dateId-$next
- Logged: $date
- Priority: $Priority
- Status: $Status
- Area: $Area
- Summary: $Summary
- Details: $Details
- Suggested Action: $SuggestedAction
- Metadata:
  - Source: $Source
  - Related Files: $RelatedFiles
  - Tags: $Tags
  - See Also: $SeeAlso
  - Pattern-Key: $PatternKey
  - Recurrence-Count: $RecurrenceCount
  - First-Seen: $date
  - Last-Seen: $date
- Resolution:
"@

Add-Content -Path $target -Value $entry -Encoding utf8
Write-Output "Appended learning entry LRN-$dateId-$next to $target"
