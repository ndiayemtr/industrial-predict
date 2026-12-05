from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
from app.core.platform_policy import CAPABILITIES,COMPANY_ACCESS
from app.core.professional_permission_delegation import DELEGABLE_PERMISSIONS

class EntitlementPlan(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    company_id:int=Field(gt=0,le=2147483647)
    permission:str
    can_add:bool
    can_remove:bool
    @model_validator(mode='after')
    def bounded(self):
        if self.permission not in DELEGABLE_PERMISSIONS|{COMPANY_ACCESS}:raise ValueError('UNSUPPORTED_ENTITLEMENT')
        if self.permission==COMPANY_ACCESS and (self.can_add or self.can_remove):raise ValueError('READ_ONLY_ENTITLEMENT')
        return self

class BootstrapPlan(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    email:str
    capabilities:list[str]=Field(min_length=1,max_length=4)
    entitlements:list[EntitlementPlan]=Field(min_length=1,max_length=100)
    reason:str=Field(min_length=8,max_length=500)
    @model_validator(mode='after')
    def coherent(self):
        from app.local_auth import normalize_email
        self.email=normalize_email(self.email)
        if len(set(self.capabilities))!=len(self.capabilities) or not set(self.capabilities)<=CAPABILITIES or 'directory:read' not in self.capabilities:raise ValueError('INVALID_CAPABILITIES')
        keys=[(e.company_id,e.permission) for e in self.entitlements]
        if len(set(keys))!=len(keys):raise ValueError('DUPLICATE_ENTITLEMENT')
        if any((e.company_id,COMPANY_ACCESS) not in keys for e in self.entitlements):raise ValueError('COMPANY_READ_REQUIRED')
        if self.reason!=self.reason.strip() or any(ord(c)<32 or ord(c)==127 for c in self.reason):raise ValueError('INVALID_REASON')
        return self
