# Corporate VPN and MFA Setup Guide

- **Document ID:** `it_vpn_setup`
- **Department:** IT
- **Owner:** IT Infrastructure & SecOps
- **Version:** 4.2
- **Last Updated:** 2026-10-22

## Prerequisites and Mandatory MFA Requirements

Access to NovaGrid's internal staging networks, GitHub Enterprise self-hosted runners, and internal admin consoles requires NovaVPN v4.2 (built on WireGuard) paired with phishing-resistant Multi-Factor Authentication (MFA).

### MFA and Device Posture Standards

- Phishing-Resistant MFA: Every employee must enroll a FIDO2 hardware security key (YubiKey 5C or 5 NFC) plus Okta Verify FastPass. SMS, voice call, and legacy TOTP codes are permanently disabled.
- Device Posture Verification: NovaVPN refuses connections unless CrowdStrike Falcon sensor v7.14+ is active, full-disk encryption (FileVault or BitLocker) is enabled, and OS security patches are within 14 days of release.

## VPN Installation and Connection Steps

Follow the steps below on managed macOS, Windows 11, or Ubuntu 24.04 workstations.

### Step-by-Step Setup Instructions

1. Open Kandji Self-Service (macOS), Company Portal (Windows), or run 'sudo apt install novavpn-client' (Linux) to install NovaVPN v4.2.
2. Launch NovaVPN and import the default profile 'novagrid-prod-split' (routes corporate 10.42.0.0/16 subnets) or 'novagrid-full-tunnel' when operating on untrusted hotel/airport Wi-Fi.
3. Click 'Connect with Okta SSO', sign in at sso.novagrid.io, and touch your enrolled YubiKey 5 hardware token when prompted for WebAuthn verification.
4. Confirm status shows 'Connected (WireGuard)' and verify internal DNS resolution by running 'nslookup wiki.internal.novagrid.io'.

## Session Lifetimes and Troubleshooting

- Maximum VPN session lifetime is 12 hours; sessions automatically terminate after 2 hours of workstation sleep or network inactivity.
- Error ERR_POSTURE_109 indicates an outdated OS patch or disabled firewall; open Kandji/Intune to sync compliance before retrying.
- Error ERR_DNS_401 indicates a local DNS conflict; disconnect custom DNS proxies and toggle the VPN connection.
- For urgent lockouts, contact #it-help on Slack or file a P1 ticket at help.novagrid.io (15-minute response SLA).
