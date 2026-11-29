#!/usr/bin/env python3
"""
Generate comprehensive dataset for FundAudit SLM (Distil Labs Fine-Tuning).
Covers 28 diverse venture portfolio updates across SaaS, Hardware, DeepTech, BioTech, FinTech,
including missing-data anomalies, founder-spin reconciliations, and structured asks.
"""

import json
import os

EXAMPLES = [
    # 1. CyberMesh AI - Missing Cash & Lengthened Sales Cycles
    {
        "id": "portco_01_cybermesh",
        "company_name": "CyberMesh AI",
        "sector": "CyberSecurity / B2B SaaS",
        "split": "train",
        "input": (
            "Portfolio Company: CyberMesh AI (Fund II)\n"
            "Update Date: Q3 / November 2026\n\n"
            "Hey Ozum & the investment team! \n"
            "Quick quarterly wrap-up. Momentum has been strong on product—we shipped our v2 agent pipeline ahead of schedule "
            "and customer NPS jumped to 74. On the numbers, ARR closed at $1,450,000 (up from $1,200,000 last quarter). "
            "Gross cash spending was roughly $110,000/mo, and monthly revenue is currently at $120,000, so we operated near cash-flow break-even "
            "with net burn around $15,000/mo. \n\n"
            "However, enterprise sales cycles in DACH have lengthened—we lost a key renewal with Allianz to an incumbent competitor. "
            "Also, our Lead ML Engineer left for a Big Tech offer.\n\n"
            "Asks from the fund:\n"
            "1. Urgent intro to enterprise CISOs in Munich or Berlin.\n"
            "2. Recommendations for a Senior Staff ML recruiter."
        ),
        "output": {
            "company_name": "CyberMesh AI",
            "period": "Q3 / November 2026",
            "financial_metrics": {
                "arr": {"value": 1450000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 120000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 110000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 15000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Request exact bank balance from founder"},
                {"metric": "runway_months", "severity": "HIGH", "action_required": "Cannot calculate hard runway without cash balance"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Shipped v2 agent pipeline ahead of schedule",
                "Customer NPS reached 74",
                "ARR scaled to $1.45M (+20.8% QoQ)"
            ],
            "lowlights": [
                "Lost key enterprise renewal with Allianz to incumbent competitor",
                "Sales cycles lengthening across DACH region",
                "Key personnel departure: Lead ML Engineer resigned"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Urgent intros to enterprise CISOs in Munich or Berlin", "actionee": "Partner Network / GTM Team"},
                {"category": "TALENT", "description": "Recommendations for Senior Staff ML recruiter", "actionee": "Talent Partner"}
            ],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "CyberMesh AI reached $1.45M ARR near cash-flow break-even ($15k/mo net burn), though DACH sales cycles have extended and key engineering turnover occurred. Cash balance verification currently pending."
        }
    },

    # 2. Nexus Robotics - Founder Spin Discrepancy (Grant included in runway)
    {
        "id": "portco_02_nexus_spin",
        "company_name": "Nexus Robotics",
        "sector": "Industrial Robotics / Hardware",
        "split": "train",
        "input": (
            "Nexus Robotics Monthly Update - Oct/Nov 2026\n\n"
            "Hi everyone,\n"
            "Enormous progress this month! We feel great with ~10 months of runway if our pending European innovation grant (€180k) arrives in Q1. "
            "Cash balance in our Deutsche Bank account is $360,000. \n"
            "On performance: Gross burn was $90,000 for October, while recurring revenue was $18,000 (ARR around $216,000). Total headcount is now 11. \n\n"
            "Lowlights: Hardware lead times from Taiwan pushed back our beta deployment by 6 weeks. Our primary CNC supplier in Poland raised unit costs by 12%.\n\n"
            "Asks:\n"
            "- Looking for a bridge lender or venture debt partner ($250k-$500k facility).\n"
            "- Any intros to German logistics automation buyers?"
        ),
        "output": {
            "company_name": "Nexus Robotics",
            "period": "October/November 2026",
            "financial_metrics": {
                "arr": {"value": 216000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 18000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 90000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 72000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 360000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 5.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "FOUNDER_RUNWAY_SPIN",
                    "reported_runway": "10.0 months (includes uncommitted €180k grant)",
                    "calculated_hard_runway": "5.0 months ($360k cash / $72k net burn)",
                    "variance_months": 5.0,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "ARR reached $216k ($18k/month recurring revenue)",
                "Headcount stabilized at 11 full-time employees"
            ],
            "lowlights": [
                "Taiwan hardware lead times delayed beta deployment by 6 weeks",
                "Polish CNC supplier raised unit manufacturing costs by 12%",
                "Hard runway sits at only 5.0 months against founder-reported 10 months"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Venture debt or bridge lender intro for $250k-$500k facility", "actionee": "General Partner / Investment Committee"},
                {"category": "INTRODUCTIONS", "description": "Intros to German logistics automation buyers", "actionee": "Enterprise GTM Lead"}
            ],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "Nexus Robotics reached $216k ARR; net burn stands at $72k/mo with $360k cash. Calculated hard runway is 5.0 months (vs founder's 10-mo estimate based on pending grants). Fund actively evaluating bridge/debt options."
        }
    },

    # 3. BioVance Health - High Capital Efficiency & CE Mark
    {
        "id": "portco_03_biovance",
        "company_name": "BioVance Health",
        "sector": "MedTech / BioTech",
        "split": "train",
        "input": (
            "BioVance Q3 Update:\n\n"
            "Strong quarter overall. We crossed €2.8M in ARR (growing 18% QoQ) with net negative churn (-2%). "
            "We are highly capital efficient: Net burn was only €32,000 last month. Cash balance in the bank is €1,850,000, "
            "giving us well over 50 months of runway at current spend. We also secured CE mark certification for our diagnostic software.\n\n"
            "Challenges: US FDA approval pathway is moving slower than expected, pushed from Q1 2027 to Q3 2027.\n\n"
            "Asks:\n"
            "- Looking for intro to FDA regulatory consultants with AI diagnostics experience.\n"
            "- Hiring a US Head of Sales based on the East Coast."
        ),
        "output": {
            "company_name": "BioVance Health",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 2800000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 233333, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 32000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 1850000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 57.8, "is_missing": False}
            },
            "missing_data_flags": [
                {"metric": "gross_burn_monthly", "severity": "LOW", "action_required": "Gross OPEX not explicitly split from net burn"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "ARR reached €2.8M with +18% QoQ growth",
                "Net negative churn (-2%)",
                "Achieved European CE mark certification for diagnostic software",
                "Superb capital runway (> 50 months on €1.85M cash balance)"
            ],
            "lowlights": [
                "US FDA approval timeline deferred from Q1 2027 to Q3 2027"
            ],
            "founder_asks": [
                {"category": "REGULATORY", "description": "Intro to FDA regulatory consultants specialized in AI diagnostics", "actionee": "Healthcare Venture Partner"},
                {"category": "TALENT", "description": "Recruiting US Head of Sales (East Coast based)", "actionee": "Talent Network"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "BioVance Health demonstrated stellar capital efficiency, scaling to €2.8M ARR (+18% QoQ) with €1.85M in cash (> 4 years runway) and CE mark certification, despite US FDA timelines extending into late 2027."
        }
    },

    # 4. Solaria Grid - Missing Burn & Revenue Numbers
    {
        "id": "portco_04_solaria",
        "company_name": "Solaria Grid",
        "sector": "ClimateTech / Energy",
        "split": "train",
        "input": (
            "Solaria Grid Investor Briefing - November 2026\n\n"
            "Hey partners, great momentum on our grid balancing trials in Spain. We connected 3 solar parks representing 45 MW of capacity. "
            "We have $820,000 cash remaining in our SVB account. The team is now 14 people based in Madrid and London. "
            "Our trial with Iberdrola is progressing to commercial terms next quarter.\n\n"
            "Headwinds: Interconnection regulatory approval with the Spanish grid operator took 4 months longer than anticipated.\n"
            "Asks: Need contacts at German transmission system operators (Tennet, 50Hertz)."
        ),
        "output": {
            "company_name": "Solaria Grid",
            "period": "November 2026",
            "financial_metrics": {
                "arr": {"value": None, "currency": None, "is_missing": True},
                "mrr": {"value": None, "currency": None, "is_missing": True},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": 820000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "arr", "severity": "HIGH", "action_required": "Clarify if Spanish grid trials are generating commercial ARR or unpaid pilots"},
                {"metric": "net_burn_monthly", "severity": "CRITICAL", "action_required": "Founder omitted monthly burn rate entirely"},
                {"metric": "runway_months", "severity": "CRITICAL", "action_required": "Runway cannot be determined without burn rate"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Connected 3 solar parks (45 MW capacity) in Spain",
                "Iberdrola trial advancing to commercial contract negotiations",
                "$820k cash on balance sheet"
            ],
            "lowlights": [
                "Spanish interconnection approvals experienced 4-month regulatory delay",
                "Complete omission of burn rate and revenue metrics in update"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Introductions to German TSOs (Tennet, 50Hertz)", "actionee": "Climate Partner Network"}
            ],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "Solaria Grid advanced Iberdrola commercial discussions across 45MW of Spanish solar capacity with $820k cash, but omitted monthly burn and revenue figures, prompting follow-up audit."
        }
    },

    # 5. PayFlow Embedded - Severe Capital Cliff (2.8 Months Runway)
    {
        "id": "portco_05_payflow",
        "company_name": "PayFlow Embedded",
        "sector": "FinTech / Payments",
        "split": "train",
        "input": (
            "PayFlow Q3 Shareholder Letter:\n"
            "Dear Investors,\n"
            "Q3 was challenging. Total processed payment volume (TPV) was $4.2M, but our net take-rate compressed to 0.45%, yielding $19,000 in monthly net revenue. "
            "Our monthly gross operating expenses were $92,000, resulting in net burn of $73,000/mo. "
            "Current cash reserves stand at $205,000. This leaves us with roughly 2.8 months of operational runway. "
            "We must close our planned $1M seed extension immediately to avoid a wind-down.\n\n"
            "Setbacks: BaFin compliance audit required an unexpected €40,000 legal consulting expenditure.\n"
            "Asks: Requesting all existing syndicate members to consider a pro-rata $150k bridge note this month."
        ),
        "output": {
            "company_name": "PayFlow Embedded",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 228000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 19000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 92000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 73000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 205000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 2.8, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "ACUTE_INSOLVENCY_RISK",
                    "reported_runway": "2.8 months",
                    "calculated_hard_runway": "2.8 months ($205k cash / $73k net burn)",
                    "variance_months": 0.0,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Quarterly TPV reached $4.2M",
                "Full financial transparency on net take-rate compression"
            ],
            "lowlights": [
                "Net take-rate compressed to 0.45% ($19k net revenue)",
                "Acute cash cliff: Only 2.8 months of runway ($205k cash remaining)",
                "Unexpected €40k BaFin compliance legal expense"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Existing syndicate participation in urgent $150k pro-rata bridge note", "actionee": "Managing Partner / Investment Committee"}
            ],
            "health_triage": "CRITICAL_CAPITAL_CLIFF",
            "lp_report_summary": "PayFlow Embedded is facing an acute capital cliff with 2.8 months of runway ($205k cash; $73k/mo burn) following take-rate compression and BaFin legal costs; urgent bridge financing under IC review."
        }
    },

    # 6. QuantStack - Enterprise DeepTech Developer Tool
    {
        "id": "portco_06_quantstack",
        "company_name": "QuantStack",
        "sector": "Developer Tools / AI Infrastructure",
        "split": "train",
        "input": (
            "QuantStack Monthly Update - November 2026\n"
            "Highlights: Surpassed 15,000 GitHub stars on our open-source vector engine. Closed 3 paid enterprise tier contracts ($180k ACV total), bringing our contracted ARR to $620,000 (+35% MoM). "
            "Monthly burn is steady at $65,000 against $51,000 MRR, so net cash drain was only $14,000 in October. "
            "Bank balance is healthy at $1,420,000 (well over 5 years of runway at current net burn rate). Headcount is 8 engineers.\n\n"
            "Challenges: AWS compute costs spiked unexpectedly by $8,000 due to unoptimized evaluation clusters.\n"
            "Asks: Warm intro to Head of Platform Engineering at Datadog or Snowflake."
        ),
        "output": {
            "company_name": "QuantStack",
            "period": "November 2026",
            "financial_metrics": {
                "arr": {"value": 620000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 51000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 65000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 14000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 1420000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 101.4, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": [
                "Contracted ARR grew +35% MoM to $620,000 across 3 new enterprise contracts",
                "Open-source community surpassed 15,000 GitHub stars",
                "Extremely low net cash drain ($14k/mo) with $1.42M in cash reserves"
            ],
            "lowlights": [
                "AWS infrastructure costs spiked by $8,000 due to unoptimized cluster usage"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Warm intro to Head of Platform Engineering at Datadog or Snowflake", "actionee": "Enterprise Software Partner"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "QuantStack demonstrated breakout performance, reaching $620k ARR (+35% MoM) on near-break-even operations ($14k net burn) with $1.42M in cash and 15k GitHub stars."
        }
    },

    # 7. Aerion Propulsion - Aerospace Hardware Capital Grant Misclassification
    {
        "id": "portco_07_aerion",
        "company_name": "Aerion Propulsion",
        "sector": "Aerospace / DeepTech",
        "split": "train",
        "input": (
            "Aerion Propulsion Q3 Board Memo\n"
            "Team: Hot-fire test #4 of our electric ion thruster was 100% successful at DLR Lampoldshausen! "
            "Financials: Cash in bank is €540,000. Our burn rate is €120,000 per month gross, and we have zero commercial revenue (pre-revenue stage). "
            "Founder estimate: We have 9 months of runway because the German Aerospace Center verbally confirmed a €400k research tranche for next spring. "
            "We are preparing our Series A pitch for €4M.\n\n"
            "Lowlights: Vacuum chamber rental rates doubled this quarter. Lost candidate for Lead Systems Engineer to Airbus.\n"
            "Asks: Need European deeptech Series A co-lead recommendations."
        ),
        "output": {
            "company_name": "Aerion Propulsion",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 0, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 0, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 120000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": 120000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 540000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 4.5, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "UNCOMMITTED_GRANT_IN_RUNWAY",
                    "reported_runway": "9.0 months (relies on uncontracted €400k DLR tranche)",
                    "calculated_hard_runway": "4.5 months (€540k cash / €120k burn)",
                    "variance_months": 4.5,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Successful 100% completion of electric ion thruster hot-fire test at DLR Lampoldshausen",
                "Technical milestone validated for Series A narrative"
            ],
            "lowlights": [
                "Hard runway sits at 4.5 months against founder-reported 9.0 months",
                "Vacuum chamber test costs doubled",
                "Key talent recruitment loss: Lead Systems Engineer candidate chose Airbus"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "European deeptech Series A co-lead investor recommendations for €4M round", "actionee": "General Partner / DeepTech Lead"}
            ],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "Aerion Propulsion achieved a critical thruster test milestone at DLR, but hard cash runway is 4.5 months (€540k balance at €120k/mo burn), requiring immediate Series A syndicate formation."
        }
    },

    # 8. Lumina Health - Missing Revenue & Unspecified Currency
    {
        "id": "portco_08_lumina",
        "company_name": "Lumina Health",
        "sector": "Digital Health / B2B2C",
        "split": "train",
        "input": (
            "Lumina Health Investor Email - November 2026\n"
            "Hi guys, quick update on Lumina. We onboarded 4 new corporate wellness clients covering 1,200 employees. "
            "Our net burn was 45,000 this month and we have 610,000 in the bank, giving us about 13.5 months of runway. "
            "Clinical trial enrollment reached 85% of our target patient cohort.\n\n"
            "Bottlenecks: GDPR audit for German health insurance integration took 2 months longer than anticipated.\n"
            "Asks: Need introductions to HR benefits leaders at DAX companies."
        ),
        "output": {
            "company_name": "Lumina Health",
            "period": "November 2026",
            "financial_metrics": {
                "arr": {"value": None, "currency": None, "is_missing": True},
                "mrr": {"value": None, "currency": None, "is_missing": True},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 45000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 610000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 13.6, "is_missing": False}
            },
            "missing_data_flags": [
                {"metric": "arr", "severity": "HIGH", "action_required": "ARR not disclosed for 4 corporate wellness contracts"},
                {"metric": "currency", "severity": "MEDIUM", "action_required": "Currency unspecified in email text; inferred as EUR based on German market operations"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Onboarded 4 new enterprise wellness clients (1,200 covered employees)",
                "Clinical trial enrollment reached 85% of target cohort",
                "Comfortable runway buffer (13.6 months on 610k cash balance)"
            ],
            "lowlights": [
                "German health insurance GDPR integration delayed by 2 months",
                "Omission of ARR/MRR revenue figures in monthly update"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Introductions to HR benefits directors at German DAX companies", "actionee": "Enterprise Corporate Network"}
            ],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "Lumina Health expanded enterprise footprint to 1,200 employees and reached 85% clinical trial enrollment with 13.6 months of runway (€610k cash; €45k burn), with follow-up initiated on missing contract revenue."
        }
    },

    # 9. CarbonLedger - B2B Carbon Accounting Breakout Growth
    {
        "id": "portco_09_carbonledger",
        "company_name": "CarbonLedger",
        "sector": "SaaS / ESG Compliance",
        "split": "train",
        "input": (
            "CarbonLedger Q3 2026 Performance Update\n"
            "Fellow Shareholders,\n"
            "Q3 was our breakout quarter driven by mandatory EU CSRD compliance requirements. "
            "ARR grew from €850k in Q2 to €1,420,000 at the end of October (+67% growth). "
            "Gross burn is €105,000/month while monthly recurring revenue reached €118,000, making us net cash-flow positive by +€13,000 last month! "
            "Cash in bank stands at €2,100,000. Runway is infinite at current profitability.\n\n"
            "Challenges: Customer onboarding pipeline is saturated; implementation waitlist is currently 6 weeks due to lack of solutions architects.\n"
            "Asks: Urgent need to hire 3 bilingual (DE/EN) Enterprise Solutions Architects in Frankfurt or Berlin."
        ),
        "output": {
            "company_name": "CarbonLedger",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 1420000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 118000, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 105000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": -13000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 2100000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 999.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": [
                "Breakout ARR growth of +67% QoQ to €1.42M driven by EU CSRD demand",
                "Achieved net cash-flow profitability (+€13k/month)",
                "Robust balance sheet with €2.1M in cash reserves"
            ],
            "lowlights": [
                "Implementation capacity bottleneck: 6-week onboarding waitlist due to architect shortage"
            ],
            "founder_asks": [
                {"category": "TALENT", "description": "Hire 3 bilingual (DE/EN) Enterprise Solutions Architects in Frankfurt/Berlin", "actionee": "Talent Partner"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "CarbonLedger achieved cash-flow profitability (+€13k/mo) as ARR surged +67% to €1.42M on EU regulatory tailwinds, with €2.1M in cash; fund focus is unblocking the 6-week onboarding backlog."
        }
    },

    # 10. DataMorph - High Churn & Lengthening Runway Cliff
    {
        "id": "portco_10_datamorph",
        "company_name": "DataMorph",
        "sector": "Enterprise Data / ETL",
        "split": "train",
        "input": (
            "DataMorph Monthly Shareholder Update - October 2026\n"
            "Hi all,\n"
            "Update on DataMorph: Revenue contracted slightly this month to $42,000 MRR ($504,000 ARR) due to customer churn from 2 mid-market accounts. "
            "Gross spending was $118,000, leaving net burn at $76,000. Cash balance is $310,000 in Silicon Valley Bank. "
            "We have around 4.0 months of runway remaining. We are cutting marketing spend by $15k next month to preserve cash.\n\n"
            "Lowlights: Net revenue retention dropped to 88%. Churn was driven by customer budget freezes.\n"
            "Asks: Need introductions to restructuring consultants or advice on managing down OPEX."
        ),
        "output": {
            "company_name": "DataMorph",
            "period": "October 2026",
            "financial_metrics": {
                "arr": {"value": 504000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 42000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 118000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 76000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 310000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 4.1, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "SHORT_RUNWAY_AND_REVENUE_CONTRACTION",
                    "reported_runway": "4.0 months",
                    "calculated_hard_runway": "4.1 months ($310k cash / $76k burn)",
                    "variance_months": 0.1,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Proactive OPEX reduction initiated ($15k marketing cut)"
            ],
            "lowlights": [
                "Revenue contracted to $42k MRR ($504k ARR) with NRR falling to 88%",
                "Hard runway constrained to 4.1 months ($310k cash remaining)",
                "Customer churn triggered by mid-market budget cancellations"
            ],
            "founder_asks": [
                {"category": "ADVISORY", "description": "Introductions to restructuring consultants and OPEX reduction guidance", "actionee": "Portfolio Operations Team"}
            ],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "DataMorph faces headwinds as ARR contracted to $504k (NRR 88%) with runway narrowing to 4.1 months ($310k cash; $76k/mo burn); fund operations team deployed to implement OPEX rationalization."
        }
    },

    # 11. HyperSync - Pre-Revenue DeepTech Missing Burn Rate
    {
        "id": "portco_11_hypersync",
        "company_name": "HyperSync Quantum",
        "sector": "Quantum Computing / DeepTech",
        "split": "train",
        "input": (
            "HyperSync Quantum - Q3 Investor Note\n"
            "Dear Investors,\n"
            "We have completed phase 1 cryogenic testing of our 16-qubit silicon control module with 99.4% 2-qubit gate fidelity. "
            "Our cash balance as of Sept 30 is €1,240,000. Team size remains 9 FTEs (7 PhD researchers). "
            "Currently pre-revenue, but our grant proposal with the European Quantum Flagship (€1.2M consortium share) passed the first technical evaluation stage.\n\n"
            "Lowlights: Cryo-fridge maintenance downtime delayed phase 2 testing by 3 weeks.\n"
            "Asks: Need intros to quantum algorithm teams at BMW or Airbus for benchmark co-development."
        ),
        "output": {
            "company_name": "HyperSync Quantum",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 0, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 0, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": 1240000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "HIGH", "action_required": "Founder omitted monthly cash burn rate"},
                {"metric": "runway_months", "severity": "HIGH", "action_required": "Cannot compute runway without burn rate figure"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Achieved 99.4% 2-qubit gate fidelity on 16-qubit cryogenic silicon module",
                "European Quantum Flagship grant proposal passed stage 1 evaluation",
                "Strong balance sheet with €1.24M in cash reserves"
            ],
            "lowlights": [
                "Cryogenic dilution refrigerator maintenance caused 3-week test delay",
                "Burn rate missing from quarterly update"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Intros to industrial quantum teams at BMW or Airbus for co-development", "actionee": "DeepTech Venture Partner"}
            ],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "HyperSync Quantum validated 99.4% 2-qubit gate fidelity with €1.24M in cash and advanced in EU Flagship grant evaluation; burn rate audit request sent to determine runway."
        }
    },

    # 12. AgriDrone Systems - High Inventory Capital Tie-Up
    {
        "id": "portco_12_agridrone",
        "company_name": "AgriDrone Systems",
        "sector": "AgriTech / Drone Robotics",
        "split": "train",
        "input": (
            "AgriDrone Monthly Update - Oct 2026\n"
            "Hey all, closed our autumn spraying season covering 35,000 hectares across France and Germany. "
            "Contracted ARR is €780,000 (+14% QoQ). Monthly gross burn was €85,000 and net burn was €48,000. "
            "We have €410,000 cash in the bank, giving us about 8.5 months of runway. "
            "However, we had to pre-purchase €120,000 in lithium batteries and carbon fiber airframes for spring production, which hit our liquid cash.\n\n"
            "Lowlights: Working capital squeezed by supply chain component pre-orders.\n"
            "Asks: Need an intro to an asset-backed working capital lender or equipment leasing partner."
        ),
        "output": {
            "company_name": "AgriDrone Systems",
            "period": "October 2026",
            "financial_metrics": {
                "arr": {"value": 780000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 65000, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 85000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": 48000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 410000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 8.5, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": [
                "Covered 35,000 agricultural hectares across France & Germany",
                "Contracted ARR expanded +14% QoQ to €780,000",
                "8.5 months of operational runway"
            ],
            "lowlights": [
                "Working capital compressed by €120k inventory pre-purchase of batteries and airframes"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Asset-backed working capital lender or equipment leasing partner", "actionee": "Credit & Debt Financing Partner"}
            ],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "AgriDrone reached €780k ARR (+14% QoQ) across 35k hectares with 8.5 months of runway (€410k cash; €48k/mo burn); working capital solutions actively explored for seasonal inventory financing."
        }
    },

    # 13. Securitas Cloud - Missing Cash and Runway in Fast Growing Company
    {
        "id": "portco_13_securitas",
        "company_name": "Securitas Cloud",
        "sector": "Enterprise Security / SaaS",
        "split": "train",
        "input": (
            "Securitas Cloud Q3 Investor Report:\n"
            "Hi team,\n"
            "Record quarter! ARR reached $3,100,000, up from $2,400,000 last quarter (+29% growth). "
            "Gross spending was $180,000/month while monthly revenue was $258,000, generating positive net operating cash flow of $78,000/mo. "
            "We signed enterprise multi-year contracts with SAP and Siemens.\n\n"
            "Lowlights: High sales commission payouts delayed our target cash additions.\n"
            "Asks: Looking to hire an experienced VP of Customer Success with enterprise security background."
        ),
        "output": {
            "company_name": "Securitas Cloud",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 3100000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 258000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 180000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": -78000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": 999.0, "is_missing": False}
            },
            "missing_data_flags": [
                {"metric": "cash_in_bank", "severity": "MEDIUM", "action_required": "Exact bank cash balance omitted despite cash-flow positive operations"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "ARR accelerated +29% QoQ to $3.1M with enterprise wins at SAP and Siemens",
                "Strong cash-flow positive generation (+$78k/month net)",
                "Self-sustaining operational runway"
            ],
            "lowlights": [
                "High enterprise commission outlays impacted liquid cash additions",
                "Absolute cash reserve figure omitted from update"
            ],
            "founder_asks": [
                {"category": "TALENT", "description": "Hire experienced VP of Customer Success with enterprise security domain background", "actionee": "Talent Network"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "Securitas Cloud achieved strong cash-flow positivity (+$78k/mo) as ARR reached $3.1M (+29% QoQ) on major Tier-1 enterprise logos; outstanding cash balance verification requested."
        }
    },

    # 14. OmniRoute - Logistics SaaS Churn and Low Burn
    {
        "id": "portco_14_omniroute",
        "company_name": "OmniRoute AI",
        "sector": "Logistics Tech / SaaS",
        "split": "train",
        "input": (
            "OmniRoute Q3 Shareholder Update\n"
            "Q3 summary: ARR stands at €920,000 (flat vs Q2 €915,000). Gross spend was €75,000/mo, revenue was €76,000/mo, operating at essentially zero net burn (€1,000 net burn). "
            "Bank balance is €890,000, providing over 30 months of runway. "
            "We launched our automated customs documentation module in beta with 8 freight forwarders.\n\n"
            "Lowlights: Growth stalled due to European freight volume slowdown. Sales pipeline took longer to convert.\n"
            "Asks: Need connections to mid-tier 3PL logistics operators in the Benelux region."
        ),
        "output": {
            "company_name": "OmniRoute AI",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 920000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 76000, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 75000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": 1000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 890000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 890.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": [
                "Highly resilient financial profile with near-zero net burn (€1k/mo) and €890k cash",
                "Launched automated customs documentation module with 8 beta customers"
            ],
            "lowlights": [
                "Top-line ARR growth stalled flat at €920k due to European freight slowdown",
                "Sales conversion velocity decelerated"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Introductions to mid-tier 3PL logistics operators in Benelux", "actionee": "Logistics & Supply Chain Network"}
            ],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "OmniRoute operated at break-even (€1k/mo burn) with €890k cash reserves and launched its customs module, while top-line ARR remained flat at €920k amid macro freight headwinds."
        }
    },

    # 15. SynthBio Diagnostics - Severe Missing Metrics
    {
        "id": "portco_15_synthbio",
        "company_name": "SynthBio Diagnostics",
        "sector": "BioTech / Synthetic Biology",
        "split": "train",
        "input": (
            "SynthBio Investor Letter - Fall 2026\n"
            "Hi investors, our CRISPR-based lateral flow prototype demonstrated 98.7% specificity in preliminary bench tests. "
            "We are preparing our patent filing with the European Patent Office. We have €720,000 cash remaining. "
            "Dr. Aris Thorne joined as our Chief Scientific Officer from Oxford.\n\n"
            "Challenges: Reagent supplier contamination required discarding two experimental batches ($25k loss).\n"
            "Asks: Need European patent attorneys with synthetic biology diagnostics expertise."
        ),
        "output": {
            "company_name": "SynthBio Diagnostics",
            "period": "Fall 2026",
            "financial_metrics": {
                "arr": {"value": None, "currency": None, "is_missing": True},
                "mrr": {"value": None, "currency": None, "is_missing": True},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": 720000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "CRITICAL", "action_required": "Monthly burn rate omitted from update"},
                {"metric": "runway_months", "severity": "CRITICAL", "action_required": "Cannot compute runway without burn rate figure"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "CRISPR diagnostic prototype achieved 98.7% analytical specificity in bench tests",
                "Appointed Dr. Aris Thorne (Oxford) as Chief Scientific Officer",
                "€720k cash on balance sheet"
            ],
            "lowlights": [
                "Reagent supplier contamination caused $25k experimental loss",
                "Burn rate and runway completely absent from investor letter"
            ],
            "founder_asks": [
                {"category": "LEGAL", "description": "European patent attorneys with synthetic biology diagnostics expertise", "actionee": "IP & Legal Advisory Partner"}
            ],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "SynthBio Diagnostics validated 98.7% CRISPR specificity and hired an Oxford CSO with €720k cash, but omitted operational burn and runway metrics, triggering a formal audit request."
        }
    },

    # 16. CloudScale Dev - Missing Burn & Rapid Expansion
    {
        "id": "portco_16_cloudscale",
        "company_name": "CloudScale Dev",
        "sector": "Cloud Infrastructure / DevOps",
        "split": "train",
        "input": (
            "CloudScale Monthly Update - November 2026\n"
            "Team: ARR passed $2,200,000 this month, up from $1,800,000 in August (+22% growth). "
            "Cash in bank is $1,150,000. Customer count reached 140 paying engineering organizations. "
            "We opened a new engineering hub in Lisbon and hired 4 infrastructure developers.\n\n"
            "Lowlights: Kubernetes migration caused 40 minutes of customer dashboard downtime last Tuesday (incident post-mortem sent to customers).\n"
            "Asks: Recommendations for a Head of People / HR Director to scale our European remote team."
        ),
        "output": {
            "company_name": "CloudScale Dev",
            "period": "November 2026",
            "financial_metrics": {
                "arr": {"value": 2200000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 183333, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": 1150000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "HIGH", "action_required": "Burn rate omitted following Lisbon engineering hub expansion"},
                {"metric": "runway_months", "severity": "HIGH", "action_required": "Runway duration unknown due to missing burn"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "ARR accelerated to $2.2M (+22% growth) across 140 customer organizations",
                "Opened engineering hub in Lisbon with 4 new infrastructure hires",
                "$1.15M cash on balance sheet"
            ],
            "lowlights": [
                "Kubernetes migration caused 40-minute customer dashboard downtime outage",
                "Burn rate not reported following headcount expansion"
            ],
            "founder_asks": [
                {"category": "TALENT", "description": "Recommendations for Head of People / HR Director for European scaling", "actionee": "Talent Partner"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "CloudScale scaled ARR to $2.2M (+22%) with $1.15M cash while expanding engineering into Lisbon, with follow-up initiated to audit post-expansion monthly burn rate."
        }
    },

    # 17. DeepSensing - Disguised Bridge Request & Capital Cliff
    {
        "id": "portco_17_deepsensing",
        "company_name": "DeepSensing Optics",
        "sector": "Photonics / Sensors",
        "split": "train",
        "input": (
            "DeepSensing Optics - Q3 Shareholder Memo\n"
            "Dear Investors,\n"
            "Optical sensor calibration tests completed successfully with Bosch. "
            "Financial position: Current cash is €180,000. Our monthly gross burn is €65,000 and net burn is €58,000. "
            "Founder note: We have approximately 6 months of runway if we factor in our applied Bavarian state loan (€150k). "
            "Without the loan, cash runs out in late December. We urgently need a €200k convertible note to reach series A terms.\n\n"
            "Setbacks: Cleanroom facility lease renewal was denied, requiring relocation by February.\n"
            "Asks: Syndicate participation in emergency €200k convertible note within 14 days."
        ),
        "output": {
            "company_name": "DeepSensing Optics",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 84000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 7000, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 65000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": 58000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 180000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 3.1, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "FOUNDER_RUNWAY_SPIN",
                    "reported_runway": "6.0 months (includes unapproved Bavarian state loan)",
                    "calculated_hard_runway": "3.1 months (€180k cash / €58k burn)",
                    "variance_months": 2.9,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Successful optical sensor calibration benchmark with Bosch"
            ],
            "lowlights": [
                "Severe capital cliff: Only 3.1 months of hard runway (€180k cash vs €58k/mo burn)",
                "Cleanroom facility lease denied, forcing emergency relocation by February",
                "Founder runway spin masking December cash insolvency"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Urgent syndicate participation in €200k emergency convertible note within 14 days", "actionee": "Managing Partner / Investment Committee"}
            ],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "DeepSensing Optics reached calibration milestone with Bosch but faces imminent insolvency with 3.1 months of hard runway (€180k cash; €58k burn) and lease termination; €200k emergency bridge requested."
        }
    },

    # 18. AutoFleet Electric - Strong Growth & Fleet Financing Ask
    {
        "id": "portco_18_autofleet",
        "company_name": "AutoFleet Electric",
        "sector": "Mobility Tech / EV Fleet",
        "split": "train",
        "input": (
            "AutoFleet Monthly Update - October 2026\n"
            "Hi investors, we expanded our commercial EV subscription fleet to 380 active vans across Germany. "
            "ARR reached €3,400,000, up from €2,900,000 last quarter (+17% QoQ). "
            "Gross spending was €240,000/mo, revenue was €283,000/mo, generating net operating profit of €43,000/mo. "
            "Cash reserves are €1,650,000. Runway is self-sustaining.\n\n"
            "Lowlights: Delivery delays on 50 Mercedes e-Sprinter vans delayed Q4 fleet expansion by 45 days.\n"
            "Asks: Seeking intro to specialized asset-backed debt funds for a €10M non-dilutive vehicle SPV facility."
        ),
        "output": {
            "company_name": "AutoFleet Electric",
            "period": "October 2026",
            "financial_metrics": {
                "arr": {"value": 3400000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 283333, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 240000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": -43000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 1650000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 999.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": [
                "Expanded active commercial EV fleet to 380 vehicles",
                "ARR scaled to €3.4M (+17% QoQ) with €43k/month operating profitability",
                "Robust liquidity balance of €1.65M in cash"
            ],
            "lowlights": [
                "Mercedes OEM delivery delays on 50 e-Sprinters deferred Q4 expansion by 45 days"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Introductions to asset-backed debt funds for €10M vehicle SPV credit facility", "actionee": "Credit & Debt Partner"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "AutoFleet Electric scaled to €3.4M ARR (+17% QoQ) with €43k/mo operating profit and €1.65M cash; syndicate supporting €10M non-dilutive asset-backed debt facility for fleet expansion."
        }
    },

    # 19. FinShield RegTech - Missing Cash & Lengthening Sales
    {
        "id": "portco_19_finshield",
        "company_name": "FinShield RegTech",
        "sector": "FinTech / Compliance",
        "split": "train",
        "input": (
            "FinShield RegTech Q3 Update\n"
            "Hello investors, we added 2 Tier-2 private banking clients in Zurich for our AML transaction monitoring module. "
            "ARR sits at $880,000 (up from $790,000 last quarter). Net burn was $52,000 last month on gross expenses of $125,000. "
            "Team size is 12 FTEs.\n\n"
            "Headwinds: Swiss banking security review cycles now average 7 months, slowing down deal closing.\n"
            "Asks: Intros to Chief Compliance Officers at private banks in Frankfurt or Luxembourg."
        ),
        "output": {
            "company_name": "FinShield RegTech",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 880000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 73333, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 125000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 52000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Cash balance omitted from update"},
                {"metric": "runway_months", "severity": "HIGH", "action_required": "Runway cannot be determined without cash in bank"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Signed 2 Zurich private banking clients for AML transaction monitoring",
                "ARR grew to $880k (+11.4% QoQ)"
            ],
            "lowlights": [
                "Swiss private banking security review cycles extended to 7 months",
                "Cash balance and runway omitted from report"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Intros to Chief Compliance Officers at private banks in Frankfurt or Luxembourg", "actionee": "FinTech Partner Network"}
            ],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "FinShield RegTech expanded ARR to $880k (+11.4%) with 2 new Swiss private bank logos, but enterprise procurement cycles lengthened to 7 months and cash balance was omitted."
        }
    },

    # 20. NeuroSense AI - Severe Runway Cliff (2.3 Months)
    {
        "id": "portco_20_neurosense",
        "company_name": "NeuroSense AI",
        "sector": "AI / NeuroTechnology",
        "split": "train",
        "input": (
            "NeuroSense Shareholder Emergency Memo - Nov 2026\n"
            "Confidential to Investors:\n"
            "We have $115,000 cash remaining in our account. Monthly gross burn is $62,000 and revenue is $12,000, meaning net burn is $50,000/month. "
            "Our actual cash runway is approximately 2.3 months (cash out in mid-January 2027). "
            "Lead VC term sheet for $2M Series A was abruptly pulled last week due to macro valuation realignment.\n\n"
            "Lowlights: Lead term sheet rescinded; acute insolvency risk within 70 days.\n"
            "Asks: Need emergency $150k bridge note from existing syndicate by Friday to make December payroll."
        ),
        "output": {
            "company_name": "NeuroSense AI",
            "period": "November 2026",
            "financial_metrics": {
                "arr": {"value": 144000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 12000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 62000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 50000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 115000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 2.3, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "IMMINENT_PAYROLL_INSOLVENCY",
                    "reported_runway": "2.3 months",
                    "calculated_hard_runway": "2.3 months ($115k cash / $50k burn)",
                    "variance_months": 0.0,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Full fiduciary disclosure of acute runway position"
            ],
            "lowlights": [
                "$2M Series A lead term sheet rescinded due to market conditions",
                "Extreme insolvency risk with 2.3 months of cash remaining ($115k balance)",
                "December payroll at risk without immediate emergency capital injection"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Emergency $150k bridge note from existing syndicate by Friday for payroll continuity", "actionee": "Investment Committee / Managing Partners"}
            ],
            "health_triage": "CRITICAL_CAPITAL_CLIFF",
            "lp_report_summary": "NeuroSense AI faces an acute cash emergency with 2.3 months of runway ($115k cash; $50k burn) after a lead Series A term sheet was rescinded; urgent $150k bridge note under emergency IC consideration."
        }
    },

    # 21. TerraBattery - Hardware Capital Intensive & Spin
    {
        "id": "portco_21_terrabattery",
        "company_name": "TerraBattery",
        "sector": "CleanTech / Battery Storage",
        "split": "train",
        "input": (
            "TerraBattery Monthly Update - October 2026\n"
            "Hi team! We achieved 800 charge cycles at 92% retention on our sodium-ion prototype cell! "
            "Finances: Cash balance is €480,000. Our monthly burn is €110,000 gross with €10,000 pilot revenue (net burn €100,000). "
            "Runway estimate from management: 8 months if our Horizon Europe innovation grant (€350k) is disbursed in December. "
            "Commercial trial with a German grid operator signed for Q1 2027.\n\n"
            "Setbacks: Anode raw material supply from France had a 5-week quality defect hold.\n"
            "Asks: Introductions to German cleantech venture debt lenders."
        ),
        "output": {
            "company_name": "TerraBattery",
            "period": "October 2026",
            "financial_metrics": {
                "arr": {"value": 120000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 10000, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 110000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": 100000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 480000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 4.8, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "FOUNDER_RUNWAY_SPIN",
                    "reported_runway": "8.0 months (counts unverified €350k EU grant)",
                    "calculated_hard_runway": "4.8 months (€480k cash / €100k burn)",
                    "variance_months": 3.2,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Achieved 800 charge cycles at 92% retention on sodium-ion cell prototype",
                "Secured commercial utility trial for Q1 2027"
            ],
            "lowlights": [
                "Hard runway sits at 4.8 months vs 8.0 months reported by management",
                "French anode raw material quality delay of 5 weeks"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Introductions to German cleantech venture debt lenders", "actionee": "Debt Financing Team"}
            ],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "TerraBattery validated 800 cycles on sodium-ion prototype, but hard runway is 4.8 months (€480k cash at €100k/mo burn vs 8-mo founder projection); venture debt options under review."
        }
    },

    # 22. VertexPay - Missing Burn with High ARR
    {
        "id": "portco_22_vertexpay",
        "company_name": "VertexPay B2B",
        "sector": "FinTech / Cross-Border",
        "split": "train",
        "input": (
            "VertexPay Q3 Shareholder Memo\n"
            "Dear Partners,\n"
            "Cross-border payment volume reached $28M for the quarter (+40% QoQ). "
            "ARR closed at $1,800,000 with a blended take-rate of 0.65%. "
            "Our cash balance at Barclays is $1,350,000. Team size expanded to 18 people across London and Berlin. "
            "We received our UK FCA EMI license extension.\n\n"
            "Lowlights: Foreign exchange margin volatility reduced gross profit by $22k in September.\n"
            "Asks: Recruiting a Chief Compliance Officer with cross-border payments expertise."
        ),
        "output": {
            "company_name": "VertexPay B2B",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 1800000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 150000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": 1350000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "HIGH", "action_required": "Monthly burn rate omitted after headcount expansion to 18 FTEs"},
                {"metric": "runway_months", "severity": "HIGH", "action_required": "Cannot compute runway without monthly burn"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Cross-border volume reached $28M (+40% QoQ) scaling ARR to $1.8M",
                "Secured UK FCA EMI license extension",
                "Strong liquidity buffer of $1.35M in cash"
            ],
            "lowlights": [
                "FX margin volatility reduced September gross profit by $22,000",
                "Burn rate and runway omitted from quarterly update"
            ],
            "founder_asks": [
                {"category": "TALENT", "description": "Recruiting Chief Compliance Officer with cross-border payments background", "actionee": "Talent Network"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "VertexPay accelerated ARR to $1.8M on $28M quarterly cross-border volume and secured FCA EMI licensing with $1.35M in cash; burn rate audit request sent to verify runway."
        }
    },

    # =========================================================================
    # HELD-OUT TEST SPLIT (6 Strict Evaluation Benchmarks for Hackathon 40%)
    # =========================================================================

    # 23. Test Benchmark 1: Missing Burn, Severe Omission
    {
        "id": "portco_test_01_spectraml",
        "company_name": "SpectraML",
        "sector": "AI / ML Observability",
        "split": "test",
        "input": (
            "SpectraML Investor Update - October 2026\n"
            "Hey everyone! Huge product milestone: We released our multi-modal LLM tracing tool and signed 5 enterprise pilots (including Stripe and Klarna). "
            "ARR is at $740,000. Cash in bank is $580,000. We hired 2 senior engineers from Datadog.\n\n"
            "Challenges: Pilot conversion to annual paid contracts is taking 90 days instead of 30.\n"
            "Asks: Need enterprise sales coach for our engineering founders."
        ),
        "output": {
            "company_name": "SpectraML",
            "period": "October 2026",
            "financial_metrics": {
                "arr": {"value": 740000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 61666, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": 580000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "CRITICAL", "action_required": "Founder omitted monthly burn rate entirely"},
                {"metric": "runway_months", "severity": "CRITICAL", "action_required": "Cannot compute runway without burn rate"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Released multi-modal LLM tracing tool with pilots at Stripe and Klarna",
                "ARR reached $740,000",
                "Hired 2 senior engineers from Datadog"
            ],
            "lowlights": [
                "Enterprise pilot conversion cycles extended from 30 to 90 days",
                "Burn rate and runway omitted from report"
            ],
            "founder_asks": [
                {"category": "ADVISORY", "description": "Enterprise sales coaching for technical founders", "actionee": "GTM Advisory Partner"}
            ],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "SpectraML reached $740k ARR with Tier-1 pilots at Stripe and Klarna on $580k cash, but pilot conversion slowed to 90 days and burn rate was omitted from the update."
        }
    },

    # 24. Test Benchmark 2: Flagrant Founder Runway Spin
    {
        "id": "portco_test_02_voltagrid",
        "company_name": "VoltaGrid",
        "sector": "ClimateTech / Hardware",
        "split": "test",
        "input": (
            "VoltaGrid Shareholder Note - November 2026\n"
            "Hi all, we installed 4 microgrid battery units in Brandenburg. "
            "Financial overview: Cash in our Commerzbank account is €290,000. Our gross burn was €85,000 with €10,000 revenue (€75,000 net burn). "
            "We feel confident with ~8 months of runway because we expect an uncommitted €300k regional development grant to arrive early next year. "
            "Series A discussions underway.\n\n"
            "Lowlights: Battery inverter certifications took 2 months longer than anticipated.\n"
            "Asks: Intros to lead European climate funds for a €3M Series A."
        ),
        "output": {
            "company_name": "VoltaGrid",
            "period": "November 2026",
            "financial_metrics": {
                "arr": {"value": 120000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 10000, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": 85000, "currency": "EUR", "is_missing": False},
                "net_burn_monthly": {"value": 75000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 290000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 3.9, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "FOUNDER_RUNWAY_SPIN",
                    "reported_runway": "8.0 months (relies on uncontracted €300k regional grant)",
                    "calculated_hard_runway": "3.9 months (€290k cash / €75k net burn)",
                    "variance_months": 4.1,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Deployed 4 microgrid battery units in Brandenburg",
                "Commercial revenue started at €10k/month (€120k ARR)"
            ],
            "lowlights": [
                "Hard runway sits at only 3.9 months against founder-claimed 8.0 months",
                "Inverter regulatory certification delayed by 2 months"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Intros to lead European climate funds for €3M Series A", "actionee": "Climate Partner Network"}
            ],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "VoltaGrid deployed 4 microgrids in Brandenburg reaching €120k ARR, but hard runway is dangerously tight at 3.9 months (€290k cash; €75k burn vs 8-mo founder projection); Series A syndicate urgently needed."
        }
    },

    # 25. Test Benchmark 3: Tier 1 SaaS Outperformer
    {
        "id": "portco_test_03_zenithapi",
        "company_name": "ZenithAPI",
        "sector": "Developer Tools / FinTech",
        "split": "test",
        "input": (
            "ZenithAPI Q3 Shareholder Update:\n"
            "Dear Shareholders,\n"
            "Exceptional momentum in Q3. ARR hit $4,200,000, representing 84% year-over-year growth. "
            "Monthly recurring revenue is $350,000. Our monthly gross OPEX was $290,000, resulting in net positive cash flow of +$60,000 per month. "
            "Cash in bank increased to $3,800,000. We are fully default alive with infinite runway.\n\n"
            "Challenges: Datacenter expansion in Singapore faced 3-week transit delays on server racks.\n"
            "Asks: Looking to recruit a General Counsel with international cross-border fintech experience."
        ),
        "output": {
            "company_name": "ZenithAPI",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 4200000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 350000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 290000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": -60000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 3800000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 999.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": [
                "ARR reached $4.2M (+84% YoY) with $350k MRR",
                "Profitable cash generation of +$60k/month net",
                "Robust balance sheet of $3.8M cash reserves (default alive)"
            ],
            "lowlights": [
                "Singapore datacenter server rack delivery delayed by 3 weeks"
            ],
            "founder_asks": [
                {"category": "TALENT", "description": "Recruit General Counsel with international cross-border fintech experience", "actionee": "Talent Network"}
            ],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "ZenithAPI demonstrated standout performance, scaling to $4.2M ARR (+84% YoY) on positive net cash flow (+$60k/mo) with $3.8M in cash, self-funding global expansion."
        }
    },

    # 26. Test Benchmark 4: Missing Cash & Lengthened Churn
    {
        "id": "portco_test_04_cognisys",
        "company_name": "CogniSys Robotics",
        "sector": "Warehouse Automation / AI",
        "split": "test",
        "input": (
            "CogniSys Monthly Update - October 2026\n"
            "Update: We deployed our picking robot cell at a third DHL warehouse in Leipzig. "
            "ARR is €640,000 with monthly net burn around €60,000. Team headcount is 15 FTEs.\n\n"
            "Lowlights: A DHL software update caused our vision system to fault for 6 hours last Monday. Customer churn occurred with a smaller retailer in Munich (€40k ARR loss).\n"
            "Asks: Need introductions to automated warehouse leads at Otto Group or Zalando."
        ),
        "output": {
            "company_name": "CogniSys Robotics",
            "period": "October 2026",
            "financial_metrics": {
                "arr": {"value": 640000, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 53333, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 60000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Founder omitted cash balance from update"},
                {"metric": "runway_months", "severity": "HIGH", "action_required": "Runway cannot be determined without cash in bank"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Deployed third picking robot cell at DHL Leipzig facility",
                "ARR reached €640,000"
            ],
            "lowlights": [
                "Software fault caused 6-hour vision system outage at DHL",
                "Lost €40k ARR account from Munich retail customer churn",
                "Cash balance and runway omitted from report"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Introductions to automated warehouse leaders at Otto Group or Zalando", "actionee": "Enterprise Retail GTM Lead"}
            ],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "CogniSys Robotics deployed at a third DHL warehouse reaching €640k ARR despite €40k customer churn and €60k/mo net burn; cash balance verification requested to assess runway."
        }
    },

    # 27. Test Benchmark 5: Extreme Capital Emergency
    {
        "id": "portco_test_05_kryptovault",
        "company_name": "KryptoVault Custody",
        "sector": "FinTech / Digital Assets",
        "split": "test",
        "input": (
            "KryptoVault Emergency Update - November 2026\n"
            "Confidential to General Partners:\n"
            "We have $85,000 in cash remaining. Gross burn was $70,000 and revenue was $15,000, making net burn $55,000/month. "
            "Our runway is approximately 1.5 months (cash cliff in December). "
            "We need an immediate $100k bridge commitment by Tuesday or we will have to commence insolvency filings under German law.\n\n"
            "Lowlights: European MiCA regulatory audit costs exceeded budget by €50,000.\n"
            "Asks: Immediate emergency €100k bridge note from existing syndicate to bridge to acquisition talks."
        ),
        "output": {
            "company_name": "KryptoVault Custody",
            "period": "November 2026",
            "financial_metrics": {
                "arr": {"value": 180000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 15000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 70000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 55000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 85000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 1.5, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {
                    "issue": "IMMINENT_STATUTORY_INSOLVENCY",
                    "reported_runway": "1.5 months",
                    "calculated_hard_runway": "1.5 months ($85k cash / $55k burn)",
                    "variance_months": 0.0,
                    "severity": "CRITICAL_CAPITAL_CLIFF"
                }
            ],
            "highlights": [
                "Full fiduciary disclosure of acute cash position and M&A talks"
            ],
            "lowlights": [
                "Acute statutory insolvency risk with only 1.5 months of cash ($85k remaining)",
                "MiCA regulatory audit expenditures overran budget by €50,000"
            ],
            "founder_asks": [
                {"category": "CAPITAL", "description": "Immediate emergency €100k bridge note to support ongoing acquisition discussions", "actionee": "Managing Partners / IC"}
            ],
            "health_triage": "CRITICAL_CAPITAL_CLIFF",
            "lp_report_summary": "KryptoVault Custody is facing an acute capital cliff with 1.5 months of cash ($85k balance; $55k/mo burn) following MiCA regulatory expenses; emergency $100k bridge under review to bridge to acquisition."
        }
    },

    # 28. Test Benchmark 6: Pre-Revenue CleanTech Missing Burn
    {
        "id": "portco_test_06_hydroflux",
        "company_name": "HydroFlux Energy",
        "sector": "CleanTech / Hydrogen Electrolysis",
        "split": "test",
        "input": (
            "HydroFlux Energy - Q3 Shareholder Report\n"
            "Dear Investors,\n"
            "We assembled our 250 kW AEM electrolyzer prototype in our Dresden facility and demonstrated 78% electrical-to-hydrogen efficiency. "
            "Our cash balance as of October 31 is €1,600,000. Team size expanded to 12 engineers. "
            "Pre-revenue stage, but we signed a letter of intent with a regional German municipal utility for a 1 MW field demonstration in 2027.\n\n"
            "Lowlights: Membrane titanium coating supplier in Japan delayed delivery by 8 weeks.\n"
            "Asks: Need introductions to green hydrogen project developers in Northern Germany."
        ),
        "output": {
            "company_name": "HydroFlux Energy",
            "period": "Q3 2026",
            "financial_metrics": {
                "arr": {"value": 0, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 0, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": 1600000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "HIGH", "action_required": "Monthly burn rate omitted following Dresden facility expansion"},
                {"metric": "runway_months", "severity": "HIGH", "action_required": "Runway cannot be determined without monthly burn"}
            ],
            "audit_discrepancies": [],
            "highlights": [
                "Assembled 250 kW AEM electrolyzer prototype achieving 78% electrical efficiency",
                "Signed 1 MW municipal utility demonstration LOI for 2027",
                "Strong balance sheet of €1.6M in cash"
            ],
            "lowlights": [
                "Japanese titanium membrane supplier caused 8-week hardware delay",
                "Burn rate and runway omitted from quarterly update"
            ],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Introductions to green hydrogen project developers in Northern Germany", "actionee": "CleanTech Network Partner"}
            ],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "HydroFlux Energy validated 78% efficiency on 250kW hydrogen prototype and signed a 1MW municipal utility LOI with €1.6M cash; burn rate audit initiated following facility expansion."
        }
    },
    {   'id': 'portco_29_slack_1',
        'company_name': 'Unknown',
        'sector': 'Unknown',
        'split': 'train',
        'input': 'hey guys. rough month. we lost the big siemens deal. burn is up to 85k, arr sitting at 400k. we have '
                 'maybe 250k left in svb so runaway is getting tight. need a bridge soon.',
        'output': {   'company_name': None,
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 400000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 33333, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 85000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': 250000, 'currency': None, 'is_missing': False},
                                               'runway_months': {'value': 2.9, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'company_name',
                                                    'severity': 'HIGH',
                                                    'action_required': 'Identify company from sender profile'},
                                                {   'metric': 'currency',
                                                    'severity': 'MEDIUM',
                                                    'action_required': 'Assume USD or EUR based on context '
                                                                       '(Siemens/SVB)'}],
                      'audit_discrepancies': [],
                      'highlights': [],
                      'lowlights': ['Lost the big Siemens deal', 'Runway getting tight (2.9 months)'],
                      'founder_asks': [   {   'category': 'CAPITAL',
                                              'description': 'Need a bridge soon',
                                              'actionee': 'Investment Committee'}],
                      'health_triage': 'CRITICAL_CAPITAL_CLIFF',
                      'lp_report_summary': 'Company reported lost Siemens deal and tight runway (2.9 months based on '
                                           '250k cash and 85k burn) via informal channel; bridge requested.'}},
    {   'id': 'portco_30_slack_2',
        'company_name': 'Unknown',
        'sector': 'Unknown',
        'split': 'train',
        'input': 'quick update on numbers: 1.2m arr. hit 100k mrr finally! spend is flat. still have a year of runway.',
        'output': {   'company_name': None,
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 1200000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 100000, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': None,
                                                                       'currency': None,
                                                                       'is_missing': True},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': 12.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'net_burn_monthly',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Burn rate missing'},
                                                {   'metric': 'cash_in_bank',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Cash balance missing'}],
                      'audit_discrepancies': [   {   'issue': 'UNVERIFIABLE_RUNWAY',
                                                     'reported_runway': '12.0 months',
                                                     'calculated_hard_runway': None,
                                                     'variance_months': None,
                                                     'severity': 'HIGH'}],
                      'highlights': ['Hit 100k MRR (1.2m ARR)'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'NEEDS_MONITORING',
                      'lp_report_summary': 'Company hit $100k MRR milestone, claiming 12 months runway, but omitted '
                                           'cash and burn figures required for verification.'}},
    {   'id': 'portco_31_whatsapp_1',
        'company_name': 'Unknown',
        'sector': 'Unknown',
        'split': 'train',
        'input': 'Ozum, we just signed the NHS pilot! revenue is 0 but this is huge. team is scaling, we hired 3. no '
                 'cash concerns yet.',
        'output': {   'company_name': None,
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 0, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': None,
                                                                       'currency': None,
                                                                       'is_missing': True},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': None, 'is_missing': True}},
                      'missing_data_flags': [   {   'metric': 'net_burn_monthly',
                                                    'severity': 'HIGH',
                                                    'action_required': 'Missing burn rate following new hires'},
                                                {   'metric': 'cash_in_bank',
                                                    'severity': 'HIGH',
                                                    'action_required': 'Missing cash balance'}],
                      'audit_discrepancies': [],
                      'highlights': ['Signed NHS pilot', 'Hired 3 new team members'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'EFFICIENT_GROWTH',
                      'lp_report_summary': 'Pre-revenue company signed NHS pilot and expanded team by 3; requested '
                                           'cash balance to confirm runway status.'}},
    {   'id': 'portco_32_slack_3',
        'company_name': 'Unknown',
        'sector': 'Unknown',
        'split': 'train',
        'input': "update: 50k MRR. burn 20k. we're good.",
        'output': {   'company_name': None,
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 600000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 50000, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 20000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': None, 'is_missing': True}},
                      'missing_data_flags': [   {   'metric': 'cash_in_bank',
                                                    'severity': 'HIGH',
                                                    'action_required': 'Missing cash balance'}],
                      'audit_discrepancies': [],
                      'highlights': ['Reached 50k MRR'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'EFFICIENT_GROWTH',
                      'lp_report_summary': 'Company reached 50k MRR with 20k burn; cash balance omitted in short '
                                           'update.'}},
    {   'id': 'portco_33_whatsapp_2',
        'company_name': 'Unknown',
        'sector': 'Unknown',
        'split': 'train',
        'input': 'hey can you intro me to the stripe PM? Also we are down to 100k cash and burn is 40k. Need to close '
                 'this seed extension ASAP',
        'output': {   'company_name': None,
                      'period': None,
                      'financial_metrics': {   'arr': {'value': None, 'currency': None, 'is_missing': True},
                                               'mrr': {'value': None, 'currency': None, 'is_missing': True},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 40000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': 100000, 'currency': None, 'is_missing': False},
                                               'runway_months': {'value': 2.5, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'arr',
                                                    'severity': 'MEDIUM',
                                                    'action_required': 'Revenue not reported'}],
                      'audit_discrepancies': [],
                      'highlights': [],
                      'lowlights': ['Critical runway remaining (2.5 months)'],
                      'founder_asks': [   {   'category': 'INTRODUCTIONS',
                                              'description': 'Intro to Stripe PM',
                                              'actionee': 'Partner Network'},
                                          {   'category': 'CAPITAL',
                                              'description': 'Need to close seed extension ASAP',
                                              'actionee': 'Investment Team'}],
                      'health_triage': 'CRITICAL_CAPITAL_CLIFF',
                      'lp_report_summary': 'Company facing urgent capital cliff (2.5 months runway on 100k cash / 40k '
                                           'burn) while actively raising seed extension.'}},
    {   'id': 'portco_34_spin_1',
        'company_name': 'Horizon Data',
        'sector': 'SaaS',
        'split': 'train',
        'input': 'Horizon Data Q4 Update:\n'
                 'Incredible quarter. ARR is $2.4M! We are hiring rapidly to meet demand, adding 10 new engineers. '
                 'Gross spend is high but manageable. We estimate we have 24 months of runway easily because of our '
                 'strong pipeline.',
        'output': {   'company_name': 'Horizon Data',
                      'period': 'Q4',
                      'financial_metrics': {   'arr': {'value': 2400000, 'currency': 'USD', 'is_missing': False},
                                               'mrr': {'value': 200000, 'currency': 'USD', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': None,
                                                                       'currency': None,
                                                                       'is_missing': True},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': 24.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'net_burn_monthly',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Burn rate omitted despite rapid hiring'},
                                                {   'metric': 'cash_in_bank',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Cash balance missing, runway cannot be '
                                                                       'verified'}],
                      'audit_discrepancies': [   {   'issue': 'UNVERIFIABLE_RUNWAY',
                                                     'reported_runway': '24.0 months',
                                                     'calculated_hard_runway': None,
                                                     'variance_months': None,
                                                     'severity': 'HIGH'}],
                      'highlights': ['ARR reached $2.4M', 'Added 10 new engineers to meet demand'],
                      'lowlights': ['Burn and cash omitted despite aggressive hiring'],
                      'founder_asks': [],
                      'health_triage': 'NEEDS_MONITORING',
                      'lp_report_summary': 'Horizon Data reported strong growth to $2.4M ARR and aggressive hiring, '
                                           'but omitted actual cash and burn numbers while claiming 24 months runway '
                                           'based on pipeline.'}},
    {   'id': 'portco_35_spin_2',
        'company_name': 'AeroDyne',
        'sector': 'Aerospace',
        'split': 'train',
        'input': 'AeroDyne Q1: We have essentially infinite runway because the government LOI for $5M is verbally '
                 'confirmed. We are burning $200k/mo. Pre-revenue.',
        'output': {   'company_name': 'AeroDyne',
                      'period': 'Q1',
                      'financial_metrics': {   'arr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 200000,
                                                                       'currency': 'USD',
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': 999.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'cash_in_bank',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Current cash balance missing'}],
                      'audit_discrepancies': [   {   'issue': 'FOUNDER_RUNWAY_SPIN',
                                                     'reported_runway': 'Infinite (verbal LOI)',
                                                     'calculated_hard_runway': None,
                                                     'variance_months': None,
                                                     'severity': 'CRITICAL_CAPITAL_CLIFF'}],
                      'highlights': ['Government LOI for $5M verbally confirmed'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'CRITICAL_RUNWAY_ALERT',
                      'lp_report_summary': 'AeroDyne burning $200k/mo pre-revenue, claiming infinite runway based on '
                                           'uncontracted government LOI while omitting actual cash balance.'}},
    {   'id': 'portco_36_spin_3',
        'company_name': 'Veda Health',
        'sector': 'HealthTech',
        'split': 'train',
        'input': "Veda Health Update: We hit $80k MRR. We are so profitable we don't even track cash anymore. Burn is "
                 'effectively negative.',
        'output': {   'company_name': 'Veda Health',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 960000, 'currency': 'USD', 'is_missing': False},
                                               'mrr': {'value': 80000, 'currency': 'USD', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': None,
                                                                       'currency': None,
                                                                       'is_missing': True},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': None, 'is_missing': True}},
                      'missing_data_flags': [   {   'metric': 'net_burn_monthly',
                                                    'severity': 'HIGH',
                                                    'action_required': 'Needs precise burn figure instead of '
                                                                       "'effectively negative'"},
                                                {   'metric': 'cash_in_bank',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Cash balance required'}],
                      'audit_discrepancies': [],
                      'highlights': ['Reached $80k MRR'],
                      'lowlights': ["Poor financial hygiene ('don't track cash')"],
                      'founder_asks': [],
                      'health_triage': 'NEEDS_MONITORING',
                      'lp_report_summary': 'Veda Health reached $80k MRR but exhibits poor financial reporting '
                                           'hygiene, omitting exact cash and burn figures.'}},
    {   'id': 'portco_37_spin_4',
        'company_name': 'CloudNine',
        'sector': 'SaaS',
        'split': 'train',
        'input': "Update: ARR $3M. Great month. Assuming our churn doesn't increase, we have 18 months of runway. "
                 'Spend is around $150k. If you want an exact cash number, check with my co-founder.',
        'output': {   'company_name': 'CloudNine',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 3000000, 'currency': 'USD', 'is_missing': False},
                                               'mrr': {'value': 250000, 'currency': 'USD', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 150000,
                                                                       'currency': 'USD',
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': 18.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'cash_in_bank',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Follow up with co-founder for cash balance'}],
                      'audit_discrepancies': [   {   'issue': 'UNVERIFIABLE_RUNWAY',
                                                     'reported_runway': '18.0 months',
                                                     'calculated_hard_runway': None,
                                                     'variance_months': None,
                                                     'severity': 'HIGH'}],
                      'highlights': ['ARR reached $3M'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'NEEDS_MONITORING',
                      'lp_report_summary': 'CloudNine reported $3M ARR and $150k spend, estimating 18 months runway '
                                           'but explicitly deferred cash reporting.'}},
    {   'id': 'portco_38_spin_5',
        'company_name': 'AlphaBot',
        'sector': 'Hardware',
        'split': 'train',
        'input': 'AlphaBot: Production is stalled. We are burning 50k. Revenue is 0. Runway is secure though because '
                 "we're launching a crowdfunding campaign next week.",
        'output': {   'company_name': 'AlphaBot',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 0, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 50000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': None, 'currency': None, 'is_missing': True},
                                               'runway_months': {'value': None, 'is_missing': True}},
                      'missing_data_flags': [   {   'metric': 'cash_in_bank',
                                                    'severity': 'CRITICAL',
                                                    'action_required': 'Cash balance required to evaluate True '
                                                                       'runway'}],
                      'audit_discrepancies': [   {   'issue': 'FOUNDER_RUNWAY_SPIN',
                                                     'reported_runway': 'Secure (Crowdfunding)',
                                                     'calculated_hard_runway': None,
                                                     'variance_months': None,
                                                     'severity': 'CRITICAL_CAPITAL_CLIFF'}],
                      'highlights': [],
                      'lowlights': ['Production stalled', 'Relying on future crowdfunding for runway'],
                      'founder_asks': [],
                      'health_triage': 'CRITICAL_RUNWAY_ALERT',
                      'lp_report_summary': 'AlphaBot is pre-revenue burning 50k with stalled production; founder '
                                           "claims runway is 'secure' via unlaunched crowdfunding without providing "
                                           'cash balances.'}},
    {   'id': 'portco_39_deeptech_1',
        'company_name': 'QuantumLeap',
        'sector': 'DeepTech',
        'split': 'train',
        'input': 'QuantumLeap Update: We secured a one-off defense contract for $1.2M paid upfront. This is not '
                 'recurring, but it funds us. Cash is $2.4M. Burn is $150k/mo.',
        'output': {   'company_name': 'QuantumLeap',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 150000,
                                                                       'currency': 'USD',
                                                                       'is_missing': False},
                                               'cash_in_bank': {   'value': 2400000,
                                                                   'currency': 'USD',
                                                                   'is_missing': False},
                                               'runway_months': {'value': 16.0, 'is_missing': False}},
                      'missing_data_flags': [],
                      'audit_discrepancies': [],
                      'highlights': ['Secured $1.2M upfront one-off defense contract'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'EFFICIENT_GROWTH',
                      'lp_report_summary': 'QuantumLeap secured $1.2M non-recurring defense contract, bolstering cash '
                                           'to $2.4M (16 months runway at $150k burn).'}},
    {   'id': 'portco_40_deeptech_2',
        'company_name': 'BioSynthetix',
        'sector': 'BioTech',
        'split': 'train',
        'input': 'BioSynthetix Q2: Clinical trials entering phase II. We are pre-revenue. Cash in bank is €3.1M. Burn '
                 'jumped to €250k because of lab fees. We have ~12 months runway.',
        'output': {   'company_name': 'BioSynthetix',
                      'period': 'Q2',
                      'financial_metrics': {   'arr': {'value': 0, 'currency': 'EUR', 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': 'EUR', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 250000,
                                                                       'currency': 'EUR',
                                                                       'is_missing': False},
                                               'cash_in_bank': {   'value': 3100000,
                                                                   'currency': 'EUR',
                                                                   'is_missing': False},
                                               'runway_months': {'value': 12.0, 'is_missing': False}},
                      'missing_data_flags': [],
                      'audit_discrepancies': [   {   'issue': 'RUNWAY_MISCALCULATION',
                                                     'reported_runway': '12.0 months',
                                                     'calculated_hard_runway': '12.4 months',
                                                     'variance_months': 0.4,
                                                     'severity': 'LOW'}],
                      'highlights': ['Clinical trials entering phase II'],
                      'lowlights': ['Burn increased to €250k due to lab fees'],
                      'founder_asks': [],
                      'health_triage': 'EFFICIENT_GROWTH',
                      'lp_report_summary': 'BioSynthetix advanced to phase II trials; burn increased to €250k/mo, '
                                           'leaving 12.4 months hard runway on €3.1M cash.'}},
    {   'id': 'portco_41_deeptech_3',
        'company_name': 'FusionCore',
        'sector': 'Energy',
        'split': 'train',
        'input': 'FusionCore: Achieved plasma containment! We have €450k cash. Burn is €100k. We booked €50k in '
                 "consulting revenue this month, but it's not our core business. Runway is tight.",
        'output': {   'company_name': 'FusionCore',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 0, 'currency': 'EUR', 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': 'EUR', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 100000,
                                                                       'currency': 'EUR',
                                                                       'is_missing': False},
                                               'cash_in_bank': {   'value': 450000,
                                                                   'currency': 'EUR',
                                                                   'is_missing': False},
                                               'runway_months': {'value': 4.5, 'is_missing': False}},
                      'missing_data_flags': [],
                      'audit_discrepancies': [],
                      'highlights': ['Achieved plasma containment', 'Booked €50k non-core consulting revenue'],
                      'lowlights': ['Tight runway (4.5 months)'],
                      'founder_asks': [],
                      'health_triage': 'CRITICAL_RUNWAY_ALERT',
                      'lp_report_summary': 'FusionCore hit major technical milestone (plasma containment) but faces '
                                           'tight 4.5 months runway (€450k cash, €100k burn).'}},
    {   'id': 'portco_42_deeptech_4',
        'company_name': 'NanoFab',
        'sector': 'Hardware',
        'split': 'train',
        'input': 'NanoFab update: Foundational patents granted. 0 ARR. We sold 1 prototype machine for $200k. Net burn '
                 'is $80k, cash is $600k. 7.5 months left.',
        'output': {   'company_name': 'NanoFab',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 80000,
                                                                       'currency': 'USD',
                                                                       'is_missing': False},
                                               'cash_in_bank': {   'value': 600000,
                                                                   'currency': 'USD',
                                                                   'is_missing': False},
                                               'runway_months': {'value': 7.5, 'is_missing': False}},
                      'missing_data_flags': [],
                      'audit_discrepancies': [],
                      'highlights': ['Foundational patents granted', 'Sold 1 prototype for $200k'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'EFFICIENT_GROWTH',
                      'lp_report_summary': 'NanoFab secured patents and prototype sale ($200k one-off), operating with '
                                           '7.5 months runway ($600k cash, $80k burn).'}},
    {   'id': 'portco_43_deeptech_5',
        'company_name': 'Orbital Link',
        'sector': 'SpaceTech',
        'split': 'train',
        'input': 'Orbital Link Q4: Satellite launch was a success! 0 revenue currently. Gross spend is $300k, net is '
                 'the same. Cash balance is $1.8M. 6 months runway remaining. Need Series A term sheets ASAP.',
        'output': {   'company_name': 'Orbital Link',
                      'period': 'Q4',
                      'financial_metrics': {   'arr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'mrr': {'value': 0, 'currency': 'USD', 'is_missing': False},
                                               'gross_burn_monthly': {   'value': 300000,
                                                                         'currency': 'USD',
                                                                         'is_missing': False},
                                               'net_burn_monthly': {   'value': 300000,
                                                                       'currency': 'USD',
                                                                       'is_missing': False},
                                               'cash_in_bank': {   'value': 1800000,
                                                                   'currency': 'USD',
                                                                   'is_missing': False},
                                               'runway_months': {'value': 6.0, 'is_missing': False}},
                      'missing_data_flags': [],
                      'audit_discrepancies': [],
                      'highlights': ['Satellite launch successful'],
                      'lowlights': ['Short runway (6.0 months) for deeptech scaling'],
                      'founder_asks': [   {   'category': 'CAPITAL',
                                              'description': 'Need Series A term sheets ASAP',
                                              'actionee': 'General Partners'}],
                      'health_triage': 'CRITICAL_RUNWAY_ALERT',
                      'lp_report_summary': 'Orbital Link successfully launched satellite but enters critical '
                                           'fundraising window with 6.0 months runway ($1.8M cash, $300k burn).'}},
    {   'id': 'portco_44_ambiguous_1',
        'company_name': 'SecureData',
        'sector': 'CyberSecurity',
        'split': 'train',
        'input': 'SecureData: We reached 2M in recurring revenue! Spend is 120k, net burn 40k. We have 800k left. '
                 'About 20 months of runway.',
        'output': {   'company_name': 'SecureData',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 2000000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 166666, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': 120000,
                                                                         'currency': None,
                                                                         'is_missing': False},
                                               'net_burn_monthly': {   'value': 40000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': 800000, 'currency': None, 'is_missing': False},
                                               'runway_months': {'value': 20.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'currency',
                                                    'severity': 'MEDIUM',
                                                    'action_required': 'Currency not specified'}],
                      'audit_discrepancies': [],
                      'highlights': ['Reached 2M ARR'],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'EFFICIENT_GROWTH',
                      'lp_report_summary': 'SecureData reached 2M ARR with 20 months runway (800k cash, 40k burn), '
                                           'though currency was unspecified.'}},
    {   'id': 'portco_45_ambiguous_2',
        'company_name': 'LearnUp',
        'sector': 'EdTech',
        'split': 'train',
        'input': 'LearnUp Update: Revenue is 10k. Burn is 5k. Cash is 50k. We are doing fine.',
        'output': {   'company_name': 'LearnUp',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 120000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 10000, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 5000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': 50000, 'currency': None, 'is_missing': False},
                                               'runway_months': {'value': 10.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'currency',
                                                    'severity': 'MEDIUM',
                                                    'action_required': 'Currency not specified'},
                                                {   'metric': 'arr',
                                                    'severity': 'LOW',
                                                    'action_required': "Assuming 'Revenue is 10k' refers to MRR"}],
                      'audit_discrepancies': [],
                      'highlights': [],
                      'lowlights': [],
                      'founder_asks': [],
                      'health_triage': 'NEEDS_MONITORING',
                      'lp_report_summary': 'LearnUp reported ambiguous numbers (10k MRR inferred, 50k cash, 5k burn), '
                                           'giving ~10 months runway.'}},
    {   'id': 'portco_46_ambiguous_3',
        'company_name': 'AutoMate',
        'sector': 'DevOps',
        'split': 'train',
        'input': 'AutoMate: 500k ARR. 30k net burn. 150k cash. We lost our biggest client.',
        'output': {   'company_name': 'AutoMate',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 500000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 41666, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 30000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {'value': 150000, 'currency': None, 'is_missing': False},
                                               'runway_months': {'value': 5.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'currency',
                                                    'severity': 'MEDIUM',
                                                    'action_required': 'Currency not specified'}],
                      'audit_discrepancies': [],
                      'highlights': [],
                      'lowlights': ['Lost biggest client', 'Short runway (5.0 months)'],
                      'founder_asks': [],
                      'health_triage': 'CRITICAL_RUNWAY_ALERT',
                      'lp_report_summary': 'AutoMate lost biggest client and faces short 5.0 months runway (150k cash, '
                                           '30k burn).'}},
    {   'id': 'portco_47_ambiguous_4',
        'company_name': 'MediSync',
        'sector': 'HealthTech',
        'split': 'train',
        'input': 'MediSync: numbers are looking good. 2.1m arr. cash is around 3.5m. spend is 80k net. need an intro '
                 'to hospital admins.',
        'output': {   'company_name': 'MediSync',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 2100000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 175000, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 80000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {   'value': 3500000,
                                                                   'currency': None,
                                                                   'is_missing': False},
                                               'runway_months': {'value': 43.7, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'currency',
                                                    'severity': 'MEDIUM',
                                                    'action_required': 'Currency not specified'}],
                      'audit_discrepancies': [],
                      'highlights': ['ARR reached 2.1m'],
                      'lowlights': [],
                      'founder_asks': [   {   'category': 'INTRODUCTIONS',
                                              'description': 'Intro to hospital administrators',
                                              'actionee': 'Health Network Partner'}],
                      'health_triage': 'TIER_1_OUTPERFORMER',
                      'lp_report_summary': 'MediSync scaling efficiently to 2.1m ARR with 43.7 months runway (3.5m '
                                           'cash, 80k burn).'}},
    {   'id': 'portco_48_ambiguous_5',
        'company_name': 'BlockChain',
        'sector': 'Crypto',
        'split': 'train',
        'input': 'BlockChain: 1.5m revenue. 200k burn. 4m cash. SEC audit is slowing us down.',
        'output': {   'company_name': 'BlockChain',
                      'period': None,
                      'financial_metrics': {   'arr': {'value': 1500000, 'currency': None, 'is_missing': False},
                                               'mrr': {'value': 125000, 'currency': None, 'is_missing': False},
                                               'gross_burn_monthly': {   'value': None,
                                                                         'currency': None,
                                                                         'is_missing': True},
                                               'net_burn_monthly': {   'value': 200000,
                                                                       'currency': None,
                                                                       'is_missing': False},
                                               'cash_in_bank': {   'value': 4000000,
                                                                   'currency': None,
                                                                   'is_missing': False},
                                               'runway_months': {'value': 20.0, 'is_missing': False}},
                      'missing_data_flags': [   {   'metric': 'currency',
                                                    'severity': 'MEDIUM',
                                                    'action_required': 'Currency not specified'}],
                      'audit_discrepancies': [],
                      'highlights': [],
                      'lowlights': ['SEC audit is slowing down operations'],
                      'founder_asks': [],
                      'health_triage': 'EFFICIENT_GROWTH',
                      'lp_report_summary': 'BlockChain reports 1.5m ARR and 20 months runway (4m cash, 200k burn), but '
                                           'is facing operational delays from SEC audit.'}}
]

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))

    train_examples = [ex for ex in EXAMPLES if ex["split"] == "train"]
    test_examples = [ex for ex in EXAMPLES if ex["split"] == "test"]

    print(f"Total examples: {len(EXAMPLES)} (Train: {len(train_examples)}, Test: {len(test_examples)})")

    # 1. Master JSON
    master_path = os.path.join(base_dir, "master_dataset.json")
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(EXAMPLES, f, indent=2, ensure_ascii=False)
    print(f"Saved master dataset: {master_path}")

    # 2. Seed examples JSON for Distil Labs UI upload
    seed_path = os.path.join(base_dir, "seed_examples.json")
    with open(seed_path, "w", encoding="utf-8") as f:
        json.dump(train_examples, f, indent=2, ensure_ascii=False)
    print(f"Saved seed examples: {seed_path}")

    # 3. Train JSONL for Distil Labs / fine-tuning
    train_jsonl = os.path.join(base_dir, "train.jsonl")
    with open(train_jsonl, "w", encoding="utf-8") as f:
        for ex in train_examples:
            row = {
                "id": ex["id"],
                "company_name": ex["company_name"],
                "prompt": ex["input"],
                "completion": json.dumps(ex["output"], ensure_ascii=False)
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Saved train JSONL: {train_jsonl}")

    # 4. Held-out test JSONL for Benchmark evaluation
    test_jsonl = os.path.join(base_dir, "held_out_test.jsonl")
    with open(test_jsonl, "w", encoding="utf-8") as f:
        for ex in test_examples:
            row = {
                "id": ex["id"],
                "company_name": ex["company_name"],
                "prompt": ex["input"],
                "ground_truth": ex["output"]
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Saved test JSONL: {test_jsonl}")

if __name__ == "__main__":
    main()
