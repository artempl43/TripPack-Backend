from typing import Annotated

from fastapi import APIRouter, Query, Response
from sqlalchemy import select

from ..database import Database, get_or_404
from ..models import Item, Trip
from ..schemas import (
    CATEGORY_LABELS, NOT_FOUND, Category, CategoryRead, ItemCreate, ItemRead, ItemUpdate,
)

router = APIRouter(tags=["Вещи"])


@router.get("/categories", response_model=list[CategoryRead], summary="Допустимые категории вещей")
def list_categories():
    return [CategoryRead(code=code, name=name) for code, name in CATEGORY_LABELS.items()]


@router.get("/trips/{trip_id}/items", response_model=list[ItemRead],
            responses=NOT_FOUND, summary="Список вещей поездки")
def list_items(
    trip_id: int,
    db: Database,
    category: Annotated[Category | None, Query(description="Код категории")] = None,
    is_packed: Annotated[bool | None, Query(description="Только собранные или несобранные вещи")] = None,
):
    get_or_404(db, Trip, trip_id)
    query = select(Item).where(Item.trip_id == trip_id)
    if category is not None:
        query = query.where(Item.category == category)
    if is_packed is not None:
        query = query.where(Item.is_packed == is_packed)
    return db.scalars(query.order_by(Item.id)).all()


@router.post("/trips/{trip_id}/items", response_model=ItemRead, status_code=201,
             responses=NOT_FOUND, summary="Добавить вещь")
def create_item(trip_id: int, data: ItemCreate, db: Database):
    get_or_404(db, Trip, trip_id)
    item = Item(trip_id=trip_id, **data.model_dump())
    db.add(item)
    db.commit()
    return item


@router.patch("/items/{item_id}", response_model=ItemRead, responses=NOT_FOUND, summary="Изменить вещь")
def update_item(item_id: int, data: ItemUpdate, db: Database):
    """Передайте is_packed для изменения отметки о готовности."""
    item = get_or_404(db, Item, item_id)
    for field, value in data.items():
        setattr(item, field, value)
    db.commit()
    return item


@router.delete("/items/{item_id}", status_code=204, responses=NOT_FOUND, summary="Удалить вещь")
def delete_item(item_id: int, db: Database):
    db.delete(get_or_404(db, Item, item_id))
    db.commit()
    return Response(status_code=204)
