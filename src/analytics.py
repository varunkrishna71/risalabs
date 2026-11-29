"""Statistical hypothesis testing and diagnostic analytics for Challenge A."""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple
import pandas as pd

from src.data_loader import load_attendee_dataset

try:
    from scipy import stats as _scipy_stats
except ImportError:  # Lightweight Vercel serverless runtime without SciPy
    _scipy_stats = None


def _chi2_2x2_yates(ct: pd.DataFrame) -> Tuple[float, float]:
    """Exact 2x2 Yates-corrected chi-square statistic and p-value using math.erfc."""
    if _scipy_stats is not None:
        chi2, pval, _, _ = _scipy_stats.chi2_contingency(ct)
        return float(chi2), float(pval)
    a = float(ct.iloc[0, 0])
    b = float(ct.iloc[0, 1])
    c = float(ct.iloc[1, 0])
    d = float(ct.iloc[1, 1])
    n = a + b + c + d
    r1, r2 = a + b, c + d
    c1, c2 = a + c, b + d
    denom = r1 * r2 * c1 * c2
    if denom == 0:
        return 0.0, 1.0
    diff = abs(a * d - b * c) - n / 2.0
    if diff < 0:
        diff = 0.0
    chi2 = (n * diff * diff) / denom
    pval = math.erfc(math.sqrt(chi2 / 2.0))
    return chi2, pval


def _chi2_general(ct: pd.DataFrame) -> Tuple[float, int, float]:
    """General RxC Pearson chi-square with exact even-dof gamma survival fallback."""
    if _scipy_stats is not None:
        chi2, pval, dof, _ = _scipy_stats.chi2_contingency(ct)
        return float(chi2), int(dof), float(pval)
    obs = ct.to_numpy(dtype=float)
    row_sums = obs.sum(axis=1, keepdims=True)
    col_sums = obs.sum(axis=0, keepdims=True)
    total = float(obs.sum())
    exp = (row_sums @ col_sums) / total
    chi2 = float(((obs - exp) ** 2 / exp).sum())
    dof = (obs.shape[0] - 1) * (obs.shape[1] - 1)
    # Exact survival function for even dof (e.g., dof=6 -> k=3): exp(-x/2) * sum_{j=0}^{k-1} (x/2)^j / j!
    if dof % 2 == 0 and dof > 0:
        k = dof // 2
        half_x = chi2 / 2.0
        term = 1.0
        acc = 1.0
        for j in range(1, k):
            term *= half_x / j
            acc += term
        pval = math.exp(-half_x) * acc if half_x < 700 else 0.0
    else:
        pval = math.erfc(math.sqrt(chi2 / 2.0))
    return chi2, int(dof), float(pval)


def compute_diagnostic_analytics(tables: Optional[Dict[str, pd.DataFrame]] = None) -> Dict[str, Any]:
    """Run statistical tests, engagement-lift comparisons, and bottleneck diagnostics."""
    if tables is None:
        tables, _ = load_attendee_dataset()
    people = tables["people"]
    engagement = tables["engagement"]
    regs = tables["registrations"]
    reghist = tables["registration_history"]
    checkins = tables["checkins"]

    ext = people[people["person_type"] == "external"].copy()
    ext_ids = set(ext["person_id"])

    latest_reg = (
        reghist.sort_values(["registration_id", "effective_at", "history_id"])
        .groupby("registration_id", as_index=False)
        .last()
    )
    ver_chk = checkins[
        (checkins["person_id"].isin(ext_ids))
        & (checkins["result"] == "admitted")
        & (checkins["verification"] == "verified")
    ].copy()
    ver_ids = set(ver_chk["person_id"])

    reg_p = ext[ext["person_id"].isin(set(regs["person_id"]))].merge(
        regs[["person_id", "registration_id", "registered_at", "campaign_id"]],
        on="person_id",
        how="inner",
    ).merge(latest_reg[["registration_id", "status"]], on="registration_id", how="left")
    reg_p["attended"] = reg_p["person_id"].isin(ver_ids).astype(int)

    eng_ext = engagement[engagement["person_id"].isin(ext_ids)]
    signal_tests = []
    for ev_type, label in [
        ("brochure_download", "Brochure Downloaded"),
        ("event_question_submitted", "Programme Question Submitted"),
        ("nurture_email_opened", "Nurture Email Opened"),
        ("nurture_email_clicked", "Nurture Email Clicked"),
        ("opted_out", "Opted Out of Nurture"),
    ]:
        ev_ids = set(eng_ext[eng_ext["event_type"] == ev_type]["person_id"])
        reg_p["flag"] = reg_p["person_id"].isin(ev_ids).astype(int)
        ct = pd.crosstab(reg_p["flag"], reg_p["attended"])
        chi2, pval = _chi2_2x2_yates(ct)
        grp = reg_p.groupby("flag")["attended"].agg(["count", "mean"])
        rate_0 = round(100.0 * float(grp.loc[0, "mean"]), 2)
        rate_1 = round(100.0 * float(grp.loc[1, "mean"]), 2)
        signal_tests.append({
            "signal": ev_type,
            "label": label,
            "count_with_signal": int(grp.loc[1, "count"]),
            "count_without_signal": int(grp.loc[0, "count"]),
            "show_up_with_pct": rate_1,
            "show_up_without_pct": rate_0,
            "lift_pp": round(rate_1 - rate_0, 2),
            "chi2": round(float(chi2), 3),
            "p_value": float(pval),
            "statistically_significant": bool(pval < 0.01),
        })

    # Campaign heterogeneity test
    ct_camp = pd.crosstab(reg_p["campaign_id"], reg_p["attended"])
    chi2_c, dof_c, pval_c = _chi2_general(ct_camp)

    # Monthly cohort show-up rates
    reg_p["reg_month"] = pd.to_datetime(reg_p["registered_at"]).dt.strftime("%Y-%m")
    cohort_rows = []
    for m, grp in reg_p.groupby("reg_month"):
        cohort_rows.append({
            "month": m,
            "registrations": int(len(grp)),
            "attended": int(grp["attended"].sum()),
            "show_up_pct": round(100.0 * float(grp["attended"].mean()), 1),
        })

    # Attendance day split
    ver_chk["day"] = pd.to_datetime(ver_chk["occurred_at"]).dt.strftime("%Y-%m-%d")
    day_patterns = ver_chk.groupby("person_id")["day"].unique().apply(lambda d: "+".join(sorted(d))).value_counts().to_dict()

    return {
        "engagement_signal_tests": signal_tests,
        "campaign_show_up_chi2": {
            "chi2": round(float(chi2_c), 2),
            "dof": int(dof_c),
            "p_value": float(pval_c),
        },
        "registration_month_cohorts": cohort_rows,
        "attendance_day_patterns": {str(k): int(v) for k, v in day_patterns.items()},
    }
