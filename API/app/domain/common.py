from pydantic import BaseModel

class TokenOut(BaseModel):
    access_token :str
    token_type : str = "bearer"

class VerifyEmailIn(BaseModel):
    token:str

class VerifyEmailOut(BaseModel):
    emailVerified: bool
    tenantStatus: str |None=None
