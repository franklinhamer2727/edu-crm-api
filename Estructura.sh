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


echo "Estructura creada en ./API ✅"
echo "Recuerda copiar .env.example a .env y luego:"
echo "  cd API && docker compose up -d --build"
