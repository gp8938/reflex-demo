"""Feedback form component."""

from __future__ import annotations

import reflex as rx

from .forms import form_header, form_stack, submit_button


def feedback_form(on_submit, loading, result_signal) -> rx.Component:
    """Build the Feedback form component."""
    desc = form_header(
        "Feedback",
        [
            "Rating: 1 (poor) to 10 (excellent).",
            "Comments: Optional details to help us improve.",
        ],
    )
    return rx.form(
        form_stack(
            desc,
            rx.slider(default_value=5, min=1, max=10, step=1, name="feedback_rating"),
            rx.text_area(placeholder="Comments", name="feedback_comments"),
            submit_button("Send Feedback", on_submit, loading),
            rx.text(result_signal),
        ),
        on_submit=on_submit,
        reset_on_submit=False,
    )