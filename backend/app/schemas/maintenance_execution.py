from datetime import datetime,timezone
from typing import Annotated,Literal,Union
from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
from app.schemas.r102_intervention import creation_text

class StartExecution(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:Literal['START']
    expected_version:int=Field(strict=True,ge=0,le=2)
    assignee_user_id:int=Field(strict=True,gt=0,le=2147483647)
    expected_assignment_version:int|None=Field(default=None,strict=True,gt=0)
    @field_validator('expected_version',mode='before')
    @classmethod
    def strict_version(cls,v):
        if type(v) is not int:raise ValueError('Integer version required')
        return v

class CompleteExecution(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:Literal['COMPLETE']
    expected_version:int=Field(strict=True,ge=0,le=2)
    completion_report:str
    action_taken:str
    outcome:Literal['RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED']
    downtime_minutes:int|None=Field(default=None,strict=True,ge=0,le=2147483647)
    cost:float|None=Field(default=None,strict=True,ge=0,allow_inf_nan=False)
    @field_validator('expected_version',mode='before')
    @classmethod
    def strict_version(cls,v):
        if type(v) is not int:raise ValueError('Integer version required')
        return v
    @field_validator('completion_report','action_taken',mode='before')
    @classmethod
    def required_text(cls,v):
        result=creation_text(v,5000,multiline=True)
        if not result:raise ValueError('Required text')
        return result

class AssignExecution(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:Literal['ASSIGN']
    expected_version:int=Field(strict=True,ge=0,le=2147483646)
    assignee_user_id:int=Field(strict=True,gt=0,le=2147483647)

class AssignmentRead(BaseModel):
    model_config=ConfigDict(extra='forbid')
    version:int
    assignee_user_id:int
    assignee_label:str|None
    actor_user_id:int
    actor_label:str|None
    assigned_at:datetime
    @field_validator('assigned_at')
    @classmethod
    def utc_time(cls,value):
        if value.utcoffset() is None:raise ValueError('Timezone required')
        return value.astimezone(timezone.utc)

ExecutionCommand=Annotated[Union[AssignExecution,StartExecution,CompleteExecution],Field(discriminator='action')]

class ExecutionEventRead(BaseModel):
    model_config=ConfigDict(extra='forbid')
    version:int
    action:Literal['START','COMPLETE']
    from_status:Literal['planned','in_progress']
    to_status:Literal['in_progress','completed']
    actor_user_id:int
    actor_label:str|None
    occurred_at:datetime
    payload:dict
    @field_validator('occurred_at')
    @classmethod
    def utc_time(cls,value):
        if value.utcoffset() is None:raise ValueError('Timezone required')
        return value.astimezone(timezone.utc)

class ExecutionRead(BaseModel):
    model_config=ConfigDict(extra='forbid')
    maintenance_id:int
    company_id:int
    equipment_id:int
    status:Literal['planned','in_progress','completed','cancelled']
    version:int
    managed:bool
    assignee_user_id:int|None
    assignee_label:str|None
    started_by_user_id:int|None
    started_at:datetime|None
    completed_by_user_id:int|None
    completed_at:datetime|None
    completion_report:str|None
    action_taken:str|None
    outcome:Literal['RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED']|None
    downtime_minutes:int|None
    cost:float|None
    events:list[ExecutionEventRead]
    assignments:list[AssignmentRead]=Field(default_factory=list)
    @field_validator('started_at','completed_at')
    @classmethod
    def utc_time(cls,value):
        if value is not None:
            if value.utcoffset() is None:raise ValueError('Timezone required')
            return value.astimezone(timezone.utc)
        return value
