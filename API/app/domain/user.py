from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
import re

TENANT_RE = re.compile(r"^TEN-\d{6}$")
class LoginIn(BaseModel):
    email : EmailStr
    password: str = Field(min_length=6)
    tenantId: Optional[str] =None


    @field_validator('tenantId')
    @classmethod
    def validate_tenant(clscls, v):
        # Permitir None (global_admin) o formato TEN-000001
        if v is None:
            return v
        if not TENANT_RE.match(v):
            raise ValueError(f"Invalid tenant ID: {v}")
        return v

