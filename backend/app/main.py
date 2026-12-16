import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete

from .blockchain import BlockchainError, chain
from .config import settings
from .database import Base, SessionLocal, engine
from .models import Certificate
from .routers import auth, company, student
from .seed import seed

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
        if settings.blockchain_mode == "local":
            db.execute(delete(Certificate))
            db.commit()
    chain.start()
    yield


app = FastAPI(title="Платформа сертификатов онлайн-курсов", lifespan=lifespan)


@app.exception_handler(BlockchainError)
async def blockchain_error_handler(request: Request, exc: BlockchainError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    return {"status": "ok", "blockchain_mode": settings.blockchain_mode}


app.include_router(auth.router)
app.include_router(student.router)
app.include_router(company.router)

app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
