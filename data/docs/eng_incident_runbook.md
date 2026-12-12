# Production Incident Response Runbook

- **Document ID:** `eng_incident_runbook`
- **Department:** Engineering
- **Owner:** Site Reliability Engineering (SRE)
- **Version:** 5.1
- **Last Updated:** 2026-10-30

## Purpose and Activation

This runbook defines severity classification, response Service Level Agreements (SLAs), escalation paths, and post-incident review expectations for all NovaGrid production services across us-west-2, eu-west-1, and ap-southeast-1.

## Severity Matrix and Response SLAs

Any engineer noticing customer-facing anomalies may declare an incident in Slack using '/incident declare' or via PagerDuty.

| Severity | Impact Criteria | Acknowledge SLA | Status Update Cadence | Target Mitigation (MTTR) | Postmortem Due |
| --- | --- | --- | --- | --- | --- |
| P0 | Complete outage, security breach, or >25% API 5xx errors | 15 minutes | Every 30 minutes | 4 hours | Within 24 hours |
| P1 | Major feature outage (>5% errors) or P99 latency >3x SLO | 30 minutes | Every 60 minutes | 8 hours | Within 48 hours |
| P2 | Degraded non-critical service with documented workaround | 4 business hours | Every 24 hours | 24 hours | Within 5 business days |
| P3 | Minor bug or internal developer tooling disruption | Next business day | Upon resolution | 5 business days | Optional |

## Incident Command Structure

Every P0 and P1 incident automatically spins up a dedicated #inc-<id> Slack war room and Zoom bridge bridged to #inc-war-room.

### Assigned Roles and Escalation Rules

- Incident Commander (IC): Owns triage coordination, mitigation decisions, and role delegation; does NOT debug code directly.
- Communications Lead: Updates status.novagrid.io every 30 min (P0) or 60 min (P1) and notifies Enterprise Customer Success.
- Scribe: Captures timeline timestamps, hypotheses, and rollback actions in Incident.io.
- Escalation Trigger: Any P0 unmitigated after 60 minutes automatically pages the VP of Engineering; suspected data breaches immediately page SecOps and General Counsel.

## Blameless Postmortem Standards

P0 and P1 postmortems must include a 5-Whys root-cause section, detection gap analysis, and at least one Priority-1 preventive action item scheduled in Linear within 14 days.
