from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


def make_engine(database_url: str) -> Engine:
    engine = create_engine(database_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        # Reserve the SQLite writer before reading values for PATCH or copy.
        if request.method in {"POST", "PATCH", "DELETE"}:
            session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        yield session


Database = Annotated[Session, Depends(get_session)]


def get_or_404[Model: Base](session: Session, model: type[Model], resource_id: int) -> Model:
    resource = session.get(model, resource_id)
    if resource is None:
        raise HTTPException(404, "Ресурс с таким идентификатором не найден")
    return resource
