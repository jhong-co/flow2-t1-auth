"""NiceGUI authentication front-end."""

from __future__ import annotations

import os
import re
import secrets
import logging

from dotenv import load_dotenv

load_dotenv()

from nicegui import app, ui  # noqa: E402

from frontend.api_client import ApiResponse, request  # noqa: E402


EMAIL_MAX_LENGTH = 254
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
logger = logging.getLogger(__name__)


def validate_email(value: str | None) -> str | None:
    value = (value or "").strip()
    if not value:
        return "Email is required"
    if len(value) > EMAIL_MAX_LENGTH or not EMAIL_PATTERN.fullmatch(value):
        return "Enter a valid email address"
    return None


def validate_password(value: str | None) -> str | None:
    value = value or ""
    if not value:
        return "Password is required"
    if not PASSWORD_MIN_LENGTH <= len(value) <= PASSWORD_MAX_LENGTH:
        return "Password must be 8-128 characters"
    if not re.search(r"[A-Za-z]", value):
        return "Password must contain a letter"
    if not re.search(r"\d", value):
        return "Password must contain a number"
    return None


def _field_error_text(errors: dict, name: str) -> str:
    value = errors.get(name, "")
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return str(value) if value else ""


def _show_response_error(response: ApiResponse, form_error, email_error, password_error) -> None:
    email_error.text = _field_error_text(response.field_errors, "email") if response.status == 400 else ""
    password_error.text = _field_error_text(response.field_errors, "password") if response.status == 400 else ""
    if response.status != 400 or not (email_error.text or password_error.text):
        form_error.text = response.message
    else:
        form_error.text = ""


def _auth_page(register: bool) -> None:
    title = "Create account" if register else "Sign in"
    with ui.column().classes("w-full max-w-md mx-auto p-6"):
        ui.label(title).classes("text-2xl")
        form_error = ui.label().classes("text-negative")
        email = ui.input("Email").props("type=email").mark("email")
        password = ui.input("Password", password=True, password_toggle_button=True).mark("password")
        if register:
            email.validation = validate_email
            password.validation = validate_password
        else:
            email.validation = lambda value: None if (value or "").strip() else "Email is required"
            password.validation = lambda value: None if value else "Password is required"
        email_error = ui.label().classes("text-negative")
        password_error = ui.label().classes("text-negative")
        submit = ui.button("Register" if register else "Login").mark("submit")
        spinner = ui.spinner(size="sm")
        spinner.set_visibility(False)
        ui.link(
            "Already have an account? Sign in" if register else "Need an account? Register",
            "/login" if register else "/register",
        )

        busy = False

        async def submit_form() -> None:
            nonlocal busy
            if busy:
                return
            busy = True
            submit.disable()
            spinner.set_visibility(True)
            form_error.text = email_error.text = password_error.text = ""
            try:
                email_valid = email.validate()
                password_valid = password.validate()
                valid = email_valid and password_valid
                if not valid:
                    return
                payload = {"email": email.value.strip(), "password": password.value}
                response = await request("POST", "/register" if register else "/login", json=payload)
                if not response.ok:
                    _show_response_error(response, form_error, email_error, password_error)
                    return
                if register:
                    ui.notify("Account created - please sign in")
                    ui.navigate.to("/login")
                else:
                    token = response.data.get("access_token") or response.data.get("token")
                    if not isinstance(token, str) or not token:
                        form_error.text = "The server returned an invalid login response."
                        return
                    app.storage.user["token"] = token
                    app.storage.user["email"] = email.value.strip()
                    ui.navigate.to("/home")
            except Exception:
                logger.exception("Unexpected authentication form error")
                form_error.text = "Something went wrong. Please try again."
            finally:
                busy = False
                submit.enable()
                spinner.set_visibility(False)

        submit.on_click(submit_form)
        password.on("keydown.enter", submit_form)


@ui.page("/")
def index() -> None:
    ui.navigate.to("/home" if app.storage.user.get("token") else "/login")


@ui.page("/register")
def register() -> None:
    _auth_page(register=True)


@ui.page("/login")
def login() -> None:
    _auth_page(register=False)


@ui.page("/home")
async def home() -> None:
    token = app.storage.user.get("token")
    if not token:
        app.storage.user.clear()
        ui.navigate.to("/login")
        return
    response = await request("GET", "/me", token=token)
    if response.status == 401 or not response.ok:
        app.storage.user.clear()
        ui.navigate.to("/login")
        return
    email = app.storage.user.get("email") or response.data.get("email", "")
    with ui.column().classes("w-full max-w-md mx-auto p-6"):
        ui.label(f"Signed in as {email}")

        def logout() -> None:
            app.storage.user.clear()
            ui.navigate.to("/login")

        ui.button("Logout", on_click=logout)


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        port=8080,
        reload=False,
        show=False,
        storage_secret=os.getenv("FRONTEND_STORAGE_SECRET") or secrets.token_urlsafe(32),
    )
