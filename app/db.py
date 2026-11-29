"""SQLite persistence layer for the CampusFest Growth Center (Challenge A)."""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
LOCAL_DB_DIR = ROOT_DIR / "data" / "app_db"


def _resolve_db_path() -> Path:
    custom = (os.getenv("GROWTH_DB_PATH") or "").strip()
    if custom:
        return Path(custom)
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        return Path("/tmp/growth_center.db")
    try:
        LOCAL_DB_DIR.mkdir(parents=True, exist_ok=True)
        if os.access(LOCAL_DB_DIR, os.W_OK):
            return LOCAL_DB_DIR / "growth_center.db"
    except OSError:
        pass
    return Path("/tmp/growth_center.db")


DB_PATH = _resolve_db_path()
DB_DIR = DB_PATH.parent


def get_persistence_mode() -> str:
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or str(DB_PATH).startswith("/tmp"):
        return "vercel_tmp_ephemeral"
    return "local_sqlite"


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(force_reseed: bool = False) -> None:
    """Create schema if needed and seed realistic 2026 Growth Plan workspace."""
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS workspace_config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS campaigns (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                strategy_rank INTEGER NOT NULL DEFAULT 99,
                channel TEXT NOT NULL,
                owner TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                decision_tag TEXT NOT NULL DEFAULT 'Iterate',
                rice_score REAL NOT NULL DEFAULT 25.0,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                budget_inr INTEGER NOT NULL,
                actual_spend_inr INTEGER NOT NULL DEFAULT 0,
                target_leads INTEGER NOT NULL DEFAULT 0,
                actual_leads INTEGER NOT NULL DEFAULT 0,
                target_registrations INTEGER NOT NULL DEFAULT 0,
                actual_registrations INTEGER NOT NULL DEFAULT 0,
                actual_confirmed INTEGER NOT NULL DEFAULT 0,
                target_visitors INTEGER NOT NULL DEFAULT 0,
                actual_visitors INTEGER NOT NULL DEFAULT 0,
                opt_out_count INTEGER NOT NULL DEFAULT 0,
                brochure_downloads INTEGER NOT NULL DEFAULT 0,
                early_signal TEXT NOT NULL DEFAULT '',
                scale_threshold TEXT NOT NULL DEFAULT '',
                change_threshold TEXT NOT NULL DEFAULT '',
                stop_threshold TEXT NOT NULL DEFAULT '',
                is_simulated INTEGER NOT NULL DEFAULT 1,
                notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                owner TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'todo',
                deadline TEXT NOT NULL,
                created_by TEXT NOT NULL DEFAULT 'Growth Team',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pending_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                summary TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                resolved_at TEXT
            );

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                action TEXT NOT NULL,
                details_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        existing = conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
        if existing == 0 or force_reseed:
            _seed_data(conn)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _seed_data(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM tasks")
    conn.execute("DELETE FROM campaigns")
    conn.execute("DELETE FROM pending_actions")
    conn.execute("DELETE FROM audit_log")
    conn.execute("DELETE FROM workspace_config")

    now = _now()
    configs = {
        "edition_name": "CampusFest Bengaluru 2026 (Mid-Cycle Live Workspace)",
        "city": "Bengaluru (Bangalore Urban), Karnataka",
        "base_visitor_target": "3200",
        "stretch_visitor_target": "3850",
        "registration_target": "4000",
        "approved_budget_inr": "375000",
        "stretch_budget_inr": "400000",
        "venue_unique_cap": "4000",
        "venue_daily_cap": "2800",
        "walkin_expected": "150",
        "walkin_actual": "68",
        "cycle_progress_pct": "65",
        "data_notice": "SIMULATED mid-cycle 2026 tracking grounded on 2025 historical rates; switch to 2025 Baseline tab for raw untouched Attendee Dataset.xlsx actuals.",
    }
    for k, v in configs.items():
        conn.execute(
            "INSERT INTO workspace_config (key, value, updated_at) VALUES (?, ?, ?)",
            (k, v, now),
        )

    # Seed 5 strategy-aligned campaigns at ~Week 7 (mid-cycle) so Growth Manager & AI see realistic bottlenecks!
    seed_campaigns = [
        {
            "id": "GC-01",
            "name": "Inter-College Club & Squad Passes (C04 2.0)",
            "strategy_rank": 1,
            "channel": "college_partners",
            "owner": "Meera Iyer",
            "status": "active",
            "decision_tag": "Scale",
            "rice_score": 90.0,
            "start_date": "2026-01-15",
            "end_date": "2026-04-10",
            "budget_inr": 95000,
            "actual_spend_inr": 58000,
            "target_leads": 1350,
            "actual_leads": 940,
            "target_registrations": 1220,
            "actual_registrations": 865,
            "actual_confirmed": 815,
            "target_visitors": 1050,
            "actual_visitors": 735,  # Projected/verified RSVP-locked + early check-in commits; simulated mid-cycle
            "opt_out_count": 21,
            "brochure_downloads": 740,
            "early_signal": "Club MOU sign-ups & 4-pack squad redemptions",
            "scale_threshold": "Show-up >= 82% & CPA <= Rs 95",
            "change_threshold": "Show-up 70-81% or CPA Rs 96-120",
            "stop_threshold": "Club conversion < 50% or CPA > Rs 130 by Wk 4",
            "notes": "Top performer: 28 Bengaluru college clubs onboarded; squad show-up pacing at 85.0% with Rs 78.9 CPA.",
        },
        {
            "id": "GC-02",
            "name": "Double-Sided Buddy Referral Loop & Gate QR (C05 2.0)",
            "strategy_rank": 2,
            "channel": "referrals",
            "owner": "Dev Malhotra",
            "status": "active",
            "decision_tag": "Scale",
            "rice_score": 72.0,
            "start_date": "2026-01-22",
            "end_date": "2026-04-12",
            "budget_inr": 75000,
            "actual_spend_inr": 44000,
            "target_leads": 1060,
            "actual_leads": 710,
            "target_registrations": 920,
            "actual_registrations": 620,
            "actual_confirmed": 570,
            "target_visitors": 750,
            "actual_visitors": 510,
            "opt_out_count": 18,
            "brochure_downloads": 490,
            "early_signal": "K-factor >= 0.35 & 48h buddy conversion",
            "scale_threshold": "K >= 0.35 & CPA <= Rs 105",
            "change_threshold": "K 0.20-0.34 or CPA Rs 106-135",
            "stop_threshold": "K < 0.15 or fraud/dup rate > 10%",
            "notes": "Strong viral K=0.38; offline QR scanner cache tested to prevent 2025-style gate pending errors.",
        },
        {
            "id": "GC-03",
            "name": "Intent-Gated Programme Hub, SEO & AMAs (C06+C07 2.0)",
            "strategy_rank": 3,
            "channel": "organic_community",
            "owner": "Arjun Verma",
            "status": "active",
            "decision_tag": "Scale",
            "rice_score": 54.0,
            "start_date": "2026-01-15",
            "end_date": "2026-04-12",
            "budget_inr": 50000,
            "actual_spend_inr": 29500,
            "target_leads": 760,
            "actual_leads": 525,
            "target_registrations": 640,
            "actual_registrations": 445,
            "actual_confirmed": 410,
            "target_visitors": 520,
            "actual_visitors": 362,
            "opt_out_count": 14,
            "brochure_downloads": 395,
            "early_signal": "Brochure DL >= 60% & AMA questions submitted",
            "scale_threshold": "Brochure DL >= 60% & show-up >= 80%",
            "change_threshold": "Brochure DL 40-59% or opt-out > 5%",
            "stop_threshold": "Opt-out rate > 8% on community blasts",
            "notes": "Interactive schedule + brochure trigger hitting 75.2% download rate; replaced passive email blasts.",
        },
        {
            "id": "GC-04",
            "name": "Show-Up-Incentivized Micro-Ambassador Pods (C01 2.0)",
            "strategy_rank": 4,
            "channel": "ambassadors",
            "owner": "Meera Iyer",
            "status": "active",
            "decision_tag": "Change",
            "rice_score": 30.0,
            "start_date": "2026-01-25",
            "end_date": "2026-04-10",
            "budget_inr": 60000,
            "actual_spend_inr": 41000,
            "target_leads": 690,
            "actual_leads": 430,
            "target_registrations": 600,
            "actual_registrations": 355,
            "actual_confirmed": 315,
            "target_visitors": 480,
            "actual_visitors": 258,
            "opt_out_count": 19,
            "brochure_downloads": 240,
            "early_signal": "48h pre-event RSVP & zero scanner denials",
            "scale_threshold": "Pod show-up >= 80% & gate denial < 1%",
            "change_threshold": "Show-up 68-79% or CPA Rs 126-150",
            "stop_threshold": "Pod show-up < 65% by Wk 5",
            "notes": "Pacing at 72.7% projected show-up & Rs 158.9 CPA; 2 outer-ring campus pods lagging on RSVP confirmation.",
        },
        {
            "id": "GC-05",
            "name": "Paid Social & Creator Retargeting Cap (C02+C03 Pivot)",
            "strategy_rank": 5,
            "channel": "paid_creators",
            "owner": "Nisha Rao",
            "status": "active",
            "decision_tag": "Stop",
            "rice_score": 9.6,
            "start_date": "2026-02-10",
            "end_date": "2026-04-10",
            "budget_inr": 55000,
            "actual_spend_inr": 48500,
            "target_leads": 540,
            "actual_leads": 395,
            "target_registrations": 380,
            "actual_registrations": 245,
            "actual_confirmed": 190,
            "target_visitors": 250,
            "actual_visitors": 132,
            "opt_out_count": 42,
            "brochure_downloads": 115,
            "early_signal": "Brochure-retargeted CPR <= Rs 145 & opt-out < 6%",
            "scale_threshold": "CPA <= Rs 180 & show-up >= 70%",
            "change_threshold": "CPA Rs 181-240 -> tighten audience",
            "stop_threshold": "CPA > Rs 240 or opt-out > 8% -> freeze & reallocate",
            "notes": "ALERT: Breached STOP threshold! Current CPA Rs 367.4 (> Rs 240), show-up 53.9%, opt-out 10.6% (> 8%). Cold ad sets still leaking spend.",
        },
    ]

    for c in seed_campaigns:
        conn.execute(
            """
            INSERT INTO campaigns (
                id, name, strategy_rank, channel, owner, status, decision_tag, rice_score,
                start_date, end_date, budget_inr, actual_spend_inr,
                target_leads, actual_leads, target_registrations, actual_registrations,
                actual_confirmed, target_visitors, actual_visitors, opt_out_count, brochure_downloads,
                early_signal, scale_threshold, change_threshold, stop_threshold, is_simulated, notes, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                c["id"], c["name"], c["strategy_rank"], c["channel"], c["owner"], c["status"], c["decision_tag"],
                c["rice_score"], c["start_date"], c["end_date"], c["budget_inr"], c["actual_spend_inr"],
                c["target_leads"], c["actual_leads"], c["target_registrations"], c["actual_registrations"],
                c["actual_confirmed"], c["target_visitors"], c["actual_visitors"], c["opt_out_count"],
                c["brochure_downloads"], c["early_signal"], c["scale_threshold"], c["change_threshold"],
                c["stop_threshold"], c["notes"], now,
            ),
        )

    seed_tasks = [
        ("GC-01", "Sign MOUs with 12 additional South Bengaluru engineering & design clubs", "Deploy 4-pack squad pass codes via club presidents.", "Meera Iyer", "high", "in_progress", "2026-03-20"),
        ("GC-02", "Deploy offline QR pre-cache & manual override SOP at Gate 1 & Gate 2", "Prevent repeat of 2025's 60 denied/pending C01 scanner errors.", "Dev Malhotra", "high", "in_progress", "2026-03-25"),
        ("GC-03", "Replace generic reminder emails with interactive schedule + speaker AMA", "Brochure downloaders show +12.8pp higher show-up (p=3.6e-13).", "Arjun Verma", "high", "done", "2026-03-05"),
        ("GC-04", "Audit 2 outer-ring campus ambassador pods & switch payout to verified check-ins", "Ensure 48h pre-event RSVP confirmation before releasing incentives.", "Meera Iyer", "medium", "todo", "2026-03-22"),
        ("GC-05", "Pause cold Paid Social & Creator ad sets breaching Rs 240 CPA threshold", "Reallocate remaining budget to GC-01 Squad Passes & GC-02 Referrals.", "Nisha Rao", "high", "todo", "2026-03-18"),
        ("GC-02", "Launch 48h Bring-a-Buddy SMS/WhatsApp trigger on registration confirmation", "Target K-factor >= 0.35 among confirmed registrants.", "Dev Malhotra", "medium", "done", "2026-03-01"),
        ("GC-01", "Cap Day 1 concurrent slot reservations at 2,600 to protect 2,800 venue limit", "Balance overflow registrations onto Day 2 flagship hackathons.", "Meera Iyer", "medium", "todo", "2026-03-28"),
    ]
    for cid, title, desc, owner, prio, st, dl in seed_tasks:
        conn.execute(
            """
            INSERT INTO tasks (campaign_id, title, description, owner, priority, status, deadline, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Seed Plan', ?, ?)
            """,
            (cid, title, desc, owner, prio, st, dl, now, now),
        )

    conn.execute(
        "INSERT INTO audit_log (entity_type, entity_id, action, details_json, created_at) VALUES (?, ?, ?, ?, ?)",
        ("workspace", "seed", "initialized", json.dumps({"campaigns": 5, "tasks": len(seed_tasks)}), now),
    )


def get_workspace_snapshot() -> Dict[str, Any]:
    """Read live SQLite workspace config, campaigns, tasks, and compute deterministic live KPIs."""
    if not DB_PATH.exists():
        init_db()
    with get_conn() as conn:
        cfg_rows = conn.execute("SELECT key, value FROM workspace_config").fetchall()
        config = {r["key"]: r["value"] for r in cfg_rows}

        camp_rows = [dict(r) for r in conn.execute("SELECT * FROM campaigns ORDER BY strategy_rank ASC, id ASC").fetchall()]
        task_rows = [dict(r) for r in conn.execute(
            """
            SELECT t.*, c.name AS campaign_name
            FROM tasks t LEFT JOIN campaigns c ON t.campaign_id = c.id
            ORDER BY CASE t.status WHEN 'todo' THEN 1 WHEN 'in_progress' THEN 2 WHEN 'blocked' THEN 3 ELSE 4 END,
                     CASE t.priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                     t.deadline ASC
            """
        ).fetchall()]
        audit_rows = [dict(r) for r in conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 15").fetchall()]

    # Enrich each campaign with live deterministic KPIs & automated threshold evaluation
    enriched_campaigns = []
    for c in camp_rows:
        regs = c["actual_registrations"]
        vis = c["actual_visitors"]
        spend = c["actual_spend_inr"]
        budget = c["budget_inr"]
        leads = c["actual_leads"]
        conf = c["actual_confirmed"]

        show_up_pct = round(100.0 * vis / regs, 1) if regs > 0 else 0.0
        lead_to_reg_pct = round(100.0 * regs / leads, 1) if leads > 0 else 0.0
        cpr = round(spend / regs, 2) if regs > 0 else None
        cpa = round(spend / vis, 2) if vis > 0 else None
        opt_out_pct = round(100.0 * c["opt_out_count"] / leads, 1) if leads > 0 else 0.0
        budget_util_pct = round(100.0 * spend / budget, 1) if budget > 0 else 0.0
        target_pacing_pct = round(100.0 * vis / c["target_visitors"], 1) if c["target_visitors"] > 0 else 0.0

        # Deterministic decision signal based on live CPA / show-up / opt-out
        auto_signal = "Scale"
        signal_reason = "Performing within target efficiency."
        if c["status"] in ("stopped", "paused"):
            auto_signal = "Paused/Stopped"
            signal_reason = f"Campaign is currently {c['status']}."
        elif (cpa is not None and cpa > 240) or opt_out_pct > 8.0 or show_up_pct < 60.0:
            auto_signal = "Stop"
            reasons = []
            if cpa is not None and cpa > 240:
                reasons.append(f"CPA Rs {cpa:.0f} > Rs 240 stop threshold")
            if opt_out_pct > 8.0:
                reasons.append(f"Opt-out {opt_out_pct:.1f}% > 8%")
            if show_up_pct < 60.0:
                reasons.append(f"Show-up {show_up_pct:.1f}% < 60%")
            signal_reason = "; ".join(reasons)
        elif (cpa is not None and cpa > 125) or show_up_pct < 76.0:
            auto_signal = "Change"
            signal_reason = f"Show-up {show_up_pct:.1f}% / CPA Rs {cpa:.0f} needs optimization."
        else:
            signal_reason = f"Strong efficiency: {show_up_pct:.1f}% show-up, Rs {cpa:.0f} CPA."

        # Projected end-of-cycle visitors: if active, scale remaining unspent budget at current marginal efficiency (capped prudently)
        remaining_budget = max(0, budget - spend)
        if c["status"] == "active" and cpa and cpa > 0 and remaining_budget > 0:
            projected_visitors = int(round(vis + (remaining_budget / cpa)))
        else:
            projected_visitors = vis

        c_enriched = dict(c)
        c_enriched.update({
            "show_up_pct": show_up_pct,
            "lead_to_reg_pct": lead_to_reg_pct,
            "cpr_inr": cpr,
            "cpa_inr": cpa,
            "opt_out_pct": opt_out_pct,
            "budget_util_pct": budget_util_pct,
            "target_pacing_pct": target_pacing_pct,
            "auto_signal": auto_signal,
            "signal_reason": signal_reason,
            "projected_visitors": projected_visitors,
        })
        enriched_campaigns.append(c_enriched)

    total_budget = sum(c["budget_inr"] for c in enriched_campaigns)
    total_spend = sum(c["actual_spend_inr"] for c in enriched_campaigns)
    total_leads = sum(c["actual_leads"] for c in enriched_campaigns)
    total_regs = sum(c["actual_registrations"] for c in enriched_campaigns)
    total_confirmed = sum(c["actual_confirmed"] for c in enriched_campaigns)
    total_attr_vis = sum(c["actual_visitors"] for c in enriched_campaigns)
    walkin_actual = int(config.get("walkin_actual", 0))
    walkin_expected = int(config.get("walkin_expected", 0))
    total_vis = total_attr_vis + walkin_actual
    projected_total_vis = sum(c["projected_visitors"] for c in enriched_campaigns) + walkin_expected

    base_target = int(config.get("base_visitor_target", 3200))
    stretch_target = int(config.get("stretch_visitor_target", 3850))
    approved_budget = int(config.get("approved_budget_inr", 375000))

    summary = {
        "total_campaign_budget_inr": total_budget,
        "approved_budget_inr": approved_budget,
        "total_spend_inr": total_spend,
        "budget_remaining_inr": max(0, approved_budget - total_spend),
        "budget_util_pct": round(100.0 * total_spend / approved_budget, 1) if approved_budget else 0.0,
        "total_leads": total_leads,
        "total_registrations": total_regs,
        "total_confirmed": total_confirmed,
        "attributed_visitors": total_attr_vis,
        "walkin_visitors": walkin_actual,
        "total_visitors": total_vis,
        "projected_total_visitors": projected_total_vis,
        "base_visitor_target": base_target,
        "stretch_visitor_target": stretch_target,
        "target_achievement_pct": round(100.0 * total_vis / base_target, 1) if base_target else 0.0,
        "projected_achievement_pct": round(100.0 * projected_total_vis / base_target, 1) if base_target else 0.0,
        "blended_cpr_inr": round(total_spend / total_regs, 2) if total_regs else None,
        "attributed_cpa_inr": round(total_spend / total_attr_vis, 2) if total_attr_vis else None,
        "overall_cpa_inr": round(total_spend / total_vis, 2) if total_vis else None,
        "blended_show_up_pct": round(100.0 * total_attr_vis / total_regs, 1) if total_regs else 0.0,
        "open_tasks": sum(1 for t in task_rows if t["status"] != "done"),
        "done_tasks": sum(1 for t in task_rows if t["status"] == "done"),
    }

    return {
        "config": config,
        "summary": summary,
        "campaigns": enriched_campaigns,
        "tasks": task_rows,
        "audit_log": audit_rows,
    }


def log_audit(entity_type: str, entity_id: str, action: str, details: Dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO audit_log (entity_type, entity_id, action, details_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (entity_type, entity_id, action, json.dumps(details), _now()),
        )
