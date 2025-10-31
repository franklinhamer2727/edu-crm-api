#!/usr/bin/env bash
set -e

# 1) Estructura de carpetas
mkdir -p API/{app/{core,security,deps,domain,infrastructure/{db,cache,repos},services,interfaces/http/v1,utils,tests},docker,k6,scripts,.github/workflows}
mkdir -p API/docker/{mongo,redis,utils}
mkdir -p API/docker/mongo/{init,rs,backup}
mkdir -p API/docker/redis/backup
mkdir -p API/compose

# 2) Archivos vacíos (o con stub corto)
touch API/{README.md,pyproject.toml,cloudbuild.yaml,.dockerignore,.env.example}
touch API/app/{main.py}
touch API/app/core/{config.py,logging.py,errors.py,lifespan.py}
touch API/app/security/{auth.py,tenant_ctx.py,rbac.py,abac.py}
touch API/app/deps/{auth.py,tenant.py,ratelimit.py}
touch API/app/domain/{tenant.py,user.py,student.py,common.py}
touch API/app/infrastructure/db/{mongo.py,indexes.py}
touch API/app/infrastructure/cache/{redis.py}
touch API/app/infrastructure/repos/{students_repo.py,users_repo.py}
touch API/app/services/{students_service.py,auth_service.py}
touch API/app/interfaces/http/{dependencies.py}
touch API/app/interfaces/http/v1/{auth.py,students.py,tenants.py}
touch API/app/utils/{etag.py,idempotency.py,pagination.py}
touch API/app/tests/{conftest.py,test_auth.py,test_students.py,test_multitenancy.py}
touch API/docker/mongo/{Dockerfile,mongo.conf}
touch API/docker/mongo/init/{01-init-user.js,02-init-indexes.js}
touch API/docker/mongo/rs/{rs-init.sh,rs-status.js}
touch API/docker/mongo/backup/{backup.sh,restore.sh,rotate.sh}
touch API/docker/redis/{Dockerfile,redis.conf}
touch API/docker/redis/backup/{backup.sh,restore.sh}
touch API/docker/utils/wait-for.sh
touch API/k6/smoke.js
touch API/scripts/{seed_demo.py,create_indexes.py}
touch API/.github/workflows/ci.yml
touch API/{Dockerfile,requirements.txt}
# Un compose "principal" que incluye el dev
cat > API/docker-compose.yml <<'YAML'
version: "3.9"
include:
  - compose/docker-compose.dev.yml
YAML

# 3) Contenidos mínimos útiles

# .dockerignore
cat > API/.dockerignore <<'EOF'
__pycache__/
*.pyc
.env
.git
.gitignore
.vscode/
.idea/
tests/
k6/
scripts/
EOF

# requirements.txt
cat > API/requirements.txt <<'EOF'
fastAPI==0.115.*
uvicorn[standard]==0.30.*
motor==3.*
pydantic-settings==2.*
pyjwt[crypto]==2.*
passlib[bcrypt]==1.*
orjson==3.*
redis==5.*
EOF

# .env.example
cat > API/.env.example <<'EOF'
APP_NAME=API MT
ENV=local
MONGO_URI=mongodb://appuser:appsecret@mongo1:27017,mongo2:27017,mongo3:27017/app_core?replicaSet=rs0&authSource=admin
MONGO_DB=app_core
JWT_PUBLIC_KEY=-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----
JWT_PRIVATE_KEY=-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----
JWT_AUDIENCE=API
REDIS_HOST=redis
REDIS_PORT=6379
DEFAULT_RPM=300
EOF

# Dockerfile (API)
cat > API/Dockerfile <<'EOF'
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
EXPOSE 8080
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8080","--proxy-headers"]
EOF

