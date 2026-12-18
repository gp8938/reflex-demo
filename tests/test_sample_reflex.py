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


def _run_async_handler(state, name: str):
    handler = _get_handler_fn(name)
    # Patch sleeps to keep tests fast and deterministic.
    original_sleep = asyncio.sleep
    original_wait_for = asyncio.wait_for
    asyncio.sleep = _fast_sleep  # type: ignore[assignment]
    asyncio.wait_for = _fast_wait_for  # type: ignore[assignment]
    try:
        asyncio.run(_consume(handler(state)))
    finally:
        asyncio.sleep = original_sleep  # type: ignore[assignment]
        asyncio.wait_for = original_wait_for  # type: ignore[assignment]


def test_submit_contact_sets_result_message():
    state = _make_state()
    _run_async_handler(state, "submit_contact")
    assert state.contact_result == "Contact form submitted."
    assert state.last_result == "Contact form submitted."
    assert state.submitting_contact is False


def test_submit_feedback_sets_result_message():
    state = _make_state()
    _run_async_handler(state, "submit_feedback")
    assert state.feedback_result == "Feedback received. Thank you!"
    assert state.last_result == "Feedback received. Thank you!"
    assert state.submitting_feedback is False


def test_submit_signup_sets_result_message():
    state = _make_state()
    _run_async_handler(state, "submit_signup")
    assert state.signup_result == "Account created successfully."
    assert state.last_result == "Account created successfully."
    assert state.submitting_signup is False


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
