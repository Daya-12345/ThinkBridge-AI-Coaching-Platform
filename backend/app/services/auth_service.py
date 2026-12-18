"""Authentication and demo-account seeding services."""

from sqlalchemy.orm import Session

from app.core.exceptions import UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.user import UserCreate
from app.services.user_service import create_user, get_user_by_email

# Development-only demo credentials (never stored in plain text in the database).
DEMO_ACCOUNTS: tuple[dict[str, str], ...] = (
    {
        "name": "Demo Mentor",
        "email": "mentor@thinkbridge.demo",
        "password": "Mentor@123",
        "role": "mentor",
    },
    {
        "name": "Demo Learner",
        "email": "learner@thinkbridge.demo",
        "password": "Learner@123",
        "role": "learner",
    },
)


def issue_token_for_user(user: User) -> str:
    """Issue a signed JWT access token for an authenticated user."""
    return create_access_token(
        subject=user.id,
        extra_claims={"role": user.role, "email": user.email},
    )


def register_user(db: Session, payload: RegisterRequest) -> tuple[User, str]:
    """Register a new user with hashed password and return (user, access_token)."""
    user = create_user(
        db,
        UserCreate(
            name=payload.name,
            email=payload.email,
            password=payload.password,
            role=payload.role,
        ),
    )
    token = issue_token_for_user(user)
    return user, token


def authenticate_user(db: Session, payload: LoginRequest) -> tuple[User, str]:
    """Verify credentials and return (user, access_token)."""
    user = get_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password.")
    token = issue_token_for_user(user)
    return user, token


def seed_demo_accounts(db: Session) -> list[User]:
    """Idempotently seed development-only demo mentor and learner accounts."""
    created_or_existing: list[User] = []
    for account in DEMO_ACCOUNTS:
        existing = get_user_by_email(db, account["email"])
        if existing is not None:
            created_or_existing.append(existing)
            continue

        user = User(
            name=account["name"],
            email=account["email"],
            hashed_password=hash_password(account["password"]),
            role=account["role"],
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        created_or_existing.append(user)
    return created_or_existing
