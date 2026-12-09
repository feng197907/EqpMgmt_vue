"""Initialize the documented first-login accounts for a new database."""

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from backend.app.models.user import User

_bootstrap_password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_DEFAULT_ACCOUNTS = (
    ("admin", "admin123", "admin"),
    ("user", "user123", "equipment_engineer"),
)


def ensure_default_accounts(db: Session) -> None:
    """Create missing documented accounts without changing existing users."""
    for username, password, role in _DEFAULT_ACCOUNTS:
        exists = db.query(User.id).filter(User.username == username).first()
        if exists:
            continue

        db.add(
            User(
                username=username,
                password=_bootstrap_password_context.hash(password),
                role=role,
                status="active",
                must_change_password=True,
            )
        )

    db.commit()
