"""Deterministic KPI, funnel, reconciliation, and 2026 forecast engine."""
from __future__ import annotations

from typing import Any, Dict, Optional
import pandas as pd

from src.data_loader import load_attendee_dataset, load_sponsor_dataset


def compute_attendee_metrics(cutoff_date: Optional[str] = None) -> Dict[str, Any]:
    """Compute complete Challenge A metrics following Field Guide rules."""
    tables, dedup_log = load_attendee_dataset()
    event = tables["event"].iloc[0].to_dict()
    targets_df = tables["targets"].sort_values("effective_at")
    campaigns_df = tables["campaigns"]
    daily = tables["daily_marketing"].copy()
    people = tables["people"].copy()
    engagement = tables["engagement"].copy()
    regs = tables["registrations"].copy()
    reghist = tables["registration_history"].copy()
    checkins = tables["checkins"].copy()

    if cutoff_date:
        cutoff_ts = pd.Timestamp(f"{cutoff_date} 23:59:59+05:30").tz_localize(None)
        targets_df = targets_df[targets_df["effective_at"] <= cutoff_ts]
        daily = daily[daily["activity_date"] <= pd.Timestamp(cutoff_date)]
        people = people[people["first_seen_at"] <= cutoff_ts]
        engagement = engagement[engagement["occurred_at"] <= cutoff_ts]
        regs = regs[regs["registered_at"] <= cutoff_ts]
        reghist = reghist[reghist["effective_at"] <= cutoff_ts]
        checkins = checkins[checkins["occurred_at"] <= cutoff_ts]

    active_target = targets_df.iloc[-1].to_dict() if len(targets_df) else {}

    # External vs non-external segmentation
    ext_people = people[people["person_type"] == "external"].copy()
    ext_ids = set(ext_people["person_id"])
    excluded_counts = people[people["person_type"] != "external"]["person_type"].value_counts().to_dict()

    # Latest registration status per registration_id
    reghist_sorted = reghist.sort_values(["registration_id", "effective_at", "history_id"])
    latest_reg = reghist_sorted.groupby("registration_id", as_index=False).last() if len(reghist_sorted) else pd.DataFrame(columns=reghist.columns)
    ext_regs = regs[regs["person_id"].isin(ext_ids)].copy()
    ext_latest_reg = latest_reg[latest_reg["person_id"].isin(ext_ids)].copy()

    # Verified external check-ins: admitted + verified + external person
    ext_chk = checkins[checkins["person_id"].isin(ext_ids)].copy()
    ver_chk = ext_chk[(ext_chk["result"] == "admitted") & (ext_chk["verification"] == "verified")].copy()

    unique_ver_visitors = int(ver_chk["person_id"].nunique())
    attributed_visitors = int(ver_chk[ver_chk["campaign_id"].notna()]["person_id"].nunique())
    walkin_visitors = int(ver_chk[ver_chk["registration_id"].isna()]["person_id"].nunique())

    # Spend & anonymous top-of-funnel metrics
    gross_spend = int(daily[daily["marketing_spend_inr"] > 0]["marketing_spend_inr"].sum())
    credits = int(daily[daily["marketing_spend_inr"] < 0]["marketing_spend_inr"].sum())
    net_spend = int(daily["marketing_spend_inr"].sum())

    total_ext_people = int(ext_people["person_id"].nunique())
    total_ext_regs = int(ext_regs["person_id"].nunique())
    status_counts = ext_latest_reg["status"].value_counts().to_dict()
    confirmed_regs = int(status_counts.get("confirmed", 0))
    cancelled_regs = int(status_counts.get("cancelled", 0))
    waitlisted_regs = int(status_counts.get("waitlisted", 0))
    interested_regs = int(status_counts.get("interested", 0))

    # Engagement breakdown (external only)
    eng_ext = engagement[engagement["person_id"].isin(ext_ids)]
    eng_event_counts = eng_ext["event_type"].value_counts().to_dict()
    eng_unique_people = eng_ext.groupby("event_type")["person_id"].nunique().to_dict()

    # Non-admitted check-in friction
    non_admitted_chk = ext_chk[ext_chk["result"] != "admitted"].copy()
    admitted_ids = set(ver_chk["person_id"])
    denied_rows = non_admitted_chk[non_admitted_chk["result"] == "denied"]
    pending_rows = non_admitted_chk[non_admitted_chk["result"] == "pending"]
    blocked_never_admitted = int(
        non_admitted_chk[~non_admitted_chk["person_id"].isin(admitted_ids)]["person_id"].nunique()
    )

    # Campaign-level breakdown
    campaign_rows = []
    for _, c in campaigns_df.iterrows():
        cid = c["campaign_id"]
        d_c = daily[daily["campaign_id"] == cid]
        p_c = ext_people[ext_people["first_campaign_id"] == cid]
        r_c = ext_regs[ext_regs["campaign_id"] == cid]
        lr_c = ext_latest_reg[ext_latest_reg["campaign_id"] == cid]
        v_c = ver_chk[ver_chk["campaign_id"] == cid]
        e_c = eng_ext[eng_ext["campaign_id"] == cid]

        c_spend = int(d_c["marketing_spend_inr"].sum())
        c_imps = int(d_c["impressions"].sum())
        c_clicks = int(d_c["clicks"].sum())
        c_sessions = int(d_c["landing_page_sessions"].sum())
        c_reg_starts = int(d_c["registration_starts"].sum())
        c_leads = int(p_c["person_id"].nunique())
        c_regs = int(r_c["person_id"].nunique())
        c_st = lr_c["status"].value_counts().to_dict()
        c_conf = int(c_st.get("confirmed", 0))
        c_canc = int(c_st.get("cancelled", 0))
        c_wait = int(c_st.get("waitlisted", 0))
        c_intr = int(c_st.get("interested", 0))
        c_vis = int(v_c["person_id"].nunique())
        c_broch = int(e_c[e_c["event_type"] == "brochure_download"]["person_id"].nunique())
        c_ques = int(e_c[e_c["event_type"] == "event_question_submitted"]["person_id"].nunique())
        c_optout = int(e_c[e_c["event_type"] == "opted_out"]["person_id"].nunique())

        campaign_rows.append({
            "campaign_id": cid,
            "campaign_name": c["campaign_name"],
            "channel": c["channel"],
            "owner_name": c["owner_name"],
            "target_audience": c["target_audience"],
            "net_spend_inr": c_spend,
            "impressions": c_imps,
            "clicks": c_clicks,
            "ctr_pct": round(100.0 * c_clicks / c_imps, 2) if c_imps else 0.0,
            "landing_page_sessions": c_sessions,
            "registration_starts": c_reg_starts,
            "identified_leads": c_leads,
            "registrations": c_regs,
            "confirmed": c_conf,
            "cancelled": c_canc,
            "waitlisted": c_wait,
            "interested": c_intr,
            "verified_visitors": c_vis,
            "lead_to_reg_pct": round(100.0 * c_regs / c_leads, 1) if c_leads else 0.0,
            "show_up_of_regs_pct": round(100.0 * c_vis / c_regs, 1) if c_regs else 0.0,
            "show_up_of_confirmed_pct": round(100.0 * c_vis / c_conf, 1) if c_conf else 0.0,
            "cpr_inr": round(c_spend / c_regs, 2) if c_regs else None,
            "cpa_inr": round(c_spend / c_vis, 2) if c_vis else None,
            "brochure_downloads": c_broch,
            "questions_submitted": c_ques,
            "opted_out": c_optout,
            "opt_out_rate_pct": round(100.0 * c_optout / c_leads, 1) if c_leads else 0.0,
        })

    # Daily time-series (for charts)
    daily_agg = (
        daily.groupby(daily["activity_date"].dt.strftime("%Y-%m-%d"))[
            ["impressions", "clicks", "landing_page_sessions", "registration_starts", "marketing_spend_inr"]
        ]
        .sum()
        .reset_index()
        .rename(columns={"activity_date": "date"})
    )
    reg_daily = (
        ext_regs.groupby(ext_regs["registered_at"].dt.strftime("%Y-%m-%d"))["person_id"]
        .nunique()
        .reset_index()
        .rename(columns={"registered_at": "date", "person_id": "registrations"})
    )
    ts_df = daily_agg.merge(reg_daily, on="date", how="outer").fillna(0).sort_values("date")
    for col in ["impressions", "clicks", "landing_page_sessions", "registration_starts", "marketing_spend_inr", "registrations"]:
        ts_df[col] = ts_df[col].astype(int)

    overall = {
        "impressions": int(daily["impressions"].sum()),
        "clicks": int(daily["clicks"].sum()),
        "landing_page_sessions": int(daily["landing_page_sessions"].sum()),
        "registration_starts": int(daily["registration_starts"].sum()),
        "identified_external_people": total_ext_people,
        "campaign_attributed_leads": int(ext_people[ext_people["first_campaign_id"].notna()]["person_id"].nunique()),
        "external_registrations": total_ext_regs,
        "confirmed_registrations": confirmed_regs,
        "cancelled_registrations": cancelled_regs,
        "waitlisted_registrations": waitlisted_regs,
        "interested_registrations": interested_regs,
        "unique_verified_external_visitors": unique_ver_visitors,
        "attributed_verified_visitors": attributed_visitors,
        "unattributed_walkin_visitors": walkin_visitors,
        "verified_checkin_events": int(len(ver_chk)),
        "gross_spend_inr": gross_spend,
        "credits_inr": credits,
        "net_spend_inr": net_spend,
        "approved_budget_inr": int(active_target.get("marketing_budget_inr", 0)),
        "cost_per_registration_inr": round(net_spend / total_ext_regs, 2) if total_ext_regs else None,
        "cost_per_attributed_attendee_inr": round(net_spend / attributed_visitors, 2) if attributed_visitors else None,
        "overall_cost_per_attendee_inr": round(net_spend / unique_ver_visitors, 2) if unique_ver_visitors else None,
        "lead_to_reg_pct": round(100.0 * total_ext_regs / ext_people[ext_people["first_campaign_id"].notna()]["person_id"].nunique(), 1),
        "reg_to_attendance_pct": round(100.0 * attributed_visitors / total_ext_regs, 1) if total_ext_regs else 0.0,
        "confirmed_to_attendance_pct": round(100.0 * attributed_visitors / confirmed_regs, 1) if confirmed_regs else 0.0,
        "excluded_people_counts": excluded_counts,
        "gate_friction": {
            "denied_events": int(len(denied_rows)),
            "pending_events": int(len(pending_rows)),
            "unique_blocked_never_admitted": blocked_never_admitted,
        },
        "engagement_unique_people": eng_unique_people,
        "engagement_event_counts": eng_event_counts,
    }

    return {
        "event": {k: str(v) for k, v in event.items()},
        "active_target": {k: (str(v) if isinstance(v, pd.Timestamp) else v) for k, v in active_target.items()},
        "targets_history": [
            {k: (str(v) if isinstance(v, pd.Timestamp) else v) for k, v in row.items()}
            for row in targets_df.to_dict(orient="records")
        ],
        "overall": overall,
        "campaigns": campaign_rows,
        "daily_timeseries": ts_df.to_dict(orient="records"),
        "deduplication_log": [vars(d) for d in dedup_log],
        "notes": {
            "reported_reach_warning": "Summed daily reported_reach (666,297) is NOT globally unique people due to cross-day overlap.",
            "walkin_warning": "125 external walk-in visitors have no campaign_id or registration_id; unattributed does not mean zero acquisition cost.",
            "non_causal_warning": "Campaign attribution records first-touch/registration source, not causal incrementality.",
        },
    }


