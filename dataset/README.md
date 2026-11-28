# 📚 FundAudit — Distil Labs Training & Evaluation Dataset

This directory contains the training and held-out evaluation datasets for **FundAudit SLM** (Investor Reporting AI for VC).

---

## 📁 Dataset Inventory

| File | Purpose | Size | Format |
| :--- | :--- | :--- | :--- |
| **`seed_examples.json`** | Seed examples for Distil Labs task creation / UI upload | 22 examples | JSON Array |
| **`train.jsonl`** | Training split with prompt and completion | 22 examples | JSONL (`prompt`, `completion`) |
| **`held_out_test.jsonl`** | Strict held-out evaluation benchmark (for 40% judging score) | 6 examples | JSONL (`prompt`, `ground_truth`) |
| **`master_dataset.json`** | Complete annotated collection across all portco sectors | 28 examples | JSON Array |
| **`generate_dataset.py`** | Deterministic generator script to create more synthetic examples | Python 3 | Script |

---

## 🎯 Task Prompt for Distil Labs

When configuring your task on **Distil Labs**, use this prompt specification:

### System / Task Description:
```text
You are FundAudit, an institutional venture capital portfolio intelligence model.
Your task is to analyze informal, unstructured portfolio company monthly and quarterly updates and extract an audit-grade institutional report.

You must:
1. Extract core financial metrics: ARR, MRR, Gross Burn, Net Burn, Cash Balance, and Runway Months.
2. Flag missing critical metrics (e.g. if Cash in Bank, Net Burn, or Revenue are omitted, set "is_missing": true).
3. Detect founder spin or runway discrepancies (e.g. if the founder claims 10 months of runway but hard cash divided by net burn is 5.0 months because they included uncommitted grants or pending debt, flag "FOUNDER_RUNWAY_SPIN").
4. Disentangle authentic Highlights vs. Lowlights (isolate bad news buried inside optimistic prose).
5. Extract actionable Founder Asks (categorized as CAPITAL, INTRODUCTIONS, TALENT, LEGAL, or ADVISORY with an assigned actionee).
6. Triage the company into health quadrants: TIER_1_OUTPERFORMER, EFFICIENT_GROWTH, NEEDS_MONITORING, or CRITICAL_CAPITAL_CLIFF.
7. Generate a crisp, standardized 2-sentence institutional summary suitable for the quarterly LP investor report.

Output MUST strictly follow the valid JSON schema with no preamble or markdown ticks.
```

---

## 📊 Sector & Edge Case Coverage

The 28 examples cover diverse European and US startup archetypes:
- **B2B SaaS / Enterprise Infrastructure:** CyberMesh AI, QuantStack, CloudScale Dev, Securitas Cloud, DataMorph, ZenithAPI
- **Hardware & Industrial Robotics:** Nexus Robotics, Aerion Propulsion, DeepSensing Optics, CogniSys Robotics
- **BioTech, MedTech & Digital Health:** BioVance Health, Lumina Health, SynthBio Diagnostics
- **FinTech & Payments:** PayFlow Embedded, VertexPay B2B, FinShield RegTech, KryptoVault Custody
- **ClimateTech & Energy:** Solaria Grid, TerraBattery, VoltaGrid, HydroFlux Energy
- **Mobility & Logistics:** AutoFleet Electric, OmniRoute AI, AgriDrone Systems

### Critical Edge Cases Included:
1. **Omission / Negative Constraint:** 10 examples intentionally omit either Cash Balance, Monthly Burn, or Revenue to train the model's `is_missing: true` detection.
2. **Founder Runway Spin:** 6 examples feature optimistic management claims that contradict hard cash/burn mathematics.
3. **Imminent Capital Cliffs:** 5 examples feature startups with under 3 months of runway requiring emergency syndicate bridge notes.
