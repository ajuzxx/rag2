"""Generate a 32-document synthetic enterprise dataset and manifest for RAG evaluation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Union

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from fpdf import FPDF, FontFace

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DOCS_DIR = DATA_DIR / "docs"
MANIFEST_PATH = DATA_DIR / "manifest.json"

ALL_ROLES = ["intern", "employee", "engineer", "finance", "legal", "exec"]

FormatType = Literal["md", "docx", "pdf"]
DepartmentType = Literal["HR", "IT", "Engineering", "Legal", "Finance"]
SensitivityType = Literal["public", "internal", "confidential", "restricted"]


@dataclass(frozen=True)
class ParagraphBlock:
    text: str


@dataclass(frozen=True)
class BulletListBlock:
    items: list[str]


@dataclass(frozen=True)
class NumberedListBlock:
    items: list[str]


@dataclass(frozen=True)
class TableBlock:
    headers: list[str]
    rows: list[list[str]]


ContentBlock = Union[ParagraphBlock, BulletListBlock, NumberedListBlock, TableBlock]


@dataclass(frozen=True)
class SectionSpec:
    heading: str
    level: int  # 2 for H2, 3 for H3
    blocks: list[ContentBlock] = field(default_factory=list)


@dataclass(frozen=True)
class DocumentSpec:
    filename: str
    title: str
    department: DepartmentType
    sensitivity: SensitivityType
    allowed_roles: list[str]
    last_updated: str
    owner: str
    version: str
    sections: list[SectionSpec]
    omit_from_manifest: bool = False

    @property
    def doc_id(self) -> str:
        return Path(self.filename).stem

    @property
    def file_format(self) -> FormatType:
        ext = Path(self.filename).suffix.lstrip(".").lower()
        if ext not in ("md", "docx", "pdf"):
            raise ValueError(f"Unsupported format: {ext}")
        return ext  # type: ignore[return-value]

    @property
    def has_table(self) -> bool:
        return any(
            isinstance(block, TableBlock)
            for section in self.sections
            for block in section.blocks
        )


def build_documents() -> list[DocumentSpec]:
    """Return the 32 structured company document specifications."""
    return [
        # =====================================================================
        # HR (7 documents: 3 .md, 3 .docx, 1 .pdf)
        # =====================================================================
        DocumentSpec(
            filename="hr_travel_policy.md",
            title="Travel and Expense Policy",
            department="HR",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-10-15",
            owner="People Operations & Finance",
            version="3.2",
            sections=[
                SectionSpec(
                    heading="Scope and Pre-Trip Approval",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "This policy governs all business travel, lodging, meals, and incidental expenses "
                            "incurred by NovaGrid Systems, Inc. full-time employees, part-time staff, and "
                            "approved interns. All travel bookings must be made through the corporate Navan "
                            "portal and paid with an assigned Ramp corporate card whenever possible."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Approval Thresholds",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Domestic trips with total estimated cost up to $1,800 require direct manager approval in Navan at least 5 business days prior to departure.",
                                "International travel or domestic trips exceeding $1,800 require Vice President (VP) approval at least 10 business days prior to departure.",
                                "Bookings made outside Navan are ineligible for reimbursement unless the employee submits a screenshot proving at least 15% savings for identical itinerary dates.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Airfare and Ground Transportation",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Employees must select the lowest logical fare within a 2-hour departure window of "
                            "their preferred travel time and book domestic flights at least 14 calendar days in advance."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Cabin Class and Mileage Rules",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Flights under 6 consecutive hours must be booked in standard Economy or Basic Main Cabin (refundable only for executive or customer-critical trips).",
                                "Single-leg flights of 6 hours or more qualify for Premium Economy; Business Class requires prior written approval from the CFO or CEO.",
                                "Amtrak Acela Business Class is permitted for Northeast Corridor travel between Boston, New York, and Washington, D.C.",
                                "Midsize sedans are the standard rental tier; personal vehicle business mileage is reimbursed at the 2026 IRS rate of $0.67 per mile.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Lodging Limits",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Nightly hotel rates before taxes and mandatory resort/city fees must adhere to "
                            "the regional caps below. Conference hotel blocks may exceed the cap by up to 20% "
                            "with manager pre-approval."
                        ),
                        TableBlock(
                            headers=["City Tier", "Representative Cities", "Max Nightly Rate (Pre-Tax)", "Approval Exception"],
                            rows=[
                                ["Tier 1 High-Cost", "San Francisco, New York, Boston, London, Zurich", "$340 / night", "Up to +20% with VP sign-off"],
                                ["Tier 2 Major Metro", "Austin, Seattle, Chicago, Toronto, Singapore", "$265 / night", "Up to +15% with Manager sign-off"],
                                ["Tier 3 Standard", "All other domestic and international locations", "$210 / night", "Up to +15% with Manager sign-off"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Meals",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "While travelling on company business, employees can claim up to $75 per day for meals "
                            "(covering breakfast, lunch, dinner, non-alcoholic beverages, and reasonable tips up to 20%). "
                            "Unused daily meal balances do not roll over to subsequent days of a trip."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Meal Receipts and Client Entertainment",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Itemized receipts are mandatory in Ramp for any single meal or incidental charge exceeding $25.",
                                "Standalone alcohol purchases are non-reimbursable; alcohol during pre-approved customer or partner dinners is capped at 2 drinks per attendee.",
                                "Client entertainment meals must be tagged under the 'Client Hospitality' GL code and are capped at $120 per external attendee with attendee names and company recorded.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Expense Submission and Reimbursement Deadlines",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "All expense reports and Ramp card memos must be submitted within 30 calendar days "
                            "of trip completion. Out-of-pocket reimbursements are paid via payroll direct deposit "
                            "on the 1st and 15th of each month. Submissions older than 60 calendar days require "
                            "written CFO exception approval."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="hr_pto_leave_policy.md",
            title="Paid Time Off and Leave Policy",
            department="HR",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-09-20",
            owner="People Operations",
            version="2.4",
            sections=[
                SectionSpec(
                    heading="Vacation Accrual and Carryover",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid provides structured accrued Paid Time Off (PTO) rather than untracked "
                            "unlimited PTO so employees are encouraged to take measurable restorative breaks."
                        ),
                        TableBlock(
                            headers=["Tenure Tier", "Annual PTO Allowance", "Monthly Accrual Rate", "Max Annual Carryover"],
                            rows=[
                                ["0 to < 2 years", "18 business days (144 hrs)", "1.50 days / month", "5 business days"],
                                ["2 to < 5 years", "22 business days (176 hrs)", "1.83 days / month", "5 business days"],
                                ["5+ years", "26 business days (208 hrs)", "2.17 days / month", "5 business days"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Request Notice and Year-End Expiration",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Requests of 5 or more consecutive business days must be submitted in Rippling at least 10 business days in advance.",
                                "Requests of 1 to 3 days require at least 3 business days notice unless covered under sick leave.",
                                "Accrued PTO balances exceeding 5 days on December 31 expire automatically unless state law (such as California) prohibits forfeiture, in which case accrual pauses at a 240-hour cap.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Sick Leave and Company Recharge Days",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "All regular employees receive 10 paid sick and wellness days front-loaded on January 1 "
                            "(prorated for mid-year hires). Interns accrue 1 hour of paid sick leave per 30 hours worked. "
                            "In addition, NovaGrid observes 12 paid public holidays and 2 company-wide Recharge Days "
                            "on the third Friday of May and October."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Parental, Bereavement, and Sabbatical Leave",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid supports major life events with job-protected paid leave starting from Day 1 of employment."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Leave Durations and Eligibility",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Parental Leave: 16 weeks at 100% base salary for birth, adoption, or foster placement, usable continuously or in two blocks within 12 months of the qualifying event.",
                                "Bereavement Leave: 10 paid business days for immediate family (spouse, partner, child, parent, sibling) and 5 paid business days for extended family.",
                                "5-Year Sabbatical: Full-time employees completing 5 years of continuous service earn a one-time 4-week paid sabbatical plus a $1,500 travel grant.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="hr_onboarding_guide.md",
            title="New Hire Onboarding Guide",
            department="HR",
            sensitivity="public",
            allowed_roles=ALL_ROLES,
            last_updated="2026-11-01",
            owner="People Operations",
            version="4.0",
            sections=[
                SectionSpec(
                    heading="Pre-Start Preparation (Days T-7 to Day 1)",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Welcome to NovaGrid Systems, Inc. People Operations coordinates your pre-start "
                            "requirements to ensure Day 1 runs smoothly across our San Francisco, Austin, London, "
                            "Toronto, and Bengaluru hubs as well as remote locations."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Verification and Equipment Delivery",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Background verification via Checkr must clear at least 5 business days prior to start date.",
                                "Federal Form I-9 (US hires) or local right-to-work verification must be completed within 3 business days of start date.",
                                "IT ships your laptop and two YubiKey 5 hardware tokens 5 business days before start date via FedEx Priority Overnight.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="First Week Orientation Schedule",
                    level=2,
                    blocks=[
                        NumberedListBlock(
                            [
                                "9:00 AM Local Hub Time (Day 1): Welcome and Company Mission Briefing with People Ops on Zoom.",
                                "10:30 AM (Day 1): IT Security Bootcamp, Okta activation, YubiKey pairing, and 1Password setup.",
                                "1:30 PM (Day 1): Introductory 1:1 with hiring manager and assignment of 45-day Onboarding Buddy.",
                                "Day 3: Engineering Architecture or Go-To-Market Bootcamp depending on department track.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="First 30-60-90 Day Milestones",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Every new hire completes structured compliance and role-specific ramp checkpoints "
                            "tracked in Rippling."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Mandatory Compliance Deadlines",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Day 14: Complete Security Awareness, Anti-Harassment, and Code of Conduct modules in Rippling LMS.",
                                "Day 30: Finalize medical, dental, vision, and 401(k) elections in Rippling (elections cannot be changed outside Qualifying Life Events until Open Enrollment).",
                                "Day 45 and Day 90: Manager completes structured ramp calibration and feedback check-in.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="hr_benefits_handbook.pdf",
            title="Employee Benefits Handbook 2026",
            department="HR",
            sensitivity="public",
            allowed_roles=ALL_ROLES,
            last_updated="2026-10-01",
            owner="Total Rewards & Benefits",
            version="2026.2",
            sections=[
                SectionSpec(
                    heading="Health, Dental, and Vision Coverage",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Regular employees working 30 or more hours per week are eligible for comprehensive "
                            "health coverage effective on the first day of employment. Open Enrollment runs "
                            "annually from November 1 through November 18."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Medical Plan Comparison",
                    level=3,
                    blocks=[
                        TableBlock(
                            headers=["Plan Name", "Employer Premium Share", "Annual Deductible (Ind/Fam)", "Employer HSA Contribution"],
                            rows=[
                                ["NovaGrid PPO Platinum", "90% Employee / 75% Dependents", "$500 / $1,000", "Not applicable"],
                                ["HDHP with HSA", "100% Employee / 85% Dependents", "$1,650 / $3,300", "$1,200 Ind / $2,400 Fam"],
                                ["Kaiser HMO (CA/CO/WA)", "95% Employee / 80% Dependents", "$0 / $0", "Not applicable"],
                            ],
                        ),
                        ParagraphBlock(
                            "Dental coverage includes 100% preventive care and a $2,500 annual orthodontic/restorative "
                            "maximum per covered member. Vision coverage provides an annual $250 frame or contact lens allowance."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Retirement and Equity Participation",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid partners with Fidelity Investments to administer our 401(k) retirement plan "
                            "with pre-tax and Roth contribution options up to the 2026 IRS elective limit of $24,000."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="401(k) Company Match Formula",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "100% dollar-for-dollar match on the first 4% of eligible compensation contributed.",
                                "50% match on the next 2% contributed, yielding a maximum 5% employer match when you contribute 6%.",
                                "All employer matching contributions vest 100% immediately upon deposit.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Learning, Wellness, and Commuter Stipends",
                    level=2,
                    blocks=[
                        BulletListBlock(
                            [
                                "Learning & Development Budget: $2,000 per calendar year for certifications, courses, technical books, and conference registrations.",
                                "Wellness Stipend: $100 per month via Ramp for gym memberships, fitness equipment, meditation apps, or therapy copays.",
                                "Commuter Benefit: $150 per month pre-tax transit and parking allowance for hybrid hub employees.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="hr_remote_work_policy.docx",
            title="Hybrid and Remote Work Policy",
            department="HR",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-08-18",
            owner="People Operations",
            version="2.1",
            sections=[
                SectionSpec(
                    heading="Work Location Classifications",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid operates a structured hybrid-first model around five engineering and "
                            "commercial hubs while supporting designated remote roles in approved jurisdictions."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Hybrid Hub vs. Fully Remote Criteria",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Hub-Assigned Employees: Employees residing within 35 miles of our San Francisco, Austin, London, Toronto, or Bengaluru offices work in-office 3 days per week (Tuesday, Wednesday, and Thursday).",
                                "Fully Remote Employees: Employees hired into remote-designated roles or living more than 35 miles from any hub work remotely and attend two company-paid team offsites per year.",
                                "Permanent relocation requests must be submitted in Rippling 45 days in advance for payroll tax and compensation tier review.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Home Office and Connectivity Support",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "All regular employees receive a one-time $1,200 ergonomic home-office setup stipend "
                            "usable within the first 90 days of hire for a desk, ergonomic chair, monitor arm, "
                            "and task lighting. Additionally, employees receive $60 per month for high-speed home "
                            "internet via payroll reimbursement."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Temporary Work-From-Anywhere (WFA) Rules",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Employees in good standing may work remotely from approved domestic or international "
                            "locations subject to tax nexus and export-control boundaries."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Annual Limits and Overlap Hours",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Maximum 30 business days of temporary WFA per calendar year, capped at 14 consecutive days in any single international country.",
                                "Work from embargoed or high-risk security jurisdictions is strictly prohibited; check the IT Travel Security list prior to departure.",
                                "Employees must maintain at least 4 hours of daily synchronous overlap between 10:00 AM and 3:00 PM in their team's anchor time zone.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="hr_code_of_conduct.docx",
            title="Workplace Code of Conduct and Ethics",
            department="HR",
            sensitivity="public",
            allowed_roles=ALL_ROLES,
            last_updated="2026-07-10",
            owner="People Operations & Legal",
            version="3.0",
            sections=[
                SectionSpec(
                    heading="Professional Behavior and Anti-Harassment",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid Systems, Inc. is committed to a respectful, inclusive workplace free from "
                            "discrimination, harassment, and retaliation. This standard applies across physical "
                            "offices, Slack channels, customer sites, and company-sponsored social events."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Confidential Reporting and Non-Retaliation",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Suspected policy violations may be reported to your HR Business Partner, General Counsel, or anonymously via the EthicsPoint hotline (ethics.novagrid.io).",
                                "People Ops acknowledges all formal complaints within 24 business hours and initiates an impartial investigation within 3 business days.",
                                "Retaliation against any employee who raises a concern in good faith is grounds for immediate termination.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Conflicts of Interest, Gifts, and Outside Work",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Employees must avoid personal financial relationships that compromise impartial "
                            "business judgment on behalf of NovaGrid."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Gift Thresholds and Disclosure Rules",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Employees may not accept or offer gifts, tickets, or favors valued above $100 per person in a 12-month period; cash and cash equivalents (including gift cards) of any value are strictly prohibited.",
                                "Paid advisory boards, consulting, or outside employment generating over $5,000 annually or involving any software vendor/competitor must be disclosed in Rippling within 10 days.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Trading Windows and External Communications",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Quarterly equity trading blackout periods begin 15 calendar days before each quarter "
                            "close and lift 2 full business days after internal quarterly financial disclosures. "
                            "All press, analyst, and speaking requests must be cleared through comms@novagrid.io."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="hr_salary_bands.docx",
            title="2026 Compensation Bands and Equity Guidelines",
            department="HR",
            sensitivity="confidential",
            allowed_roles=["hr", "finance", "exec"],
            last_updated="2026-11-05",
            owner="Total Rewards & CFO",
            version="2026.4",
            sections=[
                SectionSpec(
                    heading="Compensation Philosophy and Geographic Tiers",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid targets the 65th percentile of Radford and Pave Series C/D cloud infrastructure "
                            "benchmarks for base salary and the 75th percentile for total equity value."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Regional Pay Multipliers",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Zone A (100% Tier-1): San Francisco Bay Area, New York City, Seattle.",
                                "Zone B (92% of Tier-1): Austin, Boston, Denver, Chicago, London.",
                                "Zone C (85% of Tier-1): Rest of US, Toronto.",
                                "Zone D (Localized Market): Bengaluru (benchmarked to 70th percentile of Indian SaaS product companies).",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Technical Individual Contributor and Leadership Bands (Zone A)",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "The table below specifies approved Zone A base salary ranges and new-hire equity "
                            "grants expressed as a percentage of fully diluted shares (4-year vest, 1-year cliff)."
                        ),
                        TableBlock(
                            headers=["Level", "Role Title", "Zone A Base Salary Range", "Target Annual Bonus", "New-Hire Equity Band"],
                            rows=[
                                ["L3", "Software Engineer I", "$130,000 - $155,000", "None (Salary-only)", "0.015% - 0.025%"],
                                ["L4", "Software Engineer II", "$160,000 - $190,000", "None (Salary-only)", "0.025% - 0.045%"],
                                ["L5", "Senior Software Engineer", "$195,000 - $235,000", "10% Target", "0.045% - 0.080%"],
                                ["L6", "Staff Engineer", "$240,000 - $285,000", "15% Target", "0.080% - 0.140%"],
                                ["L7", "Principal Engineer", "$290,000 - $345,000", "20% Target", "0.140% - 0.220%"],
                                ["L8", "Distinguished / VP Eng", "$350,000 - $410,000", "25% - 35% Target", "0.220% - 0.380%"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Merit Reviews, Promotions, and Offer Exceptions",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Annual merit compensation adjustments take effect on April 1, while mid-year promotions "
                            "take effect on October 1."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Governance and Sign-Off Rules",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Employees must spend at least 12 months in level before promotion eligibility at L5 and above.",
                                "Any candidate offer above the 75th percentile of the band requires dual approval from the VP of People and the CFO.",
                                "Sign-on bonuses exceeding $25,000 carry a 12-month prorated clawback clause.",
                            ]
                        ),
                    ],
                ),
            ],
        ),

        # =====================================================================
        # IT (6 documents: 3 .md, 1 .docx, 2 .pdf)
        # =====================================================================
        DocumentSpec(
            filename="it_vpn_setup.md",
            title="Corporate VPN and MFA Setup Guide",
            department="IT",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-10-22",
            owner="IT Infrastructure & SecOps",
            version="4.2",
            sections=[
                SectionSpec(
                    heading="Prerequisites and Mandatory MFA Requirements",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Access to NovaGrid's internal staging networks, GitHub Enterprise self-hosted runners, "
                            "and internal admin consoles requires NovaVPN v4.2 (built on WireGuard) paired with "
                            "phishing-resistant Multi-Factor Authentication (MFA)."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="MFA and Device Posture Standards",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Phishing-Resistant MFA: Every employee must enroll a FIDO2 hardware security key (YubiKey 5C or 5 NFC) plus Okta Verify FastPass. SMS, voice call, and legacy TOTP codes are permanently disabled.",
                                "Device Posture Verification: NovaVPN refuses connections unless CrowdStrike Falcon sensor v7.14+ is active, full-disk encryption (FileVault or BitLocker) is enabled, and OS security patches are within 14 days of release.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="VPN Installation and Connection Steps",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Follow the steps below on managed macOS, Windows 11, or Ubuntu 24.04 workstations."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Step-by-Step Setup Instructions",
                    level=3,
                    blocks=[
                        NumberedListBlock(
                            [
                                "Open Kandji Self-Service (macOS), Company Portal (Windows), or run 'sudo apt install novavpn-client' (Linux) to install NovaVPN v4.2.",
                                "Launch NovaVPN and import the default profile 'novagrid-prod-split' (routes corporate 10.42.0.0/16 subnets) or 'novagrid-full-tunnel' when operating on untrusted hotel/airport Wi-Fi.",
                                "Click 'Connect with Okta SSO', sign in at sso.novagrid.io, and touch your enrolled YubiKey 5 hardware token when prompted for WebAuthn verification.",
                                "Confirm status shows 'Connected (WireGuard)' and verify internal DNS resolution by running 'nslookup wiki.internal.novagrid.io'.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Session Lifetimes and Troubleshooting",
                    level=2,
                    blocks=[
                        BulletListBlock(
                            [
                                "Maximum VPN session lifetime is 12 hours; sessions automatically terminate after 2 hours of workstation sleep or network inactivity.",
                                "Error ERR_POSTURE_109 indicates an outdated OS patch or disabled firewall; open Kandji/Intune to sync compliance before retrying.",
                                "Error ERR_DNS_401 indicates a local DNS conflict; disconnect custom DNS proxies and toggle the VPN connection.",
                                "For urgent lockouts, contact #it-help on Slack or file a P1 ticket at help.novagrid.io (15-minute response SLA).",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="it_password_mfa_policy.md",
            title="Password, Authentication, and Session Security Policy",
            department="IT",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-09-12",
            owner="Information Security",
            version="3.1",
            sections=[
                SectionSpec(
                    heading="Password Standards and Credential Storage",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid enforces NIST SP 800-63B modern authentication standards across all corporate "
                            "identity providers and production platforms."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Complexity and Rotation Policy",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Okta SSO master passwords must be at least 16 characters long; break-glass administrative accounts require 24-character randomly generated passphrases.",
                                "Periodic 90-day arbitrary password rotation is NOT enforced for standard SSO accounts; immediate rotation is triggered upon suspected compromise or dark-web credential match.",
                                "1Password Enterprise is the sole approved credential vault; native browser password managers (Chrome/Safari/Edge) are disabled via MDM.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Application Session Timeout Matrix",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Session timeouts scale with resource sensitivity as enforced via Okta Global Session Policies."
                        ),
                        TableBlock(
                            headers=["System Tier", "Required MFA Method", "Idle Timeout", "Max Session Lifetime"],
                            rows=[
                                ["Okta SSO Portal", "FIDO2 YubiKey + FastPass", "30 minutes", "12 hours"],
                                ["AWS Production Console", "FIDO2 YubiKey (Re-Auth)", "15 minutes", "4 hours"],
                                ["NetSuite / Rippling Admin", "FIDO2 YubiKey", "15 minutes", "8 hours"],
                                ["Slack / Google Workspace", "Okta FastPass", "7 days", "30 days"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Lost Devices and Compromised Credentials",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Employees must report a lost or stolen corporate laptop, phone, or YubiKey within "
                            "1 hour of discovery by emailing security@novagrid.io or paging IT Security via PagerDuty. "
                            "IT immediately suspends Okta sessions and triggers remote MDM wipe."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="it_hardware_procurement.docx",
            title="IT Hardware Procurement and Refresh Policy",
            department="IT",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-08-30",
            owner="IT Asset Management",
            version="2.6",
            sections=[
                SectionSpec(
                    heading="Standard Workstation Configurations",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "IT provisions standardized, encrypted company-owned workstations based on role "
                            "compute requirements. Personal devices (BYOD) are not permitted for code access or "
                            "Confidential/Restricted data processing."
                        ),
                        TableBlock(
                            headers=["Role Profile", "Approved Laptop Spec", "Unit Budget Cap", "Refresh Cycle"],
                            rows=[
                                ["General / G&A / Sales", "MacBook Air 15 M4 (24GB/512GB) or ThinkPad X1 Carbon", "$1,600", "36 months"],
                                ["Engineering & Data", "MacBook Pro 16 M4 Pro (48GB/1TB) or ThinkPad P1 (64GB)", "$3,400", "36 months"],
                                ["Design & Media Production", "MacBook Pro 16 M4 Max (64GB/2TB)", "$4,200", "36 months"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Monitors and Accessories",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "New hires may select one standard workstation monitor kit via help.novagrid.io "
                            "charged to IT Asset Management rather than the $1,200 HR home-office furniture stipend."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Approved Peripherals Allowance",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "One 27-inch 4K USB-C display (Dell UltraSharp U2723QE or equivalent) up to $550.",
                                "One mechanical or ergonomic keyboard/mouse combo up to $220 and noise-canceling headset up to $300.",
                                "Requests for dual monitors or specialized GPUs require Engineering Director approval.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Repairs, Refresh, and Offboarding Returns",
                    level=2,
                    blocks=[
                        BulletListBlock(
                            [
                                "All laptops carry 3-year AppleCare+ or Lenovo Premier Onsite Support; loaner devices ship next-business-day during repairs.",
                                "Departing employees receive a prepaid FedEx return kit and must ship all IT hardware within 7 calendar days of their termination date.",
                                "Devices older than 36 months may be purchased at 15% of original invoice value only after IT performs a verified cryptographic wipe and removes MDM enrollment.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="it_software_licensing.md",
            title="Software Procurement and SaaS Licensing Policy",
            department="IT",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-10-08",
            owner="IT & Procurement",
            version="2.0",
            sections=[
                SectionSpec(
                    heading="Pre-Approved SaaS Catalog",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Core productivity tools—including Slack, Notion, Figma, Linear, Zoom, Rippling, and "
                            "1Password—are pre-approved and automatically provisioned via Okta Access Requests "
                            "within 2 hours of manager approval."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="New Software Request and Security Review",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Any third-party SaaS application, browser extension with OAuth scopes, or desktop tool "
                            "not in the catalog requires review based on annual contract value (ACV) and data scope."
                        ),
                        TableBlock(
                            headers=["Spend & Data Tier", "Required Reviewers", "Security Artifacts Needed", "Review SLA"],
                            rows=[
                                ["<= $2,500 ACV & No PII/Customer Data", "Manager + IT Ops", "Vendor privacy notice & SSO check", "3 business days"],
                                ["$2,501 - $25,000 ACV or Internal Data", "IT Security + Legal + Procurement", "SOC2 Type II report + DPA", "10 business days"],
                                ["> $25,000 ACV or Customer PII/PCI", "SecOps + Legal + CFO", "Full HECVAT/SIG + Pen Test + DPA", "20 business days"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Shadow IT Controls and License Reclamation",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Expensing unapproved SaaS subscriptions on Ramp cards or personal cards violates "
                            "corporate procurement policy and may be rejected."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Automated Deprovisioning Rules",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Paid SaaS seats showing zero Okta SSO logins for 45 consecutive days are automatically downgraded or reclaimed after a 7-day Slack warning.",
                                "All commercial tools above $5,000/yr must support SAML 2.0 or OIDC SSO and SCIM user lifecycle provisioning.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="it_data_classification.pdf",
            title="Enterprise Data Classification and Handling Standard",
            department="IT",
            sensitivity="internal",
            allowed_roles=ALL_ROLES,
            last_updated="2026-09-28",
            owner="Information Security & Governance",
            version="3.4",
            sections=[
                SectionSpec(
                    heading="Classification Tiers and Access Controls",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Every document, repository, dataset, and database table at NovaGrid must carry one of "
                            "four classification labels aligned to our RBAC and Data Loss Prevention (DLP) policies."
                        ),
                        TableBlock(
                            headers=["Tier", "Examples", "Encryption & Storage", "Authorized Audience"],
                            rows=[
                                ["Public", "Marketing site, OSS docs, handbooks", "TLS 1.3 in transit", "All staff & external public"],
                                ["Internal", "IT guides, HR policies, dev setup", "AES-256 at rest + SSO", "All authenticated employees & interns"],
                                ["Confidential", "Architecture, NDAs, audits, salary bands", "AES-256 + RBAC + DLP monitor", "Explicit functional roles & execs"],
                                ["Restricted", "Q3 financials, exec comp, M&A, KMS keys", "Customer-managed KMS + strict audit", "Named Finance / Exec only"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="AI Tooling and External Sharing Rules",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Improper pasting of corporate documents into consumer generative AI services poses "
                            "severe intellectual property and contractual breach risks."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Generative AI Guardrails",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Public and Internal text may be processed in approved Enterprise AI tools configured with zero-data-retention (ZDR) contractual terms.",
                                "Confidential data may ONLY be processed inside NovaGrid's VPC-hosted RAG and LLM endpoints enforcing pre-retrieval RBAC filtering.",
                                "Restricted financial, M&A, or private key material must NEVER be uploaded to external LLM web interfaces.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Retention and Secure Disposal",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Local temporary exports containing Confidential or Restricted records must be "
                            "deleted within 14 calendar days. Cloud object buckets enforce automated S3 lifecycle "
                            "purges and cryptographic erasure."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="it_security_audit.pdf",
            title="2026 Penetration Test and SOC2 Type II Audit Summary",
            department="IT",
            sensitivity="confidential",
            allowed_roles=["engineer", "exec"],
            last_updated="2026-11-12",
            owner="CISO & Security Engineering",
            version="2026-FINAL",
            sections=[
                SectionSpec(
                    heading="Audit Scope and Overall Posture",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NCC Group conducted NovaGrid's annual grey-box web, API, and cloud penetration test "
                            "from September 8 to September 26, 2026. Simultaneously, Schellman completed our "
                            "SOC2 Type II examination covering Security, Availability, and Confidentiality controls "
                            "from November 1, 2025 through October 31, 2026."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Headline Results",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "SOC2 Type II Opinion: Unqualified (clean) opinion with zero material exceptions.",
                                "Penetration Test Findings: 0 Critical, 2 High, 5 Medium, and 8 Low severity findings.",
                                "Both High-severity findings were verified remediated and re-tested by NCC Group by October 12, 2026.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Key Findings and Remediation Tracker",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["Finding ID", "Severity", "Affected Component", "Remediation SLA", "Current Status"],
                            rows=[
                                ["AUD-2026-01", "High", "IAM role eks-worker-analytics in us-west-2", "14 days", "Remediated Oct 4, 2026"],
                                ["AUD-2026-02", "High", "Missing rate limit on legacy /v1/export API", "14 days", "Remediated Oct 9, 2026"],
                                ["AUD-2026-03", "Medium", "Staging Redis cluster lacked mTLS auth", "30 days", "In progress (due Nov 25, 2026)"],
                                ["AUD-2026-04", "Medium", "Buildkite service tokens older than 180 days", "30 days", "Remediated Oct 28, 2026"],
                                ["AUD-2026-05", "Low", "Verbose 500 error trace in internal admin UI", "90 days", "Scheduled Q1 2027"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Continuous Vulnerability Management SLAs",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Critical CVEs (CVSS >= 9.0) on internet-facing containers must be patched within "
                            "72 hours, High CVEs within 14 days, and Medium CVEs within 30 days. Automated Trivy "
                            "scans block CI image promotion if unpatched Critical vulnerabilities exist."
                        ),
                    ],
                ),
            ],
        ),

        # =====================================================================
        # Engineering (7 documents: 4 .md, 1 .docx, 2 .pdf)
        # =====================================================================
        DocumentSpec(
            filename="eng_incident_runbook.md",
            title="Production Incident Response Runbook",
            department="Engineering",
            sensitivity="confidential",
            allowed_roles=["engineer", "exec"],
            last_updated="2026-10-30",
            owner="Site Reliability Engineering (SRE)",
            version="5.1",
            sections=[
                SectionSpec(
                    heading="Purpose and Activation",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "This runbook defines severity classification, response Service Level Agreements (SLAs), "
                            "escalation paths, and post-incident review expectations for all NovaGrid production "
                            "services across us-west-2, eu-west-1, and ap-southeast-1."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Severity Matrix and Response SLAs",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Any engineer noticing customer-facing anomalies may declare an incident in Slack "
                            "using '/incident declare' or via PagerDuty."
                        ),
                        TableBlock(
                            headers=["Severity", "Impact Criteria", "Acknowledge SLA", "Status Update Cadence", "Target Mitigation (MTTR)", "Postmortem Due"],
                            rows=[
                                ["P0", "Complete outage, security breach, or >25% API 5xx errors", "15 minutes", "Every 30 minutes", "4 hours", "Within 24 hours"],
                                ["P1", "Major feature outage (>5% errors) or P99 latency >3x SLO", "30 minutes", "Every 60 minutes", "8 hours", "Within 48 hours"],
                                ["P2", "Degraded non-critical service with documented workaround", "4 business hours", "Every 24 hours", "24 hours", "Within 5 business days"],
                                ["P3", "Minor bug or internal developer tooling disruption", "Next business day", "Upon resolution", "5 business days", "Optional"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Incident Command Structure",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Every P0 and P1 incident automatically spins up a dedicated #inc-<id> Slack war room "
                            "and Zoom bridge bridged to #inc-war-room."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Assigned Roles and Escalation Rules",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Incident Commander (IC): Owns triage coordination, mitigation decisions, and role delegation; does NOT debug code directly.",
                                "Communications Lead: Updates status.novagrid.io every 30 min (P0) or 60 min (P1) and notifies Enterprise Customer Success.",
                                "Scribe: Captures timeline timestamps, hypotheses, and rollback actions in Incident.io.",
                                "Escalation Trigger: Any P0 unmitigated after 60 minutes automatically pages the VP of Engineering; suspected data breaches immediately page SecOps and General Counsel.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Blameless Postmortem Standards",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "P0 and P1 postmortems must include a 5-Whys root-cause section, detection gap analysis, "
                            "and at least one Priority-1 preventive action item scheduled in Linear within 14 days."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="eng_dev_environment_setup.md",
            title="Developer Environment Setup Guide",
            department="Engineering",
            sensitivity="internal",
            allowed_roles=["intern", "employee", "engineer", "exec"],
            last_updated="2026-09-15",
            owner="Developer Productivity",
            version="3.0",
            sections=[
                SectionSpec(
                    heading="Core Local Toolchain",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "All NovaGrid software engineers, interns, and technical product staff standardize "
                            "on reproducible local tooling managed via Homebrew, uv, and container runtimes."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Required Versions and Package Policy",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Python: Python 3.13 managed exclusively through 'uv' (>= 0.12.0). Never run global 'pip install'; always use 'uv add' and commit 'uv.lock'.",
                                "Node.js: Node 22 LTS managed via 'fnm' with pnpm 9.x for frontend monorepos.",
                                "Containers & Infra: OrbStack or Docker Desktop 4.35+, Terraform 1.9+, and kubectl 1.31+.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Source Control and Local Secrets",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Workstations connect to GitHub Enterprise via hardware-backed SSH authentication."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Commit Signing and Secret Management",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Generate an Ed25519 SSH key or YubiKey resident FIDO2 SSH key and enable mandatory commit signing ('git config --global commit.gpgsign true').",
                                "Pull non-production API keys using 'novacli secrets pull --env dev' (uses short-lived 8-hour HashiCorp Vault leases).",
                                "Production secrets or customer database dumps must never exist on local developer laptops.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Running the Local Integration Stack",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Run 'docker compose up -d postgres redis localstack' from the monorepo root. Seeded "
                            "local fixtures load synthetic tenant 'tenant_dev_001' on PostgreSQL port 5432."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="eng_git_ci_workflow.md",
            title="Git Branching and CI/CD Workflow Standard",
            department="Engineering",
            sensitivity="internal",
            allowed_roles=["intern", "employee", "engineer", "exec"],
            last_updated="2026-10-03",
            owner="Platform Engineering",
            version="2.8",
            sections=[
                SectionSpec(
                    heading="Trunk-Based Development Model",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "All NovaGrid repositories follow trunk-based development targeting a green 'main' "
                            "branch at all times. Long-lived feature branches exceeding 5 business days require "
                            "feature flags via LaunchDarkly."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Pull Request and Review Policies",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Branch naming format: '<team>/<linear-id>-<kebab-summary>' (e.g., 'rag/ENG-1420-chunk-overlap').",
                                "Keep pull requests under 400 changed lines excluding lockfiles and generated snapshots.",
                                "Standard PRs require 1 CODEOWNERS approval; changes to 'auth/', 'billing/', or 'infra/' require 2 approvals including 1 Staff+ engineer or SecOps reviewer. Intern PRs always require mentor sign-off.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="CI/CD Pipeline Stages and SLA Targets",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["Pipeline Stage", "Checks Executed", "Runtime SLA", "Merge / Deploy Gate"],
                            rows=[
                                ["1. Lint & Typecheck", "ruff check, mypy --strict, eslint", "<= 2 minutes", "Blocking on PR"],
                                ["2. Unit Tests", "pytest -n auto (min 80% diff coverage)", "<= 6 minutes", "Blocking on PR"],
                                ["3. Integration Suite", "Testcontainers PG16 + Redis migrations", "<= 10 minutes", "Blocking on merge queue"],
                                ["4. Container Security", "Trivy CVE scan + CycloneDX SBOM", "<= 3 minutes", "Blocks Critical/High CVEs"],
                                ["5. Progressive Canary", "Argo Rollouts 5% -> 25% -> 100%", "15 minutes", "Auto-rollback on 5xx > 0.5%"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Production Change Windows and Rollbacks",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Non-emergency production deployments freeze on Fridays after 2:00 PM PT and during "
                            "major US/EU public holidays. Automated Argo Rollouts aborts and reverts any canary "
                            "whose 5xx error rate exceeds 0.5% or P99 latency rises 40% over 3 consecutive minutes."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="eng_api_versioning_standards.md",
            title="Public REST and GraphQL API Versioning Standards",
            department="Engineering",
            sensitivity="internal",
            allowed_roles=["engineer", "exec"],
            last_updated="2026-08-22",
            owner="API Architecture Guild",
            version="2.2",
            sections=[
                SectionSpec(
                    heading="URI Versioning and Compatibility Rules",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid exposes major API versions in the URL path ('/v1/', '/v2/', '/v3/'). "
                            "Minor enhancements and bug fixes roll out continuously without changing the URI prefix."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Breaking vs. Non-Breaking Changes",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Non-Breaking (Allowed in current version): Adding new optional request parameters, adding new JSON response keys, or adding new enum values when clients use tolerant readers.",
                                "Breaking (Requires new major version): Removing or renaming fields, changing field types, tightening validation rules, or modifying HTTP status semantics.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Deprecation Lifecycle and Rate Limits",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Once a new major API version reaches General Availability, the prior version enters "
                            "a mandatory minimum 12-month deprecation support window before sunsetting."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Headers, Errors, and Tenant Quotas",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Deprecated endpoints must emit RFC 8594 'Deprecation' and 'Sunset' HTTP headers alongside a 'Link: <url>; rel=\"deprecation\"' header.",
                                "All 4xx/5xx payloads follow RFC 9457 'application/problem+json' with 'type', 'title', 'status', 'detail', and 'trace_id'.",
                                "Default per-tenant API rate limits: 1,200 requests/min (Starter), 6,000 requests/min (Pro), and 25,000 requests/min (Enterprise).",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="eng_database_sharding_adr.docx",
            title="ADR-042: Multi-Tenant PostgreSQL Sharding Architecture",
            department="Engineering",
            sensitivity="confidential",
            allowed_roles=["engineer", "exec"],
            last_updated="2026-09-05",
            owner="Data Platform Architecture",
            version="Accepted",
            sections=[
                SectionSpec(
                    heading="Context and Scaling Bottlenecks",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid's primary single-writer Aurora PostgreSQL 16 cluster (db.r7g.8xlarge) "
                            "reached 78% sustained CPU utilization at 14,500 active tenants and 18.4 TB of "
                            "storage. Autovacuum wraparound cycles began lagging by 45 minutes during peak "
                            "document ingestion windows, risking write stalls."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Architectural Decision: Citus Hash Sharding",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "We selected Citus 12 horizontal hash sharding on PostgreSQL 16 over DynamoDB migration "
                            "or application-level custom routing to preserve transactional SQL guarantees and pgvector support."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Shard Key and Co-Location Strategy",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Distribution Key: 'tenant_id' (UUIDv7) across 64 logical shards distributed across 8 physical shard pairs (primary + synchronous standby).",
                                "Co-Located Tables: 'tenants', 'documents', 'document_chunks', 'ingestion_jobs', and 'audit_logs' share the same distribution key so 99.4% of queries execute as single-shard pushdowns.",
                                "Enterprise Isolation: Top 1% enterprise tenants exceeding 50M rows/month or requiring strict EU/APAC residency are pinned to dedicated isolated shards via 'isolate_tenant_to_new_shard'.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Migration Execution and Measured Impact",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Cutover completed via Debezium CDC dual-write backfill over a 6-week window with "
                            "zero customer downtime. Post-migration P99 tenant query latency dropped from 48 ms "
                            "to 7.2 ms, and cross-tenant billing/BI analytics moved cleanly to ClickHouse."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="eng_cloud_architecture.pdf",
            title="Production Cloud Architecture and SLO Specification",
            department="Engineering",
            sensitivity="confidential",
            allowed_roles=["engineer", "exec"],
            last_updated="2026-10-19",
            owner="Cloud Infrastructure & SRE",
            version="4.1",
            sections=[
                SectionSpec(
                    heading="Multi-Region AWS Topology",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid runs active-active stateless control and data planes across three AWS "
                            "regions on Amazon EKS (Kubernetes 1.31) managed declaratively via Terraform and ArgoCD."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Regional Clusters and Zero-Trust Networking",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "us-west-2 (Oregon, Primary Americas): 18 EKS worker nodes across 3 Availability Zones.",
                                "eu-west-1 (Ireland, EU Data Residency): 12 EKS worker nodes serving GDPR-pinned European tenants.",
                                "ap-southeast-1 (Singapore, APAC): 8 EKS worker nodes serving Asia-Pacific enterprise accounts.",
                                "All inter-service traffic enforces Istio mTLS STRICT mode; public SSH/RDP is disabled and AWS services connect solely over PrivateLink VPC endpoints.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Service Tier SLOs and Error Budgets",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["Service Tier", "Availability SLO", "P99 Latency Target", "Monthly Error Budget"],
                            rows=[
                                ["Tier-0: Auth & RBAC Gateway", "99.99%", "85 ms", "4.3 minutes"],
                                ["Tier-1: RAG Retrieval & Query API", "99.95%", "320 ms", "21.6 minutes"],
                                ["Tier-2: Document Ingestion Pipeline", "99.90%", "45 s / document", "43.2 minutes"],
                                ["Tier-3: Internal Usage Analytics", "99.50%", "5,000 ms", "3.6 hours"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Disaster Recovery Targets",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Tier-0 and Tier-1 services maintain a Recovery Point Objective (RPO) of 5 minutes "
                            "via continuous WAL archiving and cross-region S3 replication, and a Recovery Time "
                            "Objective (RTO) of 30 minutes validated in quarterly chaos failover drills."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="eng_llm_inference_design.pdf",
            title="Enterprise RAG and LLM Inference Architecture",
            department="Engineering",
            sensitivity="confidential",
            allowed_roles=["engineer", "exec"],
            last_updated="2026-11-18",
            owner="Applied AI Engineering",
            version="2.5",
            sections=[
                SectionSpec(
                    heading="Structure-Aware Chunking and Hybrid Retrieval",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid's enterprise search pipeline preserves document hierarchy and table integrity "
                            "across Markdown, DOCX, and PDF sources so citations remain traceable to exact sections."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Chunking and Reranking Pipeline",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Structure-Aware Splitting: Chunks inherit full heading breadcrumbs (H1 > H2 > H3) with a target size of 450 tokens, hard cap of 650 tokens, and 60-token overlap only inside long prose blocks.",
                                "Table Preservation: Markdown, DOCX, and PDF tables are serialized intact as single chunks up to 1,200 tokens so column relationships are never split.",
                                "Hybrid Search: Combines 1536-dim dense embeddings with BM25 lexical matching using Reciprocal Rank Fusion (k=60), followed by cross-encoder reranking of top-40 candidates down to top-8.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Model Routing Profiles and Cost Controls",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["Route Profile", "Context Window", "Max Output Tokens", "TTFT P95 Target", "Daily Token Budget / Tenant"],
                            rows=[
                                ["Intent & Query Router (Lite)", "32k tokens", "512 tokens", "180 ms", "5M tokens"],
                                ["Standard Grounded QA", "128k tokens", "2,048 tokens", "650 ms", "25M tokens"],
                                ["Multi-Doc Synthesis (Reasoning)", "200k tokens", "8,192 tokens", "1,400 ms", "10M tokens"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Pre-Retrieval Access Control and Fail-Safe Enforcement",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Every vector and lexical search executes a mandatory pre-retrieval RBAC filter "
                            "matching the caller's verified role against each chunk's 'allowed_roles' metadata. "
                            "Per NovaGrid's fail-safe security rule, any ingested document without an explicit "
                            "manifest entry automatically defaults to sensitivity='restricted' and allowed_roles=['exec']."
                        ),
                    ],
                ),
            ],
        ),

        # =====================================================================
        # Legal (6 documents: 2 .md, 3 .docx, 1 .pdf) — 1 .md omitted from manifest
        # =====================================================================
        DocumentSpec(
            filename="legal_nda_guidelines.docx",
            title="Non-Disclosure Agreement (NDA) Review and Execution Guidelines",
            department="Legal",
            sensitivity="confidential",
            allowed_roles=["legal", "exec"],
            last_updated="2026-09-25",
            owner="General Counsel & Commercial Legal",
            version="3.4",
            sections=[
                SectionSpec(
                    heading="Standard NDA Term and Scope",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid uses our standardized Mutual NDA Template v3.4 (housed in Ironclad) for "
                            "all commercial, partnership, and technical evaluation discussions involving non-public information."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Standard 3-Year Confidentiality Duration",
                    level=3,
                    blocks=[
                        ParagraphBlock(
                            "Under Clause 4.1 of NovaGrid's standard NDA guidelines, the standard NDA duration "
                            "is 3 years from the Effective Date or the date of last disclosure of Confidential "
                            "Information, whichever occurs later. Sales and Engineering teams must propose the "
                            "3-year standard term on all initial drafts."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Permitted Duration Exceptions",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Deviations from the standard 3-year confidentiality period are permitted only under "
                            "the specific exceptions documented below:"
                        ),
                        BulletListBlock(
                            [
                                "Trade Secrets Exception: Information qualifying as a trade secret under the Defend Trade Secrets Act remains protected for as long as it retains trade secret status under applicable law.",
                                "Strategic M&A and Financing Diligence: Confidentiality terms may extend up to 5 years with prior written approval from the General Counsel.",
                                "Public-Sector / Regulated Enterprise Counterparties: 5-to-7-year statutory terms require Vice President of Legal sign-off.",
                                "Prohibited Terms: Perpetual general confidentiality obligations (outside trade secrets) and confidentiality periods shorter than 2 years are strictly prohibited.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Review Matrix and Prohibited Clauses",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["NDA Request Type", "Approver Required", "Review SLA", "Redline Guidance"],
                            rows=[
                                ["Standard NovaGrid Mutual NDA (3-yr)", "Auto-approved via Ironclad", "Immediate", "No edits permitted"],
                                ["Counterparty Paper (2-3 yr term)", "Commercial Counsel", "3 business days", "Delete residual rights & non-competes"],
                                ["M&A or 5-Year Term Exception", "General Counsel", "3 business days", "Add sunset & clean-team rider"],
                                ["Residual Rights / Non-Solicit > 12 mo", "Rejected by default", "N/A", "Escalate to GC only for Fortune 100 deals"],
                            ],
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="legal_vendor_contract_playbook.docx",
            title="Commercial Vendor Contract Redline Playbook",
            department="Legal",
            sensitivity="confidential",
            allowed_roles=["legal", "exec"],
            last_updated="2026-10-12",
            owner="Commercial Legal",
            version="2.7",
            sections=[
                SectionSpec(
                    heading="Commercial Risk Framework",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "This playbook establishes NovaGrid's standard, fallback, and escalation boundaries "
                            "when negotiating Master Services Agreements (MSAs), SaaS subscriptions, and SOWs "
                            "with third-party vendors."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Key Clause Positions and Fallbacks",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["Contract Clause", "Standard Position", "Acceptable Fallback", "Escalation Authority"],
                            rows=[
                                ["General Liability Cap", "Greater of 12 months fees or $250,000", "12 months fees paid/payable", "Cap < $100,000 needs GC"],
                                ["Data Breach / IP Super-Cap", "3x annual fees (IP indemnity uncapped)", "2x annual fees (min $500,000)", "General Counsel sign-off"],
                                ["Payment Terms", "Net 45 from undisputed invoice", "Net 30", "Net 15 needs Finance Controller"],
                                ["Auto-Renewal Notice", "No auto-renewal or 30-day opt-out", "60-day opt-out notice", ">90 days notice prohibited"],
                                ["Governing Law & Venue", "State of Delaware or California", "New York", "Non-US law requires GC"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Data Protection Addenda and Subprocessors",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Any vendor processing employee PII, customer logs, or Confidential files must execute "
                            "NovaGrid's DPA prior to onboarding."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Mandatory Security and Notification Riders",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Security Incident Notice: Vendors must notify security@novagrid.io within 24 hours (maximum 48 hours) of confirming a security breach affecting NovaGrid data.",
                                "Subprocessor Changes: Vendors must give at least 30 calendar days advance written notice before adding subprocessors, with a termination right if NovaGrid objects on reasonable security grounds.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="legal_ip_assignment_policy.docx",
            title="Intellectual Property Assignment and Invention Disclosure Policy",
            department="Legal",
            sensitivity="confidential",
            allowed_roles=["legal", "exec"],
            last_updated="2026-06-14",
            owner="IP Counsel",
            version="2.0",
            sections=[
                SectionSpec(
                    heading="Employee and Contractor IP Ownership",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Clear chain of title to all software, algorithms, documentation, and patents is "
                            "essential for customer enterprise warranties and corporate diligence."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="PIIA and Statutory Carve-Outs",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "All US and international employees must execute a Proprietary Information and Inventions Agreement (PIIA) prior to Day 1 repository access.",
                                "For California employees, the PIIA incorporates the mandatory California Labor Code Section 2870 exclusion covering inventions developed wholly on personal time without NovaGrid equipment or trade secrets that do not relate to NovaGrid's business or R&D.",
                                "Independent contractors must sign a Consulting Agreement containing explicit 'Work Made for Hire' and present-tense IP assignment clauses before receiving GitHub credentials.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Prior Inventions and Patent Filing Incentives",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "New hires must list any pre-existing open-source projects or patents on Exhibit A of "
                            "their PIIA during onboarding so clean separation is documented."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Invention Disclosure Program",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Engineers submit an Invention Disclosure Form (IDF) via Ironclad Legal Intake for review by the Patent Committee (CTO + IP Counsel).",
                                "Accepted inventors receive a $2,500 filing bonus upon USPTO non-provisional submission and an additional $3,500 bonus upon patent issuance.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="legal_gdpr_data_processing.md",
            title="GDPR and CCPA Data Processing and DSAR Compliance Standard",
            department="Legal",
            sensitivity="confidential",
            allowed_roles=["legal", "exec"],
            last_updated="2026-10-27",
            owner="Data Protection Officer (DPO) & Legal",
            version="3.3",
            sections=[
                SectionSpec(
                    heading="Cross-Border Transfers and Data Residency",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid acts as a Data Processor for customer-ingested content and as a Data Controller "
                            "for employee, applicant, and website visitor records under EU GDPR, UK GDPR, and CCPA/CPRA."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Transfer Mechanisms",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "European customer workloads default to the eu-west-1 (Dublin) data residency cluster.",
                                "Authorized US support/diagnostics transfers rely on EU 2021 Standard Contractual Clauses (Modules 2 and 3), the UK International Data Transfer Addendum, and our active EU-US Data Privacy Framework certification.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Data Subject Access Requests (DSAR) and Breach Timelines",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["Compliance Obligation", "Statutory Deadline", "NovaGrid Internal SLA", "Responsible Owner"],
                            rows=[
                                ["Access / Portability Request", "30 days (GDPR) / 45 days (CCPA)", "10 business days", "Privacy Ops + SRE"],
                                ["Right to Erasure / Deletion", "30 calendar days", "12 business days (DB + backup purge)", "Privacy Ops + Data Eng"],
                                ["Data Rectification", "30 calendar days", "5 business days", "Support + Privacy Ops"],
                                ["Regulator Breach Notice", "72 hours from awareness (Art. 33)", "24 hours internal escalation to DPO/GC", "CISO + DPO + GC"],
                                ["Customer Breach Notice", "Without undue delay", "<= 48 hours per Enterprise DPA", "General Counsel + VP CS"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Data Retention and Backup Purging",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Application telemetry logs containing IP addresses are retained for 90 days. Statutory "
                            "tax, payroll, and customer billing invoices are retained for 7 years. Upon tenant "
                            "offboarding, primary records are purged within 24 hours and rolling encrypted backups "
                            "expire completely within 35 calendar days."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="legal_software_open_source_policy.pdf",
            title="Open Source Software (OSS) Usage and Contribution Policy",
            department="Legal",
            sensitivity="confidential",
            allowed_roles=["legal", "exec"],
            last_updated="2026-08-05",
            owner="IP & Product Legal",
            version="2.3",
            sections=[
                SectionSpec(
                    heading="License Classification Matrix",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Engineering teams frequently leverage open-source packages, but license contamination "
                            "can jeopardize NovaGrid's proprietary platform IP. All direct and transitive "
                            "dependencies are governed by the compatibility tiers below."
                        ),
                        TableBlock(
                            headers=["License Category", "Representative Licenses", "Commercial Product Policy", "Approval Required"],
                            rows=[
                                ["Permissive", "MIT, Apache 2.0, BSD-2/3, ISC", "Approved for static & dynamic linking", "Automated CI check"],
                                ["Weak Copyleft", "MPL 2.0, LGPL v2.1 / v3", "Allowed via unmodified dynamic linking", "Legal notice verification"],
                                ["Strong Copyleft", "GPL v2, GPL v3", "Prohibited in shipped/hosted product", "CTO + GC exception (internal only)"],
                                ["Network Copyleft", "AGPL v3, SSPL", "Strictly prohibited across all repos", "Banned (No exceptions)"],
                                ["Unlicensed / Custom", "No LICENSE file or bespoke terms", "Prohibited until reviewed", "IP Counsel review (10 days)"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Automated Compliance Gates and Attribution",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "FOSSA license scanning runs automatically on every pull request in GitHub Actions/Buildkite."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="SBOM and Notice Generation",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Every production container build emits a signed CycloneDX Software Bill of Materials (SBOM) stored for 5 years.",
                                "THIRD_PARTY_NOTICES.txt is regenerated automatically at release time to satisfy Apache 2.0 and MIT attribution requirements.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Outbound Open Source Contributions",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Patches under 50 lines to already-approved upstream dependencies need only Engineering "
                            "Manager sign-off. Signing a corporate Contributor License Agreement (CLA) or open-sourcing "
                            "a new NovaGrid repository requires written approval from Legal and the VP of Engineering."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="legal_litigation_hold_protocol.md",
            title="Litigation Hold and Legal Preservation Protocol",
            department="Legal",
            sensitivity="confidential",
            allowed_roles=["legal", "exec"],
            last_updated="2026-11-10",
            owner="General Counsel & Litigation",
            version="1.9",
            omit_from_manifest=True,  # Intentionally omitted to test fail-safe default restricted/["exec"]
            sections=[
                SectionSpec(
                    heading="Trigger Events and Hold Issuance",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "A formal Litigation Hold suspends routine document retention and automated deletion "
                            "schedules whenever NovaGrid reasonably anticipates litigation, arbitration, or a "
                            "government regulatory investigation."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Preservation Triggers and Timelines",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Qualifying Triggers: Receipt of a subpoena, civil investigative demand, EEOC/labor charge, patent infringement notice, or formal demand letter.",
                                "General Counsel issues a written Litigation Hold Notice to affected custodians and IT Security within 24 hours of trigger confirmation.",
                                "IT Security activates Google Vault, Slack Enterprise Grid Legal Hold, Rippling, and GitHub archive freezes within 4 hours of Hold Notice receipt.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Custodian Compliance and Spoliation Sanctions",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "All named custodians share strict personal responsibility for preserving potentially "
                            "relevant emails, Slack direct messages, notebooks, and local working files."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Acknowledgment and Audit Cadence",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Custodians must sign electronic hold acknowledgments within 48 hours of notice delivery.",
                                "Legal issues bi-monthly reminder attestations until the General Counsel formally lifts the hold via a written Hold Release Notice.",
                                "Intentional deletion, concealment, or alteration of covered records constitutes spoliation, exposing NovaGrid to severe court sanctions and resulting in immediate disciplinary action up to termination.",
                            ]
                        ),
                    ],
                ),
            ],
        ),

        # =====================================================================
        # Finance (6 documents: 2 .md, 2 .docx, 2 .pdf) — 1 .docx omitted from manifest
        # =====================================================================
        DocumentSpec(
            filename="fin_q3_revenue.pdf",
            title="FY2026 Q3 Financial Results and Regional Revenue Report",
            department="Finance",
            sensitivity="restricted",
            allowed_roles=["finance", "exec"],
            last_updated="2026-10-18",
            owner="Chief Financial Officer & FP&A",
            version="Board-Final",
            sections=[
                SectionSpec(
                    heading="Consolidated Q3 FY2026 Performance Highlights",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "For the third fiscal quarter ended September 30, 2026, NovaGrid Systems, Inc. "
                            "achieved total consolidated revenue of $42.8M, representing 18% YoY growth "
                            "over Q3 FY2025 revenue of $36.27M and +5.4% sequential growth over Q2 FY2026 ($40.6M)."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Revenue Mix and Margin Profile",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Subscription SaaS Revenue: $39.4M (92.1% of total revenue), up 19.8% YoY.",
                                "Professional Services & Onboarding: $3.4M (7.9% of total revenue), essentially flat YoY.",
                                "Non-GAAP Gross Margin expanded 180 basis points YoY to 79.4%, driven by AWS Graviton4 and inference routing optimizations.",
                                "Free Cash Flow turned positive for the second straight quarter at +$6.1M (14.3% FCF margin); ending cash and marketable securities stood at $118.5M.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Q3 Revenue Breakdown by Geographic Region",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "EMEA and APAC outperformed corporate averages due to new local data-residency clusters "
                            "and enterprise channel expansions in London and Singapore."
                        ),
                        TableBlock(
                            headers=["Region", "Q3 FY2026 Revenue", "Share of Total", "Q3 FY2025 Revenue", "YoY Growth"],
                            rows=[
                                ["North America", "$24.5M", "57.2%", "$21.10M", "+16.1%"],
                                ["EMEA", "$11.2M", "26.2%", "$9.30M", "+20.4%"],
                                ["APAC", "$5.4M", "12.6%", "$4.35M", "+24.1%"],
                                ["LATAM", "$1.7M", "4.0%", "$1.52M", "+11.8%"],
                                ["Total Consolidated", "$42.8M", "100.0%", "$36.27M", "+18.0%"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Q4 FY2026 Guidance and Key Variance Risks",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Management sets Q4 FY2026 revenue guidance at $45.0M to $46.2M. Primary forecast "
                            "risks include EUR/GBP foreign exchange fluctuations (estimated $0.4M sensitivity) and "
                            "timing of three late-quarter multi-year Enterprise renewals totaling $2.9M ACV."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="fin_exec_compensation.docx",
            title="Executive Compensation, Bonus Structure, and Equity Bands",
            department="Finance",
            sensitivity="restricted",
            allowed_roles=["exec"],
            last_updated="2026-11-02",
            owner="Compensation Committee & CFO",
            version="2026-CONF",
            sections=[
                SectionSpec(
                    heading="Governance and Peer Benchmarking",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Executive cash and equity packages are approved exclusively by the Compensation "
                            "Committee of the Board of Directors and benchmarked annually by Compensia against "
                            "late-stage private SaaS companies between $150M and $300M ARR."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Executive Base Salary, Bonus Targets, and Equity Bands",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "The table below establishes approved base salary bands, annual cash bonus targets, "
                            "and new-hire equity grant guidelines as a percentage of fully diluted capitalization."
                        ),
                        TableBlock(
                            headers=["Executive Tier", "Base Salary Band", "Target Annual Bonus", "Max Bonus Multiplier", "Equity Band (% FDS)"],
                            rows=[
                                ["Vice President (VP)", "$310,000 - $385,000", "35% of Base", "150% of Target", "0.15% - 0.30%"],
                                ["Senior VP (SVP)", "$390,000 - $460,000", "50% of Base", "150% of Target", "0.30% - 0.55%"],
                                ["C-Suite (CFO/CTO/CPO/GC)", "$450,000 - $540,000", "75% of Base", "150% of Target", "0.60% - 1.25%"],
                                ["Chief Executive Officer (CEO)", "$575,000 - $650,000", "100% of Base", "150% of Target", "3.50% - 5.00%"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Annual Bonus Structure and Performance Weighting",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Annual executive cash bonuses are calculated semi-annually and paid out in full by "
                            "March 15 following fiscal audit completion."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Bonus Metrics and Gate Criteria",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "60% Corporate Financial Component: Weighted 40% Net New ARR attainment and 20% Non-GAAP Operating Margin / Rule-of-40 performance.",
                                "40% Functional OKR Component: Evaluated by the CEO (and by the Board for the CEO) against pre-agreed annual operational milestones.",
                                "Minimum Threshold Gate: Corporate ARR attainment must reach at least 85% of the Board plan for any corporate bonus pool funding to unlock.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Equity Vesting, Refreshers, and Change-in-Control Terms",
                    level=2,
                    blocks=[
                        BulletListBlock(
                            [
                                "Grant Split: Executive equity grants split 50% time-based RSUs/options (4-year vest, 25% 1-year cliff, quarterly thereafter) and 50% Performance Stock Units (PSUs) tied to 3-year valuation and ARR milestones.",
                                "Change-in-Control Protection: Double-trigger 100% acceleration of unvested time-based equity upon termination without Cause or resignation for Good Reason within 12 months post-acquisition.",
                                "Severance Package: 12 months base salary + prorated bonus + 12 months COBRA for C-Suite; 6 months base + COBRA for VP and SVP tiers.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="fin_fy2027_operating_budget.md",
            title="FY2027 Annual Operating Plan and Departmental Budget",
            department="Finance",
            sensitivity="restricted",
            allowed_roles=["finance", "exec"],
            last_updated="2026-11-20",
            owner="FP&A & CFO",
            version="FY27-V1",
            sections=[
                SectionSpec(
                    heading="FY2027 Corporate Financial Envelope",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "The FY2027 Annual Operating Plan (effective January 1, 2027 through December 31, 2027) "
                            "targets $212.0M ending ARR (+22% YoY over $173.8M projected FY2026 exit ARR) while "
                            "expanding Non-GAAP operating margin to +8.5%."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Headcount and Capital Discipline",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Approved FY2027 year-end headcount is capped at 690 FTEs (+65 net new hires above the 625 FTE FY2026 baseline).",
                                "Total operating expense envelope is set at $175.0M across all five functional cost centers.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Departmental Budget and Headcount Allocation",
                    level=2,
                    blocks=[
                        TableBlock(
                            headers=["Cost Center / Department", "FY2027 OpEx Budget", "Share of OpEx", "YE2027 Headcount Cap"],
                            rows=[
                                ["Engineering & Cloud Infrastructure", "$68.4M", "39.1%", "265 FTEs"],
                                ["Sales & Marketing", "$54.2M", "31.0%", "195 FTEs"],
                                ["Customer Success & Support", "$21.8M", "12.5%", "110 FTEs"],
                                ["G&A (HR, Legal, Finance)", "$19.6M", "11.2%", "82 FTEs"],
                                ["IT & Enterprise Security", "$11.0M", "6.3%", "38 FTEs"],
                                ["Total Operating Plan", "$175.0M", "100.0%", "690 FTEs"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Variance Controls and Reallocation Governance",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "FP&A conducts formal monthly budget-versus-actual (BvA) reviews by business day 7 "
                            "in Anaplan. Unspent hiring or travel funds may NOT be reallocated toward software "
                            "vendors or contractors without explicit CFO sign-off."
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="fin_procurement_approval_matrix.md",
            title="Financial Spend and Procurement Approval Matrix",
            department="Finance",
            sensitivity="restricted",
            allowed_roles=["finance", "exec"],
            last_updated="2026-09-10",
            owner="Corporate Controller & Procurement",
            version="3.0",
            sections=[
                SectionSpec(
                    heading="Spend Authority and Signature Matrix",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "No employee may commit NovaGrid funds, execute vendor order forms, or issue purchase "
                            "orders (POs) without obtaining all approvals corresponding to the total contract value "
                            "(TCV) over the full non-cancellable term."
                        ),
                        TableBlock(
                            headers=["Total Commitment (TCV)", "Required Approvals", "Competitive Bidding Rule", "Authorized Signer"],
                            rows=[
                                ["<= $2,500", "Cost Center Manager", "1 vendor quote", "Manager (Ramp PO optional)"],
                                ["$2,501 - $15,000", "Manager + Department Director/VP", "1 written quote", "VP of Department"],
                                ["$15,001 - $75,000", "VP + FP&A + Legal", "2 competitive quotes", "VP or CFO"],
                                ["$75,001 - $250,000", "SVP/C-Suite + CFO + Legal + IT Sec", "3 competitive bids", "CFO"],
                                ["> $250,000", "CEO + CFO (+ Board Audit if > $1M)", "Formal RFP (3+ vendors)", "Dual CEO & CFO"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Anti-Splitting and Emergency Spend Rules",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Accounting runs automated monthly duplicate-vendor audits across Ramp and NetSuite."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Exceptions and Policy Violations",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "PO Splitting Prohibited: Dividing a single purchase into multiple invoices under $2,500 or $15,000 to evade higher signature gates is a severe compliance breach.",
                                "P0 Emergency Infrastructure Spend: During an active P0 production outage, the VP of Engineering or SRE On-Call Lead may authorize up to $25,000 in emergency cloud capacity with retroactive CFO notification within 24 hours.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="fin_saas_unit_economics.pdf",
            title="SaaS Unit Economics and Cohort Retention Analysis Q3 2026",
            department="Finance",
            sensitivity="restricted",
            allowed_roles=["finance", "exec"],
            last_updated="2026-10-25",
            owner="Strategic Finance & FP&A",
            version="Q3-2026",
            sections=[
                SectionSpec(
                    heading="Core SaaS Efficiency Metrics",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "NovaGrid improved go-to-market efficiency for the fourth consecutive quarter, lifting "
                            "SaaS Magic Number above 1.0x and shortening Customer Acquisition Cost (CAC) payback "
                            "to 15.1 months."
                        ),
                        TableBlock(
                            headers=["SaaS KPI", "Q3 FY2025", "Q2 FY2026", "Q3 FY2026", "Target Benchmark"],
                            rows=[
                                ["Ending ARR", "$143.2M", "$161.4M", "$170.5M", ">= $173.8M Q4 exit"],
                                ["Net Revenue Retention (NRR)", "114%", "117%", "119%", ">= 115%"],
                                ["Gross Logo Retention (GRR)", "91.5%", "92.4%", "93.1%", ">= 92.0%"],
                                ["SaaS Magic Number", "0.88", "0.96", "1.04", ">= 0.90"],
                                ["CAC Payback (Months)", "18.2 mo", "16.4 mo", "15.1 mo", "<= 16.0 mo"],
                                ["LTV / CAC Ratio", "4.3x", "4.8x", "5.2x", ">= 4.0x"],
                            ],
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Segment Cohort Performance",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Expansion momentum continues to concentrate in multi-workspace Enterprise deployments."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Enterprise vs. Mid-Market Breakdown",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Enterprise Segment (ACV >= $100,000): 184 customers representing $105.7M ARR (62% of total ARR), generating 126% NRR and 13.8-month CAC payback.",
                                "Mid-Market Segment (ACV $15,000 - $99,999): 740 customers representing $64.8M ARR (38% of total ARR), generating 108% NRR and 17.4-month CAC payback.",
                                "Primary Churn Drivers: 58% of Q3 gross churn stemmed from M&A consolidation among Mid-Market accounts under $30k ACV.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
        DocumentSpec(
            filename="fin_ma_acquisition_memo.docx",
            title="Project Keystone: Confidential M&A Target Evaluation Memo",
            department="Finance",
            sensitivity="restricted",
            allowed_roles=["exec"],
            last_updated="2026-11-28",
            owner="Corporate Development & CEO",
            version="STRICTLY-CONFIDENTIAL",
            omit_from_manifest=True,  # Intentionally omitted to test fail-safe default restricted/["exec"]
            sections=[
                SectionSpec(
                    heading="Strategic Rationale and Target Overview",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Project Keystone evaluates the potential strategic acquisition of StrataPulse AI, Inc., "
                            "a Seattle-based Series A vector indexing and observability startup founded in 2023 "
                            "with 28 employees (21 engineers) and $4.2M audited ARR growing 140% YoY."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Indicative Valuation and Deal Structure",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Proposed Non-Binding LOI Valuation: $38.0M to $44.0M enterprise value (9.0x to 10.5x trailing ARR).",
                                "Consideration Mix: 65% cash ($24.7M - $28.6M funded from existing $118.5M balance sheet reserves) and 35% NovaGrid common stock.",
                                "Retention Holdbacks: 30% of founder equity consideration subject to a 3-year time-vested retention schedule.",
                            ]
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Diligence Workstreams and Confidentiality Wall",
                    level=2,
                    blocks=[
                        ParagraphBlock(
                            "Closing is targeted for February 15, 2027 pending confirmatory technical, legal, and "
                            "customer concentration diligence."
                        ),
                    ],
                ),
                SectionSpec(
                    heading="Identified Risks and Insider Wall",
                    level=3,
                    blocks=[
                        BulletListBlock(
                            [
                                "Open-Source Clean-Room Audit: Black Duck IP audit due December 18, 2026 to verify zero AGPL contamination.",
                                "Customer Concentration: StrataPulse's top 2 customers represent 38% of ARR; renewal commitments will be required as closing conditions.",
                                "Need-to-Know Wall: Project Keystone documents are restricted strictly to Executive Committee members; unauthorized disclosure triggers immediate SEC/MNPI compliance action.",
                            ]
                        ),
                    ],
                ),
            ],
        ),
    ]


def render_markdown(doc: DocumentSpec, out_path: Path) -> None:
    """Render a DocumentSpec to a clean structured Markdown file."""
    lines: list[str] = [
        f"# {doc.title}",
        "",
        f"- **Document ID:** `{doc.doc_id}`",
        f"- **Department:** {doc.department}",
        f"- **Owner:** {doc.owner}",
        f"- **Version:** {doc.version}",
        f"- **Last Updated:** {doc.last_updated}",
        "",
    ]

    for section in doc.sections:
        prefix = "#" * section.level
        lines.append(f"{prefix} {section.heading}")
        lines.append("")
        for block in section.blocks:
            if isinstance(block, ParagraphBlock):
                lines.append(block.text)
                lines.append("")
            elif isinstance(block, BulletListBlock):
                for item in block.items:
                    lines.append(f"- {item}")
                lines.append("")
            elif isinstance(block, NumberedListBlock):
                for idx, item in enumerate(block.items, start=1):
                    lines.append(f"{idx}. {item}")
                lines.append("")
            elif isinstance(block, TableBlock):
                header_row = "| " + " | ".join(block.headers) + " |"
                sep_row = "| " + " | ".join("---" for _ in block.headers) + " |"
                lines.append(header_row)
                lines.append(sep_row)
                for row in block.rows:
                    lines.append("| " + " | ".join(row) + " |")
                lines.append("")

    out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _set_cell_shading(cell: docx.table._Cell, fill_hex: str) -> None:
    """Apply background shading to a python-docx table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tc_pr.append(shd)


