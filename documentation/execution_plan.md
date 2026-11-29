# Phase 3: Complete Execution Plan (Challenge A – Attendee Growth)

## 1. Strategic Framework & City Selection
- **Selected City:** **Bengaluru (Bangalore Urban), Karnataka**
  - *External Evidence (AISHE, Ministry of Education):* Bangalore Urban ranks **#1 in India** for highest concentration of colleges (**1,148 colleges**), inside a state with **2.76M+ higher education students** and **41.8% GER** (vs 30.0% national GER). Prominent multi-day Bengaluru fests routinely draw 5,000–30,000+ footfall across dense engineering, management, and arts/science clusters.
  - *Target Segments (3 Prioritized Tiers within Bengaluru's ~650,000 estimated commuting college student TAM):*
    1. **Tier 1 – Intra-City Tech, Design & Management Clubs (~180,000 SAM):** Highest baseline show-up (85.6% in `C04` College Partnerships) and lowest CPA (₹80.5).
    2. **Tier 2 – Peer-Referred & Campus Ambassador Networks (~250,000 SAM):** High trust & social commitment (75.0%–78.6% show-up in `C01`/`C05`, ₹69–₹108 CPA).
    3. **Tier 3 – Broad Metro Student Discovery (`Organic` + `High-Intent Social/Creators`, ~220,000 SAM):** High reach volume, requires strict intent-gating to fix 2025's 50% no-show rate.

## 2. Next-Edition Quantitative Growth Model (90-Day Cycle, Budget Cap: ₹4,00,000, Venue Capacity: 4,000 Unique / 2,800 Concurrent Daily)
- **2025 Observed Baseline:** ₹2,74,000 net spend → 3,625 external leads → 2,800 external registrations → 2,050 unique verified attendees (1,925 attributed @ ₹142.34 CPA + 125 walk-ins; overall ₹133.66 CPA; 68.8% registered show-up rate).
- **2026 Base Case Target:** **3,200 unique verified attendees (+56.1% vs 2025)** from 4,100 external registrations (74.4% attributed show-up = 3,050 + 150 walk-ins) on ₹3,75,000 spend (**₹122.95 attributed CPA** / **₹117.19 overall CPA**). Achievable by reallocating 55.5% of wasted paid/creator spend into high-converting campus/referral loops, fixing gate verification friction, and enforcing pre-event intent activation.
- **2026 Stretch Target:** **3,850 unique verified attendees (+87.8% vs 2025, 96.3% of 4,000 unique venue cap)** from 4,700 registrations (78.1% attributed show-up = 3,670 + 180 walk-ins) on ₹4,00,000 budget (**₹108.99 attributed CPA** / **₹103.90 overall CPA**). Requires full viral referral multiplier + inter-college squad pass traction without exceeding the 2,800/day concurrent gate cap (managed via Day 1/Day 2 slot balancing).

## 3. Five Ranked Strategies (RICE Prioritization: `(Reach × Impact × Confidence) / Effort`)
1. **Rank 1 (RICE 90.0) – Inter-College Club & Squad Passes (`College Partnerships 2.0`):** Tiered 4-pack group passes & club showcases across 40+ Bengaluru colleges. **Double Down.** (+750 incremental attendees over 2025 C04 baseline; Budget ₹85,000; Timeline Wk 1–10).
2. **Rank 2 (RICE 72.0) – Double-Sided "Bring-a-Buddy" Referral Loop + Gate QR Fast-Track (`Student Referrals + Check-in Fix`):** Post-registration instant squad invite + offline QR cache & manual override SOP to eliminate 2025's 60 denied/pending C01 gate failures. **Double Down.** (+520 incremental attendees; Budget ₹65,000; Timeline Wk 2–12).
3. **Rank 3 (RICE 54.0) – High-Intent Programme Discovery & SEO (`Organic + Intent-Gated Nurture`):** Replace passive email blasts ($p=0.989$ zero lift) with interactive schedule/brochure + Q&A AMA triggers (+12.8 pp show-up lift observed) & campus search SEO. **Scale Selectively.** (+280 incremental attendees; Budget ₹45,000; Timeline Wk 1–12).
4. **Rank 4 (RICE 30.0) – Micro-Campus Ambassador Pods with Verified-Show-Up Incentives (`Ambassadors Rebuilt`):** Shift ambassador payouts from raw registrations to *verified gate check-ins* with 48h pre-event RSVP confirmation. **Iterate / Conditional.** (+250 incremental attendees; Budget ₹95,000; Timeline Wk 2–11).
5. **Rank 5 (RICE 9.6) – Broad Paid Social & Macro-Creator Ads (`Paid Social / Creator Restructuring`):** **Deprioritize / Cap & Pivot.** 2025's ₹1.52L spend yielded ₹273.5–₹337.1 CPA and 50% no-show. Cut budget by 44% (to ₹85,000 Base / ₹1,10,000 Stretch) and restrict solely to lookalike retargeting of brochure-downloaders & deadline urgency; kill broad awareness ads if CPA > ₹180 at Week 4.

*(Deduplication rule against double-counting: Every incremental attendee is assigned exclusively via first-touch campaign attribution; cross-channel touches count once under primary source, keeping attributed sum = 3,050 Base / 3,670 Stretch plus 150 / 180 unattributed walk-ins.)*

## 4. Growth Center Product Architecture
- **Backend:** Python 3.14 + Starlette + Uvicorn REST API (`app/main.py`) + SQLite persistence (`data/app_db/growth_center.db`) + Deterministic Metrics & Analytics Engine (`src/metrics_engine.py`, `src/analytics.py`).
- **Dual-Mode Data Preservation:**
  1. **Live Active Plan (`2026 Growth Center Simulation` — clearly labeled simulated/editable):** Pre-seeded with the 5 prioritized strategy campaigns + targets + 12 actionable tasks; supports full CRUD, budget edits, status changes, and task execution with persistent SQLite updates.
  2. **Historical Baseline (`CampusFest 2025 Original Dataset` — read-only preserved):** Loaded directly from `Attendee Dataset.xlsx` (deduplicated per Field Guide), viewable via a mode toggle in the dashboard and always queryable by the AI Growth Analyst for historical comparisons and testing!
- **Embedded AI Growth Analyst (`app/ai_analyst.py`):**
  - Deterministic Python query/calculation engine reading live SQLite state + preserved 2025 Excel metrics (zero hallucinated arithmetic).
  - Supports optional Gemini API key (`GEMINI_API_KEY` in `.env` or UI) while working 100% deterministically out-of-the-box without requiring an external key.
  - Multi-turn conversation memory in SQLite (`chat_messages`), explicit confirmation workflow (`pending_action`) before creating/updating tasks or campaigns, and strict missing-data honesty for unanswerable questions.
- **Frontend:** Responsive dark-slate/indigo executive Growth Command Center (`app/static/index.html`, `styles.css`, `app.js`) with ECharts/Chart.js visualizations, funnel view, diagnosis panel, scenario simulator, campaign & task manager, and embedded AI Copilot drawer.
