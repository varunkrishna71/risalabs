# CampusFest Bengaluru — Growth Center & Strategy (RISA Labs Growth APM Assignment)

> **Candidate:** Varun Krishna Kunjam (Roll No. `23155122`) — Growth APM Candidate  
> **Selected Track:** Challenge A – Attendee Growth  
> **Tier 1 City:** Bengaluru (Bangalore Urban), Karnataka  
> **Submission Deliverables:**  
> 1. **Final Three-Slide Strategy Deck:** [`outputs/CampusFest_Growth_Strategy_Final.pdf`](outputs/CampusFest_Growth_Strategy_Final.pdf) (exactly 3 slides) & editable [`outputs/CampusFest_Growth_Strategy_Final.pptx`](outputs/CampusFest_Growth_Strategy_Final.pptx)  
> 2. **Live Working Growth Center & Embedded AI Analyst:** **https://risalabs-rosy.vercel.app/** *(also runnable locally at `http://127.0.0.1:8000`)*  
> 3. **Comprehensive README:** This document (`README.md`)

---

## 1. Project Overview
This project implements the end-to-end RISA Labs Growth APM assignment for **CampusFest**, a flagship 2-day inter-collegiate festival in a Tier 1 Indian city. It combines:
- Evidence-based challenge selection after auditing **both** `Attendee Dataset.xlsx` (Challenge A) and `Sponsor Dataset (1).xlsx` (Challenge B) without mixing their records or metrics.
- Quantitative 2025 baseline reconciliation, statistical intent-signal validation (SciPy chi-square tests), and a non-overlapping 2026 Bengaluru growth forecast model (Base Case: **3,200** verified attendees; Stretch Target: **3,850** verified attendees).
- A persistent, working **Growth Center** web application featuring analytics dashboards, funnel & bottleneck diagnosis, a what-if budget reallocation simulator, full campaign/task CRUD backed by SQLite, a read-only explorer for the preserved 2025 historical Excel dataset, and an **Embedded AI Growth Analyst & Copilot** with user-confirmed execution and honest handling of missing data.

---

## 2. Challenge Selection & Evidence (`Attendee` vs `Sponsor`)
Both workbooks were audited independently before selecting **Challenge A – Attendee Growth**:

| Criterion | Challenge A (`Attendee Dataset.xlsx`) | Challenge B (`Sponsor Dataset (1).xlsx`) |
|---|---|---|
| **Core Objective Alignment** | Verified external physical attendance (`admitted` + `verified` check-ins) directly observed: **2,050 unique external visitors**. | Objective asks to maximize **cash collected** before the festival, yet **zero bank receipts, payment dates, or cash-collected fields exist** (`confirmed_value_inr` is explicitly face value only, including ₹2,40,000 in-kind). |
| **Budget & Unit Economics** | Complete daily marketing ledger (`marketing_spend_inr`): ₹2,80,500 gross debits − ₹6,500 credits = **₹2,74,000 net spend** vs ₹3,00,000 budget. Exact CPR & CPA calculable. | **Zero campaign spend or budget data** in `Sponsor campaigns`; sponsor CAC and ROI cannot be computed. |
| **Statistical Power** | 3,625 external leads, 2,800 external registrations, 11,650 engagement events across 7 campaigns (`p < 1e-12` signal tests). | 180 brands, 58 opportunities, 24 confirmed partnerships (0 closed across 3 of 6 campaigns). |

**Conclusion:** Challenge A provides complete end-to-end funnel, spend, and verified outcome tracking without fabricating core target variables. Challenge B analysis is preserved solely in [`notebooks/02_sponsor_eda_comparison.ipynb`](notebooks/02_sponsor_eda_comparison.ipynb) and [`documentation/data_quality_and_comparison.md`](documentation/data_quality_and_comparison.md).

---

## 3. Research & City Selection (Bengaluru)
- **City Choice:** **Bengaluru (Bangalore Urban), Karnataka**.
- **Sourced External Evidence (Ministry of Education — All India Survey on Higher Education / AISHE):**
  - **Bangalore Urban ranks #1 in India** for highest concentration of colleges (**1,148 colleges**).
  - **Karnataka** records **2.76 million+ (27.6 lakh)** higher education students and a **41.8% Gross Enrolment Ratio (GER)** vs **30.0%** national average.
  - Prominent Bengaluru inter-collegiate fests routinely attract 5,000–30,000+ cumulative multi-day footfall across dense engineering, design, management, and arts/science clusters connected via Namma Metro and BMTC transit.
