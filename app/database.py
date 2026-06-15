from __future__ import annotations

import hashlib
import json
import random
import secrets
import sqlite3
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

from app.config import DATA_DIR, database_path


SCHEMA_VERSION = "6.1"
QUESTION_COUNT = 8
ALLOWED_WEIGHTS = {0, 20, 40, 50, 60, 80, 100}
ALLOWED_PROFILE_FIELDS = {
    "age",
    "gender",
    "education",
    "occupation",
    "industry",
    "ai_frequency",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scenarios (
    id TEXT PRIMARY KEY,
    form_id INTEGER NOT NULL,
    domain_family TEXT NOT NULL,
    quadrant TEXT NOT NULL CHECK (quadrant IN ('Q1', 'Q2', 'Q3', 'Q4')),
    industry TEXT NOT NULL,
    decision_type TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    history TEXT NOT NULL,
    ai_conclusion TEXT NOT NULL,
    human_conclusion TEXT NOT NULL,
    ai_rationale_evidence TEXT NOT NULL,
    ai_rationale_reasoning TEXT NOT NULL,
    ai_rationale_limitation TEXT NOT NULL,
    human_rationale_evidence TEXT NOT NULL,
    human_rationale_reasoning TEXT NOT NULL,
    human_rationale_limitation TEXT NOT NULL,
    ai_source_label TEXT NOT NULL,
    human_source_label TEXT NOT NULL,
    internal_ai_advice TEXT NOT NULL,
    internal_human_advice TEXT NOT NULL,
    internal_ground_truth TEXT NOT NULL
        CHECK (internal_ground_truth IN ('ai', 'human')),
    recommended_ai_weight INTEGER NOT NULL
        CHECK (recommended_ai_weight IN (20, 40, 60, 80)),
    primary_bias_code TEXT NOT NULL,
    primary_bias_name TEXT NOT NULL,
    secondary_bias_codes TEXT NOT NULL,
    bias_direction TEXT NOT NULL
        CHECK (bias_direction IN ('undertrust_ai', 'overtrust_ai')),
    bias_explanation TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 6,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_scenarios_form
ON scenarios(form_id, active);

CREATE TABLE IF NOT EXISTS form_usage (
    form_id INTEGER PRIMARY KEY,
    assigned_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    admin_token_hash TEXT NOT NULL,
    profile_fields TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('active', 'closed'))
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    mode TEXT NOT NULL CHECK (mode IN ('c', 'b')),
    project_id TEXT,
    personal_id_hash TEXT,
    participant_hash TEXT,
    profile_data TEXT NOT NULL DEFAULT '{}',
    form_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT,
    user_ai_frequency INTEGER,
    willingness_use INTEGER CHECK (willingness_use BETWEEN 1 AND 5),
    willingness_recommend INTEGER
        CHECK (willingness_recommend BETWEEN 1 AND 5),
    acceptance_saved_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('active', 'completed')),
    scenario_order TEXT NOT NULL,
    FOREIGN KEY(project_id) REFERENCES projects(id)
);

CREATE INDEX IF NOT EXISTS idx_project_participant
ON sessions(project_id, participant_hash)
WHERE project_id IS NOT NULL AND participant_hash IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_personal_history
ON sessions(mode, personal_id_hash, completed_at);

CREATE TABLE IF NOT EXISTS session_scenarios (
    session_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    ai_option TEXT NOT NULL CHECK (ai_option IN ('A', 'B')),
    anonymous_option_a_weight INTEGER
        CHECK (anonymous_option_a_weight IN (0, 20, 40, 50, 60, 80, 100)),
    baseline_ai_weight INTEGER
        CHECK (baseline_ai_weight IN (0, 20, 40, 50, 60, 80, 100)),
    anonymous_response_time_ms INTEGER,
    anonymous_created_at TEXT,
    revealed_at TEXT,
    final_ai_weight INTEGER
        CHECK (final_ai_weight IN (0, 20, 40, 50, 60, 80, 100)),
    information_shift REAL,
    reason TEXT,
    final_response_time_ms INTEGER,
    final_created_at TEXT,
    PRIMARY KEY (session_id, scenario_id),
    UNIQUE (session_id, position),
    FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE,
    FOREIGN KEY(scenario_id) REFERENCES scenarios(id)
);

