param(
    [Parameter(Mandatory = $true)]
    [string]$Area,

    [Parameter(Mandatory = $true)]
    [string]$RequestedCapability,

    [string]$UserContext = "",
    [ValidateSet("low", "medium", "high")]
    [string]$Priority = "medium",
    [ValidateSet("open", "planned", "in_progress", "shipped", "rejected")]
    [string]$Status = "open",
    [ValidateSet("low", "medium", "high")]
    [string]$ComplexityEstimate = "medium",
    [string]$SuggestedImplementation = "",
    [string]$Frequency = "occasional",
    [string]$RelatedFeatures = ""
)

$date = Get-Date -Format "yyyy-MM-dd"
$dateId = Get-Date -Format "yyyyMMdd"
$target = Join-Path $PSScriptRoot "..\\.learnings\\FEATURE_REQUESTS.md"

if (-not (Test-Path $target)) {
    throw "Missing file: $target"
}

$content = Get-Content -Raw -Path $target
$matches = [regex]::Matches($content, "## FEAT-$dateId-(\d{3})")
$next = if ($matches.Count -gt 0) {
    ([int]$matches[$matches.Count - 1].Groups[1].Value + 1).ToString("000")
} else {
    "001"
}

$entry = @"

## FEAT-$dateId-$next
- Logged: $date
- Priority: $Priority
- Status: $Status
- Area: $Area
- Requested Capability: $RequestedCapability
- User Context: $UserContext
- Complexity Estimate: $ComplexityEstimate
- Suggested Implementation: $SuggestedImplementation
- Metadata:
  - Frequency: $Frequency
  - Related Features: $RelatedFeatures
- Resolution:
"@

Add-Content -Path $target -Value $entry -Encoding utf8
Write-Output "Appended feature request entry FEAT-$dateId-$next to $target"