- **Addressable Market & Segment Assumptions (Clearly Labeled Assumptions):**
  - Assuming ~565 commuting UG/PG students per institution across 1,148 colleges yields an estimated **~650,000 addressable student TAM**.
  - **Tier 1 (~180K SAM):** Tech, Design & Management college clubs (`C04` 2025 show-up: **85.6%**, CPA **₹80.5**).
  - **Tier 2 (~250K SAM):** Peer-referred & campus ambassador networks (`C05` CPA **₹69.1**, `C01` show-up **75.0%**).
  - **Tier 3 (~220K SAM):** High-intent search & retargeted digital discovery (`C06` CPA **₹71.8**; cold social/creators capped due to 50% no-show).

---

## 4. Data Sources, Preprocessing & Metric Definitions

### 4.1 Preserved Original Files (Untouched)
- `Attendee Dataset.xlsx` (11 sheets, 15 Jan – 20 Apr 2025, `Asia/Kolkata`)
- `Sponsor Dataset (1).xlsx` (12 sheets, audited for comparison only)
- `IIT BHU - RISA Labs Growth APM Assignment.pdf`

### 4.2 Preprocessing Rules (Per `Field guide` & `Read me`)
1. **Import-Retry Deduplication:** Dropped exact duplicate stable IDs (`Daily Marketing`: 483 → 481 on `activity_id`; `Registration History`: 5,911 → 5,907 on `history_id`; `Check-ins`: 3,390 → 3,370 on `event_id`). Total **26 duplicate rows removed**.
2. **External Entity Filtering:** Excluded 60 non-external identities in `People` (`40 internal` on `C06`, `10 staff`, `10 test`) from attendee funnel targets.
3. **Full-State Registration History:** Sorted by `(registration_id, effective_at, history_id)` and took the latest eligible state `<= cutoff` (`2,500 confirmed`, `183 cancelled`, `88 waitlisted`, `29 interested` = `2,800` external registrations).
4. **Verified Physical Attendance:** Filtered `Check-ins` to `person_type == 'external'`, `result == 'admitted'`, `verification == 'verified'`, and deduplicated by `person_id` (**3,250 check-in events → 2,050 unique verified external visitors**: `1,925` campaign-attributed + `125` unattributed walk-ins).
5. **Net Marketing Spend:** Summed `marketing_spend_inr` inclusive of 4 negative vendor credit/adjustment rows (`₹2,80,500 gross − ₹6,500 credits = ₹2,74,000 net`).
6. **Non-Summable Reach Rule:** Daily `reported_reach` (sum = 666,297 row-days) is NOT summed as globally unique people because cross-day overlap is unmeasured.

### 4.3 Metric Formulas
- **Cost Per Registration (CPR):** `Net Spend / External Registrations` = `274,000 / 2,800 = ₹97.86`
- **Cost Per Attributed Attendee (Attributed CPA):** `Net Spend / Attributed Verified Visitors` = `274,000 / 1,925 = ₹142.34`
- **Overall Cost Per Attendee:** `Net Spend / Total Verified Visitors` = `274,000 / 2,050 = ₹133.66` *(note: denominator includes 125 unattributed walk-ins)*
- **Registration Show-Up Rate:** `Attributed Verified Visitors / External Registrations` = `1,925 / 2,800 = 68.75%`
- **Confirmed Show-Up Rate:** `Attributed Verified Visitors / Confirmed Registrations` = `1,925 / 2,500 = 77.0%`

---

## 5. Historical Findings, Growth Targets & Five Strategies

### 5.1 Key 2025 Diagnostic Findings (Observed Facts)
1. **Severe Paid/Creator Spend Waste:** `Paid Social (C02)` + `Creator Partners (C03)` consumed **₹1,52,000 (55.5% of net spend)** but delivered only **515 visitors (26.8% of attributed)** at **50.0% show-up** and **₹273.5 / ₹337.1 CPA**, with **12.2% / 8.8% opt-out rates**.
2. **Intent Signals vs Passive Email Blasts (SciPy Chi-Square, $n=2,800$):**
   - `brochure_download`: **74.7%** show-up vs **61.9%** without (**+12.8 pp**, $\chi^2 = 52.86, p = 3.58 \times 10^{-13}$)
   - `event_question_submitted`: **79.4%** vs **68.0%** (**+11.4 pp**, $\chi^2 = 10.11, p = 1.48 \times 10^{-3}$)
   - `nurture_email_opened`: **68.9%** vs **68.7%** (**+0.2 pp**, $p = 0.989$, **zero lift**)