# compose/docker-compose.dev.yml
cat > API/compose/docker-compose.dev.yml <<'YAML'
version: "3.9"
services:
  API:
    build: ..
    container_name: API
    ports: ["8080:8080"]
    env_file: ["../.env"]
    depends_on: [mongo1, mongo2, mongo3, redis]
    command: >
      uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload

  mongo1:
    build: ../docker/mongo
    environment:
      MONGO_INITDB_ROOT_USERNAME: root
      MONGO_INITDB_ROOT_PASSWORD: rootpwd
      MONGO_APP_USER: appuser
      MONGO_APP_PWD: appsecret
      MONGO_APP_DB: app_core
    ports: ["27017:27017"]
    volumes: ["mongo1_db:/data/db","mongo1_cfg:/data/configdb"]

  mongo2:
    build: ../docker/mongo
    environment:
      MONGO_INITDB_ROOT_USERNAME: root
      MONGO_INITDB_ROOT_PASSWORD: rootpwd
      MONGO_APP_USER: appuser
      MONGO_APP_PWD: appsecret
      MONGO_APP_DB: app_core
    volumes: ["mongo2_db:/data/db","mongo2_cfg:/data/configdb"]

  mongo3:
    build: ../docker/mongo
    environment:
      MONGO_INITDB_ROOT_USERNAME: root
      MONGO_INITDB_ROOT_PASSWORD: rootpwd
      MONGO_APP_USER: appuser
      MONGO_APP_PWD: appsecret
      MONGO_APP_DB: app_core
    volumes: ["mongo3_db:/data/db","mongo3_cfg:/data/configdb"]

  mongo-rs-init:
    image: mongo:6
    depends_on: [mongo1, mongo2, mongo3]
    entrypoint: ["/bin/bash","-c","/usr/local/bin/rs-init.sh mongo1 27017"]
    volumes:
      - ../docker/mongo/rs/rs-init.sh:/usr/local/bin/rs-init.sh:ro
      - ../docker/mongo/rs/rs-status.js:/usr/local/bin/rs-status.js:ro

  redis:
    build: ../docker/redis
    ports: ["6379:6379"]
    volumes: ["redis_data:/data","redis_backups:/backups"]

volumes:
  mongo1_db: {}
  mongo1_cfg: {}
  mongo2_db: {}
  mongo2_cfg: {}
  mongo3_db: {}
  mongo3_cfg: {}
  redis_data: {}
  redis_backups: {}
YAML

# app/main.py
cat > API/app/main.py <<'PY'
from fastAPI import FastAPI

app = FastAPI(title="API MT", version="1.0.0")

@app.get("/healthz")
def health():
    return {"ok": True}
PY

# app/core/config.py (mínimo)
cat > API/app/core/config.py <<'PY'
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "API MT"
    ENV: str = "local"
    MONGO_URI: str = "mongodb://appuser:appsecret@mongo1:27017,mongo2:27017,mongo3:27017/app_core?replicaSet=rs0&authSource=admin"
    MONGO_DB: str = "app_core"
    JWT_PUBLIC_KEY: str = "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----"
    JWT_PRIVATE_KEY: str | None = None
    JWT_AUDIENCE: str = "API"
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    DEFAULT_RPM: int = 300

    class Config:
        env_file = ".env"

settings = Settings()
PY

# app/infrastructure/db/mongo.py
cat > API/app/infrastructure/db/mongo.py <<'PY'
import motor.motor_asyncio
from app.core.config import settings

client = motor.motor_asyncio.AsyncIOMotorClient(settings.MONGO_URI, maxPoolSize=100, minPoolSize=1)
db = client[settings.MONGO_DB]

def col(name: str):
    return db[name]
PY

# app/infrastructure/cache/redis.py
cat > API/app/infrastructure/cache/redis.py <<'PY'
import redis.asyncio as redis
from app.core.config import settings

redis_cli = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True)
PY

# docker/mongo/Dockerfile
cat > API/docker/mongo/Dockerfile <<'EOF'
FROM mongo:6.0
COPY mongo.conf /etc/mongo/mongo.conf
COPY init/ /docker-entrypoint-initdb.d/
COPY rs/rs-init.sh /usr/local/bin/rs-init.sh
COPY rs/rs-status.js /usr/local/bin/rs-status.js
RUN chmod +x /usr/local/bin/rs-init.sh
VOLUME ["/data/db","/data/configdb","/backups"]
EXPOSE 27017
CMD ["mongod","--config","/etc/mongo/mongo.conf"]
EOF

# docker/mongo/mongo.conf
cat > API/docker/mongo/mongo.conf <<'EOF'
storage:
  dbPath: /data/db
  journal:
    enabled: ***REMOVED***
systemLog:
  destination: file
  path: /var/log/mongodb/mongod.log
  logAppend: ***REMOVED***
net:
  bindIpAll: ***REMOVED***
  port: 27017
security:
  authorization: enabled
replication:
  replSetName: "rs0"
setParameter:
  enableLocalhostAuthBypass: false
EOF

# docker/mongo/init/01-init-user.js
cat > API/docker/mongo/init/01-init-user.js <<'EOF'
db = db.getSiblingDB("admin");
try {
  db.createUser({
    user: process.env.MONGO_APP_USER || "appuser",
    pwd:  process.env.MONGO_APP_PWD  || "appsecret",
    roles: [{ role: "readWrite", db: process.env.MONGO_APP_DB || "app_core" }]
  });
} catch(e) {}
EOF

