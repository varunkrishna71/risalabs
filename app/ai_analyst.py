"""Data-grounded AI Growth Analyst & Copilot for CampusFest Growth Center."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.db import get_conn, get_workspace_snapshot, log_audit
from src.analytics import compute_diagnostic_analytics
from src.metrics_engine import compute_attendee_metrics, get_2026_strategy_model

_HIST_2025_CACHE: Optional[Dict[str, Any]] = None
_DIAG_2025_CACHE: Optional[Dict[str, Any]] = None


def _get_hist_cached() -> Dict[str, Any]:
    global _HIST_2025_CACHE
    if _HIST_2025_CACHE is None:
        _HIST_2025_CACHE = compute_attendee_metrics()
    return _HIST_2025_CACHE


def _get_diag_cached() -> Dict[str, Any]:
    global _DIAG_2025_CACHE
    if _DIAG_2025_CACHE is None:
        _DIAG_2025_CACHE = compute_diagnostic_analytics()
    return _DIAG_2025_CACHE


UNANSWERABLE_PATTERNS: List[Tuple[str, str]] = [
    (
        r"\b(gender|male|female|age|demographic|year of study|semester|branch|degree|cgpa|home\s*town|college name|which college)\b",
        "Insufficient Data — Missing Attendee Demographics: Neither the 2025 `Attendee Dataset.xlsx` (`People` table) nor the live 2026 Growth Center database stores attendee demographics (age, gender, academic year, degree, or specific college names). Available `People` fields are limited to `person_id`, `person_name` (synthetic display label), `person_type` (`external`, `internal`, `staff`, `test`), `first_touch_source`, and `first_campaign_id`. To answer college- or demographic-level questions, we would need to add optional college/year fields to the registration form."
    ),
    (
        r"\b(sponsor|sponsorship|cash collected|bank receipt|invoice|payment date|beardo|in-kind|in kind)\b",
        "Out of Scope / Missing Payment Evidence: This Growth Center is built exclusively for **Challenge A (Attendee Growth)** — Challenge B data is intentionally kept separate. Furthermore, our Phase 2 audit of `Sponsor Dataset (1).xlsx` confirmed that sponsorship records contain **zero bank receipts, payment dates, or collected cash amounts** (and zero campaign spend data), so cash collected cannot be determined from either source dataset."
    ),
    (
        r"\b(unique reach|global reach|cross-day reach|deduplicated reach|total people reached)\b",
        "Cannot Be Determined — Non-Summable Platform Reach: `Daily Marketing` reports daily platform-level `reported_reach` (summing to 666,297 row-days across 2025), but as explicitly documented in the `Field guide`, cross-day identity overlap is not supplied. Summing daily `reported_reach` would double-count repeat users, so globally unique reach cannot be calculated from the available data. We can, however, verify **3,625 unique identified external people** in `People`."
    ),
    (
        r"\b(weather|rain|temperature|exam|competitor|ticket price|revenue|profit|roi|margin)\b",
        "Insufficient Data — External / Financial Fields Not Recorded: The available datasets and live Growth Center do not track ticket pricing, festival revenue, weather conditions, university exam calendars, or competitor events. Marketing spend (`marketing_spend_inr` = Rs 274,000 net in 2025) is tracked, so cost metrics (CPR, CPA) are exact, but revenue/ROI and external causal drivers cannot be determined from current data."
    ),
    (
        r"\b(causal|causally|prove incrementality|ab test|a/b test|holdout|control group)\b",
        "Cannot Prove Causality From 2025 Observational Data: As noted in the 2025 `Read me`, campaign attribution (`first_campaign_id` and `Registrations.campaign_id`) records a source relationship, not a randomized holdout or controlled incrementality test. Statistical associations (such as brochure download +12.8pp show-up lift, p = 3.58e-13) are strong observational predictors, not proven causal effects without a prospective A/B or geo-holdout experiment."
    ),
]


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _extract_money_inr(text: str) -> Optional[int]:
    low = text.lower()
    # First check explicit currency/unit forms
    for match in re.finditer(r"(?:₹|rs\.?|inr)\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|lakh|lakhs|l)?|\b(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|lakh|lakhs)\b", low):
        num_str = match.group(1) or match.group(3)
        unit = match.group(2) or match.group(4) or ""
        if not num_str:
            continue
        val = float(num_str.replace(",", ""))
        if unit == "k":
            val *= 1000
        elif unit in ("lakh", "lakhs", "l"):
            val *= 100000
        if val >= 500:
            return int(round(val))
    # Fallback: bare integers >= 1000 that are not years (2024..2027) or IDs
    for match in re.finditer(r"(?<![a-z0-9-])(\d{4,7})(?![a-z0-9-])", low):
        val = int(match.group(1))
        if val not in (2024, 2025, 2026, 2027) and val >= 1000:
            return val
    return None


def _match_campaigns(text: str, live_camps: List[Dict[str, Any]], hist_camps: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    low = text.lower()
    matched_live = []
    for c in live_camps:
        cid = c["id"].lower()
        name_words = [w for w in re.split(r"[^a-z0-9]+", c["name"].lower()) if len(w) >= 4 and w not in ("2026", "passes", "loop", "pivot")]
        if cid in low or c["channel"].lower() in low or any(w in low for w in name_words[:3]):
            matched_live.append(c)

    matched_hist = []
    for c in hist_camps:
        cid = c["campaign_id"].lower()
        if re.search(rf"\b{re.escape(cid)}\b", low) or c["campaign_name"].lower() in low:
            matched_hist.append(c)

    return matched_live, matched_hist


def get_chat_history(session_id: str, limit: int = 30) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, role, content, metadata_json, created_at FROM chat_messages WHERE session_id = ? ORDER BY id ASC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        try:
            item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
        except Exception:
            item["metadata"] = {}
        out.append(item)
    return out


def clear_chat_history(session_id: str) -> None:
    """Clear conversation messages and supersede pending actions for a session."""
    now = _now()
    with get_conn() as conn:
        conn.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        conn.execute(
            "UPDATE pending_actions SET status = 'cancelled', resolved_at = ? WHERE session_id = ? AND status = 'pending'",
            (now, session_id),
        )


def get_pending_action(session_id: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM pending_actions WHERE session_id = ? AND status = 'pending' ORDER BY id DESC LIMIT 1",
            (session_id,),
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    d["payload"] = json.loads(d["payload_json"])
    return d


def _create_pending_action(session_id: str, action_type: str, payload: Dict[str, Any], summary: str) -> Dict[str, Any]:
    now = _now()
    with get_conn() as conn:
        # Supersede any prior pending action in this session
        conn.execute(
            "UPDATE pending_actions SET status = 'superseded', resolved_at = ? WHERE session_id = ? AND status = 'pending'",
            (now, session_id),
        )
        cur = conn.execute(
            "INSERT INTO pending_actions (session_id, action_type, payload_json, summary, status, created_at) VALUES (?, ?, ?, ?, 'pending', ?)",
            (session_id, action_type, json.dumps(payload), summary, now),
        )
        aid = cur.lastrowid
    return {"id": aid, "action_type": action_type, "payload": payload, "summary": summary, "status": "pending"}


def execute_pending_action(action_id: int, confirm: bool = True) -> Dict[str, Any]:
    """Execute or cancel a proposed pending action after explicit user confirmation."""
    now = _now()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM pending_actions WHERE id = ?", (action_id,)).fetchone()
        if not row:
            raise ValueError(f"Pending action {action_id} not found.")
        if row["status"] != "pending":
            raise ValueError(f"Action {action_id} is already {row['status']}.")

        if not confirm:
            conn.execute("UPDATE pending_actions SET status = 'cancelled', resolved_at = ? WHERE id = ?", (now, action_id))
            return {"status": "cancelled", "action_id": action_id, "message": "Proposed action cancelled. No changes were written."}

        payload = json.loads(row["payload_json"])
        atype = row["action_type"]
        result_msg = ""

        if atype == "create_task":
            cur = conn.execute(
                """
                INSERT INTO tasks (campaign_id, title, description, owner, priority, status, deadline, created_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'todo', ?, 'AI Growth Analyst (Confirmed)', ?, ?)
                """,
                (
                    payload.get("campaign_id"),
                    payload["title"],
                    payload.get("description", ""),
                    payload.get("owner", "Meera Iyer"),
                    payload.get("priority", "high"),
                    payload.get("deadline", (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")),
                    now,
                    now,
                ),
            )
            task_id = cur.lastrowid
            result_msg = f"Task #{task_id} created: '{payload['title']}' (Owner: {payload.get('owner')}, Priority: {payload.get('priority')}, Deadline: {payload.get('deadline')})."
            conn.execute(
                "INSERT INTO audit_log (entity_type, entity_id, action, details_json, created_at) VALUES (?, ?, ?, ?, ?)",
                ("task", str(task_id), "ai_confirmed_create", json.dumps(payload), now),
            )

        elif atype == "reallocate_budget":
            from_id = payload["from_campaign_id"]
            to_id = payload["to_campaign_id"]
            amt = int(payload["amount_inr"])
            from_row = conn.execute("SELECT budget_inr, name FROM campaigns WHERE id = ?", (from_id,)).fetchone()
            to_row = conn.execute("SELECT budget_inr, name FROM campaigns WHERE id = ?", (to_id,)).fetchone()
            if not from_row or not to_row:
                raise ValueError("Invalid campaign IDs for reallocation.")
            new_from = max(0, int(from_row["budget_inr"]) - amt)
            new_to = int(to_row["budget_inr"]) + amt
            conn.execute("UPDATE campaigns SET budget_inr = ?, status = ?, decision_tag = 'Stop', updated_at = ? WHERE id = ?", (new_from, payload.get("from_status", "paused"), now, from_id))
            conn.execute("UPDATE campaigns SET budget_inr = ?, decision_tag = 'Scale', updated_at = ? WHERE id = ?", (new_to, now, to_id))
            result_msg = f"Reallocated Rs {amt:,} from {from_id} (new budget Rs {new_from:,}, status: {payload.get('from_status', 'paused')}) to {to_id} (new budget Rs {new_to:,}). Dashboard projections updated."
            conn.execute(
                "INSERT INTO audit_log (entity_type, entity_id, action, details_json, created_at) VALUES (?, ?, ?, ?, ?)",
                ("campaign", f"{from_id}->{to_id}", "ai_confirmed_reallocate", json.dumps(payload), now),
            )

        elif atype == "update_campaign_status":
            cid = payload["campaign_id"]
            new_status = payload["status"]
            conn.execute("UPDATE campaigns SET status = ?, updated_at = ? WHERE id = ?", (new_status, now, cid))
            result_msg = f"Updated campaign {cid} status to '{new_status}'."
            conn.execute(
                "INSERT INTO audit_log (entity_type, entity_id, action, details_json, created_at) VALUES (?, ?, ?, ?, ?)",
                ("campaign", cid, "ai_confirmed_status", json.dumps(payload), now),
            )

        conn.execute("UPDATE pending_actions SET status = 'executed', resolved_at = ? WHERE id = ?", (now, action_id))
        conn.execute(
            "INSERT INTO chat_messages (session_id, role, content, metadata_json, created_at) VALUES (?, 'assistant', ?, ?, ?)",
            (row["session_id"], f"Confirmed and executed: {result_msg}", json.dumps({"executed_action_id": action_id, "action_type": atype}), now),
        )

    return {"status": "executed", "action_id": action_id, "message": result_msg}


def _save_message(session_id: str, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO chat_messages (session_id, role, content, metadata_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, content, json.dumps(metadata or {}), _now()),
        )


def _build_deterministic_analysis(
    user_msg: str,
    session_id: str,
    live: Dict[str, Any],
    hist: Dict[str, Any],
    diag: Dict[str, Any],
    history: List[Dict[str, Any]],
) -> Tuple[str, Dict[str, Any], Optional[Dict[str, Any]]]:
    """Deterministic Python analytical brain grounded on live SQLite + 2025 Excel data."""
    low = user_msg.lower().strip()
    live_camps = live["campaigns"]
    hist_camps = hist["campaigns"]
    summ = live["summary"]
    hov = hist["overall"]

    # 0. Check pending action confirmation or cancellation
    pending = get_pending_action(session_id)
    if pending:
        if re.search(r"^(yes|confirm|approve|proceed|ok|okay|do it|execute|save it|create it|go ahead)\b", low):
            res = execute_pending_action(pending["id"], confirm=True)
            # Re-read updated live snapshot after execution
            updated_live = get_workspace_snapshot()
            us = updated_live["summary"]
            reply = (
                f"**Executed:** {res['message']}\n\n"
                f"**Updated Live Workspace State:**\n"
                f"- Open Tasks: **{us['open_tasks']}** (Done: {us['done_tasks']})\n"
                f"- Total Campaign Budget: **Rs {us['total_campaign_budget_inr']:,}** | Projected Visitors: **{us['projected_total_visitors']:,}** vs Base Target **{us['base_visitor_target']:,}**\n\n"
                f"You can ask a follow-up question about the updated plan anytime."
            )
            return reply, {"intent": "action_confirmed", "executed": res}, None
        if re.search(r"^(no|cancel|reject|stop|don't|abort|nevermind)\b", low):
            execute_pending_action(pending["id"], confirm=False)
            return "Cancelled the proposed action. No records were modified in the Growth Center.", {"intent": "action_cancelled"}, None

    # 1. Check out-of-scope / missing data queries FIRST (honest uncertainty)
    for pattern, explanation in UNANSWERABLE_PATTERNS:
        if re.search(pattern, low):
            return explanation, {"intent": "insufficient_data", "data_grounded": True}, None

    # Extract last referenced campaign from prior assistant metadata for follow-up questions
    last_cid = None
    last_intent = None
    for m in reversed(history):
        meta = m.get("metadata", {})
        if meta.get("focus_campaign_id"):
            last_cid = meta["focus_campaign_id"]
            last_intent = meta.get("intent")
            break

    matched_live, matched_hist = _match_campaigns(user_msg, live_camps, hist_camps)
    if not matched_live and last_cid and re.search(r"\b(it|its|that|this campaign|the campaign|why|how|turn that|convert that|make it)\b", low):
        matched_live = [c for c in live_camps if c["id"] == last_cid]

    # Sort live campaigns by CPA descending (worst) and ascending (best)
    camps_with_cpa = [c for c in live_camps if c["cpa_inr"] is not None]
    worst_live = max(camps_with_cpa, key=lambda c: c["cpa_inr"]) if camps_with_cpa else live_camps[-1]
    best_live = min(camps_with_cpa, key=lambda c: c["cpa_inr"]) if camps_with_cpa else live_camps[0]

    # 2. Action / Task creation or budget reallocation proposal (requires confirmation!)
    if re.search(r"\b(create|add|make|turn|convert|log|assign)\b.*\b(task|action|todo|to-do|item)\b|\b(turn that into|convert to task|propose a task)\b", low):
        target_c = matched_live[0] if matched_live else worst_live
        if target_c["auto_signal"] == "Stop" or target_c["id"] == "GC-05":
            title = f"Pause cold spend on {target_c['id']} & reallocate Rs 25,000 to {best_live['id']}"
            desc = (
                f"Evidence: {target_c['id']} ({target_c['name']}) is at Rs {target_c['cpa_inr']:.0f} CPA "
                f"with {target_c['show_up_pct']}% show-up and {target_c['opt_out_pct']}% opt-out, breaching Stop thresholds. "
                f"Shift budget toward {best_live['id']} (Rs {best_live['cpa_inr']:.0f} CPA, {best_live['show_up_pct']}% show-up)."
            )
            owner = target_c["owner"]
            prio = "high"
        elif target_c["auto_signal"] == "Change" or target_c["id"] == "GC-04":
            title = f"Audit lagging pods in {target_c['id']} & enforce 48h RSVP lock"
            desc = f"Current show-up is {target_c['show_up_pct']}% at Rs {target_c['cpa_inr']:.0f} CPA. Tie payouts to verified gate check-ins."
            owner = target_c["owner"]
            prio = "high"
        else:
            title = f"Scale {target_c['id']} ({target_c['name'][:28]}) with additional Bengaluru club slots"
            desc = f"Campaign is pacing at {target_c['show_up_pct']}% show-up and Rs {target_c['cpa_inr']:.0f} CPA. Expand high-converting tier."
            owner = target_c["owner"]
            prio = "medium"

        deadline = (datetime.now() + timedelta(days=4)).strftime("%Y-%m-%d")
        payload = {
            "campaign_id": target_c["id"],
            "title": title,
            "description": desc,
            "owner": owner,
            "priority": prio,
            "deadline": deadline,
        }
        pa = _create_pending_action(session_id, "create_task", payload, title)
        reply = (
            f"I have drafted a new action item based on live campaign metrics. **Please confirm before I save it to the Growth Center:**\n\n"
            f"- **Title:** {payload['title']}\n"
            f"- **Campaign:** {target_c['id']} — {target_c['name']}\n"
            f"- **Owner:** {payload['owner']}\n"
            f"- **Priority:** {payload['priority'].upper()} | **Deadline:** {payload['deadline']}\n"
            f"- **Data Rationale:** {payload['description']}\n\n"
            f"Reply **'Confirm'** or click **Confirm & Execute** below to create this task."
        )
        return reply, {"intent": "propose_task", "focus_campaign_id": target_c["id"]}, pa

    if re.search(r"\b(pause|stop|reallocate|shift|move)\b.*\b(budget|spend|rs|₹|\d+k|campaign)\b", low) and re.search(r"\b(execute|apply|do it|update|make|shift|move)\b", low):
        amt = _extract_money_inr(low) or 20000
        from_c = matched_live[0] if len(matched_live) >= 1 else worst_live
        to_c = matched_live[1] if len(matched_live) >= 2 else best_live
        if from_c["id"] == to_c["id"]:
            to_c = best_live if from_c["id"] != best_live["id"] else live_camps[0]
        amt = min(amt, max(0, from_c["budget_inr"] - from_c["actual_spend_inr"]) + 10000, from_c["budget_inr"])

        est_gain = int(round(amt / to_c["cpa_inr"])) if to_c["cpa_inr"] else 0
        est_loss = int(round(amt / from_c["cpa_inr"])) if from_c["cpa_inr"] else 0
        payload = {
            "from_campaign_id": from_c["id"],
            "to_campaign_id": to_c["id"],
            "amount_inr": amt,
            "from_status": "paused",
        }
        summary = f"Shift Rs {amt:,} budget from {from_c['id']} to {to_c['id']} and pause {from_c['id']}"
        pa = _create_pending_action(session_id, "reallocate_budget", payload, summary)
        reply = (
            f"**What-If & Proposed Budget Reallocation (Awaiting Confirmation):**\n"
            f"- Move **Rs {amt:,}** from **{from_c['id']}** (current CPA **Rs {from_c['cpa_inr']:.1f}**, show-up **{from_c['show_up_pct']}%**) "
            f"to **{to_c['id']}** (current CPA **Rs {to_c['cpa_inr']:.1f}**, show-up **{to_c['show_up_pct']}%**).\n"
            f"- **Estimated Net Impact:** ~+{est_gain} visitors gained on {to_c['id']} vs ~-{est_loss} marginal visitors on {from_c['id']} = **~{est_gain - est_loss:+d} net visitors** (assuming marginal CPA holds; assumption).\n\n"
            f"Reply **'Confirm'** or click **Confirm & Execute** to apply this budget update and pause {from_c['id']}."
        )
        return reply, {"intent": "propose_reallocation", "focus_campaign_id": from_c["id"]}, pa

    # 3. What-if simulation question (without mutating)
    if re.search(r"\b(what if|simulate|if we shift|if we move|reallocate)\b", low):
        amt = _extract_money_inr(low) or 25000
        from_c = matched_live[0] if len(matched_live) >= 1 else worst_live
        to_c = matched_live[1] if len(matched_live) >= 2 else best_live
        if from_c["id"] == to_c["id"]:
            to_c = best_live
        gain = round(amt / to_c["cpa_inr"], 1) if to_c["cpa_inr"] else 0
        loss = round(amt / from_c["cpa_inr"], 1) if from_c["cpa_inr"] else 0
        net = round(gain - loss, 1)
        reply = (
            f"**Deterministic What-If Simulation (Live Workspace Rates):**\n"
            f"Shifting **Rs {amt:,}** from **{from_c['id']} ({from_c['name']})** to **{to_c['id']} ({to_c['name']})**:\n"
            f"- **Source ({from_c['id']}):** Current CPA = **Rs {from_c['cpa_inr']:.2f}** -> loses ~**{loss:.0f}** marginal attendees.\n"
            f"- **Target ({to_c['id']}):** Current CPA = **Rs {to_c['cpa_inr']:.2f}** -> gains ~**{gain:.0f}** attendees.\n"
            f"- **Net Lift:** **+{net:.0f} attendees** on identical spend (reduces blended attributed CPA below current **Rs {summ['attributed_cpa_inr']:.2f}**).\n"
            f"- *Assumption note:* Assumes marginal CPA stays flat within venue capacity ({live['config']['venue_unique_cap']} unique).\n\n"
            f"Would you like me to propose a task or budget reallocation for your confirmation?"
        )
        return reply, {"intent": "what_if", "focus_campaign_id": from_c["id"]}, None

    # 4. 2025 Historical Dataset specific questions
    if re.search(r"\b(2025|historical|original dataset|excel|walk-in|walkin|denied|pending|credit|credits|brochure|nurture|chi|significance|p-value)\b", low) or matched_hist:
        if len(matched_hist) >= 2:
            comp_lines = "\n".join(
                f"- **{hc['campaign_id']} ({hc['campaign_name']}):** Spend Rs {hc['net_spend_inr']:,} | Leads {hc['identified_leads']:,} | Regs {hc['registrations']:,} | Visitors **{hc['verified_visitors']:,}** | Show-up **{hc['show_up_of_regs_pct']}%** | CPA **Rs {hc['cpa_inr']}** | Opt-out {hc['opt_out_rate_pct']}%"
                for hc in matched_hist
            )
            reply = f"**2025 Historical Side-by-Side Comparison ({len(matched_hist)} Campaigns):**\n{comp_lines}"
            return reply, {"intent": "historical_comparison", "focus_campaign_id": last_cid}, None

        if len(matched_hist) == 1:
            hc = matched_hist[0]
            reply = (
                f"**2025 Historical Baseline — {hc['campaign_id']} ({hc['campaign_name']}):**\n"
                f"- **Net Spend:** Rs {hc['net_spend_inr']:,} | **Impressions:** {hc['impressions']:,} | **Clicks:** {hc['clicks']:,} (CTR {hc['ctr_pct']}%)\n"
                f"- **Identified External Leads:** {hc['identified_leads']:,} -> **Registrations:** {hc['registrations']:,} ({hc['lead_to_reg_pct']}%)\n"
                f"- **Latest Reg Status:** {hc['confirmed']} confirmed, {hc['cancelled']} cancelled, {hc['waitlisted']} waitlisted, {hc['interested']} interested\n"
                f"- **Verified Visitors:** **{hc['verified_visitors']:,}** | **Reg Show-Up Rate:** **{hc['show_up_of_regs_pct']}%** | **Confirmed Show-Up:** {hc['show_up_of_confirmed_pct']}%\n"
                f"- **CPR:** Rs {hc['cpr_inr']} | **Attributed CPA:** **Rs {hc['cpa_inr']}** | **Opt-Out Rate:** {hc['opt_out_rate_pct']}%"
            )
            return reply, {"intent": "historical_campaign", "focus_campaign_id": last_cid}, None

        sig_lines = "\n".join(
            f"- **{s['label']}:** {s['show_up_with_pct']}% vs {s['show_up_without_pct']}% ({s['lift_pp']:+.1f}pp, p = {s['p_value']:.2e})"
            for s in diag["engagement_signal_tests"]
        )
        reply = (
            f"**Preserved 2025 Historical Dataset (`Attendee Dataset.xlsx`) Summary:**\n"
            f"- **External Funnel:** **3,625** identified external people (vs 3,600 goal) -> **2,800** external registrations (vs 3,200 goal) -> **2,500** confirmed -> **2,050** unique verified visitors (vs 2,200 goal: **1,925** campaign-attributed + **125** unattributed walk-ins).\n"
            f"- **Excluded Records:** 40 internal (`C06`), 10 staff, 10 test people; plus 26 duplicate retry rows removed.\n"
            f"- **Marketing Ledger:** Rs {hov['gross_spend_inr']:,} gross debits {hov['credits_inr']:,} vendor credits = **Rs {hov['net_spend_inr']:,} net spend** (91.3% of Rs {hov['approved_budget_inr']:,} budget). Attributed CPA = **Rs {hov['cost_per_attributed_attendee_inr']}**, Overall CPA = **Rs {hov['overall_cost_per_attendee_inr']}**.\n"
            f"- **Gate Friction (C01):** {hov['gate_friction']['denied_events']} denied + {hov['gate_friction']['pending_events']} pending check-ins -> **{hov['gate_friction']['unique_blocked_never_admitted']} confirmed C01 registrants** never admitted.\n"
            f"- **Statistical Intent Signals (n=2,800):**\n{sig_lines}"
        )
        return reply, {"intent": "historical_overview"}, None

    # 5. Tasks / Owners / Deadlines query
    if re.search(r"\b(task|tasks|todo|action item|deadline|owner|who owns)\b", low):
        tasks = live["tasks"]
        open_t = [t for t in tasks if t["status"] != "done"]
        lines = "\n".join(
            f"- **[#{t['id']} | {t['status'].upper()} | {t['priority'].upper()}]** {t['title']} — Owner: *{t['owner']}*, Due: `{t['deadline']}` ({t.get('campaign_id') or 'General'})"
            for t in open_t[:8]
        )
        reply = (
            f"**Live Execution Tasks ({len(open_t)} Open, {summ['done_tasks']} Done):**\n"
            f"{lines if lines else 'All tasks are currently completed!'}"
        )
        return reply, {"intent": "tasks_overview"}, None

    # 5b. RICE / Strategy / Venue Capacity / Thresholds query
    if re.search(r"\b(rice|capacity|stretch|base case|threshold|thresholds|scale|strategy|strategies|bengaluru|city)\b", low) and not matched_live:
        strat_lines = "\n".join(
            f"- **#{c['strategy_rank']} {c['id']} ({c['name'][:36]}) — RICE {c['rice_score']} [{c['auto_signal']}]:** Budget Rs {c['budget_inr']:,} | Visitors {c['actual_visitors']:,}/{c['target_visitors']:,} | CPA Rs {c['cpa_inr']}"
            for c in live_camps
        )
        reply = (
            f"**2026 Bengaluru Strategy & Guardrails:**\n"
            f"- **Targets:** Base Case **3,200** visitors (live pacing: {summ['total_visitors']:,}, projected: {summ['projected_total_visitors']:,}) | Stretch **3,850** visitors | Venue Cap: **{live['config']['venue_unique_cap']} unique / {live['config']['venue_daily_cap']} daily concurrent**.\n"
            f"- **RICE Ranked Portfolio:**\n{strat_lines}"
        )
        return reply, {"intent": "strategy_overview"}, None

    # 6. Multi-campaign live comparison or single campaign deep dive
    if len(matched_live) >= 2:
        comp_lines = "\n".join(
            f"- **{c['id']} ({c['name'][:32]}) [{c['auto_signal']}]:** Status `{c['status']}` | Spend Rs {c['actual_spend_inr']:,}/Rs {c['budget_inr']:,} | Regs {c['actual_registrations']:,} | Visitors **{c['actual_visitors']:,}**/{c['target_visitors']:,} | Show-up **{c['show_up_pct']}%** | CPA **Rs {c['cpa_inr']}** | Opt-out {c['opt_out_pct']}%"
            for c in matched_live
        )
        reply = f"**Live Campaign Comparison ({len(matched_live)} Campaigns):**\n{comp_lines}"
        return reply, {"intent": "campaign_comparison", "focus_campaign_id": matched_live[0]["id"]}, None

    if len(matched_live) == 1:
        c = matched_live[0]
        reply = (
            f"**Live Campaign Deep Dive — {c['id']}: {c['name']}**\n"
            f"- **Status:** `{c['status'].upper()}` | **System Signal:** `{c['auto_signal']}` ({c['signal_reason']})\n"
            f"- **Owner:** {c['owner']} | **RICE Score:** {c['rice_score']}\n"
            f"- **Budget & Spend:** Rs {c['actual_spend_inr']:,} spent / Rs {c['budget_inr']:,} budget ({c['budget_util_pct']}% utilized)\n"
            f"- **Funnel Actuals:** {c['actual_leads']:,} leads -> {c['actual_registrations']:,} regs ({c['lead_to_reg_pct']}%) -> {c['actual_confirmed']:,} confirmed -> **{c['actual_visitors']:,} visitors** (Target: {c['target_visitors']:,}, {c['target_pacing_pct']}% pacing)\n"
            f"- **Unit Economics:** Show-Up Rate = **{c['show_up_pct']}%** | CPR = **Rs {c['cpr_inr']}** | CPA = **Rs {c['cpa_inr']}** | Opt-Out = **{c['opt_out_pct']}%**\n"
            f"- **Thresholds:** Scale: *{c['scale_threshold']}* | Stop: *{c['stop_threshold']}*\n"
            f"- **Projected End-of-Cycle Visitors:** **{c['projected_visitors']:,}**"
        )
        return reply, {"intent": "campaign_detail", "focus_campaign_id": c["id"]}, None

    # 7. Diagnosis / Underperforming / Bottleneck / Recommendation / Summary (Default data-grounded response)
    stop_camps = [c for c in live_camps if c["auto_signal"] == "Stop"]
    change_camps = [c for c in live_camps if c["auto_signal"] == "Change"]
    scale_camps = [c for c in live_camps if c["auto_signal"] == "Scale"]

    diag_lines = []
    for c in live_camps:
        cpa_str = f"Rs {c['cpa_inr']:.1f}" if c["cpa_inr"] else "N/A"
        diag_lines.append(
            f"- **{c['id']} ({c['name'][:34]}) [{c['auto_signal'].upper()}]:** {c['actual_visitors']:,}/{c['target_visitors']:,} visitors, "
            f"Show-up **{c['show_up_pct']}%**, CPA **{cpa_str}**, Spend Rs {c['actual_spend_inr']:,}/Rs {c['budget_inr']:,}, Opt-out {c['opt_out_pct']}%"
        )

    reply = (
        f"**Live Growth Center Diagnosis ({live['config']['edition_name']}):**\n"
        f"- **Current Pacing:** **{summ['total_visitors']:,}** total visitors ({summ['attributed_visitors']:,} attributed + {summ['walkin_visitors']} walk-ins) vs Base Target **{summ['base_visitor_target']:,}** ({summ['target_achievement_pct']}%). Projected end-of-cycle = **{summ['projected_total_visitors']:,}**.\n"
        f"- **Spend & Efficiency:** Rs {summ['total_spend_inr']:,} spent of Rs {summ['approved_budget_inr']:,} approved budget ({summ['budget_util_pct']}%). Live Attributed CPA = **Rs {summ['attributed_cpa_inr']}** (Blended Show-Up: **{summ['blended_show_up_pct']}%**).\n\n"
        f"**Campaign-by-Campaign Breakdown:**\n" + "\n".join(diag_lines) + "\n\n"
        f"**Primary Bottleneck Identified:** **{worst_live['id']} ({worst_live['name']})** is breaching Stop thresholds ({worst_live['signal_reason']}). "
        f"Meanwhile, **{best_live['id']}** is delivering the lowest CPA at **Rs {best_live['cpa_inr']:.1f}** with **{best_live['show_up_pct']}%** show-up.\n"
        f"**Recommended Next Action:** Pause cold ad sets on **{worst_live['id']}** and shift remaining budget into **{best_live['id']}** / **{scale_camps[0]['id'] if scale_camps else best_live['id']}**. "
        f"*(Ask me to 'turn this into a task' or 'shift Rs 20,000 from {worst_live['id']} to {best_live['id']}' and I'll prepare it for your confirmation!)*"
    )
    return reply, {"intent": "diagnosis_overview", "focus_campaign_id": worst_live["id"]}, None


async def _try_gemini_synthesis(
    user_msg: str,
    deterministic_reply: str,
    live: Dict[str, Any],
    hist: Dict[str, Any],
    history: List[Dict[str, Any]],
    api_key: str,
) -> Tuple[Optional[str], Optional[str]]:
    """Optional Gemini API NLU layer grounded strictly on live deterministic snapshot."""
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    system_context = {
        "instructions": (
            "You are the embedded AI Growth Analyst for CampusFest Bengaluru (Challenge A - Attendee Growth). "
            "Answer strictly using the live SQLite workspace JSON, preserved 2025 historical Excel baseline JSON, and the pre-computed deterministic analysis provided. "
            "NEVER invent numbers, percentages, or missing fields. Distinguish observed 2025 facts vs simulated 2026 live workspace numbers vs assumptions. "
            "If the deterministic analysis flags insufficient/missing data, state honestly what is missing. "
            "If a pending_action was created, clearly present its details and ask for user confirmation."
        ),
        "live_workspace_summary": live["summary"],
        "live_campaigns": [
            {k: c[k] for k in ("id", "name", "status", "owner", "budget_inr", "actual_spend_inr", "actual_leads", "actual_registrations", "actual_visitors", "target_visitors", "show_up_pct", "cpa_inr", "opt_out_pct", "auto_signal", "signal_reason")}
            for c in live["campaigns"]
        ],
        "open_tasks_count": live["summary"]["open_tasks"],
        "historical_2025_overall": hist["overall"],
        "deterministic_computed_answer": deterministic_reply,
    }
    recent_turns = [{"role": m["role"], "text": m["content"][:500]} for m in history[-6:]]

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            f"SYSTEM DATA CONTEXT:\n{json.dumps(system_context)}\n\n"
                            f"RECENT CONVERSATION:\n{json.dumps(recent_turns)}\n\n"
                            f"USER QUESTION:\n{user_msg}\n\n"
                            "Produce a concise, executive, well-formatted markdown answer grounded in the exact numbers above."
                        )
                    }
                ],
            }
        ],
        "generationConfig": {"temperature": 0.15, "maxOutputTokens": 900},
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                cands = data.get("candidates", [])
                if cands:
                    parts = cands[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text, None
                return None, "Gemini returned an empty candidate response; used deterministic grounded engine."
            return None, f"Gemini API returned HTTP {resp.status_code}; used deterministic grounded engine."
    except Exception as exc:
        return None, f"Gemini request failed ({type(exc).__name__}); used deterministic grounded engine."


async def handle_chat_turn(
    session_id: str,
    user_message: str,
    gemini_api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Process one user chat turn against live SQLite + preserved 2025 Excel data."""
    _save_message(session_id, "user", user_message)

    live = get_workspace_snapshot()
    hist = _get_hist_cached()
    diag = _get_diag_cached()
    history = get_chat_history(session_id, limit=24)

    reply, meta, pending_action = _build_deterministic_analysis(
        user_message, session_id, live, hist, diag, history
    )

    api_key = (gemini_api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    engine_mode = "deterministic_grounded"
    gemini_warning = None
    # Keep action confirmation / insufficient-data / executed confirmations strictly deterministic so gates are never altered
    if api_key and meta.get("intent") not in ("action_confirmed", "action_cancelled", "propose_task", "propose_reallocation", "insufficient_data"):
        gem_text, gemini_warning = await _try_gemini_synthesis(user_message, reply, live, hist, history, api_key)
        if gem_text:
            reply = gem_text
            engine_mode = "gemini_plus_deterministic_grounding"

    meta["engine_mode"] = engine_mode
    if gemini_warning:
        meta["gemini_warning"] = gemini_warning
    _save_message(session_id, "assistant", reply, meta)

    return {
        "session_id": session_id,
        "reply": reply,
        "metadata": meta,
        "pending_action": pending_action,
        "engine_mode": engine_mode,
        "gemini_warning": gemini_warning,
    }
