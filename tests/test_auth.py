import logging

import jwt
import pytest
from sqlmodel import Session, select

from backend.models import User
from backend.security import hash_password, verify_password


TEST_JWT_SECRET = "test-jwt-secret-for-auth-tests"


# Scenario 1: Given a valid new email + password, when register is called, then the user is created and the hash differs from plaintext.
def test_s1_register_returns_safe_user_and_stores_argon2id_hash(client, session: Session):
    response = client.post(
        "/register",
        json={"email": "ana@example.com", "password": "Secret123"},
    )

    assert response.status_code == 201
    assert set(response.json()) == {"id", "email", "createdAt"}

    user = session.exec(select(User)).one()
    assert user.password_hash != "Secret123"
    assert user.password_hash.startswith("$argon2id$")


# Scenario 2: Given an already-registered email, when register is called, then the response is 409 and no duplicate is created.
def test_s2_duplicate_register_returns_409_without_duplicate(client, session: Session, registered_user):
    response = client.post(
        "/register",
        json={"email": registered_user["email"], "password": "Another123"},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Email already in use"}
    assert len(session.exec(select(User)).all()) == 1


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"email": "not-an-email", "password": "Secret123"}, "email"),
        ({"email": "ana@example.com", "password": "Short1"}, "password"),
        ({"email": "ana@example.com", "password": "abcdefgh"}, "password"),
        ({"email": "ana@example.com", "password": "12345678"}, "password"),
    ],
)
# Scenario 3: Given an invalid email or short password, when register is called, then the response is 400 with field errors.
def test_s3_invalid_registration_returns_400_with_offending_field(payload, field, client):
    response = client.post("/register", json=payload)

    assert response.status_code == 400
    assert field in response.json()["errors"]
    assert response.status_code != 422


# Scenario 4: Given a registered user + correct password, when login is called, then a token/session with expiry is returned.
def test_s4_login_returns_token_with_expected_expiry(client, registered_user):
    response = client.post(
        "/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["expiresIn"] == 3600
    assert set(body["user"]) == {"id", "email"}
    claims = jwt.decode(body["token"], TEST_JWT_SECRET, algorithms=["HS256"])
    assert claims["sub"] == registered_user["id"]
    assert claims["exp"] - claims["iat"] == 3600


# Scenario 5: Given a registered user + wrong password, when login is called, then the response is 401 with a generic message.
def test_s5_wrong_password_and_unknown_email_have_identical_401_bodies(client, registered_user):
    wrong_password = client.post(
        "/login",
        json={"email": registered_user["email"], "password": "Wrong123"},
    )
    unknown_email = client.post(
        "/login",
        json={"email": "unknown@example.com", "password": "Wrong123"},
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == {"detail": "Invalid email or password"}
    assert unknown_email.json() == {"detail": "Invalid email or password"}
    assert wrong_password.json() == unknown_email.json()


# Scenario 6: Given a stored hash + correct password, when verify is called, then verification returns true.
def test_s6_password_hash_round_trip_verifies_correct_and_rejects_wrong_password():
    password_hash = hash_password("Secret123")

    assert verify_password("Secret123", password_hash) is True
    assert verify_password("Wrong123", password_hash) is False


def test_uppercase_whitespace_email_is_duplicate_but_login_normalizes(client, registered_user):
    duplicate = client.post(
        "/register",
        json={"email": " ANA@Example.COM ", "password": "Another123"},
    )
    login = client.post(
        "/login",
        json={"email": " ANA@Example.COM ", "password": registered_user["password"]},
    )

    assert duplicate.status_code == 409
    assert login.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [{"email": "", "password": ""}, {}, {"email": "ana@example.com"}, {"password": "Secret123"}],
)
def test_empty_or_missing_fields_return_400_with_errors(client, payload):
    response = client.post("/register", json=payload)

    assert response.status_code == 400
    assert response.json()["errors"]


def test_oversized_email_and_password_return_400_with_both_field_errors(client):
    response = client.post(
        "/register",
        json={"email": "a" * 300, "password": "a" * 5000},
    )

    assert response.status_code == 400
    assert {"email", "password"}.issubset(response.json()["errors"])


def test_login_before_registration_returns_401(client):
    response = client.post(
        "/login",
        json={"email": "not-registered@example.com", "password": "Secret123"},
    )

    assert response.status_code == 401


def test_two_hashes_of_same_password_use_different_salts():
    first_hash = hash_password("Secret123")
    second_hash = hash_password("Secret123")

    assert first_hash != second_hash


def test_me_without_token_returns_401(client):
    response = client.get("/me")

    assert response.status_code == 401


def test_me_with_invalid_token_returns_401(client):
    response = client.get("/me", headers={"Authorization": "Bearer invalid-token"})

    assert response.status_code == 401


def test_me_with_valid_token_returns_safe_user(client, registered_user):
    login = client.post(
        "/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )
    token = login.json()["token"]

    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == registered_user["id"]
    assert "password_hash" not in body
    assert "passwordHash" not in body


def test_fifth_failed_login_is_allowed_but_sixth_and_correct_password_are_locked(client, registered_user):
    for _ in range(5):
        response = client.post(
            "/login",
            json={"email": registered_user["email"], "password": "Wrong123"},
        )
        assert response.status_code == 401

    sixth_failure = client.post(
        "/login",
        json={"email": registered_user["email"], "password": "Wrong123"},
    )
    correct_password = client.post(
        "/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )

    assert sixth_failure.status_code == 429
    assert correct_password.status_code == 429


def test_authentication_does_not_log_password_or_token(client, registered_user, caplog):
    caplog.set_level(logging.DEBUG)
    password = registered_user["password"]

    with caplog.at_level(logging.DEBUG):
        login = client.post(
            "/login",
            json={"email": registered_user["email"], "password": password},
        )
        token = login.json()["token"]
        client.post(
            "/login",
            json={"email": registered_user["email"], "password": "Wrong123"},
        )

    assert password not in caplog.text
    assert token not in caplog.text