3. **Gate Verification Friction (`C01`):** 50 `denied` (20 later admitted, 30 net blocked) + 30 `pending/unverified` scanner check-ins = **60 confirmed C01 registrants never admitted at the gate**.

### 5.2 2026 Growth Targets & Capacity Guardrails (Modeled Projections)
- **Venue & Budget Constraints:** 4,000 unique 2-day capacity, 2,800 concurrent daily cap, 90-day cycle, ₹4,00,000 hard budget cap.
- **2026 Base Case:** **3,200 unique verified visitors (+56.1% vs 2025)** from 4,000 registrations (3,050 attributed + 150 walk-ins) on ₹3,55,000 spend (₹20,000 reserve below ₹3.75L; Attributed CPA **₹116.39**).
- **2026 Stretch Target:** **3,850 unique verified visitors (+87.8% vs 2025, 96.3% of venue cap)** from 4,550 registrations (3,670 attributed + 180 walk-ins) on ₹4,00,000 budget (Attributed CPA **₹108.99**).

### 5.3 Ranked 5 Strategies (RICE = `(Reach × Impact × Confidence) / Effort`)
| Rank | Strategy | RICE | Decision | Base Budget | Base Visitors (Delta vs 2025) | Stretch Visitors |
|---:|---|---:|---|---:|---:|---:|
| 1 | Inter-College Club & Squad Passes (`C04 2.0`) | 90.0 | **Double Down** | ₹95,000 | 1,050 (+665) | 1,250 |
| 2 | Buddy Referral Loop & QR Gate Fast-Track (`C05+Ops`) | 72.0 | **Double Down** | ₹75,000 | 750 (+475) | 900 |
| 3 | Intent-Gated Programme Hub, SEO & AMAs (`C06+C07`) | 54.0 | **Scale Selectively** | ₹50,000 | 520 (+160) | 620 |
| 4 | Show-Up Micro-Ambassador Pods (`C01 2.0`) | 30.0 | **Iterate** | ₹60,000 | 480 (+90) | 580 |
| 5 | Paid Social & Macro-Creators → Retargeting Cap (`C02+C03`) | 9.6 | **Deprioritize (-64% spend)** | ₹55,000 | 250 (-265 cut) | 320 |
| — | Reserve / Gate & Test Ops + Unattributed Walk-ins | — | — | ₹20,000 | 150 (+25) | 180 |
| **Total** | **Reconciled Portfolio (No Double Counting)** | — | — | **₹3,55,000** | **3,200 (+1,150)** | **3,850 (+1,800)** |

---

## 6. Growth Center Product Architecture & Tools Used
- **Backend & Persistence:** Python 3.14, Starlette, Uvicorn, SQLite (`data/app_db/growth_center.db`) with input validation & audit logging
- **Data Analysis & Visualization:** Pandas, NumPy, SciPy, OpenPyXL, Matplotlib, PyMuPDF (`fitz`), Jupyter (`nbformat`, `nbclient`), Headless Google Chrome (HTML-to-PDF slide rendering)
- **Frontend:** Responsive Warm Alabaster & Antique Gold SPA (`#FAF7F0` / `#FFFFFF` / `#ECE4D2` / `#A87B1F`, `app/static/`) with interactive SVG hover tooltips, column sorting, multi-filter search, CSV export, and toast notifications
- **Embedded AI Growth Analyst (`app/ai_analyst.py`):**
  - Deterministic Python query, multi-campaign comparison, and what-if engine reading **live SQLite state** + **preserved 2025 Excel metrics** on every turn.
  - Optional Google Gemini synthesis (`GEMINI_API_KEY` via `.env` or UI key drawer) layered on top of deterministic numbers, with transparent warning surfacing if an invalid key or API error occurs.
  - Explicit **user-confirmation gate** (`pending_actions` table) before writing tasks or budget changes, plus session reset (`/api/ai/clear`).
  - Honest detection and refusal of unsupported queries (demographics, sponsor cash receipts, cross-day unique reach, causal proof).

---

