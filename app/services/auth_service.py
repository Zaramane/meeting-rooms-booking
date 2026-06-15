from __future__ import annotations

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.models import Role, User
from app.repositories.repositories import UserRepository


class AuthError(Exception):
    """Ошибка аутентификации/регистрации."""


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def register(
        self, username: str, password: str, role: Role
    ) -> User:
        if await self.users.get_by_username(username):
            raise AuthError("Пользователь с таким логином уже существует")
        user = User(
            username=username,
            hashed_password=hash_password(password),
            role=role,
        )
        return await self.users.create(user)

    async def authenticate(self, username: str, password: str) -> str:
        user = await self.users.get_by_username(username)
        if not user or not verify_password(password, user.hashed_password):
            raise AuthError("Неверный логин или пароль")
        return create_access_token(subject=user.username, role=user.role.value)
