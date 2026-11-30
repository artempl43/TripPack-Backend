import re
from datetime import date
from enum import StrEnum
from typing import Annotated, NotRequired, TypedDict

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints


class Category(StrEnum):
    documents = "documents"
    clothes = "clothes"
    electronics = "electronics"
    hygiene = "hygiene"
    medicine = "medicine"
    food = "food"
    other = "other"


CATEGORY_LABELS = {
    Category.documents: "Документы",
    Category.clothes: "Одежда",
    Category.electronics: "Электроника",
    Category.hygiene: "Гигиена",
    Category.medicine: "Аптечка",
    Category.food: "Еда",
    Category.other: "Прочее",
}


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Quantity = Annotated[int, Field(gt=0, strict=True, examples=[2])]


def check_date_format(value: object) -> object:
    if isinstance(value, date):
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return value
    raise ValueError("Укажите дату в формате ГГГГ-ММ-ДД")


CalendarDate = Annotated[date, BeforeValidator(check_date_format)]
StartDate = Annotated[CalendarDate, Field(description="Дата начала поездки.", examples=["2027-05-10"])]
EndDate = Annotated[
    CalendarDate | None,
    Field(description="Дата окончания должна совпадать с датой начала или быть позже. Допускается null.",
          examples=["2027-05-15", None]),
]


class TripDatesAndName(TypedDict):
    name: Annotated[Name, Field(examples=["Весенний отпуск"])]
    start_date: StartDate
    end_date: NotRequired[EndDate]
    description: NotRequired[str | None]


class TripCreate(TripDatesAndName):
    destination: Annotated[Name, Field(examples=["Казань"])]


class TripCopy(TripDatesAndName):
    """Без переопределения место и описание берутся из исходной поездки."""

    destination: NotRequired[Name]


class TripUpdate(TypedDict, total=False):
    """Пропущенные поля сохраняются. Передайте end_date: null для открытой даты."""

    name: Name
    destination: Name
    start_date: StartDate
    end_date: EndDate
    description: str | None


class TripRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
    name: str = Field(examples=["Весенний отпуск"])
    destination: str = Field(examples=["Казань"])
    start_date: StartDate
    end_date: EndDate
    description: str | None = Field(examples=["Поездка на поезде"])


class ItemCreate(BaseModel):
    name: Name = Field(examples=["Паспорт"])
    category: Category = Field(examples=["documents"])
    quantity: Quantity = 1
    is_packed: bool = False


class ItemUpdate(TypedDict, total=False):
    name: Name
    category: Category
    quantity: Quantity
    is_packed: bool


class ItemRead(ItemCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[7])
    trip_id: int = Field(examples=[1])


class Progress(BaseModel):
    total_items: int = Field(examples=[5])
    packed_items: int = Field(examples=[3])
    unpacked_items: int = Field(examples=[2])
    progress_percent: float = Field(examples=[60.0])


class CategoryRead(BaseModel):
    code: Category
    name: str = Field(examples=["Документы"])


class ErrorMessage(BaseModel):
    detail: str = Field(examples=["Ресурс с таким идентификатором не найден"])


NOT_FOUND = {404: {"model": ErrorMessage, "description": "Ресурс не найден"}}
