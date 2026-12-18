import asyncio
import types

import sample_reflex.sample_reflex as app_module
from sample_reflex.components.forms import form_header, form_stack, submit_button
from sample_reflex.data import get_users_df
from sample_reflex.navigation import NAV_ITEMS
from sample_reflex.sample_reflex import State


def _field_names():
    # Reflex State metaclass stores fields in get_fields() (pydantic-like).
    get_fields = getattr(State, "get_fields", None)
    if callable(get_fields):
        return set(get_fields().keys())
    return set(getattr(State, "__annotations__", {}).keys())


def test_state_has_expected_fields_and_defaults():
    fields = _field_names()
    expected = {
        "current_view",
        "last_result",
        "contact_result",
        "feedback_result",
        "signup_result",
        "submitting_contact",
        "submitting_feedback",
        "submitting_signup",
        "contact_name",
        "contact_email",
        "contact_message",
        "feedback_rating",
        "feedback_comments",
        "signup_email",
        "signup_password",
    }
    assert expected.issubset(fields)

    # Defaults as defined in source (read from field defaults)
    get_fields = State.get_fields()
    assert get_fields["current_view"].default == "home"
    assert get_fields["last_result"].default == ""
    assert get_fields["contact_result"].default == ""
    assert get_fields["feedback_result"].default == ""
    assert get_fields["signup_result"].default == ""
    assert get_fields["submitting_contact"].default is False
    assert get_fields["submitting_feedback"].default is False
    assert get_fields["submitting_signup"].default is False
    assert get_fields["contact_name"].default == ""
    assert get_fields["contact_email"].default == ""
    assert get_fields["contact_message"].default == ""
    assert get_fields["feedback_rating"].default == 5
    assert get_fields["feedback_comments"].default == ""
    assert get_fields["signup_email"].default == ""
    assert get_fields["signup_password"].default == ""


def _make_state():
    """Create a lightweight state-like object for handler tests."""
    return types.SimpleNamespace(
        current_view="home",
        last_result="",
        contact_result="",
        feedback_result="",
        signup_result="",
        submitting_contact=False,
        submitting_feedback=False,
        submitting_signup=False,
        contact_name="",
        contact_email="",
        contact_message="",
        feedback_rating=5,
        feedback_comments="",
        signup_email="",
        signup_password="",
    )


def _get_handler_fn(name: str):
    """Return the underlying callable for a State handler/event."""
    handler = getattr(State, name)
    fn = getattr(handler, "fn", None)
    if fn is not None:
        return fn
    wrapped = getattr(handler, "__wrapped__", None)
    if wrapped is not None:
        return wrapped
    return handler


async def _consume(async_gen):
    async for _ in async_gen:
        pass


async def _fast_sleep(_seconds=0):
    return None


async def _fast_wait_for(awaitable, timeout=None):
    return await awaitable


def _run_async_handler(state, name: str, form_data: dict = None):
    handler = _get_handler_fn(name)
    # Patch sleeps to keep tests fast and deterministic.
    original_sleep = asyncio.sleep
    original_wait_for = asyncio.wait_for
    asyncio.sleep = _fast_sleep  # type: ignore[assignment]
    asyncio.wait_for = _fast_wait_for  # type: ignore[assignment]
    try:
        if form_data is not None:
            asyncio.run(_consume(handler(state, form_data)))
        else:
            asyncio.run(_consume(handler(state)))
    finally:
        asyncio.sleep = original_sleep  # type: ignore[assignment]
        asyncio.wait_for = original_wait_for  # type: ignore[assignment]


def test_submit_contact_sets_result_message():
    state = _make_state()
    form_data = {
        "contact_name": "John Doe",
        "contact_email": "john@example.com",
        "contact_message": "Hello, this is a test message.",
    }
    _run_async_handler(state, "submit_contact", form_data)
    assert state.contact_result == "Contact form submitted. Thank you, John Doe!"
    assert state.last_result == "Contact form submitted. Thank you, John Doe!"
    assert state.submitting_contact is False
    # Form should be cleared on success
    assert state.contact_name == ""
    assert state.contact_email == ""
    assert state.contact_message == ""


