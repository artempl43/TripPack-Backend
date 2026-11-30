from datetime import date

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import Integer, func, select

from ..database import Database, get_or_404
from ..models import Item, Trip
from ..schemas import NOT_FOUND, Progress, TripCopy, TripCreate, TripRead, TripUpdate

router = APIRouter(prefix="/trips", tags=["Поездки"])


def validate_dates(start_date: date, end_date: date | None) -> None:
    if end_date is not None and end_date < start_date:
        raise HTTPException(422, detail=[{
            "loc": ["body", "end_date"],
            "msg": "Дата окончания не может быть раньше даты начала",
            "type": "value_error",
        }])


@router.get("", response_model=list[TripRead], summary="Список поездок")
def list_trips(db: Database):
    return db.scalars(select(Trip).order_by(Trip.id)).all()


@router.post("", response_model=TripRead, status_code=201, summary="Создать поездку")
def create_trip(data: TripCreate, db: Database):
    validate_dates(data["start_date"], data.get("end_date"))
    trip = Trip(**data)
    db.add(trip)
    db.commit()
    return trip


@router.get("/{trip_id}", response_model=TripRead, responses=NOT_FOUND, summary="Получить поездку")
def read_trip(trip_id: int, db: Database):
    return get_or_404(db, Trip, trip_id)


@router.patch("/{trip_id}", response_model=TripRead, responses=NOT_FOUND, summary="Изменить поездку")
def update_trip(trip_id: int, data: TripUpdate, db: Database):
    """Проверяет переданные даты вместе с сохранёнными, затем применяет изменения."""
    trip = get_or_404(db, Trip, trip_id)
    validate_dates(data.get("start_date", trip.start_date), data.get("end_date", trip.end_date))
    for field, value in data.items():
        setattr(trip, field, value)
    db.commit()
    return trip


@router.delete("/{trip_id}", status_code=204, responses=NOT_FOUND, summary="Удалить поездку и её вещи")
def delete_trip(trip_id: int, db: Database):
    db.delete(get_or_404(db, Trip, trip_id))
    db.commit()
    return Response(status_code=204)


@router.post("/{trip_id}/copy", response_model=TripRead, status_code=201,
             responses=NOT_FOUND, summary="Скопировать поездку с вещами")
def copy_trip(trip_id: int, data: TripCopy, db: Database):
    """Укажите название и новую дату начала. Без даты окончания поездка будет открытой.
    Все вещи копируются со сброшенной отметкой готовности.
    """
    source = get_or_404(db, Trip, trip_id)
    validate_dates(data["start_date"], data.get("end_date"))
    trip = Trip(
        name=data["name"],
        destination=data.get("destination", source.destination),
        start_date=data["start_date"],
        end_date=data.get("end_date"),
        description=data.get("description", source.description),
    )
    trip.items = [
        Item(name=item.name, category=item.category, quantity=item.quantity, is_packed=False)
        for item in source.items
    ]
    db.add(trip)
    db.commit()
    return trip


@router.get("/{trip_id}/progress", response_model=Progress, responses=NOT_FOUND, summary="Прогресс сборов")
def read_progress(trip_id: int, db: Database):
    """Считает позиции списка независимо от количества предметов в каждой позиции."""
    get_or_404(db, Trip, trip_id)
    counts = select(func.count(Item.id), func.sum(Item.is_packed.cast(Integer)))
    total, packed = db.execute(counts.where(Item.trip_id == trip_id)).one()
    packed = packed or 0
    return Progress(
        total_items=total,
        packed_items=packed,
        unpacked_items=total - packed,
        progress_percent=round(100 * packed / total, 2) if total else 0,
    )
