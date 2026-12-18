"""Signup form component."""

from __future__ import annotations

import reflex as rx

from .forms import form_header, form_stack, submit_button


def signup_form(on_submit, loading, result_signal) -> rx.Component:
    """Build the Signup form component."""
    desc = form_header(
        "Create an account",
        [
            "Email: We'll use this for login and notifications.",
            "Password: At least 8 characters for security.",
        ],
    )
    return rx.form(
        form_stack(
            desc,
            rx.input(placeholder="Email", type="email", name="signup_email", required=True),
            rx.input(
                placeholder="Password",
                type="password",
                name="signup_password",
                required=True,
                min_length=8,
            ),
            submit_button("Create Account", on_submit, loading),
            rx.text(result_signal),
        ),
        on_submit=on_submit,
        reset_on_submit=False,
    )