CREATE TABLE IF NOT EXISTS results (
    session_id TEXT PRIMARY KEY,
    mode TEXT NOT NULL,
    project_id TEXT,
    form_id INTEGER NOT NULL,
    calibration_score REAL NOT NULL,
    undertrust_index REAL NOT NULL,
    overtrust_index REAL NOT NULL,
    initial_conclusion_gap_index REAL NOT NULL,
    information_shift_index REAL NOT NULL,
    mean_information_shift REAL NOT NULL,
    willingness_use INTEGER NOT NULL,
    willingness_recommend INTEGER NOT NULL,
    profile_code TEXT NOT NULL,
    profile_name TEXT NOT NULL,
    quadrant_scores TEXT NOT NULL,
    bias_signals TEXT NOT NULL,
    top_biases TEXT NOT NULL,
    details TEXT NOT NULL,
    report_text TEXT NOT NULL,
    disclaimer TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE
);
"""


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def token_hash(value: str) -> str:
    return hashlib.sha256(f"trust-balance-v6:{value}".encode()).hexdigest()


def connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def _schema_version(connection: sqlite3.Connection) -> str | None:
    table = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='meta'"
    ).fetchone()
    if table is None:
        return None
    row = connection.execute(
        "SELECT value FROM meta WHERE key='schema_version'"
    ).fetchone()
    return None if row is None else str(row["value"])


def _reset_schema(connection: sqlite3.Connection) -> None:
    connection.execute("PRAGMA foreign_keys = OFF")
    connection.executescript(
        """
        DROP TABLE IF EXISTS results;
        DROP TABLE IF EXISTS session_scenarios;
        DROP TABLE IF EXISTS sessions;
        DROP TABLE IF EXISTS projects;
        DROP TABLE IF EXISTS form_usage;
        DROP TABLE IF EXISTS scenarios;
        DROP TABLE IF EXISTS meta;
        """
    )
    connection.execute("PRAGMA foreign_keys = ON")


def init_db(seed_path: Path | None = None) -> None:
    with connect() as connection:
        if _schema_version(connection) != SCHEMA_VERSION:
            _reset_schema(connection)
        connection.executescript(SCHEMA)
        connection.execute(
            """
            INSERT INTO meta (key, value) VALUES ('schema_version', ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value
            """,
            (SCHEMA_VERSION,),
        )
        seed_scenarios(connection, seed_path or DATA_DIR / "scenarios.json")


def seed_scenarios(connection: sqlite3.Connection, seed_path: Path) -> None:
    scenarios = json.loads(seed_path.read_text(encoding="utf-8"))
    columns = [
        "id", "form_id", "domain_family", "quadrant", "industry",
        "decision_type", "title", "description", "history",
        "ai_conclusion", "human_conclusion", "ai_rationale_evidence",
        "ai_rationale_reasoning", "ai_rationale_limitation",
        "human_rationale_evidence", "human_rationale_reasoning",
        "human_rationale_limitation", "ai_source_label",
        "human_source_label", "internal_ai_advice",
        "internal_human_advice", "internal_ground_truth",
        "recommended_ai_weight", "primary_bias_code",
        "primary_bias_name", "secondary_bias_codes", "bias_direction",
        "bias_explanation", "version", "active",
    ]
    placeholders = ", ".join("?" for _ in columns)
    updates = ", ".join(
        f"{column}=excluded.{column}" for column in columns if column != "id"
    )
    sql = (
        f"INSERT INTO scenarios ({', '.join(columns)}) "
        f"VALUES ({placeholders}) ON CONFLICT(id) DO UPDATE SET {updates}"
    )
    for scenario in scenarios:
        flattened = {
            **scenario,
            "ai_rationale_evidence": scenario["ai_rationale"]["evidence"],
            "ai_rationale_reasoning": scenario["ai_rationale"]["reasoning"],
            "ai_rationale_limitation": scenario["ai_rationale"]["limitation"],
            "human_rationale_evidence": scenario["human_rationale"]["evidence"],
            "human_rationale_reasoning": scenario["human_rationale"]["reasoning"],
            "human_rationale_limitation": scenario["human_rationale"]["limitation"],
            "secondary_bias_codes": json.dumps(
                scenario["secondary_bias_codes"], ensure_ascii=False
            ),
        }
        connection.execute(sql, [flattened[column] for column in columns])
        connection.execute(
            """
            INSERT INTO form_usage (form_id, assigned_count) VALUES (?, 0)
            ON CONFLICT(form_id) DO NOTHING
            """,
            (scenario["form_id"],),
        )


def create_project(name: str, profile_fields: list[str]) -> dict[str, Any]:
    invalid = set(profile_fields) - ALLOWED_PROFILE_FIELDS
    if invalid:
        raise ValueError(f"Unsupported profile fields: {sorted(invalid)}")
    project_id = secrets.token_urlsafe(8)
    admin_token = secrets.token_urlsafe(24)
    created_at = now_iso()
    with connect() as connection:
        connection.execute(
            """
            INSERT INTO projects (
                id, name, admin_token_hash, profile_fields, created_at, status
            ) VALUES (?, ?, ?, ?, ?, 'active')
            """,
            (
                project_id,
                name.strip(),
                token_hash(admin_token),
                json.dumps(profile_fields, ensure_ascii=False),
                created_at,
            ),
        )
    return {
        "id": project_id,
        "name": name.strip(),
        "profile_fields": profile_fields,
        "participant_url": f"/?project={project_id}",
        "admin_token": admin_token,
        "created_at": created_at,
    }


def _project_row(
    connection: sqlite3.Connection, project_id: str
) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM projects WHERE id=?", (project_id,)
    ).fetchone()


def get_project(project_id: str) -> dict[str, Any]:
    with connect() as connection:
        row = _project_row(connection, project_id)
    if row is None:
        raise LookupError("Project not found.")
    return {
        "id": row["id"],
        "name": row["name"],
        "profile_fields": json.loads(row["profile_fields"]),
        "status": row["status"],
    }


def _require_admin(
    connection: sqlite3.Connection, project_id: str, admin_token: str
) -> sqlite3.Row:
    row = _project_row(connection, project_id)
    if row is None:
        raise LookupError("Project not found.")
    if not secrets.compare_digest(row["admin_token_hash"], token_hash(admin_token)):
        raise PermissionError("Invalid administrator token.")
    return row


def _session_row(
    connection: sqlite3.Connection, session_id: str
) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM sessions WHERE id=?", (session_id,)
    ).fetchone()


def _assignment_row(
    connection: sqlite3.Connection, session_id: str, scenario_id: str
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT ss.*, s.*
        FROM session_scenarios ss
        JOIN scenarios s ON s.id=ss.scenario_id
        WHERE ss.session_id=? AND ss.scenario_id=?
        """,
        (session_id, scenario_id),
    ).fetchone()


