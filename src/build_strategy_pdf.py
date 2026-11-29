"""Generate the exact 3-slide executive Strategy PDF via Headless Chrome and verify page count."""
from __future__ import annotations

import subprocess
from pathlib import Path
import fitz  # pymupdf

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "outputs"
CHARTS_DIR = OUT_DIR / "charts"
HTML_PATH = OUT_DIR / "strategy_slides.html"
PDF_PATH = OUT_DIR / "CampusFest_Growth_Strategy_3Slides.pdf"
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def build_html() -> str:
    c1 = (CHARTS_DIR / "01_cpa_vs_showup.png").as_uri()
    c2 = (CHARTS_DIR / "02_funnel_2025_vs_2026.png").as_uri()
    c3 = (CHARTS_DIR / "03_signal_lift.png").as_uri()
    c4 = (CHARTS_DIR / "04_strategy_bridge_2026.png").as_uri()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>CampusFest Bengaluru — Growth Strategy (Challenge A)</title>
<style>
  @page {{
    size: 13.333in 7.5in;
    margin: 0;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    color: #0f172a;
    background: #ffffff;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .slide {{
    width: 13.333in;
    height: 7.5in;
    padding: 0.32in 0.42in 0.26in;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
    break-after: page;
    overflow: hidden;
    background: #ffffff;
    position: relative;
  }}
  .slide:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}
  .header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    border-bottom: 2.5px solid #1e3a8a;
    padding-bottom: 6px;
    margin-bottom: 8px;
  }}
  .kicker {{
    font-size: 9.5pt;
    font-weight: 700;
    color: #2563eb;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }}
  .header h1 {{
    font-size: 18pt;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.15;
  }}
  .header-right {{
    text-align: right;
    font-size: 8.8pt;
    color: #334155;
  }}
  .header-right strong {{ color: #0f172a; font-size: 9.5pt; }}
  .pill {{
    display: inline-block;
    padding: 2px 7px;
    border-radius: 999px;
    font-size: 7.5pt;
    font-weight: 700;
  }}
  .pill-blue {{ background: #dbeafe; color: #1e40af; }}
  .pill-green {{ background: #dcfce7; color: #166534; }}
  .pill-amber {{ background: #fef3c7; color: #92400e; }}
  .pill-red {{ background: #fee2e2; color: #991b1b; }}
  .pill-slate {{ background: #e2e8f0; color: #334155; }}

  .grid-2 {{ display: grid; grid-template-columns: 1.05fr 1.15fr; gap: 12px; flex: 1; min-height: 0; }}
  .grid-2-eq {{ display: grid; grid-template-columns: 1.38fr 0.88fr; gap: 12px; flex: 1; min-height: 0; }}
  .col {{ display: flex; flex-direction: column; gap: 7px; min-height: 0; }}

  .box {{
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 8px 10px;
    background: #f8fafc;
  }}
  .box-white {{ background: #ffffff; }}
  .box-title {{
    font-size: 9.5pt;
    font-weight: 800;
    color: #1e3a8a;
    margin-bottom: 4px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 6px;
  }}
  .kpi {{
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 6px 9px;
    background: #f8fafc;
  }}
  .kpi-accent {{ background: #eff6ff; border-color: #93c5fd; }}
  .kpi-green {{ background: #ecfdf5; border-color: #6ee7b7; }}
  .kpi .lbl {{ font-size: 7.5pt; font-weight: 700; color: #475569; text-transform: uppercase; }}
  .kpi .val {{ font-size: 14pt; font-weight: 800; color: #0f172a; margin: 1px 0; }}
  .kpi .sub {{ font-size: 7.5pt; color: #475569; }}

  ul.compact {{ padding-left: 14px; font-size: 8.3pt; line-height: 1.35; color: #1e293b; }}
  ul.compact li {{ margin-bottom: 2.5px; }}
  p.sm {{ font-size: 8.3pt; line-height: 1.35; color: #1e293b; }}

  table {{ width: 100%; border-collapse: collapse; font-size: 7.6pt; }}
  th, td {{ padding: 3px 5px; border-bottom: 1px solid #e2e8f0; text-align: left; vertical-align: top; }}
  th {{ background: #f1f5f9; color: #334155; font-weight: 800; font-size: 7.3pt; text-transform: uppercase; }}

  .chart-img {{
    width: 100%;
    height: auto;
    max-height: 1.98in;
    object-fit: contain;
    display: block;
    margin: 0 auto;
  }}
  .chart-img-sm {{
    width: 100%;
    height: auto;
    max-height: 1.72in;
    object-fit: contain;
    display: block;
    margin: 0 auto;
  }}

  .workflow-steps {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 6px;
    margin-top: 4px;
  }}
  .wf-step {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 6px;
    padding: 5px 6px;
    font-size: 7.4pt;
    line-height: 1.25;
  }}
  .wf-step strong {{ display: block; color: #1e40af; margin-bottom: 2px; font-size: 7.7pt; }}

  .footer {{
    border-top: 1px solid #cbd5e1;
    padding-top: 4px;
    margin-top: 5px;
    display: flex;
    justify-content: space-between;
    font-size: 7.2pt;
    color: #64748b;
  }}
</style>
</head>
<body>

<!-- ==================== SLIDE 1 ==================== -->
<section class="slide">
  <div>
    <div class="header">
      <div>
        <div class="kicker">Slide 1 of 3 · Challenge A: Attendee Growth</div>
        <h1>How High Can You Aim? — Bengaluru 2026 Growth Model</h1>
      </div>
      <div class="header-right">
        <strong>Candidate: Growth APM Submission (IIT BHU)</strong><br/>
        RISA Labs Growth APM Assignment · Selected Track: Challenge A
      </div>
    </div>

    <div class="kpi-strip">
      <div class="kpi">
        <div class="lbl">2025 Observed Baseline</div>
        <div class="val">2,050 Visitors</div>
        <div class="sub">2,800 Ext Regs · Net Spend Rs 2.74L · Attr CPA Rs 142.3</div>
      </div>
      <div class="kpi kpi-accent">
        <div class="lbl">2026 Base Case Target</div>
        <div class="val">3,200 Visitors (+56%)</div>
        <div class="sub">4,000 Regs · 76.3% Show-Up · Rs 3.55L Spend · CPA Rs 116.4</div>
      </div>
      <div class="kpi kpi-green">
        <div class="lbl">2026 Stretch Target</div>
        <div class="val">3,850 Visitors (+88%)</div>
        <div class="sub">4,550 Regs · 80.7% Show-Up · Rs 4.00L Cap · CPA Rs 109.0</div>
      </div>
      <div class="kpi">
        <div class="lbl">Venue &amp; Budget Guardrails</div>
        <div class="val">4,000 Cap / Rs 4.0L</div>
        <div class="sub">2,800 concurrent/day cap · 90-day cycle · Stretch = 96.3% cap</div>
      </div>
    </div>
  </div>

  <div class="grid-2">
    <div class="col">
      <div class="box">
        <div class="box-title">1. Tier 1 City Choice: Bengaluru (Bangalore Urban) <span class="pill pill-blue">AISHE #1 District</span></div>
        <ul class="compact">
          <li><strong>Highest Campus Density in India:</strong> AISHE reports <strong>1,148 colleges</strong> in Bangalore Urban (#1 nationally); Karnataka holds <strong>2.76M+ students</strong> &amp; <strong>41.8% GER</strong> (vs 30.0% India avg).</li>
          <li><strong>Addressable Student TAM (Assumed):</strong> ~650,000 commuting UG/PG students across engineering, design, management &amp; arts clusters linked by Namma Metro/BMTC.</li>
          <li><strong>Why Challenge A Over B:</strong> Attendee data tracks verified check-ins + Rs 2.74L daily spend ledger; Sponsor data has <strong>0 cash receipts</strong> and <strong>0 spend data</strong>.</li>
        </ul>
      </div>

      <div class="box">
        <div class="box-title">2. Prioritized Target Segments (Bengaluru SAM)</div>
        <table>
          <thead><tr><th>Segment</th><th>Est. SAM</th><th>2025 Proof &amp; Prioritization Rationale</th></tr></thead>
          <tbody>
            <tr><td><strong>T1: Tech, Design &amp; Mgmt Clubs</strong></td><td>~180K</td><td><strong>Highest quality:</strong> C04 delivered <strong>85.6% show-up</strong> &amp; <strong>Rs 80.5 CPA</strong>. Squad sign-ups lock attendance.</td></tr>
            <tr><td><strong>T2: Peer Referrals &amp; Pods</strong></td><td>~250K</td><td><strong>Best unit cost:</strong> C05 Rs 69.1 CPA (78.6% show-up); C01 75.0% show-up despite 60 gate blocks.</td></tr>
            <tr><td><strong>T3: Intent Search &amp; Retargeting</strong></td><td>~220K</td><td><strong>Conditional:</strong> C06 Organic (Rs 71.8 CPA); C02/C03 cold ads wasted <strong>55.5% spend at 50% show-up</strong>.</td></tr>
          </tbody>
        </table>
      </div>

      <div class="box box-white">
        <div class="box-title">3. 2025 Funnel Bottlenecks Driving 2026 Assumptions</div>
        <ul class="compact">
          <li><strong>Spend Waste:</strong> Paid Social (C02) + Creators (C03) burned Rs 1.52L (55.5%) for 26.8% of attributed visitors (Rs 274–337 CPA). Reallocating this funds Base Case growth.</li>
          <li><strong>Intent &gt; Passive Nurture:</strong> Brochure downloaders showed <strong>+12.8pp lift</strong> (p=3.6e-13); passive email opens showed <strong>+0.2pp (p=0.989, zero lift)</strong>.</li>
          <li><strong>Gate Loss:</strong> 60 confirmed C01 registrants denied/pending at gate; fixing scanner SOP lifts show-up without extra ad spend.</li>
        </ul>
      </div>
    </div>

    <div class="col">
      <div class="box box-white">
        <div class="box-title">Quantitative Funnel: 2025 Observed vs 2026 Base &amp; Stretch <span class="pill pill-slate">External Only</span></div>
        <img class="chart-img" src="{c2}" alt="Funnel comparison" />
      </div>
      <div class="box box-white">
        <div class="box-title">2025 Channel Efficiency Diagnosis (Bubble = Net Spend)</div>
        <img class="chart-img" src="{c1}" alt="CPA vs Show-up" />
      </div>
    </div>
  </div>

  <div class="footer">
    <span><strong>Sources &amp; Provenance:</strong> Observed 2025 metrics from untouched <em>Attendee Dataset.xlsx</em> (3,625 ext leads, 2,800 regs, 2,050 visitors; 60 non-ext &amp; 26 retry rows excluded). City stats: MoE AISHE Reports.</span>
    <span><strong>Assumption Note:</strong> SAM sizes (~650K) and 2026 conversion/CPA curves are modeled projections; 150 (Base) / 180 (Stretch) walk-ins projected separately.</span>
  </div>
</section>

<!-- ==================== SLIDE 2 ==================== -->
<section class="slide">
  <div>
    <div class="header">
      <div>
        <div class="kicker">Slide 2 of 3 · Strategy Portfolio &amp; Capital Allocation</div>
        <h1>Where Will You Place Your Bets? — Ranked 5-Strategy Portfolio</h1>
      </div>
      <div class="header-right">
        <strong>Framework: RICE Score = (Reach x Impact x Confidence) / Effort</strong><br/>
        Total Base Spend: Rs 3.55L (+Rs 20K reserve) · Stretch: Rs 4.00L
      </div>
    </div>
  </div>

  <div class="box box-white" style="margin-bottom:7px;">
    <table>
      <thead>
        <tr>
          <th style="width:17%;">Rank &amp; Strategy</th>
          <th style="width:8%;">RICE &amp; Bet</th>
          <th style="width:23%;">Concept &amp; Why It Works (2025 Evidence)</th>
          <th style="width:16%;">Base → Stretch Contrib. (vs 2025)</th>
          <th style="width:14%;">Budget, Owner &amp; Timeline</th>
          <th style="width:22%;">Test Design &amp; Monitored KPIs</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>#1. Inter-College Club &amp; Squad Passes</strong> (C04 2.0)</td>
          <td><strong>90.0</strong><br/><span class="pill pill-green">DOUBLE DOWN</span></td>
          <td>4-pack group passes &amp; club showcases across 40+ Bengaluru colleges. Leverages C04's <strong>85.6% show-up</strong> &amp; peer social lock-in.</td>
          <td><strong>1,050 → 1,250</strong> vis<br/>(+665 Base / +865 Stretch)</td>
          <td><strong>Rs 95K</strong> (Str Rs 1.10L)<br/>Meera · Wk 1–10</td>
          <td>A/B test 4-pack vs solo pass across 20 matched clubs. KPIs: Club MOUs, squad redemptions, show-up &ge;82%, CPA &le;Rs 95.</td>
        </tr>
        <tr>
          <td><strong>#2. Buddy Referral Loop &amp; QR Fast-Track</strong> (C05+Ops)</td>
          <td><strong>72.0</strong><br/><span class="pill pill-green">DOUBLE DOWN</span></td>
          <td>Instant post-reg buddy invite + offline QR pre-cache at gates. C05 had lowest CPA (<strong>Rs 69.1</strong>); fixes 2025's <strong>60 gate losses</strong>.</td>
          <td><strong>750 → 900</strong> vis<br/>(+475 Base / +625 Stretch)</td>
          <td><strong>Rs 75K</strong> (Str Rs 90K)<br/>Dev · Wk 2–12</td>
          <td>48h WhatsApp/SMS referral reward vs control; pre-event QR stress test. KPIs: K-factor &ge;0.35, gate denial &lt;1%, CPA &le;Rs 105.</td>
        </tr>
        <tr>
          <td><strong>#3. Intent-Gated Hub, SEO &amp; AMAs</strong> (C06+C07)</td>
          <td><strong>54.0</strong><br/><span class="pill pill-blue">SCALE SELECT.</span></td>
          <td>Replace passive emails (<strong>p=0.989 zero lift</strong>) with interactive schedule/brochure &amp; AMAs (<strong>+12.8pp show-up lift</strong>, p=3.6e-13).</td>
          <td><strong>520 → 620</strong> vis<br/>(+160 Base / +260 Stretch)</td>
          <td><strong>Rs 50K</strong> (Str Rs 55K)<br/>Arjun · Wk 1–12</td>
          <td>Intent-triggered AMA invite vs standard drip. KPIs: Brochure DL &ge;60%, Q&amp;A rate, show-up &ge;80%, opt-out &lt;5%.</td>
        </tr>
        <tr>
          <td><strong>#4. Show-Up Micro-Ambassador Pods</strong> (C01 2.0)</td>
          <td><strong>30.0</strong><br/><span class="pill pill-amber">ITERATE</span></td>
          <td>Pay campus pods per <strong>verified gate check-in</strong> (not raw signup) + 48h RSVP lock. Prevents phantom regs &amp; fixes C01 gate friction.</td>
          <td><strong>480 → 580</strong> vis<br/>(+90 Base / +190 Stretch)</td>
          <td><strong>Rs 60K</strong> (Str Rs 70K)<br/>Meera · Wk 2–11</td>
          <td>Pilot payout-on-entry in 10 pods vs flat fee in 10 pods. KPIs: 48h RSVP confirm %, pod show-up &ge;80%, CPA &le;Rs 125.</td>
        </tr>
        <tr>
          <td><strong>#5. Paid Social &amp; Creators → Retarget Cap</strong> (C02+C03)</td>
          <td><strong>9.6</strong><br/><span class="pill pill-red">DEPRIORITIZE</span></td>
          <td><strong>Cut Rs 97K (-64%)</strong> vs 2025's Rs 1.52L waste. Kill cold awareness ads (50% show-up, Rs 274–337 CPA); run brochure-retargeting only.</td>
          <td><strong>250 → 320</strong> vis<br/>(<strong>-265</strong> intentional cut)</td>
          <td><strong>Rs 55K</strong> (Str Rs 75K)<br/>Nisha · Wk 5–11</td>
          <td>Holdout geo/audience test on brochure retargeting only. KPIs: CPR &le;Rs 145, CPA &le;Rs 220, opt-out &lt;6%.</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="grid-2-eq">
    <div class="box box-white">
      <div class="box-title">2026 Base Case Bridge: +1,150 Net Visitors Without Double-Counting <span class="pill pill-blue">First-Touch Exclusive</span></div>
      <img class="chart-img-sm" src="{c4}" alt="2026 Strategy Bridge" />
    </div>
    <div class="col">
      <div class="box">
        <div class="box-title">Explicit Bets: Double Down vs Cut</div>
        <ul class="compact">
          <li><strong>Double Down (#1 &amp; #2):</strong> Allocate <strong>50.7% of campaign spend (Rs 1.70L)</strong> to Squad Passes &amp; Referrals -> delivers <strong>56.3% of Base Case attendance (1,800/3,200)</strong> at Rs 94 blended CPA.</li>
          <li><strong>Deprioritize (#5):</strong> Deliberately sacrifice 265 low-intent paid/creator visitors to eliminate Rs 97K waste &amp; 12.2% opt-out fatigue.</li>
        </ul>
      </div>
      <div class="box">
        <div class="box-title">Constraints, Dependencies &amp; Overlap Control</div>
        <ul class="compact">
          <li><strong>No Double-Counting:</strong> Every attendee counts once under fixed <em>first_campaign_id</em>; Squad (#1) &amp; Referral (#2) exclude same-person double credit.</li>
          <li><strong>Operational Dependency:</strong> #1/#4 volume depends on #2's offline QR gate cache; Day 1 cap set at 2,600 to respect 2,800 daily concurrent limit.</li>
        </ul>
      </div>
    </div>
  </div>

  <div class="footer">
    <span><strong>Reconciliation:</strong> Base attributed visitors = 1,050 + 750 + 520 + 480 + 250 = 3,050 (+150 walk-ins = 3,200). Base campaign spend = Rs 3.35L (+Rs 20K gate/test ops = Rs 3.55L; Rs 20K reserve below Rs 3.75L).</span>
    <span><strong>RICE Inputs:</strong> Reach (1-10), Impact (0.5-3), Confidence (0.5-1.0), Effort (person-months 0.2-0.5).</span>
  </div>
</section>

<!-- ==================== SLIDE 3 ==================== -->
<section class="slide">
  <div>
    <div class="header">
      <div>
        <div class="kicker">Slide 3 of 3 · Experimentation, Guardrails &amp; Live Decision System</div>
        <h1>How Will You Know What's Working? — Signals, Thresholds &amp; AI Loop</h1>
      </div>
      <div class="header-right">
        <strong>Weekly Review Cadence + Real-Time Growth Center Alerts</strong><br/>
        Deterministic Metrics + Confirmed Execution Workflow
      </div>
    </div>
  </div>

  <div class="box box-white" style="margin-bottom:7px;">
    <table>
      <thead>
        <tr>
          <th style="width:15%;">Strategy</th>
          <th style="width:20%;">Critical Variables &amp; Biggest Risk</th>
          <th style="width:19%;">Early Signals (Wk 1–4)</th>
          <th style="width:25%;">Measurable Scale / Change / Stop Thresholds</th>
          <th style="width:21%;">Corrective Action When Metrics Shift</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>#1. College Squad Passes</strong></td>
          <td><strong>Vars:</strong> Club MOU velocity, squad fill rate.<br/><strong>Risk:</strong> Campus exam/fest clashes.</td>
          <td>MOUs signed by Wk 2; % of 4-pack codes redeemed within 7 days.</td>
          <td><span class="pill pill-green">SCALE</span> Show-up &ge;82%, CPA &le;Rs 95<br/><span class="pill pill-amber">CHANGE</span> Show-up 70–81%<br/><span class="pill pill-red">STOP</span> Conv &lt;50% or CPA &gt;Rs 130 (Wk 4)</td>
          <td>Shift slots to non-exam South/East Bengaluru clusters; unlock bonus stage slot for 20+ squad clubs.</td>
        </tr>
        <tr>
          <td><strong>#2. Buddy Referrals + QR Ops</strong></td>
          <td><strong>Vars:</strong> K-factor, gate scan latency.<br/><strong>Risk:</strong> Self-referral spam; offline scanner lag.</td>
          <td>Invites sent per reg; 48h buddy signup; offline QR stress-test pass.</td>
          <td><span class="pill pill-green">SCALE</span> K &ge;0.35, CPA &le;Rs 105<br/><span class="pill pill-amber">CHANGE</span> K 0.20–0.34<br/><span class="pill pill-red">STOP</span> K &lt;0.15 or dup/fraud &gt;10%</td>
          <td>Enforce OTP/college-ID dedup; auto-trigger buddy reward at 24h; pre-deploy manual fallback desk at Gate 1.</td>
        </tr>
        <tr>
          <td><strong>#3. Intent Hub &amp; SEO/AMAs</strong></td>
          <td><strong>Vars:</strong> Brochure DL %, AMA Q&amp;A rate.<br/><strong>Risk:</strong> Community fatigue / opt-outs.</td>
          <td>Brochure DL &ge;55%; AMA question rate; weekly opt-out delta.</td>
          <td><span class="pill pill-green">SCALE</span> DL &ge;60%, Show-up &ge;80%<br/><span class="pill pill-amber">CHANGE</span> DL 40–59% or opt-out &gt;5%<br/><span class="pill pill-red">STOP</span> Opt-out &gt;8% on blasts</td>
          <td>Suppress non-openers; swap generic reminders for interactive schedule cards &amp; speaker AMA clips.</td>
        </tr>
        <tr>
          <td><strong>#4. Micro-Ambassador Pods</strong></td>
          <td><strong>Vars:</strong> 48h RSVP confirm %, pod check-in %.<br/><strong>Risk:</strong> Low-intent padding before cutoff.</td>
          <td>Pod lead-to-reg speed; pre-event 48h RSVP lock; scanner denial %.</td>
          <td><span class="pill pill-green">SCALE</span> Show-up &ge;80%, Denial &lt;1%<br/><span class="pill pill-amber">CHANGE</span> Show-up 68–79%<br/><span class="pill pill-red">STOP</span> Pod show-up &lt;65% by Wk 5</td>
          <td>Reclaim unspent stipends from bottom-quartile pods; enforce verified-entry-only bonus tier.</td>
        </tr>
        <tr>
          <td><strong>#5. Paid Social &amp; Creators Cap</strong></td>
          <td><strong>Vars:</strong> Retargeted CPR, opt-out %.<br/><strong>Risk:</strong> Broad ad leakage driving 50% no-shows.</td>
          <td>Wk 5 retarget CPR &le;Rs 145; brochure view share; opt-out &lt;6%.</td>
          <td><span class="pill pill-green">SCALE</span> CPA &le;Rs 180, Show-up &ge;70%<br/><span class="pill pill-amber">CHANGE</span> CPA Rs 181–240<br/><span class="pill pill-red">STOP</span> CPA &gt;Rs 240 or opt-out &gt;8%</td>
          <td><strong>Hard Stop:</strong> Freeze cold ad sets immediately &amp; reallocate remaining budget to #1 Squads &amp; #2 Referrals.</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="grid-2-eq">
    <div class="box box-white">
      <div class="box-title">Why These Leading Indicators? (2025 Chi-Square Proof)</div>
      <img class="chart-img-sm" src="{c3}" alt="Signal lift chart" />
    </div>
    <div class="box">
      <div class="box-title">Growth Center &amp; AI Copilot: Insight-to-Action Workflow <span class="pill pill-green">Live in App</span></div>
      <p class="sm">Our Starlette + SQLite Growth Center tracks live thresholds and embeds an AI Growth Analyst grounded in live DB + preserved 2025 Excel data:</p>
      <div class="workflow-steps">
        <div class="wf-step"><strong>1. Detect</strong>Dashboard flags <code>GC-05</code> breaching Stop: Rs 367 CPA, 53.9% show-up, 10.6% opt-out.</div>
        <div class="wf-step"><strong>2. Diagnose</strong>AI compares live vs 2025 C02/C03 data &amp; cites <code>GC-01</code> (Rs 78.9 CPA, 85% show-up).</div>
        <div class="wf-step"><strong>3. Simulate</strong>What-if engine computes shifting Rs 25K (GC-05→GC-01) = <strong>+249 net</strong>.</div>
        <div class="wf-step"><strong>4. Confirm</strong>AI proposes task &amp; budget edit card; waits for explicit user confirmation.</div>
        <div class="wf-step"><strong>5. Execute</strong>SQLite saves task, updates budget &amp; projections; AI answers follow-ups on new state.</div>
      </div>
      <p class="sm" style="margin-top:6px;"><strong>Uncertainty Guardrail:</strong> AI explicitly declines to fabricate missing metrics (e.g., demographics, sponsor cash receipts, cross-day unique reach).</p>
    </div>
  </div>

  <div class="footer">
    <span><strong>Verification:</strong> All 2025 statistics computed deterministically via Python/SciPy on deduplicated <em>Attendee Dataset.xlsx</em> (n=2,800 external registrations).</span>
    <span><strong>Live Product Demo:</strong> Working dashboard, SQLite campaign/task manager, and confirmed AI execution loop verified end-to-end.</span>
  </div>
</section>

</body>
</html>
"""


def build_pdf() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(build_html(), encoding="utf-8")

    cmd = [
        str(CHROME_EXE),
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.as_uri(),
    ]
    subprocess.run(cmd, check=True, timeout=60)

    doc = fitz.open(PDF_PATH)
    page_count = len(doc)
    print(f"PDF generated: {PDF_PATH} | Pages: {page_count}")
    if page_count != 3:
        raise RuntimeError(f"Expected exactly 3 pages in strategy PDF, got {page_count}!")

    # Export PNG previews of all 3 slides for visual inspection
    preview_dir = OUT_DIR / "slide_previews"
    preview_dir.mkdir(exist_ok=True)
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=150)
        pix.save(preview_dir / f"slide_{i}.png")
    doc.close()
    return PDF_PATH


if __name__ == "__main__":
    build_pdf()
