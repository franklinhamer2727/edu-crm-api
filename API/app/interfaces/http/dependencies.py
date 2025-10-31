from fastapi import APIRouter
from .v1 import auth as v1_auth
from .v1 import students as v1_students
from .v1 import tenants as v1_tenants

api_router = APIRouter()
api_router.include_router(v1_auth.router)
api_router.include_router(v1_students.router)
api_router.include_router(v1_tenants.router)