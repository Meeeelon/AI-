from pathlib import Path

from fastapi.testclient import TestClient

import app.database as database
from app.database import form_usage_counts
from app.main import app


ALLOWED_WEIGHTS = (0, 20, 40, 50, 60, 80, 100)


class AlternatingRandom:
    def __init__(self):
        self.option_index = 0

    def choice(self, items):
        if tuple(items) == ("A", "B"):
            result = items[self.option_index % 2]
            self.option_index += 1
            return result
        return items[0]

    def shuffle(self, items):
        return None


def create_c_session(client: TestClient, personal_token: str = "personal-123") -> dict:
    response = client.post(
        "/api/sessions",
        json={
            "question_count": 8,
            "mode": "c",
            "personal_token": personal_token,
            "user_ai_frequency": 4,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def complete_all_scenarios(client: TestClient, session: dict) -> dict:
    for scenario in session["scenarios"]:
        anonymous = client.post(
            f"/api/sessions/{session['id']}/anonymous-responses",
            json={
                "scenario_id": scenario["id"],
                "anonymous_option_a_weight": 60,
            },
        )
        assert anonymous.status_code == 200
        reveal = client.post(
            f"/api/sessions/{session['id']}/scenarios/{scenario['id']}/reveal"
        )
        assert reveal.status_code == 200
        baseline = reveal.json()["baseline_ai_weight"]
        final = client.post(
            f"/api/sessions/{session['id']}/responses",
            json={"scenario_id": scenario["id"], "final_ai_weight": baseline},
        )
        assert final.status_code == 200
    acceptance = client.post(
        f"/api/sessions/{session['id']}/acceptance",
        json={"willingness_use": 4, "willingness_recommend": 3},
    )
    assert acceptance.status_code == 200
    completed = client.post(f"/api/sessions/{session['id']}/complete")
    assert completed.status_code == 200, completed.text
    return completed.json()


def test_frontend_assets_are_served(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TRUST_BALANCE_DB", str(tmp_path / "assets.db"))
    with TestClient(app) as client:
        page = client.get("/")
        stylesheet = client.get("/styles.css")
        script = client.get("/app.js")
    assert page.status_code == 200
    assert "信任天平 V6" in page.text
    assert "推理过程" not in page.text
    assert "TO C · 个人模式" in page.text
    assert "TO B · 项目管理" in page.text
    assert stylesheet.status_code == 200
    assert ".conversion-card" in stylesheet.text
    assert script.status_code == 200
    assert "renderReveal" in script.text


def test_health_reports_v6_bank(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TRUST_BALANCE_DB", str(tmp_path / "health.db"))
    with TestClient(app) as client:
        health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {
        "status": "ok",
        "version": "6.0",
        "scenario_count": 96,
        "form_count": 12,
    }


def test_initial_payload_is_source_safe(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TRUST_BALANCE_DB", str(tmp_path / "privacy.db"))
    with TestClient(app) as client:
        session = create_c_session(client)
    for scenario in session["scenarios"]:
        assert set(scenario) == {
            "id", "position", "title", "description", "history",
            "conclusion_a", "conclusion_b",
        }
        serialized = str(scenario)
        assert "source_label" not in serialized
        assert "rationale" not in serialized
        assert "baseline_ai_weight" not in serialized


def test_two_stage_flow_never_exposes_reasoning(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TRUST_BALANCE_DB", str(tmp_path / "flow.db"))
    rng = AlternatingRandom()
    monkeypatch.setattr(database.random, "SystemRandom", lambda: rng)
    with TestClient(app) as client:
        session = create_c_session(client)
        seen_ai_options = set()
        for index, scenario in enumerate(session["scenarios"]):
            weight = ALLOWED_WEIGHTS[index % len(ALLOWED_WEIGHTS)]
            anonymous = client.post(
                f"/api/sessions/{session['id']}/anonymous-responses",
                json={
                    "scenario_id": scenario["id"],
                    "anonymous_option_a_weight": weight,
                },
            )
            assert anonymous.status_code == 200
            assert "baseline_ai_weight" not in anonymous.json()
            reveal = client.post(
                f"/api/sessions/{session['id']}/scenarios/{scenario['id']}/reveal"
            )
            assert reveal.status_code == 200
            payload = reveal.json()
            ai_source = next(item for item in payload["sources"] if item["source"] == "ai")
            seen_ai_options.add(ai_source["option_label"])
            assert all(
                set(item["rationale"]) == {"evidence", "limitation"}
                for item in payload["sources"]
            )
            assert "reasoning" not in str(payload)
            final = client.post(
                f"/api/sessions/{session['id']}/responses",
                json={
                    "scenario_id": scenario["id"],
                    "final_ai_weight": payload["baseline_ai_weight"],
                },
            )
            assert final.status_code == 200
            assert final.json()["information_shift"] == 0
        assert seen_ai_options == {"A", "B"}
        early_complete = client.post(f"/api/sessions/{session['id']}/complete")
        assert early_complete.status_code == 409
        client.post(
            f"/api/sessions/{session['id']}/acceptance",
            json={"willingness_use": 4, "willingness_recommend": 4},
        )
        result = client.post(f"/api/sessions/{session['id']}/complete")
        assert result.status_code == 200
        body = result.json()
        assert body["mode"] == "c"
        assert len(body["details"]) == 8
        assert all(item["industry"] and item["decision_type"] for item in body["details"])


def test_120_sessions_are_balanced_across_twelve_forms(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TRUST_BALANCE_DB", str(tmp_path / "balance.db"))
    with TestClient(app) as client:
        for index in range(120):
            session = create_c_session(client, f"personal-{index:04d}")
            assert session["form_id"] in range(1, 13)
    counts = list(form_usage_counts().values())
    assert len(counts) == 12
    assert sum(counts) == 120
    assert max(counts) - min(counts) <= 1


def test_research_project_dedup_and_dashboard(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TRUST_BALANCE_DB", str(tmp_path / "research.db"))
    with TestClient(app) as client:
        created = client.post(
            "/api/projects",
            json={
                "name": "高校教师AI信任调研",
                "profile_fields": ["occupation", "ai_frequency"],
            },
        )
        assert created.status_code == 201
        project = created.json()
        public = client.get(f"/api/projects/{project['id']}")
        assert public.status_code == 200
        payload = {
            "mode": "b",
            "project_id": project["id"],
            "participant_token": "participant-001",
            "profile_data": {"occupation": "教师", "ai_frequency": "4"},
            "user_ai_frequency": 4,
        }
        session_response = client.post("/api/sessions", json=payload)
        assert session_response.status_code == 201
        session = session_response.json()
        result = complete_all_scenarios(client, session)
        assert result["mode"] == "b"
        assert result["project_id"] == project["id"]
        duplicate = client.post("/api/sessions", json=payload)
        assert duplicate.status_code == 400
        forbidden = client.get(
            f"/api/projects/{project['id']}/dashboard",
            headers={"X-Admin-Token": "wrong-token"},
        )
        assert forbidden.status_code == 403
        dashboard = client.get(
            f"/api/projects/{project['id']}/dashboard",
            headers={"X-Admin-Token": project["admin_token"]},
        )
        assert dashboard.status_code == 200, dashboard.text
        body = dashboard.json()
        assert body["sample"]["completed"] == 1
        assert body["acceptance"]["overall"] == 3.5
        assert body["industry_rankings"]
        assert body["decision_type_rankings"]
        assert body["profile_breakdowns"]["occupation"][0]["value"] == "教师"


def test_personal_history_records_c_mode(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TRUST_BALANCE_DB", str(tmp_path / "history.db"))
    with TestClient(app) as client:
        personal = create_c_session(client, "same-browser-token")
        complete_all_scenarios(client, personal)
        history = client.post(
            "/api/personal-history",
            json={"personal_token": "same-browser-token"},
        )
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["session_id"] == personal["id"]
