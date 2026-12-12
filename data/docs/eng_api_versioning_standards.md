# Public REST and GraphQL API Versioning Standards

- **Document ID:** `eng_api_versioning_standards`
- **Department:** Engineering
- **Owner:** API Architecture Guild
- **Version:** 2.2
- **Last Updated:** 2026-08-22

## URI Versioning and Compatibility Rules

NovaGrid exposes major API versions in the URL path ('/v1/', '/v2/', '/v3/'). Minor enhancements and bug fixes roll out continuously without changing the URI prefix.

### Breaking vs. Non-Breaking Changes

- Non-Breaking (Allowed in current version): Adding new optional request parameters, adding new JSON response keys, or adding new enum values when clients use tolerant readers.
- Breaking (Requires new major version): Removing or renaming fields, changing field types, tightening validation rules, or modifying HTTP status semantics.

## Deprecation Lifecycle and Rate Limits

Once a new major API version reaches General Availability, the prior version enters a mandatory minimum 12-month deprecation support window before sunsetting.

### Headers, Errors, and Tenant Quotas

- Deprecated endpoints must emit RFC 8594 'Deprecation' and 'Sunset' HTTP headers alongside a 'Link: <url>; rel="deprecation"' header.
- All 4xx/5xx payloads follow RFC 9457 'application/problem+json' with 'type', 'title', 'status', 'detail', and 'trace_id'.
- Default per-tenant API rate limits: 1,200 requests/min (Starter), 6,000 requests/min (Pro), and 25,000 requests/min (Enterprise).
