"""R102 v1: advisory checks derived from a trusted, non-persisted P101 result."""
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RecommendedAction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str
    justification: str


class MaintenanceRecommendation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    rule_id: Literal['R102-THERMAL-P101'] = 'R102-THERMAL-P101'
    rule_version: Literal['1.0.0'] = '1.0.0'
    status: Literal['RECOMMENDED', 'NO_ANOMALY', 'UNAVAILABLE']
    reason: str
    title: str
    explanation: str
    priority: None = None
    actions: list[RecommendedAction]
    limits: list[str]
    # Exact P101 identifiers/statistics/hashes and server-verified provenance.
    evidence: dict
    provenance: dict
