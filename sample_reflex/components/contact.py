"""Contact form component."""

from __future__ import annotations

import reflex as rx

from .forms import form_header, form_stack, submit_button


def contact_form(on_submit, loading, result_signal) -> rx.Component:
    """Build the Contact form using reusable helpers.

    Args:
        on_submit: Event handler to trigger on submit (receives form_data dict).
        loading: Reactive bool indicating submitting state.
        result_signal: Reactive string to display status/result.
    """
    desc = form_header(
        "Contact form",
        [
            "Name: What we should call you.",
            "Email: A valid address so we can reply.",
            "Message: Your question or request.",
        ],
    )
    return rx.form(
        form_stack(
            desc,
            rx.input(placeholder="Name", name="contact_name", required=True),
            rx.input(placeholder="Email", type="email", name="contact_email", required=True),
            rx.text_area(placeholder="Message", name="contact_message", required=True),
            submit_button("Submit", on_submit, loading),
            rx.text(result_signal),
        ),
        on_submit=on_submit,
        reset_on_submit=False,
    )