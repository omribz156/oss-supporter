# Offline integration checks. A real gh invocation must never run here.
$ErrorActionPreference = "Stop"
$status = Join-Path $PSScriptRoot "../oss-status.ps1"
$detail = Join-Path $PSScriptRoot "../oss-pr-detail.ps1"
$root = Join-Path $PSScriptRoot "../../.."
$claims = [IO.Path]::GetTempFileName()
$snapshot = [IO.Path]::GetTempFileName()
$mockPr = @{
  state = "OPEN"
  mergeStateStatus = "DIRTY"
  reviewDecision = "APPROVED"
  comments = @()
  reviews = @()
  commits = @()
  statusCheckRollup = @()
}
$mockPages = '[[{"body":"first","path":"a"}],[{"body":"second","path":"b"}]]'

function gh {
  $global:LASTEXITCODE = 0
  if ($args[0] -eq "pr") {
    return $mockPr | ConvertTo-Json -Depth 5
  }
  if ($args[0] -eq "api" -and $args -contains "--paginate" -and $args -contains "--slurp") {
    return $mockPages
  }
  throw "Unexpected gh invocation"
}

function Assert-Action([string]$Expected) {
  & $status -LeadClaimsPath $claims -JsonOut $snapshot | Out-Null
  $result = Get-Content -LiteralPath $snapshot -Raw | ConvertFrom-Json
  if ($result.Action -ne $Expected) { throw "Expected $Expected, got $($result.Action)" }
}

try {
  $template = Get-Content -LiteralPath (Join-Path $root "templates/lead-claim.md") -Raw
  $template.Replace("| scouted |", "| sent |") | Set-Content -LiteralPath $claims
  & $status -LeadClaimsPath $claims -ListRefsOnly -JsonOut $snapshot | Out-Null
  $row = Get-Content -LiteralPath $snapshot -Raw | ConvertFrom-Json
  if ($row.Url -ne "https://github.com/owner/repo/issues/123") { throw "Template did not yield the issue" }

  @"
| Field | Value |
| --- | --- |
| Lead | owner/repo#123 |
| Status | blocked |
| Owner | operator |
| Public link | https://github.com/owner/repo/pull/456 |
| Slice | example |
| Updated | 2026-05-20 |
| Notes | example |
"@ | Set-Content -LiteralPath $claims
  & $status -LeadClaimsPath $claims -ListRefsOnly -JsonOut $snapshot | Out-Null
  $row = Get-Content -LiteralPath $snapshot -Raw | ConvertFrom-Json
  if ($row.Url -ne "https://github.com/owner/repo/pull/456") { throw "Legacy claim lost" }

  Assert-Action "check-conflict"
  $mockPr.mergeStateStatus = "CLEAN"
  $mockPr.statusCheckRollup = @(@{ name = "clang"; conclusion = "FAILURE"; status = "COMPLETED" })
  Assert-Action "check-ci"
  $mockPr.statusCheckRollup = @(@{ context = "CLA"; state = "FAILURE"; targetUrl = "https://example.org" })
  Assert-Action "blocked-user"
  $pr = & $detail -Repo owner/repo -Number 456 | ConvertFrom-Json
  if ($pr.FailedChecks[0].Name -ne "CLA") { throw "Missing commit status" }
  $mockPr.state = "CLOSED"
  Assert-Action "cleanup-closed"
  $mockPr.mergedAt = "2026-05-21T00:00:00Z"
  Assert-Action "cleanup-merged"

  $example = Join-Path $root "examples/minimal-workbench"
  & $status -LeadClaimsPath "$example/support/lead-claims.md" -ActiveLedgerPath "$example/active-issues.md" -ListRefsOnly -JsonOut $snapshot | Out-Null
  $rows = Get-Content -LiteralPath $snapshot -Raw | ConvertFrom-Json
  if ($rows.Count -ne 2 -or $rows.Kind -notcontains "pr" -or $rows.Kind -notcontains "issue-comment") {
    throw "Expected one PR and one issue after deduplication"
  }

  $template | Set-Content -LiteralPath $claims
  & $status -LeadClaimsPath $claims -ListRefsOnly -JsonOut $snapshot | Out-Null
  if ((Get-Content -LiteralPath $snapshot -Raw).Trim() -ne "[]") { throw "Stale snapshot after empty sweep" }

  $pr = & $detail -Repo owner/repo -Number 456 | ConvertFrom-Json
  if ($pr.InlineComments.Count -ne 2 -or $pr.InlineComments[1].Path -ne "b") { throw "Missing inline page" }
  if ($pr.InlineComments[0].Body) { throw "Body included by default" }
  $mockPages = '[[]]'
  $pr = & $detail -Repo owner/repo -Number 456 | ConvertFrom-Json
  if ($pr.InlineComments.Count -ne 0) { throw "Phantom inline comment" }
  Write-Output "Offline status checks passed"
} finally {
  Remove-Item -LiteralPath $claims, $snapshot -Force
}
