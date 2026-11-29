"""Starlette REST API & static frontend host for CampusFest Bengaluru Growth Center."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from app.ai_analyst import (
    clear_chat_history,
    execute_pending_action,
    get_chat_history,
    get_pending_action,
    handle_chat_turn,
)
from app.db import get_conn, get_persistence_mode, get_workspace_snapshot, init_db, log_audit
from src.analytics import compute_diagnostic_analytics
from src.data_loader import load_attendee_dataset
from src.metrics_engine import compute_attendee_metrics, get_2026_strategy_model

def _load_local_env() -> None:
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_local_env()

STATIC_DIR = Path(__file__).resolve().parent / "static"
_CACHE_HIST: Dict[str, Any] = {}
_CACHE_DIAG: Dict[str, Any] = {}


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _get_historical_2025() -> Dict[str, Any]:
    if not _CACHE_HIST:
        _CACHE_HIST.update(compute_attendee_metrics())
    return _CACHE_HIST


def _get_diagnostics() -> Dict[str, Any]:
    if not _CACHE_DIAG:
        tables, _ = load_attendee_dataset()
        _CACHE_DIAG.update(compute_diagnostic_analytics(tables=tables))
    return _CACHE_DIAG


async def homepage(request: Request):
    return FileResponse(STATIC_DIR / "index.html")


async def health(request: Request):
    init_db()
    snap = get_workspace_snapshot()
    return JSONResponse({
        "status": "ok",
        "challenge": "Challenge A - Attendee Growth",
        "persistence_mode": get_persistence_mode(),
        "live_campaigns": len(snap["campaigns"]),
        "live_tasks": len(snap["tasks"]),
        "historical_2025_visitors": _get_historical_2025()["overall"]["unique_verified_external_visitors"],
        "gemini_server_key_configured": bool((os.getenv("GEMINI_API_KEY") or "").strip()),
    })


async def get_dashboard(request: Request):
    cutoff = request.query_params.get("cutoff_date")
    if cutoff:
        try:
            datetime.strptime(cutoff, "%Y-%m-%d")
        except ValueError:
            return JSONResponse({"error": "Invalid cutoff_date format. Expected YYYY-MM-DD."}, status_code=400)
    hist = compute_attendee_metrics(cutoff_date=cutoff) if cutoff else _get_historical_2025()
    return JSONResponse({
        "live": get_workspace_snapshot(),
        "historical_2025": hist,
        "diagnostics": _get_diagnostics(),
        "strategy_model": get_2026_strategy_model(),
    })


VALID_CAMPAIGN_STATUSES = {"active", "paused", "stopped", "completed"}
VALID_TASK_STATUSES = {"todo", "in_progress", "blocked", "done"}
VALID_TASK_PRIORITIES = {"high", "medium", "low"}
NON_NEGATIVE_CAMP_INT_FIELDS = {
    "budget_inr", "actual_spend_inr", "target_leads", "actual_leads",
    "target_registrations", "actual_registrations", "actual_confirmed",
    "target_visitors", "actual_visitors", "opt_out_count", "brochure_downloads", "strategy_rank",
}


async def create_campaign(request: Request):
    body = await request.json()
    name = (body.get("name") or "").strip()
    if not name:
        return JSONResponse({"error": "Campaign name is required."}, status_code=400)
    status_val = body.get("status", "active")
    if status_val not in VALID_CAMPAIGN_STATUSES:
        return JSONResponse({"error": f"Invalid status '{status_val}'."}, status_code=400)
    for nf in ("budget_inr", "actual_spend_inr", "target_visitors", "actual_visitors"):
        if nf in body and int(body[nf]) < 0:
            return JSONResponse({"error": f"{nf} cannot be negative."}, status_code=400)
    if int(body.get("target_visitors", 180)) < 1:
        return JSONResponse({"error": "target_visitors must be at least 1."}, status_code=400)

    cid = (body.get("id") or f"GC-{str(uuid.uuid4())[:4].upper()}").strip()
    now = _now()
    with get_conn() as conn:
        exists = conn.execute("SELECT 1 FROM campaigns WHERE id = ?", (cid,)).fetchone()
        if exists:
            return JSONResponse({"error": f"Campaign ID {cid} already exists."}, status_code=409)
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
                cid,
                name,
                int(body.get("strategy_rank", 6)),
                body.get("channel", "campus_events"),
                body.get("owner", "Meera Iyer"),
                body.get("status", "active"),
                body.get("decision_tag", "Iterate"),
                float(body.get("rice_score", 25.0)),
                body.get("start_date", "2026-02-01"),
                body.get("end_date", "2026-04-12"),
                int(body.get("budget_inr", 25000)),
                int(body.get("actual_spend_inr", 0)),
                int(body.get("target_leads", 300)),
                int(body.get("actual_leads", 0)),
                int(body.get("target_registrations", 240)),
                int(body.get("actual_registrations", 0)),
                int(body.get("actual_confirmed", 0)),
                int(body.get("target_visitors", 180)),
                int(body.get("actual_visitors", 0)),
                int(body.get("opt_out_count", 0)),
                int(body.get("brochure_downloads", 0)),
                body.get("early_signal", "Weekly registration velocity"),
                body.get("scale_threshold", "CPA <= Rs 110 & Show-up >= 78%"),
                body.get("change_threshold", "CPA Rs 111-160"),
                body.get("stop_threshold", "CPA > Rs 200"),
                body.get("notes", ""),
                now,
            ),
        )
    log_audit("campaign", cid, "created", {"name": name, "budget_inr": body.get("budget_inr", 25000)})
    return JSONResponse({"status": "created", "campaign_id": cid, "live": get_workspace_snapshot()}, status_code=201)


async def update_campaign(request: Request):
    cid = request.path_params["campaign_id"]
    body = await request.json()
    allowed = {
        "name", "channel", "owner", "status", "decision_tag", "rice_score",
        "start_date", "end_date", "budget_inr", "actual_spend_inr",
        "target_leads", "actual_leads", "target_registrations", "actual_registrations",
        "actual_confirmed", "target_visitors", "actual_visitors", "opt_out_count",
        "brochure_downloads", "notes", "strategy_rank",
    }
    updates = {k: v for k, v in body.items() if k in allowed}
    if not updates:
        return JSONResponse({"error": "No valid fields provided."}, status_code=400)
    if "name" in updates and not str(updates["name"]).strip():
        return JSONResponse({"error": "Campaign name cannot be empty."}, status_code=400)
    if "status" in updates and updates["status"] not in VALID_CAMPAIGN_STATUSES:
        return JSONResponse({"error": f"Invalid status '{updates['status']}'."}, status_code=400)
    for nf in NON_NEGATIVE_CAMP_INT_FIELDS & set(updates.keys()):
        try:
            updates[nf] = int(updates[nf])
        except (TypeError, ValueError):
            return JSONResponse({"error": f"{nf} must be an integer."}, status_code=400)
        if updates[nf] < 0:
            return JSONResponse({"error": f"{nf} cannot be negative."}, status_code=400)
    if "target_visitors" in updates and updates["target_visitors"] < 1:
        return JSONResponse({"error": "target_visitors must be at least 1."}, status_code=400)

    updates["updated_at"] = _now()
    set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
    values = list(updates.values()) + [cid]

    with get_conn() as conn:
        cur = conn.execute(f"UPDATE campaigns SET {set_clause} WHERE id = ?", values)
        if cur.rowcount == 0:
            return JSONResponse({"error": f"Campaign {cid} not found."}, status_code=404)

    log_audit("campaign", cid, "updated", updates)
    return JSONResponse({"status": "updated", "campaign_id": cid, "live": get_workspace_snapshot()})


async def delete_campaign(request: Request):
    cid = request.path_params["campaign_id"]
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM campaigns WHERE id = ?", (cid,))
        if cur.rowcount == 0:
            return JSONResponse({"error": f"Campaign {cid} not found."}, status_code=404)
    log_audit("campaign", cid, "deleted", {"campaign_id": cid})
    return JSONResponse({"status": "deleted", "live": get_workspace_snapshot()})


async def create_task(request: Request):
    body = await request.json()
    title = (body.get("title") or "").strip()
    if not title:
        return JSONResponse({"error": "Task title is required."}, status_code=400)
    prio = body.get("priority", "medium")
    status_val = body.get("status", "todo")
    if prio not in VALID_TASK_PRIORITIES:
        return JSONResponse({"error": f"Invalid priority '{prio}'."}, status_code=400)
    if status_val not in VALID_TASK_STATUSES:
        return JSONResponse({"error": f"Invalid task status '{status_val}'."}, status_code=400)
    now = _now()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO tasks (campaign_id, title, description, owner, priority, status, deadline, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                body.get("campaign_id") or None,
                title,
                body.get("description", ""),
                body.get("owner", "Meera Iyer"),
                body.get("priority", "medium"),
                body.get("status", "todo"),
                body.get("deadline", "2026-03-30"),
                body.get("created_by", "Growth Manager"),
                now,
                now,
            ),
        )
        tid = cur.lastrowid
    log_audit("task", str(tid), "created", {"title": title})
    return JSONResponse({"status": "created", "task_id": tid, "live": get_workspace_snapshot()}, status_code=201)


async def update_task(request: Request):
    tid = int(request.path_params["task_id"])
    body = await request.json()
    allowed = {"campaign_id", "title", "description", "owner", "priority", "status", "deadline"}
    updates = {k: v for k, v in body.items() if k in allowed}
    if not updates:
        return JSONResponse({"error": "No valid task fields provided."}, status_code=400)
    if "title" in updates and not str(updates["title"]).strip():
        return JSONResponse({"error": "Task title cannot be empty."}, status_code=400)
    if "priority" in updates and updates["priority"] not in VALID_TASK_PRIORITIES:
        return JSONResponse({"error": f"Invalid priority '{updates['priority']}'."}, status_code=400)
    if "status" in updates and updates["status"] not in VALID_TASK_STATUSES:
        return JSONResponse({"error": f"Invalid task status '{updates['status']}'."}, status_code=400)
    updates["updated_at"] = _now()
    set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
    values = list(updates.values()) + [tid]
    with get_conn() as conn:
        cur = conn.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?", values)
        if cur.rowcount == 0:
            return JSONResponse({"error": f"Task {tid} not found."}, status_code=404)
    log_audit("task", str(tid), "updated", updates)
    return JSONResponse({"status": "updated", "task_id": tid, "live": get_workspace_snapshot()})


async def delete_task(request: Request):
    tid = int(request.path_params["task_id"])
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (tid,))
        if cur.rowcount == 0:
            return JSONResponse({"error": f"Task {tid} not found."}, status_code=404)
    log_audit("task", str(tid), "deleted", {"task_id": tid})
    return JSONResponse({"status": "deleted", "live": get_workspace_snapshot()})


async def update_config(request: Request):
    body = await request.json()
    allowed = {"base_visitor_target", "stretch_visitor_target", "approved_budget_inr", "walkin_actual", "walkin_expected"}
    now = _now()
    with get_conn() as conn:
        for k, v in body.items():
            if k in allowed:
                conn.execute(
                    "INSERT INTO workspace_config (key, value, updated_at) VALUES (?, ?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
                    (k, str(v), now),
                )
    log_audit("config", "workspace", "updated", {k: v for k, v in body.items() if k in allowed})
    return JSONResponse({"status": "updated", "live": get_workspace_snapshot()})


async def reset_workspace(request: Request):
    init_db(force_reseed=True)
    return JSONResponse({"status": "reset", "live": get_workspace_snapshot()})


async def ai_history(request: Request):
    session_id = request.query_params.get("session_id", "default")
    return JSONResponse({
        "session_id": session_id,
        "messages": get_chat_history(session_id),
        "pending_action": get_pending_action(session_id),
    })


async def ai_chat(request: Request):
    body = await request.json()
    session_id = (body.get("session_id") or "default").strip()
    message = (body.get("message") or "").strip()
    api_key = (body.get("gemini_api_key") or "").strip() or None
    if not message:
        return JSONResponse({"error": "Message cannot be empty."}, status_code=400)
    res = await handle_chat_turn(session_id, message, gemini_api_key=api_key)
    res["live"] = get_workspace_snapshot()
    return JSONResponse(res)


async def ai_confirm(request: Request):
    body = await request.json()
    try:
        action_id = int(body.get("action_id"))
    except (TypeError, ValueError):
        return JSONResponse({"error": "Valid integer action_id is required."}, status_code=400)
    confirm = bool(body.get("confirm", True))
    try:
        res = execute_pending_action(action_id, confirm=confirm)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    res["live"] = get_workspace_snapshot()
    return JSONResponse(res)


async def ai_clear(request: Request):
    body = await request.json()
    session_id = (body.get("session_id") or "default").strip()
    clear_chat_history(session_id)
    return JSONResponse({"status": "cleared", "session_id": session_id})


def create_app() -> Starlette:
    init_db()
    routes = [
        Route("/", homepage, methods=["GET"]),
        Route("/api/index", homepage, methods=["GET"]),
        Route("/api/index.py", homepage, methods=["GET"]),
        Route("/api/health", health, methods=["GET"]),
        Route("/api/dashboard", get_dashboard, methods=["GET"]),
        Route("/api/campaigns", create_campaign, methods=["POST"]),
        Route("/api/campaigns/{campaign_id}", update_campaign, methods=["PATCH"]),
        Route("/api/campaigns/{campaign_id}", delete_campaign, methods=["DELETE"]),
        Route("/api/tasks", create_task, methods=["POST"]),
        Route("/api/tasks/{task_id}", update_task, methods=["PATCH"]),
        Route("/api/tasks/{task_id}", delete_task, methods=["DELETE"]),
        Route("/api/config", update_config, methods=["PATCH"]),
        Route("/api/workspace/reset", reset_workspace, methods=["POST"]),
        Route("/api/ai/history", ai_history, methods=["GET"]),
        Route("/api/ai/chat", ai_chat, methods=["POST"]),
        Route("/api/ai/confirm", ai_confirm, methods=["POST"]),
        Route("/api/ai/clear", ai_clear, methods=["POST"]),
        Mount("/static", app=StaticFiles(directory=str(STATIC_DIR)), name="static"),
    ]
    app = Starlette(debug=False, routes=routes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return app


app = create_app()