def test_submit_contact_validation_errors():
    state = _make_state()
    # Missing required fields
    form_data = {"contact_name": "", "contact_email": "", "contact_message": ""}
    _run_async_handler(state, "submit_contact", form_data)
    assert "Validation error" in state.contact_result
    assert "Name is required" in state.contact_result
    assert "Email is required" in state.contact_result
    assert "Message is required" in state.contact_result
    assert state.submitting_contact is False

    # Invalid email
    state = _make_state()
    form_data = {"contact_name": "John", "contact_email": "invalid", "contact_message": "Test"}
    _run_async_handler(state, "submit_contact", form_data)
    assert "Validation error" in state.contact_result
    assert "Invalid email format" in state.contact_result


def test_submit_feedback_sets_result_message():
    state = _make_state()
    form_data = {"feedback_rating": "8", "feedback_comments": "Great service!"}
    _run_async_handler(state, "submit_feedback", form_data)
    assert state.feedback_result == "Feedback received (rating: 8). Thank you!"
    assert state.last_result == "Feedback received (rating: 8). Thank you!"
    assert state.submitting_feedback is False
    # Form should be cleared on success
    assert state.feedback_rating == 5
    assert state.feedback_comments == ""


def test_submit_feedback_validation_errors():
    state = _make_state()
    # Rating out of range
    form_data = {"feedback_rating": "15", "feedback_comments": ""}
    _run_async_handler(state, "submit_feedback", form_data)
    assert "Validation error" in state.feedback_result
    assert "Rating must be between 1 and 10" in state.feedback_result
    assert state.submitting_feedback is False


def test_submit_signup_sets_result_message():
    state = _make_state()
    form_data = {"signup_email": "newuser@example.com", "signup_password": "securepass123"}
    _run_async_handler(state, "submit_signup", form_data)
    assert state.signup_result == "Account created successfully for newuser@example.com."
    assert state.last_result == "Account created successfully for newuser@example.com."
    assert state.submitting_signup is False
    # Form should be cleared on success
    assert state.signup_email == ""
    assert state.signup_password == ""


def test_submit_signup_validation_errors():
    state = _make_state()
    # Missing required fields
    form_data = {"signup_email": "", "signup_password": ""}
    _run_async_handler(state, "submit_signup", form_data)
    assert "Validation error" in state.signup_result
    assert "Email is required" in state.signup_result
    assert "Password is required" in state.signup_result
    assert state.submitting_signup is False

    # Invalid email
    state = _make_state()
    form_data = {"signup_email": "invalid", "signup_password": "securepass123"}
    _run_async_handler(state, "submit_signup", form_data)
    assert "Validation error" in state.signup_result
    assert "Invalid email format" in state.signup_result

    # Password too short
    state = _make_state()
    form_data = {"signup_email": "user@example.com", "signup_password": "short"}
    _run_async_handler(state, "submit_signup", form_data)
    assert "Validation error" in state.signup_result
    assert "Password must be at least 8 characters" in state.signup_result


def test_view_switch_handlers():
    state = _make_state()
    # view_* methods may be wrapped as EventHandlers by Reflex; call underlying fn.
    _get_handler_fn("view_contact")(state)
    assert state.current_view == "contact"
    _get_handler_fn("view_feedback")(state)
    assert state.current_view == "feedback"
    _get_handler_fn("view_signup")(state)
    assert state.current_view == "signup"
    _get_handler_fn("view_data")(state)
    assert state.current_view == "data"
    _get_handler_fn("view_home")(state)
    assert state.current_view == "home"


def test_navigation_items():
    labels = [label for label, _ in NAV_ITEMS]
    views = [view for _, view in NAV_ITEMS]
    assert "Home" in labels
    assert views == ["home", "contact", "feedback", "signup", "data"]


def test_get_users_df_loads_csv():
    df = get_users_df()
    # Should load the bundled CSV; be tolerant but meaningful.
    assert df is not None
    assert not df.empty
    # Check for expected columns from assets/users.csv
    assert "email" in df.columns
    assert "first_name" in df.columns or "name" in df.columns
    assert "id" in df.columns


def test_form_helper_functions_return_components():
    # These should build Reflex components without raising.
    header = form_header("Title", ["one", "two"])
    stack = form_stack(header)
    # Use a no-op event spec-like callable that returns an empty list to satisfy Reflex validation.
    button = submit_button("Go", on_click=lambda: [], loading=False)
    assert header is not None
    assert stack is not None
    assert button is not None


def test_module_exports_index_and_app():
    assert callable(app_module.index)
    assert app_module.app is not None