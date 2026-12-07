from datetime import datetime, timedelta
from typing import Literal
import re
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator

MAX_COMMENT = 500
Status = Literal['PENDING', 'UNDER_REVIEW', 'ACTION_REQUIRED', 'REJECTED']
Action = Literal['TAKE_OWNERSHIP', 'CONFIRM_ACTION', 'REJECT']
TERMINAL = ('ACTION_REQUIRED', 'REJECTED')


def normalize_comment(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError('Comment must be text')
    value = value.replace('\r\n', '\n').replace('\r', '\n')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', value):
        raise ValueError('Invalid comment control character')
    value = re.sub(r'^[\s\uFEFF]+|[\s\uFEFF]+$', '', value)
    if len(value) > MAX_COMMENT:
        raise ValueError('Comment exceeds 500 characters')
    return value or None


def target(action):
    return {'TAKE_OWNERSHIP':'UNDER_REVIEW', 'CONFIRM_ACTION':'ACTION_REQUIRED', 'REJECT':'REJECTED'}[action]


def allowed_transition(previous, action):
    return previous == 'PENDING' if action == 'TAKE_OWNERSHIP' else previous in ('PENDING', 'UNDER_REVIEW')


class TrackingCommand(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    action: Action
    expected_version: int = Field(ge=0, le=2147483647)
    comment: str | None = None

    @field_validator('comment', mode='before')
    @classmethod
    def normalized(cls, value):
        return normalize_comment(value)

    @model_validator(mode='after')
    def justified(self):
        if self.action == 'REJECT' and self.comment is None:
            raise ValueError('Rejection justification required')
        if self.action == 'TAKE_OWNERSHIP' and self.comment is not None:
            raise ValueError('Ownership has no comment')
        return self


class TakeOwnership(TrackingCommand):
    # Keep the existing Python contract for the first action.
    action: Literal['TAKE_OWNERSHIP']


class TrackingEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra='forbid')
    id: int = Field(gt=0)
    recommendation_id: int = Field(gt=0)
    action: Action
    from_status: Status
    to_status: Status
    version: int = Field(ge=1, le=2)
    actor_user_id: int = Field(gt=0)
    occurred_at: datetime
    # Keep the original ownership event JSON unchanged when no comment exists.
    comment: str | None = Field(default=None, exclude_if=lambda v: v is None)

    @field_validator('occurred_at')
    @classmethod
    def utc(cls, value):
        if value.utcoffset() != timedelta(0):
            raise ValueError('UTC required')
        return value

    @model_validator(mode='after')
    def valid_event(self):
        if (not allowed_transition(self.from_status, self.action) or self.to_status != target(self.action)
                or self.version != (1 if self.from_status == 'PENDING' else 2)
                or normalize_comment(self.comment) != self.comment
                or self.action == 'REJECT' and not self.comment
                or self.action == 'TAKE_OWNERSHIP' and self.comment is not None):
            raise ValueError('Invalid tracking event')
        return self


class TrackingIdentity(BaseModel):
    """Current display information, never an historical identity snapshot."""
    model_config = ConfigDict(extra='forbid', strict=True)
    user_id: int = Field(gt=0)
    label: str = Field(min_length=1, max_length=254)

    @field_validator('label')
    @classmethod
    def normalized(cls, value):
        if value != value.strip() or not value or re.search(r'[\x00-\x1f\x7f]', value):
            raise ValueError('Invalid display identity')
        return value


class TrackingRead(BaseModel):
    model_config = ConfigDict(extra='forbid')
    recommendation_id: int = Field(gt=0)
    company_id: int = Field(gt=0)
    equipment_id: int = Field(gt=0)
    status: Status
    version: int
    owner_user_id: int | None
    taken_at: datetime | None
    events: list[TrackingEvent]
    identities: list[TrackingIdentity] = Field(default_factory=list, max_length=3, exclude_if=lambda v: not v)

    @model_validator(mode='after')
    def coherent(self):
        if self.status == 'PENDING':
            valid = self.version == 0 and self.owner_user_id is None and self.taken_at is None and not self.events
        else:
            valid = (self.version in (1, 2) and len(self.events) == self.version
                and self.owner_user_id is not None and self.owner_user_id > 0
                and self.taken_at is not None and self.taken_at.utcoffset() == timedelta(0))
            previous, stamp = 'PENDING', self.taken_at
            seen = set()
            for index, event in enumerate(self.events, 1):
                valid = valid and (event.recommendation_id == self.recommendation_id and event.version == index
                    and event.from_status == previous and event.id not in seen
                    and stamp is not None and event.occurred_at >= stamp)
                if index == 1:
                    valid = valid and event.actor_user_id == self.owner_user_id and event.occurred_at == self.taken_at
                seen.add(event.id)
                previous, stamp = event.to_status, event.occurred_at
            valid = valid and previous == self.status
        participants = {e.actor_user_id for e in self.events} | ({self.owner_user_id} if self.owner_user_id else set())
        identity_ids = [identity.user_id for identity in self.identities]
        valid = valid and len(set(identity_ids)) == len(identity_ids) and set(identity_ids) <= participants
        if not valid:
            raise ValueError('Incoherent tracking')
        return self
