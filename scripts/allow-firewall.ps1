Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$rules = @(
    @{ Name = "Sentinel FX Backend 8000"; Port = 8000 },
    @{ Name = "Sentinel FX Frontend 5173"; Port = 5173 }
)

foreach ($rule in $rules) {
    $existing = Get-NetFirewallRule -DisplayName $rule.Name -ErrorAction SilentlyContinue
    if (-not $existing) {
        New-NetFirewallRule `
            -DisplayName $rule.Name `
            -Direction Inbound `
            -Action Allow `
            -Protocol TCP `
            -LocalPort $rule.Port `
            -Profile Private | Out-Null
    }
}

Write-Output "Firewall rules are configured for ports 8000 and 5173 on Private networks."