def compute_sponsor_metrics() -> Dict[str, Any]:
    """Compute Challenge B metrics independently for comparison & reporting only."""
    tables, dedup_log = load_sponsor_dataset()
    targets_df = tables["targets"].sort_values("effective_at")
    active_target = targets_df.iloc[-1].to_dict()
    brands = tables["brands"]
    contacts = tables["contacts"]
    campaigns = tables["campaigns"]
    interactions = tables["interactions"]
    qual = tables["brand_qualification"].sort_values(["brand_id", "effective_at", "history_id"])
    latest_qual = qual.groupby("brand_id", as_index=False).last()
    opps = tables["opportunities"]
    opphist = tables["opportunity_history"].sort_values(["opportunity_id", "effective_at", "history_id"])
    latest_opp = opphist.groupby("opportunity_id", as_index=False).last().merge(
        opps[["opportunity_id", "support_type", "sponsor_campaign_id"]], on="opportunity_id", how="left"
    )

    confirmed = latest_opp[latest_opp["stage"] == "partner_confirmed"]
    camp_rows = []
    for _, c in campaigns.iterrows():
        scid = c["sponsor_campaign_id"]
        si = interactions[interactions["sponsor_campaign_id"] == scid]
        lq = latest_qual[latest_qual["sponsor_campaign_id"] == scid]
        lo = latest_opp[latest_opp["sponsor_campaign_id"] == scid]
        conf_c = lo[lo["stage"] == "partner_confirmed"]
        camp_rows.append({
            "sponsor_campaign_id": scid,
            "campaign_name": c["campaign_name"],
            "channel": c["channel"],
            "interaction_events": int(len(si)),
            "unique_brands_engaged": int(si["brand_id"].nunique()),
            "positive_reply_brands": int(si[(si["event_type"] == "replied") & (si["outcome"] == "positive")]["brand_id"].nunique()),
            "meetings_held_brands": int(si[si["event_type"] == "meeting_held"]["brand_id"].nunique()),
            "latest_qualified_brands": int((lq["qualification_status"] == "qualified").sum()),
            "opportunities": int(len(lo)),
            "confirmed_partnerships": int(len(conf_c)),
            "confirmed_total_value_inr": int(conf_c["confirmed_value_inr"].sum()),
            "confirmed_cash_value_inr": int(conf_c[conf_c["support_type"] == "cash"]["confirmed_value_inr"].sum()),
            "confirmed_inkind_value_inr": int(conf_c[conf_c["support_type"] == "in_kind"]["confirmed_value_inr"].sum()),
        })

    return {
        "active_target": {k: (str(v) if isinstance(v, pd.Timestamp) else v) for k, v in active_target.items()},
        "overall": {
            "total_brands": int(len(brands)),
            "total_contacts": int(len(contacts)),
            "interaction_events": int(len(interactions)),
            "unique_brands_positive_reply": int(interactions[(interactions["event_type"] == "replied") & (interactions["outcome"] == "positive")]["brand_id"].nunique()),
            "unique_brands_meeting_held": int(interactions[interactions["event_type"] == "meeting_held"]["brand_id"].nunique()),
            "qualification_breakdown": latest_qual["qualification_status"].value_counts().to_dict(),
            "opportunity_stage_breakdown": latest_opp["stage"].value_counts().to_dict(),
            "confirmed_partnerships": int(len(confirmed)),
            "confirmed_total_value_inr": int(confirmed["confirmed_value_inr"].sum()),
            "confirmed_cash_face_value_inr": int(confirmed[confirmed["support_type"] == "cash"]["confirmed_value_inr"].sum()),
            "confirmed_inkind_face_value_inr": int(confirmed[confirmed["support_type"] == "in_kind"]["confirmed_value_inr"].sum()),
            "cash_collected_inr": None,
            "campaign_spend_inr": None,
        },
        "campaigns": camp_rows,
        "deduplication_log": [vars(d) for d in dedup_log],
        "data_gaps": [
            "No bank receipt, payment date, invoice, or cash_collected field exists in the dataset.",
            "confirmed_value_inr is face value only (includes ₹240,000 in-kind) and is explicitly not cash collected.",
            "No campaign spend/budget field exists; sponsor CAC and ROI cannot be calculated.",
        ],
    }


