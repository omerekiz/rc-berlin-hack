import json
import os

NEW_SEEDS = [
    # --- SLACK / WHATSAPP STYLE (Messy, Typos, Short) ---
    {
        "id": "portco_29_slack_1",
        "company_name": "Unknown",
        "sector": "Unknown",
        "split": "train",
        "input": "hey guys. rough month. we lost the big siemens deal. burn is up to 85k, arr sitting at 400k. we have maybe 250k left in svb so runaway is getting tight. need a bridge soon.",
        "output": {
            "company_name": None,
            "period": None,
            "financial_metrics": {
                "arr": {"value": 400000, "currency": None, "is_missing": False},
                "mrr": {"value": 33333, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 85000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": 250000, "currency": None, "is_missing": False},
                "runway_months": {"value": 2.9, "is_missing": False}
            },
            "missing_data_flags": [
                {"metric": "company_name", "severity": "HIGH", "action_required": "Identify company from sender profile"},
                {"metric": "currency", "severity": "MEDIUM", "action_required": "Assume USD or EUR based on context (Siemens/SVB)"}
            ],
            "audit_discrepancies": [],
            "highlights": [],
            "lowlights": ["Lost the big Siemens deal", "Runway getting tight (2.9 months)"],
            "founder_asks": [{"category": "CAPITAL", "description": "Need a bridge soon", "actionee": "Investment Committee"}],
            "health_triage": "CRITICAL_CAPITAL_CLIFF",
            "lp_report_summary": "Company reported lost Siemens deal and tight runway (2.9 months based on 250k cash and 85k burn) via informal channel; bridge requested."
        }
    },
    {
        "id": "portco_30_slack_2",
        "company_name": "Unknown",
        "sector": "Unknown",
        "split": "train",
        "input": "quick update on numbers: 1.2m arr. hit 100k mrr finally! spend is flat. still have a year of runway.",
        "output": {
            "company_name": None,
            "period": None,
            "financial_metrics": {
                "arr": {"value": 1200000, "currency": None, "is_missing": False},
                "mrr": {"value": 100000, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": 12.0, "is_missing": False}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "CRITICAL", "action_required": "Burn rate missing"},
                {"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Cash balance missing"}
            ],
            "audit_discrepancies": [{"issue": "UNVERIFIABLE_RUNWAY", "reported_runway": "12.0 months", "calculated_hard_runway": None, "variance_months": None, "severity": "HIGH"}],
            "highlights": ["Hit 100k MRR (1.2m ARR)"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "Company hit $100k MRR milestone, claiming 12 months runway, but omitted cash and burn figures required for verification."
        }
    },
    {
        "id": "portco_31_whatsapp_1",
        "company_name": "Unknown",
        "sector": "Unknown",
        "split": "train",
        "input": "Ozum, we just signed the NHS pilot! revenue is 0 but this is huge. team is scaling, we hired 3. no cash concerns yet.",
        "output": {
            "company_name": None,
            "period": None,
            "financial_metrics": {
                "arr": {"value": 0, "currency": None, "is_missing": False},
                "mrr": {"value": 0, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "HIGH", "action_required": "Missing burn rate following new hires"},
                {"metric": "cash_in_bank", "severity": "HIGH", "action_required": "Missing cash balance"}
            ],
            "audit_discrepancies": [],
            "highlights": ["Signed NHS pilot", "Hired 3 new team members"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "Pre-revenue company signed NHS pilot and expanded team by 3; requested cash balance to confirm runway status."
        }
    },
    {
        "id": "portco_32_slack_3",
        "company_name": "Unknown",
        "sector": "Unknown",
        "split": "train",
        "input": "update: 50k MRR. burn 20k. we're good.",
        "output": {
            "company_name": None,
            "period": None,
            "financial_metrics": {
                "arr": {"value": 600000, "currency": None, "is_missing": False},
                "mrr": {"value": 50000, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 20000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [{"metric": "cash_in_bank", "severity": "HIGH", "action_required": "Missing cash balance"}],
            "audit_discrepancies": [],
            "highlights": ["Reached 50k MRR"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "Company reached 50k MRR with 20k burn; cash balance omitted in short update."
        }
    },
    {
        "id": "portco_33_whatsapp_2",
        "company_name": "Unknown",
        "sector": "Unknown",
        "split": "train",
        "input": "hey can you intro me to the stripe PM? Also we are down to 100k cash and burn is 40k. Need to close this seed extension ASAP",
        "output": {
            "company_name": None,
            "period": None,
            "financial_metrics": {
                "arr": {"value": None, "currency": None, "is_missing": True},
                "mrr": {"value": None, "currency": None, "is_missing": True},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 40000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": 100000, "currency": None, "is_missing": False},
                "runway_months": {"value": 2.5, "is_missing": False}
            },
            "missing_data_flags": [{"metric": "arr", "severity": "MEDIUM", "action_required": "Revenue not reported"}],
            "audit_discrepancies": [],
            "highlights": [],
            "lowlights": ["Critical runway remaining (2.5 months)"],
            "founder_asks": [
                {"category": "INTRODUCTIONS", "description": "Intro to Stripe PM", "actionee": "Partner Network"},
                {"category": "CAPITAL", "description": "Need to close seed extension ASAP", "actionee": "Investment Team"}
            ],
            "health_triage": "CRITICAL_CAPITAL_CLIFF",
            "lp_report_summary": "Company facing urgent capital cliff (2.5 months runway on 100k cash / 40k burn) while actively raising seed extension."
        }
    },

    # --- MISSING CASH / HIGH SPIN ---
    {
        "id": "portco_34_spin_1",
        "company_name": "Horizon Data",
        "sector": "SaaS",
        "split": "train",
        "input": "Horizon Data Q4 Update:\nIncredible quarter. ARR is $2.4M! We are hiring rapidly to meet demand, adding 10 new engineers. Gross spend is high but manageable. We estimate we have 24 months of runway easily because of our strong pipeline.",
        "output": {
            "company_name": "Horizon Data",
            "period": "Q4",
            "financial_metrics": {
                "arr": {"value": 2400000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 200000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": 24.0, "is_missing": False}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "CRITICAL", "action_required": "Burn rate omitted despite rapid hiring"},
                {"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Cash balance missing, runway cannot be verified"}
            ],
            "audit_discrepancies": [{"issue": "UNVERIFIABLE_RUNWAY", "reported_runway": "24.0 months", "calculated_hard_runway": None, "variance_months": None, "severity": "HIGH"}],
            "highlights": ["ARR reached $2.4M", "Added 10 new engineers to meet demand"],
            "lowlights": ["Burn and cash omitted despite aggressive hiring"],
            "founder_asks": [],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "Horizon Data reported strong growth to $2.4M ARR and aggressive hiring, but omitted actual cash and burn numbers while claiming 24 months runway based on pipeline."
        }
    },
    {
        "id": "portco_35_spin_2",
        "company_name": "AeroDyne",
        "sector": "Aerospace",
        "split": "train",
        "input": "AeroDyne Q1: We have essentially infinite runway because the government LOI for $5M is verbally confirmed. We are burning $200k/mo. Pre-revenue.",
        "output": {
            "company_name": "AeroDyne",
            "period": "Q1",
            "financial_metrics": {
                "arr": {"value": 0, "currency": "USD", "is_missing": False},
                "mrr": {"value": 0, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 200000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": 999.0, "is_missing": False}
            },
            "missing_data_flags": [{"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Current cash balance missing"}],
            "audit_discrepancies": [{"issue": "FOUNDER_RUNWAY_SPIN", "reported_runway": "Infinite (verbal LOI)", "calculated_hard_runway": None, "variance_months": None, "severity": "CRITICAL_CAPITAL_CLIFF"}],
            "highlights": ["Government LOI for $5M verbally confirmed"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "AeroDyne burning $200k/mo pre-revenue, claiming infinite runway based on uncontracted government LOI while omitting actual cash balance."
        }
    },
    {
        "id": "portco_36_spin_3",
        "company_name": "Veda Health",
        "sector": "HealthTech",
        "split": "train",
        "input": "Veda Health Update: We hit $80k MRR. We are so profitable we don't even track cash anymore. Burn is effectively negative.",
        "output": {
            "company_name": "Veda Health",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 960000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 80000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [
                {"metric": "net_burn_monthly", "severity": "HIGH", "action_required": "Needs precise burn figure instead of 'effectively negative'"},
                {"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Cash balance required"}
            ],
            "audit_discrepancies": [],
            "highlights": ["Reached $80k MRR"],
            "lowlights": ["Poor financial hygiene ('don't track cash')"],
            "founder_asks": [],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "Veda Health reached $80k MRR but exhibits poor financial reporting hygiene, omitting exact cash and burn figures."
        }
    },
    {
        "id": "portco_37_spin_4",
        "company_name": "CloudNine",
        "sector": "SaaS",
        "split": "train",
        "input": "Update: ARR $3M. Great month. Assuming our churn doesn't increase, we have 18 months of runway. Spend is around $150k. If you want an exact cash number, check with my co-founder.",
        "output": {
            "company_name": "CloudNine",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 3000000, "currency": "USD", "is_missing": False},
                "mrr": {"value": 250000, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 150000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": 18.0, "is_missing": False}
            },
            "missing_data_flags": [{"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Follow up with co-founder for cash balance"}],
            "audit_discrepancies": [{"issue": "UNVERIFIABLE_RUNWAY", "reported_runway": "18.0 months", "calculated_hard_runway": None, "variance_months": None, "severity": "HIGH"}],
            "highlights": ["ARR reached $3M"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "CloudNine reported $3M ARR and $150k spend, estimating 18 months runway but explicitly deferred cash reporting."
        }
    },
    {
        "id": "portco_38_spin_5",
        "company_name": "AlphaBot",
        "sector": "Hardware",
        "split": "train",
        "input": "AlphaBot: Production is stalled. We are burning 50k. Revenue is 0. Runway is secure though because we're launching a crowdfunding campaign next week.",
        "output": {
            "company_name": "AlphaBot",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 0, "currency": None, "is_missing": False},
                "mrr": {"value": 0, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 50000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": None, "currency": None, "is_missing": True},
                "runway_months": {"value": None, "is_missing": True}
            },
            "missing_data_flags": [{"metric": "cash_in_bank", "severity": "CRITICAL", "action_required": "Cash balance required to evaluate True runway"}],
            "audit_discrepancies": [{"issue": "FOUNDER_RUNWAY_SPIN", "reported_runway": "Secure (Crowdfunding)", "calculated_hard_runway": None, "variance_months": None, "severity": "CRITICAL_CAPITAL_CLIFF"}],
            "highlights": [],
            "lowlights": ["Production stalled", "Relying on future crowdfunding for runway"],
            "founder_asks": [],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "AlphaBot is pre-revenue burning 50k with stalled production; founder claims runway is 'secure' via unlaunched crowdfunding without providing cash balances."
        }
    },

    # --- DEEPTECH / LUMPY REVENUE ---
    {
        "id": "portco_39_deeptech_1",
        "company_name": "QuantumLeap",
        "sector": "DeepTech",
        "split": "train",
        "input": "QuantumLeap Update: We secured a one-off defense contract for $1.2M paid upfront. This is not recurring, but it funds us. Cash is $2.4M. Burn is $150k/mo.",
        "output": {
            "company_name": "QuantumLeap",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 0, "currency": "USD", "is_missing": False},
                "mrr": {"value": 0, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 150000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 2400000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 16.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": ["Secured $1.2M upfront one-off defense contract"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "QuantumLeap secured $1.2M non-recurring defense contract, bolstering cash to $2.4M (16 months runway at $150k burn)."
        }
    },
    {
        "id": "portco_40_deeptech_2",
        "company_name": "BioSynthetix",
        "sector": "BioTech",
        "split": "train",
        "input": "BioSynthetix Q2: Clinical trials entering phase II. We are pre-revenue. Cash in bank is €3.1M. Burn jumped to €250k because of lab fees. We have ~12 months runway.",
        "output": {
            "company_name": "BioSynthetix",
            "period": "Q2",
            "financial_metrics": {
                "arr": {"value": 0, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 0, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 250000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 3100000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 12.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [
                {"issue": "RUNWAY_MISCALCULATION", "reported_runway": "12.0 months", "calculated_hard_runway": "12.4 months", "variance_months": 0.4, "severity": "LOW"}
            ],
            "highlights": ["Clinical trials entering phase II"],
            "lowlights": ["Burn increased to €250k due to lab fees"],
            "founder_asks": [],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "BioSynthetix advanced to phase II trials; burn increased to €250k/mo, leaving 12.4 months hard runway on €3.1M cash."
        }
    },
    {
        "id": "portco_41_deeptech_3",
        "company_name": "FusionCore",
        "sector": "Energy",
        "split": "train",
        "input": "FusionCore: Achieved plasma containment! We have €450k cash. Burn is €100k. We booked €50k in consulting revenue this month, but it's not our core business. Runway is tight.",
        "output": {
            "company_name": "FusionCore",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 0, "currency": "EUR", "is_missing": False},
                "mrr": {"value": 0, "currency": "EUR", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 100000, "currency": "EUR", "is_missing": False},
                "cash_in_bank": {"value": 450000, "currency": "EUR", "is_missing": False},
                "runway_months": {"value": 4.5, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": ["Achieved plasma containment", "Booked €50k non-core consulting revenue"],
            "lowlights": ["Tight runway (4.5 months)"],
            "founder_asks": [],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "FusionCore hit major technical milestone (plasma containment) but faces tight 4.5 months runway (€450k cash, €100k burn)."
        }
    },
    {
        "id": "portco_42_deeptech_4",
        "company_name": "NanoFab",
        "sector": "Hardware",
        "split": "train",
        "input": "NanoFab update: Foundational patents granted. 0 ARR. We sold 1 prototype machine for $200k. Net burn is $80k, cash is $600k. 7.5 months left.",
        "output": {
            "company_name": "NanoFab",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 0, "currency": "USD", "is_missing": False},
                "mrr": {"value": 0, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 80000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 600000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 7.5, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": ["Foundational patents granted", "Sold 1 prototype for $200k"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "NanoFab secured patents and prototype sale ($200k one-off), operating with 7.5 months runway ($600k cash, $80k burn)."
        }
    },
    {
        "id": "portco_43_deeptech_5",
        "company_name": "Orbital Link",
        "sector": "SpaceTech",
        "split": "train",
        "input": "Orbital Link Q4: Satellite launch was a success! 0 revenue currently. Gross spend is $300k, net is the same. Cash balance is $1.8M. 6 months runway remaining. Need Series A term sheets ASAP.",
        "output": {
            "company_name": "Orbital Link",
            "period": "Q4",
            "financial_metrics": {
                "arr": {"value": 0, "currency": "USD", "is_missing": False},
                "mrr": {"value": 0, "currency": "USD", "is_missing": False},
                "gross_burn_monthly": {"value": 300000, "currency": "USD", "is_missing": False},
                "net_burn_monthly": {"value": 300000, "currency": "USD", "is_missing": False},
                "cash_in_bank": {"value": 1800000, "currency": "USD", "is_missing": False},
                "runway_months": {"value": 6.0, "is_missing": False}
            },
            "missing_data_flags": [],
            "audit_discrepancies": [],
            "highlights": ["Satellite launch successful"],
            "lowlights": ["Short runway (6.0 months) for deeptech scaling"],
            "founder_asks": [{"category": "CAPITAL", "description": "Need Series A term sheets ASAP", "actionee": "General Partners"}],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "Orbital Link successfully launched satellite but enters critical fundraising window with 6.0 months runway ($1.8M cash, $300k burn)."
        }
    },

    # --- MISSING CURRENCY / AMBIGUOUS AMOUNTS ---
    {
        "id": "portco_44_ambiguous_1",
        "company_name": "SecureData",
        "sector": "CyberSecurity",
        "split": "train",
        "input": "SecureData: We reached 2M in recurring revenue! Spend is 120k, net burn 40k. We have 800k left. About 20 months of runway.",
        "output": {
            "company_name": "SecureData",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 2000000, "currency": None, "is_missing": False},
                "mrr": {"value": 166666, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": 120000, "currency": None, "is_missing": False},
                "net_burn_monthly": {"value": 40000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": 800000, "currency": None, "is_missing": False},
                "runway_months": {"value": 20.0, "is_missing": False}
            },
            "missing_data_flags": [{"metric": "currency", "severity": "MEDIUM", "action_required": "Currency not specified"}],
            "audit_discrepancies": [],
            "highlights": ["Reached 2M ARR"],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "SecureData reached 2M ARR with 20 months runway (800k cash, 40k burn), though currency was unspecified."
        }
    },
    {
        "id": "portco_45_ambiguous_2",
        "company_name": "LearnUp",
        "sector": "EdTech",
        "split": "train",
        "input": "LearnUp Update: Revenue is 10k. Burn is 5k. Cash is 50k. We are doing fine.",
        "output": {
            "company_name": "LearnUp",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 120000, "currency": None, "is_missing": False},
                "mrr": {"value": 10000, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 5000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": 50000, "currency": None, "is_missing": False},
                "runway_months": {"value": 10.0, "is_missing": False}
            },
            "missing_data_flags": [
                {"metric": "currency", "severity": "MEDIUM", "action_required": "Currency not specified"},
                {"metric": "arr", "severity": "LOW", "action_required": "Assuming 'Revenue is 10k' refers to MRR"}
            ],
            "audit_discrepancies": [],
            "highlights": [],
            "lowlights": [],
            "founder_asks": [],
            "health_triage": "NEEDS_MONITORING",
            "lp_report_summary": "LearnUp reported ambiguous numbers (10k MRR inferred, 50k cash, 5k burn), giving ~10 months runway."
        }
    },
    {
        "id": "portco_46_ambiguous_3",
        "company_name": "AutoMate",
        "sector": "DevOps",
        "split": "train",
        "input": "AutoMate: 500k ARR. 30k net burn. 150k cash. We lost our biggest client.",
        "output": {
            "company_name": "AutoMate",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 500000, "currency": None, "is_missing": False},
                "mrr": {"value": 41666, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 30000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": 150000, "currency": None, "is_missing": False},
                "runway_months": {"value": 5.0, "is_missing": False}
            },
            "missing_data_flags": [{"metric": "currency", "severity": "MEDIUM", "action_required": "Currency not specified"}],
            "audit_discrepancies": [],
            "highlights": [],
            "lowlights": ["Lost biggest client", "Short runway (5.0 months)"],
            "founder_asks": [],
            "health_triage": "CRITICAL_RUNWAY_ALERT",
            "lp_report_summary": "AutoMate lost biggest client and faces short 5.0 months runway (150k cash, 30k burn)."
        }
    },
    {
        "id": "portco_47_ambiguous_4",
        "company_name": "MediSync",
        "sector": "HealthTech",
        "split": "train",
        "input": "MediSync: numbers are looking good. 2.1m arr. cash is around 3.5m. spend is 80k net. need an intro to hospital admins.",
        "output": {
            "company_name": "MediSync",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 2100000, "currency": None, "is_missing": False},
                "mrr": {"value": 175000, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 80000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": 3500000, "currency": None, "is_missing": False},
                "runway_months": {"value": 43.7, "is_missing": False}
            },
            "missing_data_flags": [{"metric": "currency", "severity": "MEDIUM", "action_required": "Currency not specified"}],
            "audit_discrepancies": [],
            "highlights": ["ARR reached 2.1m"],
            "lowlights": [],
            "founder_asks": [{"category": "INTRODUCTIONS", "description": "Intro to hospital administrators", "actionee": "Health Network Partner"}],
            "health_triage": "TIER_1_OUTPERFORMER",
            "lp_report_summary": "MediSync scaling efficiently to 2.1m ARR with 43.7 months runway (3.5m cash, 80k burn)."
        }
    },
    {
        "id": "portco_48_ambiguous_5",
        "company_name": "BlockChain",
        "sector": "Crypto",
        "split": "train",
        "input": "BlockChain: 1.5m revenue. 200k burn. 4m cash. SEC audit is slowing us down.",
        "output": {
            "company_name": "BlockChain",
            "period": None,
            "financial_metrics": {
                "arr": {"value": 1500000, "currency": None, "is_missing": False},
                "mrr": {"value": 125000, "currency": None, "is_missing": False},
                "gross_burn_monthly": {"value": None, "currency": None, "is_missing": True},
                "net_burn_monthly": {"value": 200000, "currency": None, "is_missing": False},
                "cash_in_bank": {"value": 4000000, "currency": None, "is_missing": False},
                "runway_months": {"value": 20.0, "is_missing": False}
            },
            "missing_data_flags": [{"metric": "currency", "severity": "MEDIUM", "action_required": "Currency not specified"}],
            "audit_discrepancies": [],
            "highlights": [],
            "lowlights": ["SEC audit is slowing down operations"],
            "founder_asks": [],
            "health_triage": "EFFICIENT_GROWTH",
            "lp_report_summary": "BlockChain reports 1.5m ARR and 20 months runway (4m cash, 200k burn), but is facing operational delays from SEC audit."
        }
    }
]
