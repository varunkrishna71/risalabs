# Phase 2: Data Quality Audit, Reconciliation & Challenge Selection

## 1. Challenge A (`Attendee Dataset.xlsx`) – Data Quality & Reconciliation

### 1.1 Deduplication & Exclusion Rules (Per `Field guide` & `Read me`)
| Worksheet | Raw Rows | Deduplication Key | Duplicate IDs Removed | Clean Rows | Notes |
|---|---:|---|---:|---:|---|
| `Campaigns` | 7 | `campaign_id` | 0 | 7 | Static campaign definitions (`C01`–`C07`) |
| `Daily Marketing` | 483 | `activity_id` | 2 (exact retries) | 481 | Covers 2025-01-20 to 2025-04-18; includes 4 negative credit/adjustment rows (-₹6,500) |
| `People` | 3,685 | `person_id` | 0 | 3,685 | 3,625 `external`, 40 `internal`, 10 `staff`, 10 `test` |
| `Interest and Engagement` | 11,650 | `interaction_id` | 0 | 11,650 | All 11,650 belong to 3,500 unique `external` people |
| `Registrations` | 2,840 | `registration_id` | 0 | 2,840 | 2,800 `external` + 40 `internal` (1 registration per person) |
| `Registration History` | 5,911 | `history_id` | 4 (exact retries) | 5,907 | Full-state status versions; latest eligible version used |
| `Check-ins` | 3,390 | `event_id` | 20 (exact retries) | 3,370 | 3,330 external events, 20 internal, 10 staff, 10 test |

### 1.2 Observed 2025 Overall Performance vs Revised Target (`2025-03-15`)
- **Identified External People:** **3,625** vs Target **3,600** (**100.7%**, +25). Comprises 3,500 campaign-attributed leads + 125 unattributed `walk_in` external people. (Excludes 40 internal, 10 staff, 10 test).
- **External Registrations:** **2,800** vs Target **3,200** (**87.5%**, -400). Excludes 40 `internal` registrations on `C06`.
  - Latest Registration Status (external): **2,500 confirmed** (89.3%), **183 cancelled** (6.5%), **88 waitlisted** (3.1%), **29 interested** (1.0%).
- **Unique Verified External Visitors:** **2,050** vs Target **2,200** (**93.2%**, -150).
  - Comprises **1,925 campaign-attributed registered visitors** + **125 unattributed external walk-ins** (0 overlap).
  - Total verified external check-in events = **3,250** across 2,050 unique people (725 attended both days, 705 Day 1 only, 620 Day 2 only).
  - **Excluded/Non-admitted external check-ins:** 50 `denied/verified` (all C01 on Apr 12 — 20 later admitted, 30 never admitted) + 30 `pending/unverified` (all C01 on Apr 13 — 0 admitted). **60 confirmed C01 registrants blocked/unverified at the gate!**
- **Marketing Budget Utilization:** Net spend **₹274,000** (₹280,500 gross debits − ₹6,500 credits) vs **₹300,000** approved revised budget (**91.3%** utilized, ₹26,000 unspent).
- **Overall Cost Metrics (2025 Baseline):**
  - Cost per External Registration = ₹274,000 / 2,800 = **₹97.86**
  - Cost per Attributed External Attendee = ₹274,000 / 1,925 = **₹142.34**
  - Overall Cost per Verified External Attendee = ₹274,000 / 2,050 = **₹133.66** (note: numerator is campaign spend while denominator includes 125 unattributed walk-ins).

