"""End-to-end automated functional, validation, persistence, and AI Copilot QA suite."""
from starlette.testclient import TestClient
from app.main import create_app
from app.db import init_db

init_db(force_reseed=True)
app = create_app()
client = TestClient(app)

# 1. Health & initial dashboard
r = client.get("/api/health")
assert r.status_code == 200
h = r.json()
assert h["historical_2025_visitors"] == 2050
assert h["live_campaigns"] == 5

d = client.get("/api/dashboard").json()
assert d["historical_2025"]["overall"]["unique_verified_external_visitors"] == 2050
assert d["live"]["summary"]["total_visitors"] == 2065
init_vis = d["live"]["summary"]["total_visitors"]

# 2. Validation checks (HTTP 400 guards)
assert client.get("/api/dashboard?cutoff_date=not-a-date").status_code == 400
assert client.post("/api/campaigns", json={"name": ""}).status_code == 400
assert client.post("/api/campaigns", json={"name": "Bad Budget", "budget_inr": -500}).status_code == 400
assert client.patch("/api/campaigns/GC-01", json={"status": "invalid_status"}).status_code == 400
assert client.post("/api/tasks", json={"title": ""}).status_code == 400
assert client.patch("/api/tasks/1", json={"priority": "urgent"}).status_code == 400
print("Input validation guards (6/6) OK")

# 3. Cutoff filter on 2025 historical dataset
d_cut = client.get("/api/dashboard?cutoff_date=2025-03-15").json()
assert d_cut["historical_2025"]["overall"]["unique_verified_external_visitors"] == 0
assert d_cut["historical_2025"]["overall"]["external_registrations"] == 1562

# 4. Campaign CRUD + persistence across app restart
r_new = client.post("/api/campaigns", json={
    "id": "GC-TEST",
    "name": "HSR Hackathon Outreach",
    "channel": "campus_events",
    "owner": "Riya Kapoor",
    "budget_inr": 20000,
    "actual_spend_inr": 5000,
    "actual_registrations": 80,
    "actual_visitors": 65,
    "target_visitors": 150,
})
assert r_new.status_code == 201
assert r_new.json()["live"]["summary"]["total_visitors"] == init_vis + 65

r_upd = client.patch("/api/campaigns/GC-TEST", json={"budget_inr": 35000, "actual_visitors": 75, "notes": "Updated note"})
assert r_upd.status_code == 200
assert r_upd.json()["live"]["summary"]["total_visitors"] == init_vis + 75

app2 = create_app()
client2 = TestClient(app2)
d2 = client2.get("/api/dashboard").json()
assert any(c["id"] == "GC-TEST" and c["budget_inr"] == 35000 and c["notes"] == "Updated note" for c in d2["live"]["campaigns"])
client2.delete("/api/campaigns/GC-TEST")
print("Campaign CRUD & restart persistence OK")

# 5. Complete AI Insight-to-Action & Edge-Case Workflow
sess = "qa-session-upgrade"
client2.post("/api/ai/clear", json={"session_id": sess})

# A: Diagnosis
c1 = client2.post("/api/ai/chat", json={"session_id": sess, "message": "Which campaign is underperforming and what is our biggest bottleneck?"}).json()
assert "GC-05" in c1["reply"] and "367" in c1["reply"]

# B: Follow-up context
c2 = client2.post("/api/ai/chat", json={"session_id": sess, "message": "Tell me more about its metrics and thresholds"}).json()
assert "GC-05" in c2["reply"] and "53.9%" in c2["reply"]

# C: Multi-campaign comparison (live & 2025)
c_cmp_live = client2.post("/api/ai/chat", json={"session_id": sess, "message": "Compare GC-01 and GC-05"}).json()
assert "GC-01" in c_cmp_live["reply"] and "GC-05" in c_cmp_live["reply"] and "Comparison" in c_cmp_live["reply"]

c_cmp_hist = client2.post("/api/ai/chat", json={"session_id": sess, "message": "Compare C04 and C02 in 2025"}).json()
assert "C04" in c_cmp_hist["reply"] and "C02" in c_cmp_hist["reply"] and "Comparison" in c_cmp_hist["reply"]

# D: Bare rupee amount what-if simulation
c_wi = client2.post("/api/ai/chat", json={"session_id": sess, "message": "What if we shift 25000 from GC-05 to GC-01?"}).json()
assert "25,000" in c_wi["reply"]

# E: Task proposal -> confirmation gate -> write to SQLite
tasks_before = client2.get("/api/dashboard").json()["live"]["summary"]["open_tasks"]
c3 = client2.post("/api/ai/chat", json={"session_id": sess, "message": "Turn that recommendation into a task"}).json()
assert c3["pending_action"] is not None
assert client2.get("/api/dashboard").json()["live"]["summary"]["open_tasks"] == tasks_before

c4 = client2.post("/api/ai/chat", json={"session_id": sess, "message": "Confirm"}).json()
assert "Executed:" in c4["reply"]
assert c4["live"]["summary"]["open_tasks"] == tasks_before + 1

# F: Unanswerable / missing data question
c7 = client2.post("/api/ai/chat", json={"session_id": sess, "message": "What is the gender and college name breakdown of attendees?"}).json()
assert "Insufficient Data" in c7["reply"]

# G: Invalid Gemini key surfaces warning without crashing deterministic answer
c_bad_key = client2.post("/api/ai/chat", json={"session_id": sess, "message": "Which campaign is underperforming?", "gemini_api_key": "INVALID_KEY_TEST"}).json()
assert "GC-05" in c_bad_key["reply"]
assert c_bad_key["gemini_warning"] is not None

# H: Clear chat works
client2.post("/api/ai/clear", json={"session_id": sess})
hist_after = client2.get(f"/api/ai/history?session_id={sess}").json()
assert len(hist_after["messages"]) == 0

client2.post("/api/workspace/reset")
print("ALL UPGRADED E2E & AI COPILOT TESTS PASSED!")
