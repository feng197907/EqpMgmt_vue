from backend.app.models.user import User
from backend.app.services.auth_service import verify_password
from backend.app.services.bootstrap_service import ensure_default_accounts


def test_default_accounts_are_created_and_can_log_in(client, db):
    ensure_default_accounts(db)

    admin = db.query(User).filter(User.username == "admin").one()
    normal_user = db.query(User).filter(User.username == "user").one()
    assert verify_password("admin123", admin.password)
    assert verify_password("user123", normal_user.password)
    assert admin.must_change_password is True
    assert normal_user.must_change_password is True

    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    assert response.json()["must_change_password"] is True


def test_default_account_initialization_does_not_reset_existing_password(db):
    ensure_default_accounts(db)
    admin = db.query(User).filter(User.username == "admin").one()
    admin.password = "existing-hash"
    db.commit()

    ensure_default_accounts(db)

    assert db.query(User).filter(User.username == "admin").one().password == "existing-hash"