def render_docx(doc: DocumentSpec, out_path: Path) -> None:
    """Render a DocumentSpec to a structured Word (.docx) document with Heading styles."""
    word_doc = docx.Document()

    for section in word_doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)

    normal_style = word_doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)

    # Top-level H1 heading for structure-aware DOCX chunkers
    word_doc.add_heading(doc.title, level=1)

    meta_para = word_doc.add_paragraph()
    meta_run = meta_para.add_run(
        f"Document ID: {doc.doc_id}  |  Department: {doc.department}  |  "
        f"Owner: {doc.owner}  |  Version: {doc.version}  |  Last Updated: {doc.last_updated}"
    )
    meta_run.italic = True
    meta_run.font.size = Pt(9.5)
    meta_run.font.color.rgb = RGBColor(90, 98, 110)

    for section in doc.sections:
        word_doc.add_heading(section.heading, level=section.level)
        for block in section.blocks:
            if isinstance(block, ParagraphBlock):
                word_doc.add_paragraph(block.text)
            elif isinstance(block, BulletListBlock):
                for item in block.items:
                    word_doc.add_paragraph(item, style="List Bullet")
            elif isinstance(block, NumberedListBlock):
                for item in block.items:
                    word_doc.add_paragraph(item, style="List Number")
            elif isinstance(block, TableBlock):
                table = word_doc.add_table(rows=1 + len(block.rows), cols=len(block.headers))
                table.style = "Table Grid"
                # Header row
                for col_idx, header_text in enumerate(block.headers):
                    cell = table.cell(0, col_idx)
                    cell.text = ""
                    run = cell.paragraphs[0].add_run(header_text)
                    run.bold = True
                    run.font.size = Pt(9.5)
                    _set_cell_shading(cell, "E6ECF5")
                # Data rows
                for row_idx, row_vals in enumerate(block.rows, start=1):
                    for col_idx, val in enumerate(row_vals):
                        cell = table.cell(row_idx, col_idx)
                        cell.text = ""
                        run = cell.paragraphs[0].add_run(val)
                        run.font.size = Pt(9.5)
                word_doc.add_paragraph()

    word_doc.save(str(out_path))