### 1.3 Campaign-Wise Reconciliation (`Attendee Dataset.xlsx`, External Only)
| ID | Campaign | Net Spend (₹) | Impressions | Clicks | Sessions | Reg Starts | ID Leads | Ext Regs | Confirmed | Verified Visitors | Show-Up % (of Regs) | CPR (₹) | CPA (₹) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C01 | Campus Ambassadors | 42,000 | 136,929 | 4,862 | 3,685 | 968 | 600 | 520 | 480 | 390 | 75.0% | 80.8 | 107.7 |
| C02 | Paid Social | 93,000 | 325,693 | 6,867 | 5,282 | 1,145 | 960 | 680 | 580 | 340 | 50.0% | 136.8 | 273.5 |
| C03 | Creator Partners | 59,000 | 209,666 | 5,274 | 4,066 | 720 | 490 | 350 | 290 | 175 | 50.0% | 168.6 | 337.1 |
| C04 | College Partnerships | 31,000 | 150,205 | 6,736 | 5,246 | 841 | 500 | 450 | 420 | 385 | 85.6% | 68.9 | 80.5 |
| C05 | Student Referrals | 19,000 | 72,438 | 3,453 | 2,575 | 679 | 410 | 350 | 320 | 275 | 78.6% | 54.3 | 69.1 |
| C06 | Organic Search | 14,000 | 68,402 | 2,404 | 1,893 | 714 | 290 | 250 | 225 | 195 | 78.0% | 56.0 | 71.8 |
| C07 | Community Groups | 16,000 | 65,682 | 2,474 | 1,898 | 481 | 250 | 200 | 185 | 165 | 82.5% | 80.0 | 97.0 |
| — | **Campaign Subtotal** | **274,000** | **1,029,015** | **32,070** | **24,645** | **5,548** | **3,500** | **2,800** | **2,500** | **1,925** | **68.8%** | **97.9** | **142.3** |
| — | Unattributed Walk-ins | 0 (unknown) | — | — | — | — | 125 | 0 | 0 | 125 | — | — | — |
| — | **Total External** | **274,000** | **1,029,015** | **32,070** | **24,645** | **5,548** | **3,625** | **2,800** | **2,500** | **2,050** | **68.8%*** | **97.9** | **133.7** |

*\*Overall registered show-up rate = 1,925 / 2,800 = 68.75% (or 1,925 / 2,500 confirmed = 77.0%).*

### 1.4 Key Diagnostic Bottlenecks in Challenge A
1. **Severe Spend Misallocation:** `Paid Social` (C02) + `Creator Partners` (C03) consumed **₹152,000 (55.5% of net spend)** but delivered only **515 visitors (26.8% of attributed visitors)** at **₹273.5 and ₹337.1 CPA**, vs **₹69.1–₹80.5 CPA** for `Student Referrals`, `Organic Search`, and `College Partnerships`.
2. **Post-Registration Show-Up Gap (C02 & C03):** Both C02 and C03 suffer a **50.0% registration-to-attendance drop-off** ($\chi^2 = 280.43, p = 1.27 \times 10^{-57}$ across campaigns) and high cancellations/waitlists (13.2%–15.4% combined) plus high nurture opt-out rates (12.2% in C02, 8.8% in C03).
3. **Passive Email Nurture Ineffectiveness:** Nurture email opens (68.9% vs 68.7%, $p = 0.989$) and clicks (69.1% vs 68.7%, $p = 0.963$) show **zero lift** on attendance, whereas **brochure downloads** (+12.8 pp lift, $p = 3.58 \times 10^{-13}$) and **event question submissions** (+11.4 pp lift, $p = 0.0015$) strongly predict actual attendance.
4. **Gate Verification Friction on Campus Ambassadors (C01):** 60 confirmed C01 registrants who reached the venue gate were denied (30 net) or left `pending/unverified` (30), costing 60 immediate visitors (enough to bring total attendance to 2,110).

---

## 2. Challenge B (`Sponsor Dataset (1).xlsx`) – Data Quality & Reconciliation

### 2.1 Deduplication & Funnel Summary
- **Deduplication:** `Sponsor interactions`: 953 → 950 (3 retries); `Brand qualification`: 434 → 433 (1 retry); `Opportunity history`: 230 → 228 (2 retries). All other sheets had 0 ID duplicates.
- **Funnel Totals:**
  - Total Prospective Brands: **180** (270 contacts).
  - Brands with Outreach / Inbound / Intro: **180** (950 total interaction events).
  - Unique Brands with Positive Reply: **74**; Meetings Held: **60**.
  - Latest Brand Qualification: **60 qualified** (beat revised target of 55), 28 engaged, 63 dormant, 21 unqualified, 8 unreviewed.
  - Partner Opportunities (58 total across 57 brands; 1 brand had 2): **24 `partner_confirmed`** (missed revised target of 28 by 4), 8 negotiating, 6 proposal_sent, 6 contacted, 6 prospecting, 7 lost, 1 withdrawn.
  - **Confirmed Partnership Face Value:** **₹2,240,000** total (**₹2,000,000 cash** across 20 deals, avg ₹100,000; **₹240,000 in-kind** across 4 deals, avg ₹60,000).
