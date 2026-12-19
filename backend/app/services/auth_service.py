from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictException,
    UnauthorizedException,
    ValidationException,
)
from app.core.security import (
    create_access_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import (
    AuthTokenResponse,
    ChangePasswordRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    UserUpdateRequest,
)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)

    def register(self, payload: UserRegisterRequest) -> AuthTokenResponse:
        if self.repo.get_by_email(payload.email):
            raise ConflictException(
                "An account with this email already exists.", error_code="EMAIL_TAKEN"
            )
        if self.repo.get_by_username(payload.username):
            raise ConflictException(
                "This username is already taken.", error_code="USERNAME_TAKEN"
            )

        hashed = hash_password(payload.password)
        try:
            user = self.repo.create(
                username=payload.username, email=payload.email, hashed_password=hashed
            )
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictException(
                "An account with this email or username already exists.",
                error_code="ACCOUNT_CONFLICT",
            ) from exc

        token, expires_in = create_access_token(subject=user.id)
        return AuthTokenResponse(
            access_token=token,
            expires_in=expires_in,
            user=UserResponse.model_validate(user),
        )

    def login(self, payload: UserLoginRequest) -> AuthTokenResponse:
        user = self.repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise UnauthorizedException(
                "Invalid email or password.", error_code="INVALID_CREDENTIALS"
            )

        # Transparently upgrade password hash if parameters were strengthened
        if needs_rehash(user.hashed_password):
            user.hashed_password = hash_password(payload.password)
            self.repo.update(user)

        token, expires_in = create_access_token(subject=user.id)
        return AuthTokenResponse(
            access_token=token,
            expires_in=expires_in,
            user=UserResponse.model_validate(user),
        )

    def update_profile(self, user: User, payload: UserUpdateRequest) -> UserResponse:
        if payload.username is not None and payload.username != user.username:
            existing = self.repo.get_by_username(payload.username)
            if existing and existing.id != user.id:
                raise ConflictException(
                    "This username is already taken.", error_code="USERNAME_TAKEN"
                )
            user.username = payload.username.strip()

        if payload.email is not None and payload.email.lower() != user.email.lower():
            existing = self.repo.get_by_email(payload.email)
            if existing and existing.id != user.id:
                raise ConflictException(
                    "An account with this email already exists.", error_code="EMAIL_TAKEN"
                )
            user.email = payload.email.lower()

        updated = self.repo.update(user)
        return UserResponse.model_validate(updated)

    def change_password(self, user: User, payload: ChangePasswordRequest) -> None:
        if not verify_password(payload.current_password, user.hashed_password):
            raise ValidationException(
                "Current password is incorrect.", error_code="INVALID_CURRENT_PASSWORD"
            )
        if payload.current_password == payload.new_password:
            raise ValidationException(
                "New password must be different from your current password.",
                error_code="SAME_PASSWORD",
            )
        user.hashed_password = hash_password(payload.new_password)
        self.repo.update(user)
