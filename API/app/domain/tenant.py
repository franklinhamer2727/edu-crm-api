from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List
import re
import zoneinfo

SLUG_RE = re.compile(r"^[a-z0-9-]{3,30}$")
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")  # ISO-3166-1 alpha-2

def _validate_password_policy(pw: str) -> None:
    # ≥10 chars, minúscula, mayúscula, dígito, símbolo
    if len(pw) < 10:
        raise ValueError("Password must be at least 10 characters")
    if not re.search(r"[a-z]", pw): raise ValueError("Password needs lowercase")
    if not re.search(r"[A-Z]", pw): raise ValueError("Password needs uppercase")
    if not re.search(r"\d", pw):    raise ValueError("Password needs digit")
    if not re.search(r"\W", pw):    raise ValueError("Password needs symbol")

class AdminSignup(BaseModel):
    email: EmailStr
    fullName: str
    phone: Optional[str] = None
    password: str
    mfaPreference: Optional[str] = Field(default=None, description="sms|totp|none")

    @field_validator("password")
    @classmethod
    def _check_pw(cls, v: str) -> str:
        _validate_password_policy(v)
        return v

class TenantSignupIn(BaseModel):
    name: str
    legalName: Optional[str] = None
    slug: str
    country: str  # ISO-3166-1 alpha-2
    tz: str       # IANA timezone
    plan: str = "free"
    billingEmail: Optional[EmailStr] = None
    allowedDomains: Optional[List[str]] = None
    settings: Optional[dict] = None
    admin: AdminSignup

    @field_validator("slug")
    @classmethod
    def _check_slug(cls, v: str) -> str:
        if not SLUG_RE.match(v):
            raise ValueError("Invalid slug format [a-z0-9-]{3,30}")
        return v

    @field_validator("country")
    @classmethod
    def _check_country(cls, v: str) -> str:
        if not COUNTRY_RE.match(v):
            raise ValueError("Invalid ISO-3166-1 alpha-2 country code")
        return v

    @field_validator("tz")
    @classmethod
    def _check_tz(cls, v: str) -> str:
        try:
            zoneinfo.ZoneInfo(v)
        except Exception:
            raise ValueError("Invalid IANA timezone")
        return v

class TenantSignupOut(BaseModel):
    tenantId: str
    adminUserId: str
    status: str = "pending_verification"


# SOLO PARA DEV / PRUEBAS: permite devolver verifyToken y verifyLink
class TenantSignupOutDev(TenantSignupOut):
    verifyToken: str | None = None