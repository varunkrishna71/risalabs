"""Generate clean, publication-ready charts for Challenge A, Challenge B, and the 3-Slide Strategy PDF."""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.metrics_engine import compute_attendee_metrics, compute_sponsor_metrics, get_2026_strategy_model
from src.analytics import compute_diagnostic_analytics

CHARTS_DIR = Path(__file__).resolve().parent.parent / "outputs" / "charts"


def setup_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.linewidth": 0.6,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def generate_all_charts() -> list[Path]:
    setup_style()
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    att = compute_attendee_metrics()
    diag = compute_diagnostic_analytics()
    model = get_2026_strategy_model()
    spo = compute_sponsor_metrics()

    camps = pd.DataFrame(att["campaigns"]).sort_values("cpa_inr", ascending=True)

    # 1. Campaign CPA vs Show-Up Rate Quadrant (Strategy Slide 1 / Diagnostic)
    fig, ax = plt.subplots(figsize=(7.6, 4.2), dpi=220)
    colors = ["#059669" if c < 110 else "#D97706" if c < 180 else "#DC2626" for c in camps["cpa_inr"]]
    sizes = camps["net_spend_inr"] / 180.0
    ax.scatter(camps["cpa_inr"], camps["show_up_of_regs_pct"], s=sizes, c=colors, alpha=0.88, edgecolors="#0F172A", linewidth=1.0, zorder=3)
    offsets = {
        "C04": (8, 5),
        "C07": (10, -2),
        "C05": (-18, 12),
        "C06": (10, -18),
        "C01": (12, -8),
        "C02": (-58, 16),
        "C03": (-58, -26),
    }
    for _, r in camps.iterrows():
        dx, dy = offsets.get(r["campaign_id"], (8, 4))
        ax.annotate(
            f"{r['campaign_name']}\n(₹{r['cpa_inr']:.0f}, {r['show_up_of_regs_pct']:.0f}%)",
            (r["cpa_inr"], r["show_up_of_regs_pct"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.8,
            fontweight="bold",
            color="#1E293B",
            arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.7) if r["campaign_id"] in ("C05", "C06", "C02", "C03") else None,
        )
    ax.axvline(142.3, color="#64748B", linestyle=":", linewidth=1.1, label="Blended Attributed CPA (₹142)")
    ax.axhline(68.8, color="#64748B", linestyle="--", linewidth=1.1, label="Avg Reg Show-Up (68.8%)")
    ax.set_xlabel("Cost Per Attributed Attendee - CPA (INR)", fontsize=9, fontweight="bold", color="#0F172A")
    ax.set_ylabel("Registration-to-Attendance Show-Up (%)", fontsize=9, fontweight="bold", color="#0F172A")
    ax.set_title("2025 Baseline Diagnosis: Spend vs Show-Up Efficiency (Bubble = Net Spend)", fontsize=10.5, fontweight="bold", color="#0F172A", pad=10)
    ax.set_xlim(40, 375)
    ax.set_ylim(42, 94)
    ax.legend(loc="lower left", fontsize=7.5, frameon=True)
    p1 = CHARTS_DIR / "01_cpa_vs_showup.png"
    fig.tight_layout()
    fig.savefig(p1, dpi=220)
    plt.close(fig)
    saved.append(p1)

    # 2. Funnel Comparison: 2025 Actual vs 2026 Base vs 2026 Stretch
    fig, ax = plt.subplots(figsize=(6.8, 3.8), dpi=220)
    stages = ["Identified\nExternal Leads", "Completed\nRegistrations", "Verified\nVisitors"]
    v_2025 = [3625, 2800, 2050]
    v_base = [4400 + 150, 4000, 3200]  # 4,400 camp leads + 150 walk-ins = 4,550 external leads
    v_stretch = [5180 + 180, 4550, 3850]  # 5,180 camp leads + 180 walk-ins = 5,360 external leads

    x = np.arange(len(stages))
    w = 0.25
    b1 = ax.bar(x - w, v_2025, width=w, label="2025 Actual (₹2.74L)", color="#94A3B8")
    b2 = ax.bar(x, v_base, width=w, label="2026 Base Case (₹3.55L)", color="#2563EB")
    b3 = ax.bar(x + w, v_stretch, width=w, label="2026 Stretch (₹4.00L)", color="#059669")
    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 70, f"{h:,}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#0F172A")
    ax.axhline(4000, color="#DC2626", linestyle="--", linewidth=1.1, label="Venue 2-Day Unique Cap (4,000)")
    ax.set_xticks(x)
    ax.set_xticklabels(stages, fontsize=8.5, fontweight="bold")
    ax.set_ylabel("Unique External People", fontsize=9, fontweight="bold")
    ax.set_title("Quantitative Attendee Funnel: 2025 Baseline vs 2026 Targets", fontsize=10.5, fontweight="bold", pad=10)
    ax.set_ylim(0, 6000)
    ax.legend(loc="upper right", fontsize=7.5, frameon=True)
    p2 = CHARTS_DIR / "02_funnel_2025_vs_2026.png"
    fig.tight_layout()
    fig.savefig(p2, dpi=220)
    plt.close(fig)
    saved.append(p2)

    # 3. Engagement Signal Lift Chart (p-values & Show-up Rate)
    sig_df = pd.DataFrame(diag["engagement_signal_tests"])
    fig, ax = plt.subplots(figsize=(7.2, 3.7), dpi=220)
    y = np.arange(len(sig_df))
    h = 0.35
    ax.barh(y + h / 2, sig_df["show_up_with_pct"], height=h, label="With Signal", color="#2563EB")
    ax.barh(y - h / 2, sig_df["show_up_without_pct"], height=h, label="Without Signal", color="#CBD5E1")
    for i, r in sig_df.iterrows():
        sig_tag = f"+{r['lift_pp']:.1f}pp (p={r['p_value']:.1e})" if r["statistically_significant"] else f"{r['lift_pp']:+.1f}pp (NS)"
        ax.text(max(r["show_up_with_pct"], r["show_up_without_pct"]) + 1.5, i, sig_tag, va="center", fontsize=7.8, fontweight="bold", color="#0F172A")
    ax.set_yticks(y)
    ax.set_yticklabels(sig_df["label"], fontsize=8.5, fontweight="bold")
    ax.set_xlabel("Registration-to-Attendance Show-Up Rate (%)", fontsize=9, fontweight="bold")
    ax.set_title("Intent Signal Validation (n=2,800 External Regs)", fontsize=10, fontweight="bold", pad=18)
    ax.set_xlim(0, 115)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.11), ncol=2, fontsize=7.8, frameon=False)
    p3 = CHARTS_DIR / "03_signal_lift.png"
    fig.tight_layout()
    fig.savefig(p3, dpi=220)
    plt.close(fig)
    saved.append(p3)

    # 4. 2026 Strategy Bridge (2025 Actual -> 2026 Base Case Waterfall/Bridge)
    strats = model["strategies"]
    fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=220)
    labels = ["2025\nBaseline", "S1: Squad\nPasses", "S2: Buddy\nReferrals", "S3: Intent\n& SEO", "S4: Pod\nAmbass.", "S5: Paid\nCap/Cut", "Walk-in\nDelta", "2026\nBase Case"]
    deltas = [2050] + [s["base_case"]["incremental_vs_2025"] for s in strats] + [25, 3200]
    bottoms = [0]
    running = 2050
    for d in deltas[1:-1]:
        bottoms.append(running if d >= 0 else running + d)
        running += d
    bottoms.append(0)
    heights = [2050] + [abs(d) for d in deltas[1:-1]] + [3200]
    bar_colors = ["#64748B"] + ["#059669" if d >= 0 else "#DC2626" for d in deltas[1:-1]] + ["#2563EB"]

    bars = ax.bar(labels, heights, bottom=bottoms, color=bar_colors, width=0.58, edgecolor="#0F172A", linewidth=0.6)
    for idx, (b, h_val, d_val) in enumerate(zip(bottoms, heights, deltas)):
        top = b + h_val
        txt = f"{d_val:,}" if idx in (0, len(deltas) - 1) else f"{d_val:+d}"
        ax.text(idx, top + 60, txt, ha="center", va="bottom", fontsize=8, fontweight="bold", color="#0F172A")
    ax.set_ylabel("Unique Verified Attendees", fontsize=9, fontweight="bold")
    ax.set_title("2026 Base Case Attendee Bridge (+1,150 Net Visitors Without Double-Counting)", fontsize=10, fontweight="bold", pad=10)
    ax.set_ylim(0, 3950)
    ax.tick_params(axis="x", labelsize=8)
    p4 = CHARTS_DIR / "04_strategy_bridge_2026.png"
    fig.tight_layout()
    fig.savefig(p4, dpi=220)
    plt.close(fig)
    saved.append(p4)

    # 5. Challenge B Sponsor Pipeline Comparison Chart (supporting reports only)
    sc = pd.DataFrame(spo["campaigns"])
    fig, ax = plt.subplots(figsize=(6.8, 3.6), dpi=220)
    x = np.arange(len(sc))
    ax.bar(x - 0.18, sc["latest_qualified_brands"], width=0.35, label="Qualified Brands", color="#6366F1")
    ax.bar(x + 0.18, sc["confirmed_partnerships"], width=0.35, label="Confirmed Deals", color="#10B981")
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace(" ", "\n") for n in sc["campaign_name"]], fontsize=7.5)
    ax.set_ylabel("Count of Brands / Deals", fontsize=9, fontweight="bold")
    ax.set_title("Challenge B Audit: Qualified Brands vs Confirmed Deals\n(No Cash Receipt or Campaign Spend Data Recorded)", fontsize=9.5, fontweight="bold", pad=10)
    ax.legend(fontsize=8)
    p5 = CHARTS_DIR / "05_sponsor_pipeline_audit.png"
    fig.tight_layout()
    fig.savefig(p5, dpi=220)
    plt.close(fig)
    saved.append(p5)

    return saved


if __name__ == "__main__":
    paths = generate_all_charts()
    for p in paths:
        print("Generated chart:", p)
