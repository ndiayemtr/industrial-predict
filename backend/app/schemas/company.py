from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CompanyBase(BaseModel):
    name: str
    code: str
    description: str | None = None


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    name: str | None = Field(default=None, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    description: str | None = None

    @field_validator('name', 'code')
    @classmethod
    def required_text(cls, value):
        if value is None or not value.strip():
            raise ValueError('A non-empty value is required')
        return value


class CompanyRead(CompanyBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
