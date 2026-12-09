#!/usr/bin/env bash
# GOD'S ASSYLUM — Linux UFW Firewall Hardening Script
# Run as root / sudo on the hosting server.

set -euo pipefail

echo "Configuring UFW firewall for God's Assylum..."

ufw --force reset
ufw default deny incoming
ufw default allow outgoing

# Allow SSH only if administering remotely (uncomment if needed)
# ufw allow 22/tcp comment 'SSH administrative access'

# Explicitly deny direct public access to FastAPI and frontend dev ports
ufw deny 8000/tcp comment 'Block direct access to FastAPI origin'
ufw deny 3000/tcp comment 'Block direct access to CRA dev server'

ufw --force enable
ufw status verbose

echo "[OK] UFW configured. FastAPI remains private on 127.0.0.1:8000 behind Cloudflare Tunnel."
