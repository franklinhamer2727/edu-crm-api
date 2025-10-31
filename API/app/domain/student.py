from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from datetime import datetime

class StudentIn(BaseModel):
    firstName: str
    lastName: str
    email: EmailStr
    phone: Optional[str] =None
    status: str = Field(default="active", description="active|inactive|deleted")

class StudentUpdate(BaseModel):
    firstName: Optional[str] =None
    lastName: Optional[str] =None
    email: Optional[EmailStr] =None
    phone: Optional[str] = None
    status: Optional[str] = Field(default=None, description="active|inactive|deleted")

class StudentOut(BaseModel):
    id: str =Field(alias="_id")
    tenantId: str
    firstName: str
    lastName: str
    email: EmailStr
    phone: Optional[str] =None
    status: str
    createdAt: datetime
    updatedAt: datetime

class StudentsListOut(BaseModel):
    items: list[StudentOut]
    nextCursor: Optional[str] = None
    limit: int


