from fastapi import FastAPI
from .logging_config import setup_logging
import logging, os
from .core.lifespan import lifespan
from .interfaces.http.dependencies import api_router
from .core.config import settings
logging.getLogger("pymongo.topology").setLevel(logging.WARNING)
logging.getLogger("pymongo").setLevel(logging.WARNING)
setup_logging("DEBUG")
log = logging.getLogger("app")

app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(api_router)


@app.get("/healthz")
async def healthz():
    log.info("API iniciando ✅")
    log.info(f"MAIL_FROM={os.getenv('MAIL_FROM')}")
    k = os.getenv('SENDGRID_API_KEY') or ''
    log.info(f"SENDGRID_API_KEY={k[:6] + '******' if k else '(vacía)'}")
    return {"status":"ok"}