## 7. Project Structure
```text
risalabs/
├── Attendee Dataset.xlsx                          # Untouched original Challenge A workbook
├── Sponsor Dataset (1).xlsx                       # Untouched original Challenge B workbook
├── IIT BHU - RISA Labs Growth APM Assignment.pdf  # Original assignment prompt
├── README.md                                      # This file
├── requirements.txt
├── .env.example
├── data/
│   ├── processed/                                 # Cleaned CSV exports (attendee/ & sponsor/)
│   └── app_db/growth_center.db                    # Persistent SQLite database
├── notebooks/
│   ├── 01_attendee_eda_and_model.ipynb            # Executed Challenge A notebook
│   └── 02_sponsor_eda_comparison.ipynb            # Executed Challenge B audit notebook
├── src/
│   ├── data_loader.py                             # Deduplication & Excel loading
│   ├── metrics_engine.py                          # Deterministic KPIs, funnel & 2026 model
│   ├── analytics.py                               # SciPy chi-square & cohort tests
│   ├── validation.py                              # 22 automated reconciliation checks
│   ├── generate_charts.py                         # Publication-grade charts
│   └── build_strategy_pdf.py                      # Generates 3-slide PDF & PNG previews
├── app/
│   ├── main.py                                    # Starlette REST API & SPA host
│   ├── db.py                                      # SQLite schema, seed, live KPI calculator
│   ├── ai_analyst.py                              # Grounded AI Analyst + confirmation workflow
│   └── static/                                    # index.html, styles.css, app.js
├── outputs/
│   ├── CampusFest_Growth_Strategy_3Slides.pdf     # Deliverable 1 (Exactly 3 slides)
│   ├── charts/                                    # Saved PNG visualizations
│   └── slide_previews/                            # Rendered slide verification PNGs
└── documentation/
    ├── assignment_understanding.md
    ├── data_quality_and_comparison.md
    ├── execution_plan.md
    └── final_audit.md
```

---

## 8. Setup, Run & Access Instructions

### 8.1 Installation & Data Validation
```powershell
pip install -r requirements.txt
python -m src.data_loader
python -m src.validation
```

### 8.2 Launch the Working Growth Center Demo
```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open **`http://127.0.0.1:8000`** in your browser. *(No login required; optional `GEMINI_API_KEY` can be set in `.env` or in the AI drawer's `API Key` toggle. Everything works deterministically without an API key.)*

### 8.3 Deploy to Vercel
Pre-configured via [`api/index.py`](api/index.py), [`vercel.json`](vercel.json), [`.vercelignore`](.vercelignore), and lean [`requirements.txt`](requirements.txt) (offline notebook/PDF deps are in [`requirements-dev.txt`](requirements-dev.txt)). See [`DEPLOYMENT.md`](DEPLOYMENT.md) for CLI and GitHub deployment instructions.

---

## 9. How to Test the Embedded AI Growth Analyst
1. **Diagnose Bottleneck:** Ask *"Which campaign is underperforming and what is our biggest bottleneck?"* → AI cites live `GC-05` (Rs 367.4 CPA, 53.9% show-up, 10.6% opt-out) vs `GC-01` (Rs 78.9 CPA, 85.0% show-up).
2. **Follow-Up Context:** Ask *"Tell me more about its metrics and thresholds"* → AI tracks `GC-05` from conversation context.
3. **Insight-to-Action with Confirmation:** Ask *"Turn that recommendation into a task"* → AI displays a **Pending Action** confirmation card and waits without writing to SQLite. Click **Confirm & Execute** (or reply *"Confirm"*) → Task is written to SQLite, task counter updates, and audit log records it.
4. **Live Data Mutation Check:** Edit `GC-05` status to `paused` in **Manage Campaigns**, save, and ask *"Check GC-05"* → AI immediately reports `PAUSED` and updated budget/CPA.
5. **2025 Original Dataset Query:** Ask *"How did C04 perform in 2025 and what was the brochure download lift?"* → AI reports `385` verified visitors, `85.6%` show-up, `Rs 80.52` CPA, and `+12.8pp` lift ($p = 3.58 \times 10^{-13}$).
6. **Missing-Data Honesty Test:** Ask *"What is the gender and college name breakdown of attendees?"* or *"How much sponsorship cash was collected?"* → AI explicitly explains the missing fields and refuses to fabricate figures.

---

## 10. Known Limitations
1. **Simulated 2026 Mid-Cycle Workspace:** The live editable Growth Center tracks simulated 2026 campaigns (`GC-01`–`GC-05`) built on 2025 empirical unit economics; the untouched 2025 dataset remains separately inspectable in Tab 5 and via AI queries.
2. **Observational Attribution Only:** 2025 campaign attribution is first-touch/registration-source, not randomized incrementality.
3. **Missing Demographics & Cross-Day Reach:** `People` contains no college/age/gender fields, and `Daily Marketing` `reported_reach` cannot be deduplicated across days.
4. **Local Demo Hosting:** Delivered as a locally runnable web application (`127.0.0.1:8000`) rather than a public cloud URL because no external hosting credentials were configured in this environment.
