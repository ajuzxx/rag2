# Software Procurement and SaaS Licensing Policy

- **Document ID:** `it_software_licensing`
- **Department:** IT
- **Owner:** IT & Procurement
- **Version:** 2.0
- **Last Updated:** 2026-10-08

## Pre-Approved SaaS Catalog

Core productivity tools—including Slack, Notion, Figma, Linear, Zoom, Rippling, and 1Password—are pre-approved and automatically provisioned via Okta Access Requests within 2 hours of manager approval.

## New Software Request and Security Review

Any third-party SaaS application, browser extension with OAuth scopes, or desktop tool not in the catalog requires review based on annual contract value (ACV) and data scope.

| Spend & Data Tier | Required Reviewers | Security Artifacts Needed | Review SLA |
| --- | --- | --- | --- |
| <= $2,500 ACV & No PII/Customer Data | Manager + IT Ops | Vendor privacy notice & SSO check | 3 business days |
| $2,501 - $25,000 ACV or Internal Data | IT Security + Legal + Procurement | SOC2 Type II report + DPA | 10 business days |
| > $25,000 ACV or Customer PII/PCI | SecOps + Legal + CFO | Full HECVAT/SIG + Pen Test + DPA | 20 business days |

## Shadow IT Controls and License Reclamation

Expensing unapproved SaaS subscriptions on Ramp cards or personal cards violates corporate procurement policy and may be rejected.

### Automated Deprovisioning Rules

- Paid SaaS seats showing zero Okta SSO logins for 45 consecutive days are automatically downgraded or reclaimed after a 7-day Slack warning.
- All commercial tools above $5,000/yr must support SAML 2.0 or OIDC SSO and SCIM user lifecycle provisioning.