- **Channel Concentration Bottleneck:** `SC01` (Brand Discovery Email), `SC03` (Brand Leader LinkedIn), and `SC06` (Past Conversation Revival) generated **782 interactions (82.3%) and 33 opportunities (56.9%)** with **0 confirmed deals**. All 24 confirmed partnerships came from `SC02` Warm Partner Introductions (8), `SC04` Partner Interest Form (7), and `SC05` Creator Network Referrals (9).
- **Critical Data Gaps Blocking Challenge B:**
  1. **ZERO cash collection evidence:** No payment receipts, invoices, payment dates, or collected amounts exist anywhere in the workbook.
  2. **ZERO marketing/outreach spend data:** No budget or cost fields exist to compute CAC or ROI.

---

## 3. Challenge Comparison Matrix & Selection Decision

| Evaluation Criteria | Challenge A – Attendee Growth | Challenge B – Sponsorship Growth |
|---|---|---|
| **Data Availability** | 11 sheets; 3,685 people, 11,650 engagement events, 2,840 registrations, 3,390 check-ins, 483 daily marketing rows | 12 sheets; 180 brands, 270 contacts, 953 interactions, 58 opportunities |
| **Historical Performance** | 2,050 verified visitors vs 2,200 target (93.2%); 2,800 ext regs vs 3,200 (87.5%) | 60 qualified vs 55 target; 24 confirmed vs 28 target (₹22.4L face value) |
| **Funnel Completeness** | Complete 7-stage funnel from impressions & clicks through verified gate entry | Complete through `partner_confirmed`, but stops before payment/cash receipt |
| **Conversion Analysis** | Rich statistical power ($n=2,800$); significant channel & intent-signal differences ($p < 10^{-12}$) | Small sample ($n=58$ opps, 24 wins); 3 channels had 0% close rate |
| **Budget/Spend Information** | Full daily INR spend ledger (₹280,500 gross, -₹6,500 credits, ₹274,000 net vs ₹300,000 budget) | **None.** Zero campaign spend or cost data |
| **Actual Outcome Tracking** | Verified physical entry (`admitted` + `verified`, scanner vs manual, Day 1 & Day 2) | Confirmed deal status only; no fulfillment or post-close payment data |
| **Cash Collection Evidence** | N/A (objective is physical attendance) | **Missing.** Explicitly no bank receipt or cash collected records |
| **Data Limitations** | Unattributed walk-ins (125), non-summable daily reach, no demographics | Missing core objective variable (cash collected) and missing spend data |
| **Quantitative Modelling Potential** | High: budget reallocation, CPA/CPR elasticity, show-up lift, gate capacity | Low without inventing both cash-collection curves and acquisition costs |
| **Product/AI Demonstration Potential** | High: daily trends, spend credits, funnel diagnosis, what-if budget shifts, task execution | Limited: cannot answer ROI, CAC, or actual cash-collected questions from data |

### Final Selection: **Challenge A – Attendee Growth**
**Rationale:** Challenge A has complete end-to-end funnel data, a real daily financial ledger with credits/adjustments, verified physical attendance records (`admitted` + `verified`), and sufficient statistical sample size ($n=3,625$ external people) to diagnose real bottlenecks without fabricating core target metrics. Challenge B lacks both cash-collection receipts (its core objective) and campaign cost data. All subsequent strategy slides, Growth Center analytics, and AI Copilot grounding focus exclusively on **Challenge A**, while Challenge B remains preserved solely in this comparison audit.
