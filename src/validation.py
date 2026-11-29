"""Automated validation checks for Challenge A, Challenge B, and 2026 forecast reconciliation."""
from __future__ import annotations

from src.metrics_engine import (
    compute_attendee_metrics,
    compute_sponsor_metrics,
    get_2026_strategy_model,
)
from src.analytics import compute_diagnostic_analytics


def run_all_validations() -> dict:
    """Assert every reconciliation rule and return a structured validation report."""
    att = compute_attendee_metrics()
    spo = compute_sponsor_metrics()
    model = get_2026_strategy_model()
    diag = compute_diagnostic_analytics()

    ov = att["overall"]
    camps = att["campaigns"]

    # 1. Challenge A reconciliation assertions
    assert ov["identified_external_people"] == 3625, f"Expected 3625 external people, got {ov['identified_external_people']}"
    assert ov["campaign_attributed_leads"] + ov["unattributed_walkin_visitors"] == ov["identified_external_people"]
    assert ov["external_registrations"] == 2800
    assert ov["confirmed_registrations"] == 2500
    assert ov["unique_verified_external_visitors"] == 2050
    assert ov["attributed_verified_visitors"] + ov["unattributed_walkin_visitors"] == ov["unique_verified_external_visitors"]
    assert ov["net_spend_inr"] == 274000
    assert ov["gross_spend_inr"] + ov["credits_inr"] == ov["net_spend_inr"]
    assert sum(c["net_spend_inr"] for c in camps) == ov["net_spend_inr"]
    assert sum(c["registrations"] for c in camps) == ov["external_registrations"]
    assert sum(c["verified_visitors"] for c in camps) == ov["attributed_verified_visitors"]

    # 2. Challenge B reconciliation assertions
    sov = spo["overall"]
    assert sov["total_brands"] == 180
    assert sov["confirmed_partnerships"] == 24
    assert sov["confirmed_total_value_inr"] == 2240000
    assert sov["confirmed_cash_face_value_inr"] + sov["confirmed_inkind_face_value_inr"] == sov["confirmed_total_value_inr"]
    assert sov["cash_collected_inr"] is None
    assert sov["campaign_spend_inr"] is None

    # 3. 2026 Forecast reconciliation assertions
    ms = model["summary"]
    assert ms["base_case"]["total_visitors"] == 3200
    assert ms["stretch_case"]["total_visitors"] == 3850
    assert ms["stretch_case"]["total_visitors"] <= model["venue_constraints"]["unique_2day_capacity"]
    assert ms["stretch_case"]["campaign_spend_inr"] <= model["venue_constraints"]["budget_cap_inr"]
    assert sum(s["base_case"]["incremental_vs_2025"] for s in model["strategies"]) + (
        model["walkins"]["base_case"] - model["walkins"]["baseline_2025"]
    ) == (3200 - 2050)

    return {
        "status": "ALL_PASSED",
        "attendee_checks": "11/11 passed",
        "sponsor_checks": "6/6 passed",
        "model_2026_checks": "5/5 passed",
        "diagnostic_tests_count": len(diag["engagement_signal_tests"]),
    }


if __name__ == "__main__":
    print(run_all_validations())
