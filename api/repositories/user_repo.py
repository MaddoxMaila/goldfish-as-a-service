from __future__ import annotations
from abc import ABC, abstractmethod
from uuid import UUID

from api.domain.user import User


class AbstractUserRepository(ABC):
    @abstractmethod
    async def get(self, id: UUID) -> User | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def save(self, user: User) -> User: ...

    @abstractmethod
    async def list_all(self, offset: int = 0, limit: int = 50) -> list[User]: ...


class InMemoryUserRepository(AbstractUserRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, User] = {}

    async def get(self, id: UUID) -> User | None:
        return self._store.get(id)

    async def get_by_email(self, email: str) -> User | None:
        return next((u for u in self._store.values() if u.email == email), None)

    async def save(self, user: User) -> User:
        self._store[user.id] = user
        return user

    async def list_all(self, offset: int = 0, limit: int = 50) -> list[User]:
        return list(self._store.values())[offset : offset + limit]
