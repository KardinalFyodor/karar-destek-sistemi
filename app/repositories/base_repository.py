from __future__ import annotations

from typing import Generic, List, Optional, Type, TypeVar

from sqlalchemy.orm import Session

from app.core.database import Base

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """Generic CRUD repository – tum Repository'lerin temel sinifi."""

    def __init__(self, session: Session, model: Type[T]) -> None:
        self._session = session
        self._model = model

    def get_by_id(self, record_id: int) -> Optional[T]:
        return self._session.get(self._model, record_id)

    def get_all(self) -> List[T]:
        return self._session.query(self._model).all()

    def add(self, entity: T) -> T:
        self._session.add(entity)
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def update(self, entity: T) -> T:
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def delete(self, entity: T) -> None:
        self._session.delete(entity)
        self._session.commit()

    def filter_by(self, **kwargs) -> List[T]:
        return self._session.query(self._model).filter_by(**kwargs).all()

    def count(self) -> int:
        return self._session.query(self._model).count()
