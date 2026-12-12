# GDPR and CCPA Data Processing and DSAR Compliance Standard

- **Document ID:** `legal_gdpr_data_processing`
- **Department:** Legal
- **Owner:** Data Protection Officer (DPO) & Legal
- **Version:** 3.3
- **Last Updated:** 2026-10-27

## Cross-Border Transfers and Data Residency

NovaGrid acts as a Data Processor for customer-ingested content and as a Data Controller for employee, applicant, and website visitor records under EU GDPR, UK GDPR, and CCPA/CPRA.

### Transfer Mechanisms

- European customer workloads default to the eu-west-1 (Dublin) data residency cluster.
- Authorized US support/diagnostics transfers rely on EU 2021 Standard Contractual Clauses (Modules 2 and 3), the UK International Data Transfer Addendum, and our active EU-US Data Privacy Framework certification.

## Data Subject Access Requests (DSAR) and Breach Timelines

| Compliance Obligation | Statutory Deadline | NovaGrid Internal SLA | Responsible Owner |
| --- | --- | --- | --- |
| Access / Portability Request | 30 days (GDPR) / 45 days (CCPA) | 10 business days | Privacy Ops + SRE |
| Right to Erasure / Deletion | 30 calendar days | 12 business days (DB + backup purge) | Privacy Ops + Data Eng |
| Data Rectification | 30 calendar days | 5 business days | Support + Privacy Ops |
| Regulator Breach Notice | 72 hours from awareness (Art. 33) | 24 hours internal escalation to DPO/GC | CISO + DPO + GC |
| Customer Breach Notice | Without undue delay | <= 48 hours per Enterprise DPA | General Counsel + VP CS |

## Data Retention and Backup Purging

Application telemetry logs containing IP addresses are retained for 90 days. Statutory tax, payroll, and customer billing invoices are retained for 7 years. Upon tenant offboarding, primary records are purged within 24 hours and rolling encrypted backups expire completely within 35 calendar days.
