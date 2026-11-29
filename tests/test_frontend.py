from __future__ import annotations

import httpx
import pytest

from frontend import api_client


@pytest.fixture
def wired_api(backend_app):
    api_client.set_transport(httpx.ASGITransport(app=backend_app))
    try:
        yield
    finally:
        api_client.set_transport(None)


async def _register(user, email: str, password: str = "Secret123") -> None:
    await user.open("/register")
    await user.should_see("Create account")
    user.find(marker="email").type(email)
    user.find(marker="password").type(password)
    user.find(marker="submit").click()


async def _login(user, email: str, password: str) -> None:
    await user.open("/login")
    await user.should_see("Sign in")
    user.find(marker="email").type(email)
    user.find(marker="password").type(password)
    user.find(marker="submit").click()


async def test_s1_register_then_login_reaches_home(user, wired_api):
    email = "new-user@example.com"
    await _register(user, email)
    await user.should_see("Account created - please sign in")
    await user.should_see("Sign in")

    user.find(marker="email").type(email)
    user.find(marker="password").type("Secret123")
    user.find(marker="submit").click()
    await user.should_see(f"Signed in as {email}")


async def test_s2_wrong_credentials_show_generic_error(user, wired_api, registered_user):
    await _login(user, registered_user["email"], "Wrong123")
    await user.should_see("Invalid email or password")
    await user.should_not_see("Signed in as")


async def test_s3_duplicate_registration_shows_conflict(user, wired_api, registered_user):
    await _register(user, registered_user["email"])
    await user.should_see("Email already in use")


async def test_s4_registration_validation_updates_while_typing(user, wired_api):
    await user.open("/register")
    await user.should_see("Create account")
    email = user.find(marker="email")
    password = user.find(marker="password")

    email.type("not-an-email")
    await user.should_see("Enter a valid email address")
    password.type("short")
    await user.should_see("Password must be 8-128 characters")

    email.clear()
    email.type("valid@example.com")
    password.clear()
    password.type("Valid123")
    await user.should_not_see("Enter a valid email address")
    await user.should_not_see("Password must be 8-128 characters")


async def test_s5_home_without_token_redirects_to_login(user, wired_api):
    await user.open("/home")
    await user.should_see("Sign in")


async def test_s6_auth_links_switch_views(user, wired_api):
    await user.open("/register")
    await user.should_see("Create account")
    await user.should_see("Already have an account? Sign in")

    await user.open("/login")
    await user.should_see("Sign in")
    await user.should_see("Need an account? Register")

    await user.open("/register")
    await user.should_see("Create account")
    await user.should_see("Already have an account? Sign in")
