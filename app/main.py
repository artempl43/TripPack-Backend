import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .database import Base, make_engine
from .routers import items, trips


class Health(BaseModel):
    status: Literal["ok"]


def create_app(database_url: str | None = None) -> FastAPI:
    engine = make_engine(database_url or os.getenv("DATABASE_URL", "sqlite:///./trippack.sqlite3"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(engine)
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="TripPack",
        version="1.0.0",
        description="REST API для планирования поездок и сборов по списку.",
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://artempl43.github.io",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
    allow_credentials=False,
)
    app.include_router(trips.router, prefix="/api/v1")
    app.include_router(items.router, prefix="/api/v1")

    @app.get("/health", response_model=Health, tags=["Сервер"], summary="Проверить работу сервера")
    def health():
        return Health(status="ok")

    return app


app = create_app()
