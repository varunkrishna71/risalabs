"""Generate consulting-quality 3-slide PPTX and PDF for RISA Labs Growth APM Assignment."""
from __future__ import annotations

import subprocess
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import qrcode
import fitz  # pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "outputs"
ASSETS_DIR = OUT_DIR / "deck_assets"
PPTX_PATH = OUT_DIR / "CampusFest_Growth_Strategy_Final.pptx"
PDF_PATH = OUT_DIR / "CampusFest_Growth_Strategy_Final.pdf"
PREVIEW_DIR = OUT_DIR / "final_slide_previews"
LIVE_URL = "https://risalabs-rosy.vercel.app/"

# Consulting Palette: Deep Navy, White/Light Grey, Teal, Burnt Orange
NAVY = RGBColor(11, 31, 58)         # #0B1F3A
NAVY_MID = RGBColor(23, 55, 94)     # #17375E
TEAL = RGBColor(13, 148, 136)       # #0D9488
TEAL_LIGHT = RGBColor(204, 251, 241)  # #CCFBF1
CYAN = RGBColor(8, 145, 178)        # #0891B2
ORANGE = RGBColor(234, 88, 12)      # #EA580C
ORANGE_BG = RGBColor(255, 247, 237) # #FFF7ED
BG_LIGHT = RGBColor(244, 246, 249)  # #F4F6F9
WHITE = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)    # #CBD5E1
INK = RGBColor(15, 23, 42)          # #0F172A
MUTED = RGBColor(71, 85, 105)       # #475569
GREEN_BG = RGBColor(236, 253, 245)
GREEN_INK = RGBColor(4, 120, 87)
RED_BG = RGBColor(255, 241, 242)
RED_INK = RGBColor(190, 18, 60)

FONT_MAIN = "Segoe UI"


