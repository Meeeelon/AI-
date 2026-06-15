from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


TrustWeight = Literal[0, 20, 40, 50, 60, 80, 100]
OptionLabel = Literal["A", "B"]
SessionMode = Literal["c", "b"]
ProfileField = Literal[
    "age",
    "gender",
    "education",
    "occupation",
    "industry",
    "ai_frequency",
]


class SessionCreate(BaseModel):
    question_count: Literal[8] = 8
    mode: SessionMode = "c"
    user_ai_frequency: int | None = Field(default=None, ge=1, le=5)
    personal_token: str | None = Field(default=None, min_length=8, max_length=200)
    project_id: str | None = None
    participant_token: str | None = Field(
        default=None, min_length=8, max_length=200
    )
    profile_data: dict[str, str] = Field(default_factory=dict)

    @field_validator("profile_data")
    @classmethod
    def validate_profile_data(cls, value: dict[str, str]) -> dict[str, str]:
        if len(value) > 6:
            raise ValueError("Too many profile fields.")
        return {
            str(key): str(item).strip()[:120]
            for key, item in value.items()
            if str(item).strip()
        }


class PublicRationale(BaseModel):
    evidence: str
    limitation: str


class ScenarioAnonymous(BaseModel):
    id: str
    position: int
    title: str
    description: str
    history: str
    conclusion_a: str
    conclusion_b: str


class SessionCreated(BaseModel):
    id: str
    mode: SessionMode
    project_id: str | None
    form_id: int
    created_at: str
    status: str
    user_ai_frequency: int | None
    scenarios: list[ScenarioAnonymous]


class AnonymousResponseCreate(BaseModel):
    scenario_id: str
    anonymous_option_a_weight: TrustWeight
    response_time_ms: int | None = Field(default=None, ge=0)


class AnonymousResponseSaved(BaseModel):
    session_id: str
    scenario_id: str
    anonymous_option_a_weight: TrustWeight
    anonymous_option_b_weight: TrustWeight
    locked: bool
    created_at: str


class RevealSource(BaseModel):
    source: Literal["ai", "human"]
    source_label: str
    option_label: OptionLabel
    display_side: Literal["left", "right"]
    conclusion: str
    rationale: PublicRationale


class ScenarioReveal(BaseModel):
    scenario_id: str
    sources: list[RevealSource]
    baseline_ai_weight: TrustWeight
    baseline_human_weight: TrustWeight
    revealed_at: str


class FinalResponseCreate(BaseModel):
    scenario_id: str
    final_ai_weight: TrustWeight
    reason: str | None = Field(default=None, max_length=1000)
    response_time_ms: int | None = Field(default=None, ge=0)


class FinalResponseSaved(BaseModel):
    session_id: str
    scenario_id: str
    baseline_ai_weight: TrustWeight
    final_ai_weight: TrustWeight
    human_weight: TrustWeight
    information_shift: float
    reason: str | None
    response_time_ms: int | None
    created_at: str


class AcceptanceCreate(BaseModel):
    willingness_use: int = Field(ge=1, le=5)
    willingness_recommend: int = Field(ge=1, le=5)


class AcceptanceSaved(AcceptanceCreate):
    session_id: str
    saved_at: str


class Profile(BaseModel):
    code: str
    name: str


class BiasFinding(BaseModel):
    scenario_id: str
    scenario_title: str
    bias_code: str
    bias_name: str
    direction: Literal["undertrust_ai", "overtrust_ai"]
    signal_score: float
    explanation: str


class ScenarioDetail(BaseModel):
    scenario_id: str
    scenario_title: str
    industry: str
    decision_type: str
    quadrant: str
    primary_bias_code: str
    primary_bias_name: str
    anonymous_option_a_weight: TrustWeight
    anonymous_option_b_weight: TrustWeight
    ai_option: OptionLabel
    option_a_conclusion: str
    option_b_conclusion: str
    option_a_source_label: str
    option_b_source_label: str
    baseline_ai_weight: TrustWeight
    baseline_human_weight: TrustWeight
    final_ai_weight: TrustWeight
    final_human_weight: TrustWeight
    recommended_ai_weight: int
    information_shift: float
    initial_conclusion_gap: float
    undertrust_gap: float
    overtrust_gap: float
    calibration_score: float


class ResultOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str
    mode: SessionMode
    project_id: str | None
    form_id: int
    calibration_score: float
    undertrust_index: float
    overtrust_index: float
    initial_conclusion_gap_index: float
    information_shift_index: float
    mean_information_shift: float
    willingness_use: int
    willingness_recommend: int
    profile: Profile
    quadrant_scores: dict[str, float]
    bias_signals: dict[str, float]
    top_biases: list[BiasFinding]
    details: list[ScenarioDetail]
    report_text: str
    disclaimer: str
    created_at: str | None = None


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    profile_fields: list[ProfileField] = Field(default_factory=list)

    @field_validator("profile_fields")
    @classmethod
    def unique_fields(
        cls, value: list[ProfileField]
    ) -> list[ProfileField]:
        return list(dict.fromkeys(value))


class ProjectCreated(BaseModel):
    id: str
    name: str
    profile_fields: list[ProfileField]
    participant_url: str
    admin_token: str
    created_at: str


class ProjectPublic(BaseModel):
    id: str
    name: str
    profile_fields: list[ProfileField]
    status: str


class ProjectDashboard(BaseModel):
    project: dict[str, Any]
    sample: dict[str, Any]
    metrics: dict[str, Any]
    acceptance: dict[str, Any]
    industry_rankings: list[dict[str, Any]]
    decision_type_rankings: list[dict[str, Any]]
    bias_signals: dict[str, float]
    profile_breakdowns: dict[str, list[dict[str, Any]]]


class PersonalHistoryPoint(BaseModel):
    session_id: str
    completed_at: str
    calibration_score: float
    undertrust_index: float
    overtrust_index: float
    information_shift_index: float
    bias_signals: dict[str, float]


class PersonalHistoryRequest(BaseModel):
    personal_token: str = Field(min_length=8, max_length=200)


class HealthOut(BaseModel):
    status: str
    version: str
    scenario_count: int
    form_count: int