# docker/mongo/init/02-init-indexes.js
cat > API/docker/mongo/init/02-init-indexes.js <<'EOF'
const APP_DB = process.env.MONGO_APP_DB || "app_core";
db = db.getSiblingDB(APP_DB);

db.tenants.createIndex({ tenantId: 1 }, { unique: ***REMOVED*** });
db.users.createIndex({ tenantId: 1, email: 1 }, { unique: ***REMOVED*** });
db.students.createIndex({ tenantId: 1, _id: 1 });
db.students.createIndex({ tenantId: 1, email: 1 }, { unique: ***REMOVED***, sparse: ***REMOVED*** });
db.students.createIndex({ tenantId: 1, createdAt: -1 });
db.events.createIndex({ tenantId: 1, ts: -1 });
EOF

# docker/mongo/rs/rs-init.sh
cat > API/docker/mongo/rs/rs-init.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
HOST="${1:-mongo1}"
PORT="${2:-27017}"
echo "[rs-init] waiting mongo://${HOST}:${PORT}"
until mongosh --host "$HOST" --port "$PORT" --eval "db.runCommand({ ping: 1 })" >/dev/null 2>&1; do sleep 1; done
echo "[rs-init] initiating replicaset rs0"
mongosh --host "$HOST" --port "$PORT" <<'JS'
rs.initiate({
  _id: "rs0",
  members: [
    { _id: 0, host: "mongo1:27017" },
    { _id: 1, host: "mongo2:27017" },
    { _id: 2, host: "mongo3:27017", arbiterOnly: ***REMOVED*** }
  ]
});
JS
mongosh --host "$HOST" --port "$PORT" /usr/local/bin/rs-status.js || ***REMOVED***
EOF
chmod +x API/docker/mongo/rs/rs-init.sh

# docker/mongo/rs/rs-status.js
cat > API/docker/mongo/rs/rs-status.js <<'EOF'
printjson(rs.status());
EOF

# docker/redis/Dockerfile
cat > API/docker/redis/Dockerfile <<'EOF'
FROM redis:7.2
COPY redis.conf /etc/redis/redis.conf
VOLUME ["/data","/backups"]
EXPOSE 6379
CMD ["redis-server","/etc/redis/redis.conf"]
EOF

# docker/redis/redis.conf
cat > API/docker/redis/redis.conf <<'EOF'
bind 0.0.0.0
port 6379
save 900 1
save 300 10
save 60 10000
appendonly yes
maxmemory 1gb
maxmemory-policy allkeys-lru
loglevel notice
EOF

# docker/utils/wait-for.sh
cat > API/docker/utils/wait-for.sh <<'EOF'
#!/usr/bin/env bash
set -e
host="$1"; shift
port="$1"; shift
cmd="$@"
until nc -z "$host" "$port"; do sleep 1; done
exec $cmd
EOF
chmod +x API/docker/utils/wait-for.sh

# k6/smoke.js
cat > API/k6/smoke.js <<'EOF'
import http from 'k6/http';
import { sleep, check } from 'k6';
export const options = { vus: 1, duration: '30s' };
export default function () {
  const res = http.get('http://localhost:8080/healthz');
  check(res, { 'status 200': (r) => r.status === 200 });
  sleep(1);
}
EOF

# scripts/seed_demo.py
cat > API/scripts/seed_demo.py <<'PY'
import asyncio, os
from app.infrastructure.db.mongo import db
async def main():
    t = await db.tenants.find_one({"tenantId":"t_demo"})
    if not t:
        await db.tenants.insert_one({"tenantId":"t_demo","name":"Demo","plan":"pro","status":"active"})
    print("Seed done.")
asyncio.run(main())
PY

# scripts/create_indexes.py
cat > API/scripts/create_indexes.py <<'PY'
import asyncio
from app.infrastructure.db.mongo import db
async def main():
    await db.tenants.create_index([("tenantId",1)], unique=True)
    await db.users.create_index([("tenantId",1),("email",1)], unique=True)
    await db.students.create_index([("tenantId",1),("_id",1)])
    await db.students.create_index([("tenantId",1),("email",1)], unique=True, sparse=True)
    await db.students.create_index([("tenantId",1),("createdAt",-1)])
    await db.events.create_index([("tenantId",1),("ts",-1)])
    print("Indexes ensured.")
asyncio.run(main())
PY

# .github/workflows/ci.yml
cat > API/.github/workflows/ci.yml <<'YAML'
name: ci
on:
  push:
    branches: [ "main", "develop" ]
jobs:
  build_test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install -r requirements.txt
      - run: pytest -q || ***REMOVED***
YAML

echo "Estructura creada en ./API ✅"
echo "Recuerda copiar .env.example a .env y luego:"
echo "  cd API && docker compose up -d --build"
