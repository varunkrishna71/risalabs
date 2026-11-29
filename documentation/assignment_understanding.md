# Phase 1: Assignment Understanding & Requirements Breakdown

## 1. Assignment Context & Core Objective
RISA Labs asks the candidate to act as the Growth Product Manager responsible for driving the success of **CampusFest**, a major 2-day college festival in a **Tier 1 Indian city**, under limited time, budget, and team resources.

Candidates must **choose ONE of two challenges**:
- **Challenge A – Attendee Growth:** Maximize the number of people who actually attend the festival (verified unique external visitors).
- **Challenge B – Sponsorship Growth:** Maximize sponsorship cash collected before the festival.

## 2. Evaluation Rubric (From Assignment PDF)
| Weight | Evaluation Focus |
|---|---|
| **20%** | Ambition & quantitative reasoning (evidence-backed growth targets, audience/sponsor selection, funnel math, realistic assumptions, stretch potential) |
| **20%** | Creative ideas, prioritization & tradeoffs (5 differentiated ideas, informed bets, realistic constraints, contribution estimates, clear reasons to deprioritize alternatives) |
| **15%** | Experimentation & adaptability (leading indicators, early success/failure signals, measurable scale/change/stop thresholds, sensible next actions) |
| **20%** | Dashboard & management functionality (accurate, updated funnel analytics, usable campaign & task tracking, saved changes, functioning insight-to-action workflow) |
| **20%** | Embedded AI chatbot utility (grounded answers using current data, reliable calculations, useful diagnosis & recommendations, execution support, honest handling of uncertainty) |
| **5%** | Ownership & communication (clear explanation of decisions, implementation, tools, data sources, testing, and limitations) |

## 3. Challenge-by-Challenge Requirement Decomposition

### Challenge A: Attendee Growth
- **Problem Statement:** Maximize unique verified external physical attendees across a 2-day Tier 1 city college festival while managing registration drop-off, no-shows, gate check-in friction, and a capped marketing budget.
- **Business Objective:** Convert awareness and digital/campus leads into verified physical attendance at sustainable Cost Per Attributed Attendee (CPA).
- **Dataset Scope (`Attendee Dataset.xlsx`):** 11 sheets (`Read me`, `Field guide`, `Event`, `Targets`, `Campaigns`, `Daily Marketing`, `People`, `Interest and Engagement`, `Registrations`, `Registration History`, `Check-ins`) covering 15 Jan – 20 Apr 2025 for fictional `CampusFest 2025` (12–13 Apr 2025).
- **Required Funnel & KPIs:** Impressions → Clicks → Landing Page Sessions → Registration Starts → Identified External People → Completed Registrations → Latest Confirmed Registrations → Verified External Check-ins (`admitted` + `verified`), plus Net Marketing Spend (`debits - credits`), CPR, Attributed CPA, Overall CPA, Show-up Rate, Cancellation Rate, Opt-out Rate.
- **Key Data Limitations:**
  - `reported_reach` is daily platform-reported reach without cross-day deduplication (cannot be summed into globally unique reach).
  - `impressions`, `clicks`, `landing_page_sessions`, `registration_starts` are anonymous aggregate counts, not unique people.
  - 125 external walk-in visitors have no `registration_id` and no `campaign_id` (unattributed; does not mean zero acquisition cost).
  - No demographic fields (age, gender, specific college name, year of study) exist in `People`.
  - No causal incrementality experiment exists in the 2025 dataset (attribution is observational first-touch / registration-source).

### Challenge B: Sponsorship Growth
- **Problem Statement:** Maximize sponsorship cash collected prior to the festival through brand outreach, qualification, proposals, and deal closing.
- **Business Objective:** Convert prospective brand contacts into confirmed, cash-collected sponsorships before festival start.
- **Dataset Scope (`Sponsor Dataset (1).xlsx`):** 12 sheets (`Read me`, `Field guide`, `Event`, `Targets`, `Brands`, `Sponsor contacts`, `Sponsor campaigns`, `Sponsor interactions`, `Brand qualification`, `Partner opportunities`, `Opportunity history`, `Sponsor activations`) covering 180 brands, 270 contacts, 6 campaigns, 58 opportunities.
- **Required Funnel & KPIs:** Prospective Brands → Contacted Brands → Positive Replies / Meetings Held → Latest Qualified Brands → Opportunities by Stage → Confirmed Partnerships → Cash vs In-Kind Face Value → Cash Collected.
- **Critical Data Limitations:**
  - **Zero cash collection / bank receipt / payment date evidence:** `confirmed_value_inr` is explicitly documented as reported partnership value and *"not cash collected"*.
  - **Zero campaign cost / spend data:** `Sponsor campaigns` has no budget or spend column, preventing sponsor CAC or ROI calculation.
  - **Causal limits on activations:** 3 `Sponsor activations` rows record associations to attendee campaigns (`C03`, `C04`, `C07`), not causal uplift.

## 4. Deliverable Requirements
1. **Exactly 3-Slide Strategy PDF** (with candidate name on Slide 1):
   - Slide 1: *How High Can You Aim?* (City justification, audience segments & TAM, quantitative funnel, acquisition costs, capacity constraints, base case & stretch target).
   - Slide 2: *Where Will You Place Your Bets?* (5 ranked strategies, incremental contribution, budget/resources/timeline, test plan & KPIs, prioritization framework, explicit double-down vs deprioritize decisions, overlap/double-counting controls).
   - Slide 3: *How Will You Know What's Working?* (Critical variables & risks per idea, leading indicators, measurable scale/change/stop thresholds, corrective actions, dashboard & AI decision support + workflow example).
2. **Working Growth Center Product:** Analytics dashboard, diagnosis, decision support, persistent campaign & task management, and data-grounded AI Growth Analyst & Copilot (with user-confirmed execution, follow-up context, honest uncertainty, and access to the original dataset).
3. **Comprehensive README.md:** Research, city selection, assumptions, detailed calculations, data sources, prioritization framework, architecture, setup/run instructions, AI testing guide, validation, and known limitations.