def _build_charts_and_qr() -> dict[str, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })

    # 1. Slide 1: Conversion Funnel + Base vs Stretch Comparison Chart
    fig, ax = plt.subplots(figsize=(5.8, 2.55), dpi=300)
    stages = ["Web Sessions\n(Anon / Est.)", "Identified\nExt. Leads", "Completed\nRegistrations", "Verified\nAttendees"]
    # 2025: 24,645 -> 3,625 -> 2,800 -> 2,050; Base: ~38,000 -> 4,550 -> 4,000 -> 3,200; Stretch: ~45,000 -> 5,360 -> 4,550 -> 3,850
    # Plot Identified Leads -> Registrations -> Attendees cleanly with exact scale, and annotate Sessions at top
    x = np.arange(3)
    v25 = [3625, 2800, 2050]
    vbase = [4550, 4000, 3200]
    vstr = [5360, 4550, 3850]
    w = 0.25
    b1 = ax.bar(x - w, v25, width=w, color="#94A3B8", label="2025 Actual (₹2.74L)")
    b2 = ax.bar(x, vbase, width=w, color="#0B1F3A", label="2026 Base Case (₹3.55L)")
    b3 = ax.bar(x + w, vstr, width=w, color="#0D9488", label="2026 Stretch (₹4.00L)")
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 90, f"{h:,}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#0F172A")
    ax.axhline(4000, color="#EA580C", linestyle="--", linewidth=1.2, label="Venue 2-Day Cap (4,000)")
    ax.set_xticks(x)
    ax.set_xticklabels(["Identified Ext. Leads", "Completed Registrations", "Verified Attendees"], fontsize=8.5, fontweight="bold", color="#0F172A")
    ax.set_ylim(0, 6200)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper right", fontsize=7.2, frameon=True, edgecolor="#CBD5E1")
    ax.set_title("Funnel Progression: 2025 Actual vs 2026 Base & Stretch", fontsize=9.5, fontweight="bold", color="#0B1F3A", pad=8)
    fig.tight_layout()
    p_funnel = ASSETS_DIR / "s1_funnel_targets.png"
    fig.savefig(p_funnel, dpi=300)
    plt.close(fig)

    # 2. Slide 1: Audience Segmentation & 2025 Show-up vs CPA Bubble
    fig, ax = plt.subplots(figsize=(5.6, 2.25), dpi=300)
    segs = [
        ("C04 Clubs (T1)", 80.5, 85.6, 31000, "#0D9488", (4, 13)),
        ("C05 Referrals (T2)", 69.1, 78.6, 19000, "#0D9488", (-54, 10)),
        ("C07 Community (T3)", 97.0, 82.5, 16000, "#0891B2", (26, 0)),
        ("C06 Organic (T3)", 71.8, 78.0, 14000, "#0891B2", (-48, -22)),
        ("C01 Ambassadors (T2)", 107.7, 75.0, 42000, "#17375E", (22, -12)),
        ("C02 Paid Social (T3)", 273.5, 50.0, 93000, "#EA580C", (-56, 15)),
        ("C03 Creators (T3)", 337.1, 50.0, 59000, "#EA580C", (-52, -21)),
    ]
    for name, cpa, su, sp, col, (dx, dy) in segs:
        ax.scatter(cpa, su, s=sp / 260, color=col, alpha=0.88, edgecolors="#0F172A", linewidth=0.9, zorder=3)
        ax.annotate(
            f"{name}\n₹{cpa:.0f} | {su:.0f}%",
            (cpa, su),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=6.6,
            fontweight="bold",
            color="#0F172A",
            arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.6),
        )
    ax.axvline(142.3, color="#64748B", linestyle=":", linewidth=1.0)
    ax.axhline(68.8, color="#64748B", linestyle="--", linewidth=1.0)
    ax.set_xlim(15, 375)
    ax.set_ylim(40, 101)
    ax.set_xlabel("2025 Attributed CPA (INR)", fontsize=8, fontweight="bold", color="#0F172A")
    ax.set_ylabel("Reg Show-Up (%)", fontsize=8, fontweight="bold", color="#0F172A")
    ax.set_title("2025 Channel Efficiency (Bubble = Spend; Orange = 55.5% Waste)", fontsize=8.8, fontweight="bold", color="#0B1F3A", pad=6)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    p_seg = ASSETS_DIR / "s1_efficiency.png"
    fig.savefig(p_seg, dpi=300)
    plt.close(fig)

    # 3. Slide 2: RICE Prioritization Horizontal Bar Chart
    fig, ax = plt.subplots(figsize=(5.6, 2.05), dpi=300)
    names = ["#5 Paid/Creator Cap", "#4 Ambassador Pods", "#3 Intent Hub & SEO", "#2 Buddy Referrals + QR", "#1 College Squad Passes"]
    scores = [9.6, 30.0, 54.0, 72.0, 90.0]
    cols = ["#EA580C", "#64748B", "#0891B2", "#0D9488", "#0B1F3A"]
    bars = ax.barh(names, scores, color=cols, height=0.58)
    for b, sc in zip(bars, scores):
        ax.text(sc + 1.8, b.get_y() + b.get_height() / 2, f"{sc:.1f}", va="center", fontsize=8, fontweight="bold", color="#0F172A")
    ax.set_xlim(0, 106)
    ax.set_xlabel("RICE Score = (Reach x Impact x Confidence) / Effort", fontsize=7.8, fontweight="bold", color="#0F172A")
    ax.set_title("RICE Prioritization Ranking", fontsize=9, fontweight="bold", color="#0B1F3A", pad=6)
    ax.tick_params(axis="y", labelsize=7.8)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    p_rice = ASSETS_DIR / "s2_rice.png"
    fig.savefig(p_rice, dpi=300)
    plt.close(fig)

    # 4. Slide 2: Budget Allocation Horizontal Stacked Bar (2025 vs 2026 Base Case)
    fig, ax = plt.subplots(figsize=(5.6, 1.95), dpi=300)
    cats = ["2025 Actual\n(₹2.74L)", "2026 Base Plan\n(₹3.55L)"]
    segments = [
        ("S1 Clubs (C04)", [31, 95], "#0B1F3A"),
        ("S2 Referrals (C05)", [19, 75], "#0D9488"),
        ("S3 Intent/SEO (C06+7)", [30, 50], "#0891B2"),
        ("S4 Ambassadors (C01)", [42, 60], "#64748B"),
        ("S5 Paid/Creators (C02+3)", [152, 55], "#EA580C"),
        ("Ops Reserve", [0, 20], "#CBD5E1"),
    ]
    lefts = np.zeros(2)
    for label, vals, col in segments:
        arr = np.array(vals, dtype=float)
        ax.barh(cats, arr, left=lefts, height=0.46, color=col, label=label, edgecolor="white", linewidth=0.8)
        for i, v in enumerate(arr):
            if v >= 28:
                tcol = "white" if col != "#CBD5E1" else "#0F172A"
                ax.text(lefts[i] + v / 2, i, f"₹{int(v)}K", ha="center", va="center", fontsize=7.2, fontweight="bold", color=tcol)
        lefts += arr
    ax.set_xlim(0, 385)
    ax.set_ylim(-0.45, 2.10)
    ax.set_xlabel("Marketing Budget Allocation (₹ Thousands)", fontsize=7.6, fontweight="bold", color="#0F172A")
    ax.set_title("Capital Reallocation: Cutting ₹97K Paid Waste to Fund Top 2 Bets", fontsize=8.8, fontweight="bold", color="#0B1F3A", pad=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.02), ncol=3, fontsize=6.5, frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    p_budget = ASSETS_DIR / "s2_budget_stack.png"
    fig.savefig(p_budget, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 5. Slide 3: Signal Validation Chart (Compact)
    fig, ax = plt.subplots(figsize=(5.3, 1.85), dpi=300)
    labels = ["Email Open (NS)", "Question Submitted", "Brochure Download"]
    with_sig = [68.9, 79.4, 74.7]
    without_sig = [68.7, 68.0, 61.9]
    lifts = ["+0.2pp (p=0.989)", "+11.4pp (p=1.5e-3)", "+12.8pp (p=3.6e-13)"]
    y = np.arange(len(labels))
    h = 0.34
    ax.barh(y + h / 2, with_sig, height=h, color="#0D9488", label="With Signal")
    ax.barh(y - h / 2, without_sig, height=h, color="#CBD5E1", label="Without")
    for i, ltxt in enumerate(lifts):
        ax.text(max(with_sig[i], without_sig[i]) + 1.5, i, ltxt, va="center", fontsize=7.1, fontweight="bold", color="#0F172A")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.6, fontweight="bold", color="#0F172A")
    ax.set_xlim(0, 122)
    ax.set_xlabel("2025 Reg-to-Attendee Show-Up (%)", fontsize=7.5, fontweight="bold")
    ax.set_title("2025 Chi-Square Proof: Active Intent Beats Passive Email", fontsize=8.4, fontweight="bold", color="#0B1F3A", pad=16)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.17), ncol=2, fontsize=6.8, frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    p_sig = ASSETS_DIR / "s3_signals.png"
    fig.savefig(p_sig, dpi=300)
    plt.close(fig)

    # 6. Slide 3: QR Code linking to https://risalabs-rosy.vercel.app/
    qr = qrcode.QRCode(version=2, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(LIVE_URL)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#0B1F3A", back_color="#FFFFFF")
    p_qr = ASSETS_DIR / "live_app_qr.png"
    qr_img.save(p_qr)

    return {
        "s1_funnel": p_funnel,
        "s1_eff": p_seg,
        "s2_rice": p_rice,
        "s2_budget": p_budget,
        "s3_signals": p_sig,
        "qr": p_qr,
    }


def _add_rect(slide, left, top, width, height, fill_rgb, border_rgb=None, border_pt=1.0, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if rounded:
        try:
            shp.adjustments[0] = 0.04
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_rgb
    if border_rgb is not None:
        shp.line.color.rgb = border_rgb
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def _add_text(slide, left, top, width, height, text, size=10, bold=False, color=INK, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_MAIN
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _add_header(slide, kicker, headline, right_top, right_sub):
    # Top navy accent bar
    _add_rect(slide, 0, 0, 13.333, 0.08, NAVY, rounded=False)
    _add_rect(slide, 0, 0.08, 3.2, 0.04, TEAL, rounded=False)

    _add_text(slide, 0.42, 0.16, 8.6, 0.22, kicker.upper(), size=8.5, bold=True, color=TEAL)
    _add_text(slide, 0.42, 0.37, 8.95, 0.48, headline, size=14.4, bold=True, color=NAVY)

    # Right identity / badge block
    _add_rect(slide, 9.45, 0.18, 3.46, 0.64, BG_LIGHT, BORDER, border_pt=0.8)
    _add_text(slide, 9.53, 0.22, 3.30, 0.28, right_top, size=9.5, bold=True, color=NAVY, align=PP_ALIGN.RIGHT)
    _add_text(slide, 9.53, 0.48, 3.30, 0.28, right_sub, size=8.0, bold=False, color=MUTED, align=PP_ALIGN.RIGHT)

    # Thin divider
    _add_rect(slide, 0.42, 0.90, 12.49, 0.015, BORDER, rounded=False)


def _add_footer(slide, left_note, page_num):
    _add_rect(slide, 0.42, 7.12, 12.49, 0.012, BORDER, rounded=False)
    _add_text(slide, 0.42, 7.16, 8.9, 0.24, left_note, size=7.2, color=MUTED)
    _add_text(
        slide, 9.3, 7.16, 3.61, 0.24,
        f"Varun Krishna Kunjam | Roll No. 23155122  ·  Slide {page_num}/3",
        size=7.4, bold=True, color=NAVY_MID, align=PP_ALIGN.RIGHT,
    )


def build_deck() -> tuple[Path, Path]:
    assets = _build_charts_and_qr()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: THE GROWTH OPPORTUNITY
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    _add_rect(s1, 0, 0, 13.333, 7.5, WHITE, rounded=False)
    _add_header(
        s1,
        "Slide 1 · The Growth Opportunity (Challenge A: Attendee Growth)",
        "Cutting 55% Paid Spend Waste Scales Bengaluru Attendance from 2,050 to 3,200 Base (3,850 Stretch)",
        "Varun Krishna Kunjam | Roll No. 23155122",
        "Growth APM Candidate · RISA Labs Submission",
    )

    # 4 KPI Cards Row
    kpis = [
        ("2025 OBSERVED BASELINE", "2,050 Visitors", "2,800 Ext Regs · ₹2.74L Net · ₹142.3 Attr CPA", BG_LIGHT, BORDER, NAVY),
        ("2026 BASE CASE (PROJECTED)", "3,200 Visitors (+56%)", "4,000 Regs · 76.3% Show-Up · ₹3.55L · ₹116.4 CPA", TEAL_LIGHT, TEAL, NAVY),
        ("2026 STRETCH TARGET", "3,850 Visitors (+88%)", "4,550 Regs · 80.7% Show-Up · ₹4.00L · ₹109.0 CPA", BG_LIGHT, NAVY_MID, TEAL),
        ("VENUE & BUDGET GUARDRAILS", "4,000 Cap / ₹4.0L", "2,800 Concurrent/Day · 90-Day Cycle · 96.3% Stretch", ORANGE_BG, ORANGE, ORANGE),
    ]
    for idx, (lbl, val, sub, fill, brd, vcol) in enumerate(kpis):
        x = 0.42 + idx * 3.16
        _add_rect(s1, x, 1.00, 3.01, 0.88, fill, brd, border_pt=1.0)
        _add_text(s1, x + 0.10, 1.06, 2.81, 0.18, lbl, size=7.2, bold=True, color=MUTED)
        _add_text(s1, x + 0.10, 1.24, 2.81, 0.34, val, size=15.0, bold=True, color=vcol)
        _add_text(s1, x + 0.10, 1.60, 2.81, 0.24, sub, size=7.3, color=INK)

    # Left Column: City + Segments + Biggest Opportunity
    # Card 1: City Selection
    _add_rect(s1, 0.42, 1.98, 6.10, 1.48, BG_LIGHT, BORDER, border_pt=0.9)
    _add_text(s1, 0.54, 2.04, 4.4, 0.24, "1. Tier 1 City: Bengaluru (Bangalore Urban)", size=10.0, bold=True, color=NAVY)
    _add_rect(s1, 5.05, 2.04, 1.35, 0.22, TEAL, rounded=True)
    _add_text(s1, 5.05, 2.04, 1.35, 0.22, "AISHE #1 DISTRICT", size=7.0, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    _add_text(
        s1, 0.54, 2.31, 5.86, 1.08,
        "• Highest College Density: 1,148 colleges in Bangalore Urban (#1 in India, AISHE); Karnataka holds 2.76M+ students & 41.8% GER (vs 30.0% India avg).\n"
        "• Addressable TAM (Assumed): ~650,000 commuting UG/PG students across engineering, design & management hubs linked via Namma Metro/BMTC.\n"
        "• Why Challenge A: Attendee dataset tracks verified gate check-ins & ₹2.74L spend; Sponsor dataset has 0 cash receipts and 0 spend data.",
        size=8.1, color=INK,
    )

    # Card 2: Target Audience Segmentation Table
    _add_rect(s1, 0.42, 3.55, 6.10, 1.85, WHITE, BORDER, border_pt=0.9)
    _add_text(s1, 0.54, 3.61, 5.8, 0.24, "2. Prioritized Target Audience Segments (Bengaluru SAM)", size=10.0, bold=True, color=NAVY)
    tbl_shape = s1.shapes.add_table(4, 3, Inches(0.54), Inches(3.89), Inches(5.86), Inches(1.40))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(1.85)
    tbl.columns[1].width = Inches(0.85)
    tbl.columns[2].width = Inches(3.16)
    seg_rows = [
        ("SEGMENT", "EST. SAM", "2025 EVIDENCE & PRIORITIZATION RATIONALE"),
        ("T1: Tech, Design & Mgmt Clubs", "~180K*", "Highest quality: C04 achieved 85.6% show-up & ₹80.5 CPA via peer squad lock-in."),
        ("T2: Peer Referrals & Pods", "~250K*", "Lowest cost: C05 ₹69.1 CPA (78.6% show-up); C01 75.0% despite 60 gate blocks."),
        ("T3: Search & Retargeted Digital", "~220K*", "Selective: C06 Organic ₹71.8 CPA; C02/C03 cold ads wasted 55.5% spend at 50% show-up."),
    ]
    for r_idx, row_vals in enumerate(seg_rows):
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_idx == 0 else (BG_LIGHT if r_idx % 2 == 1 else WHITE)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            p = cell.text_frame.paragraphs[0]
            run = p.add_run()
            run.text = val
            run.font.name = FONT_MAIN
            run.font.size = Pt(7.3 if r_idx == 0 else 7.6)
            run.font.bold = (r_idx == 0 or c_idx == 0)
            run.font.color.rgb = WHITE if r_idx == 0 else INK

    # Card 3: Biggest Growth Opportunity Callout (Orange Highlight)
    _add_rect(s1, 0.42, 5.49, 6.10, 1.54, ORANGE_BG, ORANGE, border_pt=1.1)
    _add_text(s1, 0.54, 5.55, 5.86, 0.24, "3. Biggest Growth Opportunity: Reallocate Paid Waste & Fix Gate Friction", size=9.8, bold=True, color=ORANGE)
    _add_text(
        s1, 0.54, 5.81, 5.86, 1.15,
        "• Paid Social (C02) + Creators (C03) consumed ₹1.52L (55.5% of net spend) for only 26.8% of attributed visitors (515) at 50.0% show-up (₹274–₹337 CPA).\n"
        "• Active Intent > Passive Nurture: Brochure downloaders showed +12.8pp show-up lift (p=3.6e-13); email opens had +0.2pp (p=0.989, zero lift).\n"
        "• Immediate Recovery: 60 confirmed C01 registrants were blocked/pending at the gate — fixing QR offline cache lifts attendance with zero media spend.",
        size=8.0, color=INK,
    )

    # Right Column: Funnel Chart + Efficiency Chart
    _add_rect(s1, 6.66, 1.98, 6.25, 2.66, WHITE, BORDER, border_pt=0.9)
    s1.shapes.add_picture(str(assets["s1_funnel"]), Inches(6.74), Inches(2.03), width=Inches(6.08))

    _add_rect(s1, 6.66, 4.72, 6.25, 2.31, WHITE, BORDER, border_pt=0.9)
    s1.shapes.add_picture(str(assets["s1_eff"]), Inches(6.76), Inches(4.76), width=Inches(6.04))

    _add_footer(
        s1,
        "Sources: 2025 actuals from Attendee Dataset.xlsx (3,625 ext leads, 2,800 regs, 2,050 visitors; 60 non-ext & 26 retry rows excluded). *Assumed Bengaluru SAM & 2026 projections.",
        1,
    )

    # =========================================================================
    # SLIDE 2: FIVE STRATEGIC GROWTH BETS
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    _add_rect(s2, 0, 0, 13.333, 7.5, WHITE, rounded=False)
    _add_header(
        s2,
        "Slide 2 · Five Strategic Growth Bets & Prioritization",
        "Doubling Down on Club Squads & Buddy Referrals Captures 56% of Base Attendance While Cutting ₹97K Waste",
        "RICE Prioritized Portfolio",
        "Base Spend: ₹3.55L (+₹20K Ops) · Stretch: ₹4.00L",
    )

    # Left Column: 5 Visually Differentiated Strategy Cards
    cards_spec = [
        (
            "#1 · Inter-College Club & Squad Passes (C04 2.0)",
            "DOUBLE DOWN · RICE 90.0",
            TEAL_LIGHT, TEAL, TEAL,
            "Target: T1 Tech/Design/Mgmt Clubs (40+ colleges) | Timeline: Wk 1–10",
            "1,050 Base (+665) · 1,250 Str | ₹95K Budget | KPI: Show-up >=82%, CPA <=₹95",
        ),
        (
            "#2 · Buddy Referral Loop & QR Gate Fast-Track (C05 + Ops)",
            "DOUBLE DOWN · RICE 72.0",
            TEAL_LIGHT, TEAL, TEAL,
            "Target: T2 Confirmed Registrants + Gate Ops | Timeline: Wk 2–12",
            "750 Base (+475) · 900 Str | ₹75K Budget | KPI: K >=0.35, Gate denial <1%",
        ),
        (
            "#3 · Intent-Gated Programme Hub, SEO & AMAs (C06 + C07)",
            "SCALE SELECTIVELY · RICE 54.0",
            BG_LIGHT, CYAN, CYAN,
            "Target: T3 High-Intent Search & Communities | Timeline: Wk 1–12",
            "520 Base (+160) · 620 Str | ₹50K Budget | KPI: Brochure DL >=60%, Opt-out <5%",
        ),
        (
            "#4 · Show-Up-Incentivized Micro-Ambassador Pods (C01 2.0)",
            "ITERATE · RICE 30.0",
            BG_LIGHT, NAVY_MID, NAVY_MID,
            "Target: T2 Campus Ambassador Pods (10-pod pilot) | Timeline: Wk 2–11",
            "480 Base (+90) · 580 Str | ₹60K Budget | KPI: Pod show-up >=80%, CPA <=₹125",
        ),
        (
            "#5 · Paid Social & Macro-Creators -> Retargeting Cap (C02+3)",
            "DEPRIORITIZE / CUT -64% · RICE 9.6",
            ORANGE_BG, ORANGE, ORANGE,
            "Target: T3 Brochure-Downloaders ONLY (Kill cold ads) | Timeline: Wk 5–11",
            "250 Base (-265 intentional cut) · 320 Str | ₹55K Budget | KPI: CPA <=₹220",
        ),
    ]
    for idx, (title, badge, bg, brd, bcol, line1, line2) in enumerate(cards_spec):
        y = 1.02 + idx * 1.19
        _add_rect(s2, 0.42, y, 6.75, 1.09, bg, brd, border_pt=1.0)
        _add_text(s2, 0.54, y + 0.06, 4.45, 0.26, title, size=9.3, bold=True, color=NAVY)
        _add_rect(s2, 5.02, y + 0.07, 2.03, 0.24, bcol, rounded=True)
        _add_text(s2, 5.02, y + 0.07, 2.03, 0.24, badge, size=7.0, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        _add_text(s2, 0.54, y + 0.38, 6.50, 0.26, line1, size=8.0, color=MUTED)
        _add_text(s2, 0.54, y + 0.68, 6.50, 0.30, line2, size=8.3, bold=True, color=INK)

    # Right Column: RICE Chart + Stacked Budget Chart + Tradeoffs Box
    _add_rect(s2, 7.32, 1.02, 5.59, 2.15, WHITE, BORDER, border_pt=0.9)
    s2.shapes.add_picture(str(assets["s2_rice"]), Inches(7.40), Inches(1.06), width=Inches(5.42))

    _add_rect(s2, 7.32, 3.25, 5.59, 2.15, WHITE, BORDER, border_pt=0.9)
    s2.shapes.add_picture(str(assets["s2_budget"]), Inches(7.40), Inches(3.30), width=Inches(5.42))

    _add_rect(s2, 7.32, 5.48, 5.59, 1.49, BG_LIGHT, NAVY_MID, border_pt=1.0)
    _add_text(s2, 7.45, 5.54, 5.34, 0.24, "Explicit Trade-Offs, Dependencies & No Double-Counting", size=9.4, bold=True, color=NAVY)
    _add_text(
        s2, 7.45, 5.80, 5.34, 1.12,
        "• Top-2 Investment: #1 + #2 receive 50.7% of campaign spend (₹1.70L) to drive 56.3% of Base Case attendance (1,800/3,200) at ₹94.4 blended CPA.\n"
        "• Deliberate Cut (#5): Sacrificing 265 low-intent paid/creator visitors saves ₹97K waste & removes 12.2% opt-out fatigue.\n"
        "• Anti-Double-Counting: Exclusive first_campaign_id attribution; reconciliation = 2,050 + 665 + 475 + 160 + 90 - 265 + 25 (walk-ins) = 3,200.",
        size=7.7, color=INK,
    )

    _add_footer(
        s2,
        "RICE = (Reach x Impact x Confidence) / Effort. Operational Dependency: #1 & #4 volume relies on #2's offline QR gate cache; Day 1 capped at 2,600.",
        2,
    )

    # =========================================================================
    # SLIDE 3: MEASUREMENT, EXPERIMENTATION & EXECUTION
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    _add_rect(s3, 0, 0, 13.333, 7.5, WHITE, rounded=False)
    _add_header(
        s3,
        "Slide 3 · Measurement, Experimentation & Live Execution",
        "Intent-Led Guardrails & an AI-Grounded Command Center Turn Live Bottlenecks into Confirmed Execution",
        "Weekly Experimentation Cadence",
        "Deterministic Analytics + Confirmed AI Actions",
    )

    # Top Section: Scale / Change / Stop Decision Matrix
    _add_rect(s3, 0.42, 1.00, 12.49, 2.98, WHITE, BORDER, border_pt=0.9)
    _add_text(s3, 0.54, 1.05, 8.5, 0.24, "Scale / Change / Stop Decision Matrix Across All Five Strategies", size=10.0, bold=True, color=NAVY)
    _add_text(s3, 9.2, 1.06, 3.6, 0.22, "Green: Scale  ·  Amber: Change  ·  Orange/Red: Stop", size=7.5, bold=True, color=MUTED, align=PP_ALIGN.RIGHT)

    m_shape = s3.shapes.add_table(6, 5, Inches(0.52), Inches(1.33), Inches(12.29), Inches(2.56))
    mt = m_shape.table
    col_ws = [1.85, 2.40, 2.15, 3.34, 2.55]
    for i, cw in enumerate(col_ws):
        mt.columns[i].width = Inches(cw)

    matrix_rows = [
        ("STRATEGY", "CRITICAL VARS & BIGGEST RISK", "EARLY SIGNALS (WK 1–4)", "SCALE / CHANGE / STOP THRESHOLDS", "CORRECTIVE ACTION"),
        ("#1 College Squads", "Vars: Club MOU pace, squad fill.\nRisk: Campus exam clashes.", "Wk 2 club MOUs; 4-pack code redemptions within 7 days.", "SCALE: Show-up >=82%, CPA <=₹95 | CHANGE: 70–81% | STOP: Conv <50% or CPA >₹130 (Wk 4)", "Shift slots to non-exam clusters; offer stage slot for 20+ squad clubs."),
        ("#2 Buddy Referrals", "Vars: K-factor, gate scan speed.\nRisk: Self-referral spam; QR lag.", "Invites/reg; 48h buddy signup; offline QR stress test.", "SCALE: K >=0.35, CPA <=₹105 | CHANGE: K 0.20–0.34 | STOP: K <0.15 or fraud >10%", "Enforce OTP/college-ID dedup; auto-reward at 24h; manual gate desk."),
        ("#3 Intent & SEO", "Vars: Brochure DL %, Q&A rate.\nRisk: Community opt-out fatigue.", "Brochure DL >=55%; AMA questions; weekly opt-out delta.", "SCALE: DL >=60%, Show-up >=80% | CHANGE: DL 40–59% | STOP: Opt-out >8% on blasts", "Suppress non-openers; replace reminders with schedule cards & AMAs."),
        ("#4 Ambassador Pods", "Vars: 48h RSVP lock, pod check-in.\nRisk: Low-intent padding.", "Pod lead-to-reg speed; 48h RSVP lock; scanner denial %.", "SCALE: Show-up >=80%, Denial <1% | CHANGE: 68–79% | STOP: Show-up <65% (Wk 5)", "Reclaim stipends from bottom-quartile pods; pay per verified entry."),
        ("#5 Paid Retarget Cap", "Vars: Retarget CPR, opt-out %.\nRisk: Cold ad leakage (50% drop).", "Wk 5 retarget CPR <=₹145; brochure view share; opt-out <6%.", "SCALE: CPA <=₹180, Show-up >=70% | CHANGE: ₹181–240 | STOP: CPA >₹240 or opt-out >8%", "HARD STOP: Freeze cold ad sets immediately; shift budget to #1 & #2."),
    ]
    for r_i, r_vals in enumerate(matrix_rows):
        for c_i, val in enumerate(r_vals):
            cell = mt.cell(r_i, c_i)
            cell.fill.solid()
            if r_i == 0:
                cell.fill.fore_color.rgb = NAVY
            elif r_i == 5 and c_i in (3, 4):
                cell.fill.fore_color.rgb = ORANGE_BG
            else:
                cell.fill.fore_color.rgb = BG_LIGHT if r_i % 2 == 1 else WHITE
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.025)
            cell.margin_bottom = Inches(0.025)
            p = cell.text_frame.paragraphs[0]
            run = p.add_run()
            run.text = val
            run.font.name = FONT_MAIN
            run.font.size = Pt(7.1 if r_i == 0 else 7.2)
            run.font.bold = (r_i == 0 or c_i == 0 or (r_i == 5 and c_i == 4))
            run.font.color.rgb = WHITE if r_i == 0 else (ORANGE if (r_i == 5 and c_i == 4) else INK)

    # Bottom Left: Compact KPI Monitoring + Signal Chart
    _add_rect(s3, 0.42, 4.06, 5.45, 2.97, WHITE, BORDER, border_pt=0.9)
    _add_text(s3, 0.54, 4.12, 5.20, 0.24, "KPI Monitoring & Statistical Leading Indicators", size=9.6, bold=True, color=NAVY)
    s3.shapes.add_picture(str(assets["s3_signals"]), Inches(0.50), Inches(4.36), width=Inches(5.28))
    _add_text(
        s3, 0.54, 6.26, 5.22, 0.72,
        "• Live Dashboard Breach Example: Growth Center auto-flags GC-05 (Paid/Creators) breaching STOP thresholds at ₹367.4 CPA (>₹240), 53.9% show-up & 10.6% opt-out (>8%).\n"
        "• Core Monitored KPIs: Verified Visitors, Attributed CPA, Reg Show-Up %, Opt-Out %, K-Factor.",
        size=7.4, color=INK,
    )

    # Bottom Right: AI Growth Analyst Workflow + Live Vercel CTA + QR Code
    _add_rect(s3, 5.99, 4.06, 6.92, 2.97, BG_LIGHT, NAVY_MID, border_pt=1.0)
    _add_text(s3, 6.12, 4.12, 4.9, 0.24, "Growth Center & AI Copilot: Insight-to-Action Workflow", size=9.6, bold=True, color=NAVY)
    _add_rect(s3, 11.42, 4.12, 1.36, 0.22, TEAL, rounded=True)
    _add_text(s3, 11.42, 4.12, 1.36, 0.22, "LIVE ON VERCEL", size=6.9, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 4 Connected Visual Workflow Nodes (Insight -> Diagnosis -> Recommendation -> Action)
    wf_nodes = [
        ("1. INSIGHT", "Flags GC-05 CPA ₹367 & 10.6% opt-out vs GC-01 ₹79 CPA.", WHITE, ORANGE),
        ("2. DIAGNOSIS", "Queries live SQLite + 2025 C02/C03 data; finds cold leak.", WHITE, NAVY_MID),
        ("3. RECOMMEND", "Simulates ₹25K shift GC-05->GC-01 = +249 net visitors.", WHITE, TEAL),
        ("4. ACTION", "Proposes task; waits for user confirm; writes SQLite.", TEAL_LIGHT, TEAL),
    ]
    for i, (wt, wd, wbg, wbrd) in enumerate(wf_nodes):
        wx = 6.12 + i * 1.69
        _add_rect(s3, wx, 4.44, 1.54, 1.10, wbg, wbrd, border_pt=1.0)
        _add_text(s3, wx + 0.06, 4.49, 1.42, 0.20, wt, size=7.6, bold=True, color=NAVY)
        _add_text(s3, wx + 0.06, 4.70, 1.42, 0.78, wd, size=7.1, color=INK)
        if i < 3:
            arr = s3.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(wx + 1.55), Inches(4.89), Inches(0.13), Inches(0.16))
            arr.fill.solid()
            arr.fill.fore_color.rgb = TEAL
            arr.line.fill.background()

    # Guardrail + CTA Button + QR Block
    _add_text(
        s3, 6.12, 5.62, 4.95, 0.42,
        "Honest Uncertainty Guardrail: AI cites live DB + preserved 2025 Excel records and refuses to fabricate missing data (e.g. demographics, sponsor cash).",
        size=7.3, color=MUTED,
    )

    # Prominent Clickable CTA Button (hyperlink on shape click_action so text stays crisp white!)
    cta_btn = _add_rect(s3, 6.12, 6.14, 4.55, 0.56, TEAL, NAVY, border_pt=1.0, rounded=True)
    cta_btn.click_action.hyperlink.address = LIVE_URL
    cta_tf = cta_btn.text_frame
    cta_tf.word_wrap = False
    cta_tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_cta = cta_tf.paragraphs[0]
    p_cta.alignment = PP_ALIGN.CENTER
    r_cta = p_cta.add_run()
    r_cta.text = "EXPLORE LIVE GROWTH CENTER ↗"
    r_cta.font.name = FONT_MAIN
    r_cta.font.size = Pt(11.0)
    r_cta.font.bold = True
    r_cta.font.color.rgb = WHITE

    # Explicit clickable URL label underneath CTA
    tb_url = s3.shapes.add_textbox(Inches(6.12), Inches(6.72), Inches(4.40), Inches(0.24))
    p_url = tb_url.text_frame.paragraphs[0]
    p_url.alignment = PP_ALIGN.CENTER
    r_url = p_url.add_run()
    r_url.text = LIVE_URL
    r_url.font.name = FONT_MAIN
    r_url.font.size = Pt(8.0)
    r_url.font.bold = True
    r_url.font.color.rgb = NAVY_MID
    r_url.hyperlink.address = LIVE_URL

    # QR Code Frame
    _add_rect(s3, 11.28, 5.62, 1.48, 1.32, WHITE, BORDER, border_pt=0.8)
    s3.shapes.add_picture(str(assets["qr"]), Inches(11.46), Inches(5.68), width=Inches(1.12))
    _add_text(s3, 11.28, 6.77, 1.48, 0.16, "Scan for Live App", size=6.6, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

    _add_footer(
        s3,
        "2025 Chi-Square (n=2,800): Brochure DL +12.8pp (p=3.6e-13), Question +11.4pp (p=1.5e-3), Email Open +0.2pp (p=0.989 NS).",
        3,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(PPTX_PATH)
    print("Saved editable PPTX:", PPTX_PATH)

    # Export PPTX -> PDF via Microsoft PowerPoint COM automation (preserves exact layout & clickable hyperlinks!)
    ps_script = f"""
$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open('{PPTX_PATH.resolve()}', $true, $false, $false)
$pres.SaveAs('{PDF_PATH.resolve()}', 32)
$pres.Close()
$ppt.Quit()
[System.Runtime.Interopservices.Marshal]::ReleaseComObject($pres) | Out-Null
[System.Runtime.Interopservices.Marshal]::ReleaseComObject($ppt) | Out-Null
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True, timeout=90)
    print("Exported PDF via PowerPoint:", PDF_PATH)

    # Verify PDF page count, link annotations, and export preview PNGs
    doc = fitz.open(PDF_PATH)
    if len(doc) != 3:
        raise RuntimeError(f"Expected 3 slides in PDF, got {len(doc)}")
    links_p3 = doc[2].get_links()
    uris = [lk.get("uri") for lk in links_p3 if lk.get("uri")]
    print(f"Verified PDF pages: {len(doc)} | Page 3 hyperlinks: {uris}")
    if LIVE_URL not in uris:
        raise RuntimeError(f"Expected clickable link {LIVE_URL} on Slide 3, found: {uris}")

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for idx, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=160)
        pix.save(PREVIEW_DIR / f"slide_{idx}.png")
    doc.close()
    return PPTX_PATH, PDF_PATH


if __name__ == "__main__":
    build_deck()
