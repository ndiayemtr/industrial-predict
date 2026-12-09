"""R102.5 commands never accept client supplied evidence or outcomes."""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Outcome = Literal['EFFECTIVE', 'PARTIALLY_EFFECTIVE', 'INEFFECTIVE', 'INSUFFICIENT_DATA']


class EvaluateEffectiveness(BaseModel):
    model_config = ConfigDict(extra='forbid')
    expected_version: int = Field(strict=True, ge=0, le=2)
    before_hours: int = Field(default=72, strict=True, ge=1, le=720)
    after_hours: int = Field(default=72, strict=True, ge=1, le=720)


class EffectivenessRead(BaseModel):
    id: int
    maintenance_id: int
    company_id: int
    equipment_id: int
    sequence: int
    actor_user_id: int
    actor_label: str | None = None
    evaluated_at: datetime
    rules_version: str
    outcome: Outcome
    evidence_sha256: str
    evidence: dict


class EffectivenessPage(BaseModel):
    items: list[EffectivenessRead]
    page: int
    has_more: bool