class EnterprisePDF(FPDF):
    """FPDF subclass with consistent page footer."""

    def __init__(self, doc_title: str, doc_id: str) -> None:
        super().__init__()
        self.doc_title = doc_title
        self.doc_id = doc_id
        self.set_auto_page_break(auto=True, margin=15)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 118, 129)
        self.cell(0, 8, f"NovaGrid Systems, Inc. | {self.doc_id} | Page {self.page_no()}/{{nb}}", align="C")


def render_pdf(doc: DocumentSpec, out_path: Path) -> None:
    """Render a DocumentSpec to a clean PDF with bold hierarchical headers and tables."""
    pdf = EnterprisePDF(doc.title, doc.doc_id)
    pdf.alias_nb_pages()
    pdf.add_page()
    pdf.set_margins(18, 16, 18)

    # H1 Title
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(20, 32, 56)
    pdf.multi_cell(0, 8, doc.title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    # Metadata subtitle
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(90, 98, 110)
    pdf.multi_cell(
        0,
        5,
        f"Document ID: {doc.doc_id} | Department: {doc.department} | Owner: {doc.owner} | Version: {doc.version} | Last Updated: {doc.last_updated}",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    for section in doc.sections:
        if section.level == 2:
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 13)
            pdf.set_text_color(24, 48, 88)
            pdf.multi_cell(0, 7, section.heading, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        else:
            pdf.ln(1)
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(40, 62, 99)
            pdf.multi_cell(0, 6, section.heading, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 35, 42)

        for block in section.blocks:
            if isinstance(block, ParagraphBlock):
                pdf.multi_cell(0, 5.2, block.text, new_x="LMARGIN", new_y="NEXT")
                pdf.ln(2)
            elif isinstance(block, BulletListBlock):
                for item in block.items:
                    pdf.multi_cell(0, 5.2, f"- {item}", new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(1)
                pdf.ln(1)
            elif isinstance(block, NumberedListBlock):
                for idx, item in enumerate(block.items, start=1):
                    pdf.multi_cell(0, 5.2, f"{idx}. {item}", new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(1)
                pdf.ln(1)
            elif isinstance(block, TableBlock):
                pdf.set_font("Helvetica", "", 8.8)
                headings_style = FontFace(emphasis="BOLD", color=(20, 32, 56), fill_color=(230, 236, 245))
                with pdf.table(
                    text_align="LEFT",
                    padding=2,
                    line_height=4.8,
                    headings_style=headings_style,
                    first_row_as_headings=True,
                ) as table:
                    header_row = table.row()
                    for h in block.headers:
                        header_row.cell(h)
                    for r in block.rows:
                        data_row = table.row()
                        for val in r:
                            data_row.cell(val)
                pdf.set_font("Helvetica", "", 10)
                pdf.ln(3)

    pdf.output(str(out_path))


def validate_specs(docs: list[DocumentSpec]) -> None:
    """Assert structural, count, RBAC, and format invariants across all specs."""
    assert len(docs) == 32, f"Expected 32 docs, got {len(docs)}"
    filenames = [d.filename for d in docs]
    assert len(set(filenames)) == 32, "Duplicate filenames detected"

    dept_counts: dict[str, int] = {}
    fmt_counts: dict[str, int] = {}
    table_docs = 0
    omitted_docs: list[DocumentSpec] = []

    for doc in docs:
        dept_counts[doc.department] = dept_counts.get(doc.department, 0) + 1
        fmt_counts[doc.file_format] = fmt_counts.get(doc.file_format, 0) + 1
        if doc.has_table:
            table_docs += 1
        if doc.omit_from_manifest:
            omitted_docs.append(doc)
        assert len(doc.sections) >= 3, f"{doc.filename} has too few sections"

    assert dept_counts == {"HR": 7, "IT": 6, "Engineering": 7, "Legal": 6, "Finance": 6}, dept_counts
    assert fmt_counts == {"md": 14, "docx": 10, "pdf": 8}, fmt_counts
    assert table_docs >= 10, f"Expected >= 10 table docs, got {table_docs}"
    assert len(omitted_docs) == 2, f"Expected 2 omitted docs, got {len(omitted_docs)}"
    assert {d.department for d in omitted_docs} == {"Legal", "Finance"}, omitted_docs


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    docs = build_documents()
    validate_specs(docs)

    renderers = {
        "md": render_markdown,
        "docx": render_docx,
        "pdf": render_pdf,
    }

    manifest_entries: list[dict[str, object]] = []
    for doc in docs:
        out_path = DOCS_DIR / doc.filename
        renderers[doc.file_format](doc, out_path)
        if not doc.omit_from_manifest:
            manifest_entries.append(
                {
                    "filename": doc.filename,
                    "doc_id": doc.doc_id,
                    "title": doc.title,
                    "department": doc.department,
                    "sensitivity": doc.sensitivity,
                    "allowed_roles": doc.allowed_roles,
                    "last_updated": doc.last_updated,
                }
            )

    MANIFEST_PATH.write_text(json.dumps(manifest_entries, indent=2) + "\n", encoding="utf-8")

    table_count = sum(1 for d in docs if d.has_table)
    print(f"Generated {len(docs)} documents in {DOCS_DIR}")
    print(f"  Formats: md={sum(d.file_format == 'md' for d in docs)}, "
          f"docx={sum(d.file_format == 'docx' for d in docs)}, "
          f"pdf={sum(d.file_format == 'pdf' for d in docs)}")
    print(f"  Documents with structured tables: {table_count}")
    print(f"Wrote {len(manifest_entries)} entries to {MANIFEST_PATH}")
    omitted = [d.filename for d in docs if d.omit_from_manifest]
    print(f"Intentionally omitted from manifest (fail-safe test): {omitted}")


if __name__ == "__main__":
    main()