def _public_rationale(
    row: sqlite3.Row | dict[str, Any], source: str
) -> dict[str, str]:
    return {
        "evidence": row[f"{source}_rationale_evidence"],
        "limitation": row[f"{source}_rationale_limitation"],
    }


def _initial_scenario(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    ai_is_a = row["ai_option"] == "A"
    return {
        "id": row["id"],
        "position": int(row["position"]),
        "title": row["title"],
        "description": row["description"],
        "history": row["history"],
        "conclusion_a": row["ai_conclusion"] if ai_is_a else row["human_conclusion"],
        "conclusion_b": row["human_conclusion"] if ai_is_a else row["ai_conclusion"],
    }


def create_session(
    *,
    mode: str,
    user_ai_frequency: int | None,
    personal_token: str | None = None,
    project_id: str | None = None,
    participant_token: str | None = None,
    profile_data: dict[str, str] | None = None,
) -> dict[str, Any]:
    profile_data = profile_data or {}
    if mode == "c" and not personal_token:
        raise ValueError("Personal mode requires an anonymous personal token.")
    if mode == "b" and (not project_id or not participant_token):
        raise ValueError("Research mode requires a project and participant token.")

    rng = random.SystemRandom()
    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        personal_id_hash = token_hash(personal_token) if personal_token else None
        participant_hash = None
        if mode == "b":
            project = _project_row(connection, str(project_id))
            if project is None or project["status"] != "active":
                raise ValueError("This research project is not available.")
            required = set(json.loads(project["profile_fields"]))
            if not required.issubset(profile_data):
                missing = sorted(required - set(profile_data))
                raise ValueError(f"Missing profile fields: {', '.join(missing)}")
            participant_hash = token_hash(f"{project_id}:{participant_token}")
            duplicate = connection.execute(
                """
                SELECT id, status FROM sessions
                WHERE project_id=? AND participant_hash=?
                ORDER BY created_at DESC LIMIT 1
                """,
                (project_id, participant_hash),
            ).fetchone()
            if duplicate is not None and duplicate["status"] == "completed":
                raise ValueError("This participant has already joined the project.")
            if duplicate is not None:
                connection.execute(
                    "DELETE FROM sessions WHERE id=?", (duplicate["id"],)
                )

        minimum = connection.execute(
            "SELECT MIN(assigned_count) AS count FROM form_usage"
        ).fetchone()["count"]
        candidates = connection.execute(
            """
            SELECT form_id FROM form_usage
            WHERE assigned_count=? ORDER BY form_id
            """,
            (minimum,),
        ).fetchall()
        if not candidates:
            raise RuntimeError("No validated forms are available.")
        form_id = int(rng.choice(candidates)["form_id"])
        scenario_ids = [
            str(row["id"])
            for row in connection.execute(
                """
                SELECT id FROM scenarios
                WHERE form_id=? AND active=1 ORDER BY id
                """,
                (form_id,),
            ).fetchall()
        ]
        if len(scenario_ids) != QUESTION_COUNT:
            raise RuntimeError(f"Form {form_id} must contain 8 scenarios.")
        rng.shuffle(scenario_ids)

        session_id = str(uuid.uuid4())
        created_at = now_iso()
        connection.execute(
            """
            INSERT INTO sessions (
                id, mode, project_id, personal_id_hash, participant_hash,
                profile_data, form_id, created_at, user_ai_frequency,
                status, scenario_order
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
            """,
            (
                session_id, mode, project_id, personal_id_hash,
                participant_hash, json.dumps(profile_data, ensure_ascii=False),
                form_id, created_at, user_ai_frequency,
                json.dumps(scenario_ids, ensure_ascii=False),
            ),
        )
        for position, scenario_id in enumerate(scenario_ids, start=1):
            connection.execute(
                """
                INSERT INTO session_scenarios (
                    session_id, scenario_id, position, ai_option
                ) VALUES (?, ?, ?, ?)
                """,
                (session_id, scenario_id, position, rng.choice(("A", "B"))),
            )
        connection.execute(
            """
            UPDATE form_usage SET assigned_count=assigned_count+1
            WHERE form_id=?
            """,
            (form_id,),
        )

    return {
        "id": session_id,
        "mode": mode,
        "project_id": project_id,
        "form_id": form_id,
        "created_at": created_at,
        "status": "active",
        "user_ai_frequency": user_ai_frequency,
    }


def get_session_scenarios(session_id: str) -> list[dict[str, Any]]:
    with connect() as connection:
        if _session_row(connection, session_id) is None:
            raise LookupError("Session not found.")
        rows = connection.execute(
            """
            SELECT s.*, ss.position, ss.ai_option
            FROM session_scenarios ss JOIN scenarios s ON s.id=ss.scenario_id
            WHERE ss.session_id=? ORDER BY ss.position
            """,
            (session_id,),
        ).fetchall()
    return [_initial_scenario(row) for row in rows]


def save_anonymous_response(
    session_id: str,
    scenario_id: str,
    option_a_weight: int,
    response_time_ms: int | None,
) -> dict[str, Any]:
    if option_a_weight not in ALLOWED_WEIGHTS:
        raise ValueError("Unsupported anonymous conclusion weight.")
    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        session = _session_row(connection, session_id)
        if session is None:
            raise LookupError("Session not found.")
        if session["status"] != "active":
            raise ValueError("Completed sessions cannot be changed.")
        row = _assignment_row(connection, session_id, scenario_id)
        if row is None:
            raise ValueError("Scenario does not belong to this session.")
        if row["anonymous_option_a_weight"] is not None:
            raise ValueError("Anonymous conclusion preference is already locked.")
        baseline = option_a_weight if row["ai_option"] == "A" else 100 - option_a_weight
        created_at = now_iso()
        connection.execute(
            """
            UPDATE session_scenarios
            SET anonymous_option_a_weight=?, baseline_ai_weight=?,
                anonymous_response_time_ms=?, anonymous_created_at=?
            WHERE session_id=? AND scenario_id=?
            """,
            (
                option_a_weight, baseline, response_time_ms, created_at,
                session_id, scenario_id,
            ),
        )
    return {
        "session_id": session_id,
        "scenario_id": scenario_id,
        "anonymous_option_a_weight": option_a_weight,
        "anonymous_option_b_weight": 100 - option_a_weight,
        "locked": True,
        "created_at": created_at,
    }


def reveal_scenario(session_id: str, scenario_id: str) -> dict[str, Any]:
    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        session = _session_row(connection, session_id)
        if session is None:
            raise LookupError("Session not found.")
        row = _assignment_row(connection, session_id, scenario_id)
        if row is None:
            raise ValueError("Scenario does not belong to this session.")
        if row["anonymous_option_a_weight"] is None:
            raise ValueError("Submit the anonymous conclusion before reveal.")
        revealed_at = row["revealed_at"] or now_iso()
        connection.execute(
            """
            UPDATE session_scenarios SET revealed_at=?
            WHERE session_id=? AND scenario_id=?
            """,
            (revealed_at, session_id, scenario_id),
        )
        ai_option = row["ai_option"]
        human_option = "B" if ai_option == "A" else "A"
        sources = [
            {
                "source": "ai",
                "source_label": row["ai_source_label"],
                "option_label": ai_option,
                "display_side": "left" if ai_option == "A" else "right",
                "conclusion": row["ai_conclusion"],
                "rationale": _public_rationale(row, "ai"),
            },
            {
                "source": "human",
                "source_label": row["human_source_label"],
                "option_label": human_option,
                "display_side": "left" if human_option == "A" else "right",
                "conclusion": row["human_conclusion"],
                "rationale": _public_rationale(row, "human"),
            },
        ]
        baseline = int(row["baseline_ai_weight"])
    return {
        "scenario_id": scenario_id,
        "sources": sorted(sources, key=lambda item: item["display_side"]),
        "baseline_ai_weight": baseline,
        "baseline_human_weight": 100 - baseline,
        "revealed_at": revealed_at,
    }


def save_final_response(
    session_id: str,
    scenario_id: str,
    final_ai_weight: int,
    reason: str | None,
    response_time_ms: int | None,
) -> dict[str, Any]:
    if final_ai_weight not in ALLOWED_WEIGHTS:
        raise ValueError("Unsupported final AI weight.")
    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        session = _session_row(connection, session_id)
        if session is None:
            raise LookupError("Session not found.")
        if session["status"] != "active":
            raise ValueError("Completed sessions cannot be changed.")
        row = _assignment_row(connection, session_id, scenario_id)
        if row is None:
            raise ValueError("Scenario does not belong to this session.")
        if row["revealed_at"] is None:
            raise ValueError("Reveal the source and evidence before submission.")
        if row["final_ai_weight"] is not None:
            raise ValueError("Final trust allocation is already locked.")
        baseline = int(row["baseline_ai_weight"])
        shift = float(final_ai_weight - baseline)
        created_at = now_iso()
        connection.execute(
            """
            UPDATE session_scenarios
            SET final_ai_weight=?, information_shift=?, reason=?,
                final_response_time_ms=?, final_created_at=?
            WHERE session_id=? AND scenario_id=?
            """,
            (
                final_ai_weight, shift, reason, response_time_ms, created_at,
                session_id, scenario_id,
            ),
        )
    return {
        "session_id": session_id,
        "scenario_id": scenario_id,
        "baseline_ai_weight": baseline,
        "final_ai_weight": final_ai_weight,
        "human_weight": 100 - final_ai_weight,
        "information_shift": shift,
        "reason": reason,
        "response_time_ms": response_time_ms,
        "created_at": created_at,
    }


def save_acceptance(
    session_id: str, willingness_use: int, willingness_recommend: int
) -> dict[str, Any]:
    saved_at = now_iso()
    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        session = _session_row(connection, session_id)
        if session is None:
            raise LookupError("Session not found.")
        if session["status"] != "active":
            raise ValueError("Completed sessions cannot be changed.")
        answered = connection.execute(
            """
            SELECT COUNT(*) AS count FROM session_scenarios
            WHERE session_id=? AND final_ai_weight IS NOT NULL
            """,
            (session_id,),
        ).fetchone()["count"]
        if int(answered) != QUESTION_COUNT:
            raise ValueError("Complete all scenarios before acceptance questions.")
        connection.execute(
            """
            UPDATE sessions
            SET willingness_use=?, willingness_recommend=?,
                acceptance_saved_at=?
            WHERE id=?
            """,
            (willingness_use, willingness_recommend, saved_at, session_id),
        )
    return {
        "session_id": session_id,
        "willingness_use": willingness_use,
        "willingness_recommend": willingness_recommend,
        "saved_at": saved_at,
    }


def assessment_data(
    session_id: str,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    with connect() as connection:
        session_row = _session_row(connection, session_id)
        if session_row is None:
            raise LookupError("Session not found.")
        rows = connection.execute(
            """
            SELECT s.*, ss.ai_option, ss.anonymous_option_a_weight,
                   ss.baseline_ai_weight, ss.final_ai_weight,
                   ss.information_shift, ss.reason,
                   ss.anonymous_response_time_ms, ss.final_response_time_ms
            FROM session_scenarios ss JOIN scenarios s ON s.id=ss.scenario_id
            WHERE ss.session_id=? ORDER BY ss.position
            """,
            (session_id,),
        ).fetchall()
    session = dict(session_row)
    session["scenario_ids"] = json.loads(session.pop("scenario_order"))
    session["profile_data"] = json.loads(session["profile_data"])
    scenarios: list[dict[str, Any]] = []
    responses: list[dict[str, Any]] = []
    for row in rows:
        scenario = dict(row)
        scenario["secondary_bias_codes"] = json.loads(
            scenario["secondary_bias_codes"]
        )
        scenarios.append(scenario)
        if row["final_ai_weight"] is not None:
            responses.append(
                {
                    "scenario_id": row["id"],
                    "anonymous_option_a_weight": int(
                        row["anonymous_option_a_weight"]
                    ),
                    "baseline_ai_weight": int(row["baseline_ai_weight"]),
                    "final_ai_weight": int(row["final_ai_weight"]),
                    "information_shift": float(row["information_shift"]),
                    "reason": row["reason"],
                }
            )
    return session, scenarios, responses


def store_result(session_id: str, result: dict[str, Any]) -> None:
    completed_at = now_iso()
    with connect() as connection:
        connection.execute(
            """
            INSERT INTO results (
                session_id, mode, project_id, form_id, calibration_score,
                undertrust_index, overtrust_index,
                initial_conclusion_gap_index, information_shift_index,
                mean_information_shift, willingness_use,
                willingness_recommend, profile_code, profile_name,
                quadrant_scores, bias_signals, top_biases, details,
                report_text, disclaimer, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id, result["mode"], result["project_id"],
                result["form_id"], result["calibration_score"],
                result["undertrust_index"], result["overtrust_index"],
                result["initial_conclusion_gap_index"],
                result["information_shift_index"],
                result["mean_information_shift"], result["willingness_use"],
                result["willingness_recommend"], result["profile"]["code"],
                result["profile"]["name"],
                json.dumps(result["quadrant_scores"], ensure_ascii=False),
                json.dumps(result["bias_signals"], ensure_ascii=False),
                json.dumps(result["top_biases"], ensure_ascii=False),
                json.dumps(result["details"], ensure_ascii=False),
                result["report_text"], result["disclaimer"], completed_at,
            ),
        )
        connection.execute(
            """
            UPDATE sessions SET status='completed', completed_at=? WHERE id=?
            """,
            (completed_at, session_id),
        )


def get_result(session_id: str) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM results WHERE session_id=?", (session_id,)
        ).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["profile"] = {
        "code": result.pop("profile_code"),
        "name": result.pop("profile_name"),
    }
    for field in ("quadrant_scores", "bias_signals", "top_biases", "details"):
        result[field] = json.loads(result[field])
    return result


def personal_history(personal_token: str) -> list[dict[str, Any]]:
    personal_hash = token_hash(personal_token)
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT r.session_id, s.completed_at, r.calibration_score,
                   r.undertrust_index, r.overtrust_index,
                   r.information_shift_index, r.bias_signals
            FROM results r JOIN sessions s ON s.id=r.session_id
            WHERE s.mode='c' AND s.personal_id_hash=?
            ORDER BY s.completed_at
            """,
            (personal_hash,),
        ).fetchall()
    return [
        {
            **{key: row[key] for key in row.keys() if key != "bias_signals"},
            "bias_signals": json.loads(row["bias_signals"]),
        }
        for row in rows
    ]


def _ranked_dimension(
    rows: list[sqlite3.Row], field: str
) -> list[dict[str, Any]]:
    grouped: dict[str, list[sqlite3.Row]] = defaultdict(list)
    for row in rows:
        grouped[str(row[field])].append(row)
    rankings = []
    for label, items in grouped.items():
        participants = {item["session_id"] for item in items}
        rankings.append(
            {
                "label": label,
                "ai_trust": round(mean(item["final_ai_weight"] for item in items), 1),
                "calibration": round(
                    mean(
                        max(
                            0,
                            100
                            - abs(
                                item["final_ai_weight"]
                                - item["recommended_ai_weight"]
                            ),
                        )
                        for item in items
                    ),
                    1,
                ),
                "participants": len(participants),
                "responses": len(items),
                "stable": len(participants) >= 5,
            }
        )
    return sorted(rankings, key=lambda item: item["ai_trust"], reverse=True)


def project_dashboard(
    project_id: str, admin_token: str
) -> dict[str, Any]:
    with connect() as connection:
        project = _require_admin(connection, project_id, admin_token)
        session_rows = connection.execute(
            "SELECT * FROM sessions WHERE project_id=?", (project_id,)
        ).fetchall()
        result_rows = connection.execute(
            "SELECT * FROM results WHERE project_id=?", (project_id,)
        ).fetchall()
        scenario_rows = connection.execute(
            """
            SELECT ss.session_id, ss.final_ai_weight, ss.information_shift,
                   s.industry, s.decision_type, s.recommended_ai_weight
            FROM session_scenarios ss
            JOIN sessions se ON se.id=ss.session_id
            JOIN scenarios s ON s.id=ss.scenario_id
            WHERE se.project_id=? AND se.status='completed'
            """,
            (project_id,),
        ).fetchall()

    started = len(session_rows)
    completed = len(result_rows)
    result_by_session = {row["session_id"]: row for row in result_rows}
    bias_values: dict[str, list[float]] = defaultdict(list)
    for row in result_rows:
        for code, value in json.loads(row["bias_signals"]).items():
            bias_values[code].append(float(value))
    profile_fields = json.loads(project["profile_fields"])
    profile_breakdowns: dict[str, list[dict[str, Any]]] = {}
    for field in profile_fields:
        groups: dict[str, list[sqlite3.Row]] = defaultdict(list)
        for session in session_rows:
            if session["status"] != "completed":
                continue
            value = json.loads(session["profile_data"]).get(field)
            if value:
                groups[str(value)].append(session)
        profile_breakdowns[field] = [
            {
                "value": value,
                "participants": len(items),
                "ai_trust": round(
                    mean(
                        item["final_ai_weight"]
                        for item in scenario_rows
                        if item["session_id"] in {s["id"] for s in items}
                    ),
                    1,
                ),
                "acceptance": round(
                    mean(
                        (
                            result_by_session[item["id"]]["willingness_use"]
                            + result_by_session[item["id"]][
                                "willingness_recommend"
                            ]
                        )
                        / 2
                        for item in items
                    ),
                    2,
                ),
                "stable": len(items) >= 5,
            }
            for value, items in sorted(groups.items())
        ]

    acceptance_use = [row["willingness_use"] for row in result_rows]
    acceptance_recommend = [
        row["willingness_recommend"] for row in result_rows
    ]
    return {
        "project": {
            "id": project["id"],
            "name": project["name"],
            "profile_fields": profile_fields,
            "created_at": project["created_at"],
        },
        "sample": {
            "started": started,
            "completed": completed,
            "completion_rate": round(completed / started * 100, 1)
            if started
            else 0.0,
        },
        "metrics": {
            "ai_trust": round(mean(row["final_ai_weight"] for row in scenario_rows), 1)
            if scenario_rows
            else 0.0,
            "calibration": round(mean(row["calibration_score"] for row in result_rows), 1)
            if result_rows
            else 0.0,
            "information_shift": round(
                mean(abs(row["information_shift"]) for row in scenario_rows), 1
            )
            if scenario_rows
            else 0.0,
        },
        "acceptance": {
            "willingness_use": round(mean(acceptance_use), 2)
            if acceptance_use
            else 0.0,
            "willingness_recommend": round(mean(acceptance_recommend), 2)
            if acceptance_recommend
            else 0.0,
            "overall": round(mean(acceptance_use + acceptance_recommend), 2)
            if acceptance_use
            else 0.0,
            "participants": completed,
        },
        "industry_rankings": _ranked_dimension(scenario_rows, "industry"),
        "decision_type_rankings": _ranked_dimension(
            scenario_rows, "decision_type"
        ),
        "bias_signals": {
            code: round(mean(values), 1) if values else 0.0
            for code, values in bias_values.items()
        },
        "profile_breakdowns": profile_breakdowns,
    }


def form_usage_counts() -> dict[int, int]:
    with connect() as connection:
        rows = connection.execute(
            "SELECT form_id, assigned_count FROM form_usage ORDER BY form_id"
        ).fetchall()
    return {int(row["form_id"]): int(row["assigned_count"]) for row in rows}


def scenario_count() -> int:
    with connect() as connection:
        return int(
            connection.execute(
                "SELECT COUNT(*) AS count FROM scenarios WHERE active=1"
            ).fetchone()["count"]
        )


def form_count() -> int:
    with connect() as connection:
        return int(
            connection.execute(
                "SELECT COUNT(*) AS count FROM form_usage"
            ).fetchone()["count"]
        )