def get_2026_strategy_model() -> Dict[str, Any]:
    """Return the reconciled 2026 Bengaluru Growth Strategy model (Base vs Stretch)."""
    strategies = [
        {
            "rank": 1,
            "strategy_id": "STRAT-01",
            "mapped_campaign_id": "C04",
            "name": "Inter-College Club & Squad Passes (College Partnerships 2.0)",
            "decision": "Double Down",
            "channel": "college_partners",
            "rice": {"reach": 9, "impact": 3.0, "confidence": 1.0, "effort": 0.3, "score": 90.0},
            "baseline_2025_visitors": 385,
            "baseline_2025_spend_inr": 31000,
            "base_case": {"budget_inr": 95000, "leads": 1350, "registrations": 1220, "verified_visitors": 1050, "show_up_pct": 86.1, "cpa_inr": 90.48, "incremental_vs_2025": 665},
            "stretch_case": {"budget_inr": 110000, "leads": 1580, "registrations": 1440, "verified_visitors": 1250, "show_up_pct": 86.8, "cpa_inr": 88.00, "incremental_vs_2025": 865},
            "timeline": "Weeks 1-10",
            "owner": "Meera Iyer",
            "early_signal": "Club MOU sign-ups & group code redemptions in Wk 1-3",
            "thresholds": {"scale": "Club pass show-up >= 82% & CPA <= Rs 95", "change": "Show-up 70-81% or CPA Rs 96-120", "stop": "Club conversion < 50% or CPA > Rs 130 by Wk 4"},
        },
        {
            "rank": 2,
            "strategy_id": "STRAT-02",
            "mapped_campaign_id": "C05",
            "name": "Double-Sided Buddy Referral Loop & QR Gate Fast-Track",
            "decision": "Double Down",
            "channel": "referrals",
            "rice": {"reach": 8, "impact": 3.0, "confidence": 0.9, "effort": 0.3, "score": 72.0},
            "baseline_2025_visitors": 275,
            "baseline_2025_spend_inr": 19000,
            "base_case": {"budget_inr": 75000, "leads": 1060, "registrations": 920, "verified_visitors": 750, "show_up_pct": 81.5, "cpa_inr": 100.00, "incremental_vs_2025": 475},
            "stretch_case": {"budget_inr": 90000, "leads": 1240, "registrations": 1080, "verified_visitors": 900, "show_up_pct": 83.3, "cpa_inr": 100.00, "incremental_vs_2025": 625},
            "timeline": "Weeks 2-12",
            "owner": "Dev Malhotra",
            "early_signal": "K-factor (invites sent per registrant) & 48h buddy conversion",
            "thresholds": {"scale": "K >= 0.35 & CPA <= Rs 105", "change": "K 0.20-0.34 or CPA Rs 106-135", "stop": "K < 0.15 or fraud/dup rate > 10%"},
        },
        {
            "rank": 3,
            "strategy_id": "STRAT-03",
            "mapped_campaign_id": "C06+C07",
            "name": "Intent-Gated Programme Hub, SEO & Community AMAs",
            "decision": "Scale Selectively",
            "channel": "organic_community",
            "rice": {"reach": 6, "impact": 2.0, "confidence": 0.9, "effort": 0.2, "score": 54.0},
            "baseline_2025_visitors": 360,
            "baseline_2025_spend_inr": 30000,
            "base_case": {"budget_inr": 50000, "leads": 760, "registrations": 640, "verified_visitors": 520, "show_up_pct": 81.3, "cpa_inr": 96.15, "incremental_vs_2025": 160},
            "stretch_case": {"budget_inr": 55000, "leads": 880, "registrations": 750, "verified_visitors": 620, "show_up_pct": 82.7, "cpa_inr": 88.71, "incremental_vs_2025": 260},
            "timeline": "Weeks 1-12",
            "owner": "Arjun Verma",
            "early_signal": "Brochure download rate (>55%) & AMA question submissions",
            "thresholds": {"scale": "Brochure DL >= 60% & show-up >= 80%", "change": "Brochure DL 40-59% or opt-out > 5%", "stop": "Opt-out rate > 8% on community blasts"},
        },
        {
            "rank": 4,
            "strategy_id": "STRAT-04",
            "mapped_campaign_id": "C01",
            "name": "Show-Up-Incentivized Micro-Ambassador Pods + Gate Recovery",
            "decision": "Iterate / Conditional",
            "channel": "ambassadors",
            "rice": {"reach": 6, "impact": 2.0, "confidence": 0.75, "effort": 0.3, "score": 30.0},
            "baseline_2025_visitors": 390,
            "baseline_2025_spend_inr": 42000,
            "base_case": {"budget_inr": 60000, "leads": 690, "registrations": 600, "verified_visitors": 480, "show_up_pct": 80.0, "cpa_inr": 125.00, "incremental_vs_2025": 90},
            "stretch_case": {"budget_inr": 70000, "leads": 820, "registrations": 710, "verified_visitors": 580, "show_up_pct": 81.7, "cpa_inr": 120.69, "incremental_vs_2025": 190},
            "timeline": "Weeks 2-11",
            "owner": "Meera Iyer",
            "early_signal": "48h pre-event RSVP reconfirmation & zero gate scanner denials",
            "thresholds": {"scale": "Pod show-up >= 80% & gate denial < 1%", "change": "Show-up 68-79% or CPA Rs 126-150", "stop": "Ambassador pod show-up < 65% by Wk 5"},
        },
        {
            "rank": 5,
            "strategy_id": "STRAT-05",
            "mapped_campaign_id": "C02+C03",
            "name": "Paid Social & Creator Ads -> Retargeting-Only Pivot",
            "decision": "Deprioritize / Cap & Pivot",
            "channel": "paid_creators",
            "rice": {"reach": 8, "impact": 1.0, "confidence": 0.6, "effort": 0.5, "score": 9.6},
            "baseline_2025_visitors": 515,
            "baseline_2025_spend_inr": 152000,
            "base_case": {"budget_inr": 55000, "leads": 540, "registrations": 380, "verified_visitors": 250, "show_up_pct": 65.8, "cpa_inr": 220.00, "incremental_vs_2025": -265},
            "stretch_case": {"budget_inr": 75000, "leads": 660, "registrations": 470, "verified_visitors": 320, "show_up_pct": 68.1, "cpa_inr": 234.38, "incremental_vs_2025": -195},
            "timeline": "Weeks 5-11 (retargeting window)",
            "owner": "Nisha Rao",
            "early_signal": "Brochure-retargeted CPR <= Rs 145 & opt-out < 6%",
            "thresholds": {"scale": "CPA <= Rs 180 & show-up >= 70%", "change": "CPA Rs 181-240 -> tighten audience", "stop": "CPA > Rs 240 or opt-out > 8% -> freeze & reallocate"},
        },
    ]

    walkins = {"baseline_2025": 125, "base_case": 150, "stretch_case": 180}
    base_camp_vis = sum(s["base_case"]["verified_visitors"] for s in strategies)
    stretch_camp_vis = sum(s["stretch_case"]["verified_visitors"] for s in strategies)
    base_spend = sum(s["base_case"]["budget_inr"] for s in strategies)
    stretch_spend = sum(s["stretch_case"]["budget_inr"] for s in strategies)
    base_regs = sum(s["base_case"]["registrations"] for s in strategies)
    stretch_regs = sum(s["stretch_case"]["registrations"] for s in strategies)

    return {
        "city": "Bengaluru (Bangalore Urban), Karnataka",
        "venue_constraints": {
            "unique_2day_capacity": 4000,
            "daily_concurrent_capacity": 2800,
            "budget_cap_inr": 400000,
            "cycle_days": 90,
        },
        "strategies": strategies,
        "walkins": walkins,
        "summary": {
            "baseline_2025": {
                "spend_inr": 274000,
                "registrations": 2800,
                "attributed_visitors": 1925,
                "walkin_visitors": 125,
                "total_visitors": 2050,
                "attributed_cpa_inr": 142.34,
                "overall_cpa_inr": 133.66,
            },
            "base_case": {
                "campaign_spend_inr": base_spend,
                "contingency_reserve_inr": 20000,
                "total_approved_budget_inr": base_spend + 20000,
                "registrations": base_regs,
                "attributed_visitors": base_camp_vis,
                "walkin_visitors": walkins["base_case"],
                "total_visitors": base_camp_vis + walkins["base_case"],
                "attributed_cpa_inr": round(base_spend / base_camp_vis, 2),
                "overall_cpa_inr": round(base_spend / (base_camp_vis + walkins["base_case"]), 2),
                "reg_show_up_pct": round(100.0 * base_camp_vis / base_regs, 1),
            },
            "stretch_case": {
                "campaign_spend_inr": stretch_spend,
                "contingency_reserve_inr": 0,
                "total_approved_budget_inr": stretch_spend,
                "registrations": stretch_regs,
                "attributed_visitors": stretch_camp_vis,
                "walkin_visitors": walkins["stretch_case"],
                "total_visitors": stretch_camp_vis + walkins["stretch_case"],
                "attributed_cpa_inr": round(stretch_spend / stretch_camp_vis, 2),
                "overall_cpa_inr": round(stretch_spend / (stretch_camp_vis + walkins["stretch_case"]), 2),
                "reg_show_up_pct": round(100.0 * stretch_camp_vis / stretch_regs, 1),
            },
        },
    }
