from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Trip(Base):
    __tablename__ = "trips"
    __table_args__ = (
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="trip_dates"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    destination: Mapped[str]
    start_date: Mapped[date]
    end_date: Mapped[date | None]
    description: Mapped[str | None]
    items: Mapped[list["Item"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan", passive_deletes=True
    )


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (CheckConstraint("quantity > 0", name="positive_quantity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    name: Mapped[str]
    category: Mapped[str]
    quantity: Mapped[int] = mapped_column(default=1)
    is_packed: Mapped[bool] = mapped_column(default=False)
    trip: Mapped[Trip] = relationship(back_populates="items")
