# GOD'S ASSYLUM — Windows Defender Firewall Hardening Script
# Run in an elevated PowerShell prompt (Run as Administrator).
# Ensures FastAPI (port 8000) and CRA dev port (3000) are NEVER exposed publicly.

Write-Host "Configuring Windows Defender Firewall for God's Assylum..." -ForegroundColor Cyan

# 1. Enable firewall across all profiles with default-deny inbound
Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled True -DefaultInboundAction Block -DefaultOutboundAction Allow

# 2. Explicitly block any unsolicited inbound TCP connections to backend/frontend ports
$blockedPorts = @(8000, 3000)
foreach ($port in $blockedPorts) {
    $ruleName = "GodsAssylum-Block-Inbound-$port"
    Remove-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
    New-NetFirewallRule `
        -DisplayName $ruleName `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort $port `
        -RemoteAddress Any `
        -Action Block `
        -Profile Any `
        -Description "Block external inbound access to local app port $port (Cloudflare Tunnel forwards via localhost)." | Out-Null
}

# 3. Ensure outbound HTTPS (443) and DNS (53) for Cloudflare Tunnel (cloudflared)
$cfRuleName = "GodsAssylum-Allow-Cloudflared-Outbound"
Remove-NetFirewallRule -DisplayName $cfRuleName -ErrorAction SilentlyContinue
New-NetFirewallRule `
    -DisplayName $cfRuleName `
    -Direction Outbound `
    -Protocol TCP `
    -RemotePort 443,7844 `
    -Action Allow `
    -Profile Any `
    -Description "Allow outbound HTTPS/QUIC-TLS connections for Cloudflare Tunnel." | Out-Null

Write-Host "[OK] Windows Firewall configured. Ports 8000 and 3000 are blocked externally." -ForegroundColor Green
