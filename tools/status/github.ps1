function Invoke-GhJson {
  param([string[]]$GhArgs)

  $output = & gh @GhArgs
  if ($LASTEXITCODE -ne 0) {
    throw ($output -join "`n")
  }

  return ($output -join "`n") | ConvertFrom-Json
}

function Convert-StatusChecks {
  param($Checks)

  # GitHub mixes workflow check runs and commit statuses in the same rollup.
  foreach ($check in $Checks) {
    if ($check.context) {
      [pscustomobject]@{
        name = $check.context
        detailsUrl = $check.targetUrl
        status = if ($check.state -in @("PENDING", "EXPECTED")) { $check.state } else { "COMPLETED" }
        conclusion = $check.state
      }
    } else {
      $check
    }
  }
}
