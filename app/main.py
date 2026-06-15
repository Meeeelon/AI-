from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import allowed_origins
from app.database import (
    assessment_data,
    create_project,
    create_session,
    form_count,
    get_project,
    get_result,
    get_session_scenarios,
    init_db,
    personal_history,
    project_dashboard,
    reveal_scenario,
    save_acceptance,
    save_anonymous_response,
    save_final_response,
    scenario_count,
    store_result,
)
from app.schemas import (
    AcceptanceCreate,
    AcceptanceSaved,
    AnonymousResponseCreate,
    AnonymousResponseSaved,
    FinalResponseCreate,
    FinalResponseSaved,
    HealthOut,
    PersonalHistoryPoint,
    PersonalHistoryRequest,
    ProjectCreate,
    ProjectCreated,
    ProjectDashboard,
    ProjectPublic,
    ResultOut,
    ScenarioAnonymous,
    ScenarioReveal,
    SessionCreate,
    SessionCreated,
)
from app.services.scoring import score_assessment


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="信任天平 V6 API",
    description="两阶段AI决策信任测评、个人学习与组织调研平台。",
    version="6.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthOut, tags=["system"])
def health() -> HealthOut:
    init_db()
    return HealthOut(
        status="ok",
        version="6.0",
        scenario_count=scenario_count(),
        form_count=form_count(),
    )


@app.post(
    "/api/projects",
    response_model=ProjectCreated,
    status_code=status.HTTP_201_CREATED,
    tags=["research"],
)
def new_project(payload: ProjectCreate) -> ProjectCreated:
    try:
        return ProjectCreated(
            **create_project(payload.name, list(payload.profile_fields))
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get(
    "/api/projects/{project_id}",
    response_model=ProjectPublic,
    tags=["research"],
)
def public_project(project_id: str) -> ProjectPublic:
    try:
        return ProjectPublic(**get_project(project_id))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get(
    "/api/projects/{project_id}/dashboard",
    response_model=ProjectDashboard,
    tags=["research"],
)
def research_dashboard(
    project_id: str,
    x_admin_token: str = Header(alias="X-Admin-Token"),
) -> ProjectDashboard:
    try:
        return ProjectDashboard(
            **project_dashboard(project_id, x_admin_token)
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post(
    "/api/sessions",
    response_model=SessionCreated,
    status_code=status.HTTP_201_CREATED,
    tags=["assessment"],
)
def start_session(payload: SessionCreate) -> SessionCreated:
    init_db()
    try:
        session = create_session(
            mode=payload.mode,
            user_ai_frequency=payload.user_ai_frequency,
            personal_token=payload.personal_token,
            project_id=payload.project_id,
            participant_token=payload.participant_token,
            profile_data=payload.profile_data,
        )
        scenarios = get_session_scenarios(session["id"])
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return SessionCreated(
        **session,
        scenarios=[ScenarioAnonymous(**item) for item in scenarios],
    )


@app.get(
    "/api/sessions/{session_id}/scenarios",
    response_model=list[ScenarioAnonymous],
    tags=["assessment"],
)
def session_scenarios(session_id: str) -> list[ScenarioAnonymous]:
    try:
        scenarios = get_session_scenarios(session_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return [ScenarioAnonymous(**item) for item in scenarios]


@app.post(
    "/api/sessions/{session_id}/anonymous-responses",
    response_model=AnonymousResponseSaved,
    tags=["assessment"],
)
def submit_anonymous_response(
    session_id: str,
    payload: AnonymousResponseCreate,
) -> AnonymousResponseSaved:
    try:
        saved = save_anonymous_response(
            session_id=session_id,
            scenario_id=payload.scenario_id,
            option_a_weight=payload.anonymous_option_a_weight,
            response_time_ms=payload.response_time_ms,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AnonymousResponseSaved(**saved)


@app.post(
    "/api/sessions/{session_id}/scenarios/{scenario_id}/reveal",
    response_model=ScenarioReveal,
    tags=["assessment"],
)
def reveal_source(session_id: str, scenario_id: str) -> ScenarioReveal:
    try:
        revealed = reveal_scenario(session_id, scenario_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return ScenarioReveal(**revealed)


@app.post(
    "/api/sessions/{session_id}/responses",
    response_model=FinalResponseSaved,
    tags=["assessment"],
)
def submit_final_response(
    session_id: str,
    payload: FinalResponseCreate,
) -> FinalResponseSaved:
    try:
        saved = save_final_response(
            session_id=session_id,
            scenario_id=payload.scenario_id,
            final_ai_weight=payload.final_ai_weight,
            reason=payload.reason,
            response_time_ms=payload.response_time_ms,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return FinalResponseSaved(**saved)


@app.post(
    "/api/sessions/{session_id}/acceptance",
    response_model=AcceptanceSaved,
    tags=["assessment"],
)
def submit_acceptance(
    session_id: str, payload: AcceptanceCreate
) -> AcceptanceSaved:
    try:
        return AcceptanceSaved(
            **save_acceptance(
                session_id,
                payload.willingness_use,
                payload.willingness_recommend,
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post(
    "/api/sessions/{session_id}/complete",
    response_model=ResultOut,
    tags=["assessment"],
)
def complete_session(session_id: str) -> ResultOut:
    existing = get_result(session_id)
    if existing is not None:
        return ResultOut(**existing)
    try:
        session, scenarios, responses = assessment_data(session_id)
        if (
            session["willingness_use"] is None
            or session["willingness_recommend"] is None
        ):
            raise ValueError("Complete the two acceptance questions first.")
        result = score_assessment(
            form_id=int(session["form_id"]),
            scenarios=scenarios,
            responses=responses,
        )
        result.update(
            {
                "mode": session["mode"],
                "project_id": session["project_id"],
                "willingness_use": int(session["willingness_use"]),
                "willingness_recommend": int(
                    session["willingness_recommend"]
                ),
            }
        )
        store_result(session_id, result)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    stored = get_result(session_id)
    if stored is None:
        raise HTTPException(status_code=500, detail="Result could not be stored.")
    return ResultOut(**stored)


@app.get(
    "/api/sessions/{session_id}/result",
    response_model=ResultOut,
    tags=["assessment"],
)
def session_result(session_id: str) -> ResultOut:
    result = get_result(session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Result not found.")
    return ResultOut(**result)


@app.post(
    "/api/personal-history",
    response_model=list[PersonalHistoryPoint],
    tags=["personal"],
)
def get_personal_history(
    payload: PersonalHistoryRequest,
) -> list[PersonalHistoryPoint]:
    return [
        PersonalHistoryPoint(**item)
        for item in personal_history(payload.personal_token)
    ]


STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
