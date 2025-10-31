import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

# Reutilizamos el router real de tu app
from app.interfaces.http.dependencies import api_router
from app.security.auth import hash_password

# ---- Fakes muy simples ----
class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id

class FakeCollection:
    def __init__(self):
        self.docs = []

    async def find_one(self, query: dict, projection: dict | None = None):
        for d in self.docs:
            ok = True
            for k, v in query.items():
                if d.get(k) != v:
                    ok = False
                    break
            if ok:
                # aplica proyección simple (incluir)
                if projection:
                    return {k: d.get(k) for k in d.keys() if k in projection or k == "_id"}
                return d
        return None

    async def insert_one(self, doc: dict):
        # genera _id fake
        if "_id" not in doc:
            doc["_id"] = f"id_{len(self.docs)+1}"
        self.docs.append(doc)
        return FakeInsertResult(doc["_id"])

class FakeDB:
    def __init__(self):
        self._cols = {"users": FakeCollection(), "events": FakeCollection()}

    def __getitem__(self, name: str):
        return self._cols[name]

@pytest.fixture()
def fake_db():
    db = FakeDB()
    # seed: global_admin (sin tenant)
    db._cols["users"].docs.append({
        "_id": "u1",
        "tenantId": None,
        "email": "dev@system.com",
        "passwordHash": hash_password("admin123"),
        "roles": ["global_admin"],
        "plan": "enterprise"
    })
    # seed: tenant admin
    db._cols["users"].docs.append({
        "_id": "u2",
        "tenantId": "TEN-000001",
        "email": "admin@tenant1.edu",
        "passwordHash": hash_password("admin123"),
        "roles": ["tenant_admin"],
        "plan": "pro"
    })
    return db

@pytest.fixture()
def test_app(fake_db):
    app = FastAPI()
    app.state.db = fake_db
    app.include_router(api_router)
    return app

@pytest.fixture()
def client(test_app):
    return TestClient(test_app)
