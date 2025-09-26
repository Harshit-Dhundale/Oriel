from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .database import init_db
from .routes import health, ingest, query

def create_app() -> FastAPI:
    app = FastAPI(title="Oriel API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router, prefix="/api")
    app.include_router(ingest.router, prefix="/api")
    app.include_router(query.router, prefix="/api")
    return app

app = create_app()

@app.on_event("startup")
def on_startup():
    init_db()
