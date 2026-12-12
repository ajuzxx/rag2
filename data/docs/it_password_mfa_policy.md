# Password, Authentication, and Session Security Policy

- **Document ID:** `it_password_mfa_policy`
- **Department:** IT
- **Owner:** Information Security
- **Version:** 3.1
- **Last Updated:** 2026-09-12

## Password Standards and Credential Storage

NovaGrid enforces NIST SP 800-63B modern authentication standards across all corporate identity providers and production platforms.

### Complexity and Rotation Policy

- Okta SSO master passwords must be at least 16 characters long; break-glass administrative accounts require 24-character randomly generated passphrases.
- Periodic 90-day arbitrary password rotation is NOT enforced for standard SSO accounts; immediate rotation is triggered upon suspected compromise or dark-web credential match.
- 1Password Enterprise is the sole approved credential vault; native browser password managers (Chrome/Safari/Edge) are disabled via MDM.

## Application Session Timeout Matrix

Session timeouts scale with resource sensitivity as enforced via Okta Global Session Policies.

| System Tier | Required MFA Method | Idle Timeout | Max Session Lifetime |
| --- | --- | --- | --- |
| Okta SSO Portal | FIDO2 YubiKey + FastPass | 30 minutes | 12 hours |
| AWS Production Console | FIDO2 YubiKey (Re-Auth) | 15 minutes | 4 hours |
| NetSuite / Rippling Admin | FIDO2 YubiKey | 15 minutes | 8 hours |
| Slack / Google Workspace | Okta FastPass | 7 days | 30 days |

## Lost Devices and Compromised Credentials

Employees must report a lost or stolen corporate laptop, phone, or YubiKey within 1 hour of discovery by emailing security@novagrid.io or paging IT Security via PagerDuty. IT immediately suspends Okta sessions and triggers remote MDM wipe.
