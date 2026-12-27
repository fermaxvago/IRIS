"""WP087 authority, adapter replacement and desktop regression evidence."""

from dataclasses import replace
from types import SimpleNamespace

import pytest
from test_desktop import Provider, finish

from iris.capabilities import CapabilityInput
from iris.capabilities.windows_actions import (
    Effect,
    WindowIdentity,
    WindowsActions,
)
from iris.desktop_chat import DesktopChat
from iris.intelligence import ConversationBusyError
from iris.windows_intent import WindowsIntent
from iris.windows_native import NativeWindows

WINDOW = WindowIdentity(
    100, 200, 123.0, 300, "Notepad", "verified-path", "notepad", "Example"
)


class FakeWindows:
    def __init__(self):
        self.calls = []
        self.values = (replace(WINDOW),)
        self.effect = Effect.DISPATCHED

    def launch(self, application):
        self.calls.append(("open", application))
        return self.effect

    def enumerate(self):
        self.calls.append(("list",))
        return self.values, False

    def close(self, identity):
        self.calls.append(("close", identity))
        return self.effect


def execute(actions, proposal, permit=None):
    if permit is None:
        permit = actions.approve(proposal)
    return actions.runtime.execute(
        proposal.operation,
        CapabilityInput(
            {
                "proposal": proposal,
                "permit": permit,
            }
        ),
    )


def listed():
    native = FakeWindows()
    now = [100.0]
    actions = WindowsActions(native, clock=lambda: now[0])
    result = execute(actions, actions.propose("window.list"))
    assert result.success and result.output.effect is Effect.CONFIRMED
    return actions, native, now, result.output.windows[0]


@pytest.mark.parametrize("application", ["calculator", "notepad"])
def test_permitted_launch_through_runtime(application):
    native = FakeWindows()
    actions = WindowsActions(native)
    p = actions.propose("application.open", application)
    result = execute(actions, p)
    assert result.success and result.output.effect is Effect.DISPATCHED
    assert native.calls == [("open", application)]


@pytest.mark.parametrize(
    "target", ["cmd", "calc.exe", "calculator && cmd", "C:/foo.exe", None, True]
)
def test_arbitrary_targets_are_rejected_without_adapter(target):
    native = FakeWindows()
    actions = WindowsActions(native)
    with pytest.raises(ValueError):
        actions.propose("application.open", target)
    assert not native.calls


@pytest.mark.parametrize("permit", [True, False, "approved", object()])
def test_caller_boolean_or_fabricated_permit_is_not_authority(permit):
    a, native, _, row = listed()
    p = a.propose("window.close", row)
    result = execute(a, p, permit)
    assert not result.success and result.output.effect is Effect.BLOCKED
    assert native.calls == [("list",)]


def test_exact_close_and_replay():
    a, native, _, row = listed()
    p = a.propose("window.close", row)
    permit = a.approve(p)
    assert execute(a, p, permit).output.effect is Effect.DISPATCHED
    assert execute(a, p, permit).output.effect is Effect.BLOCKED
    assert native.calls == [("list",), ("close", row.identity)]


@pytest.mark.parametrize(
    "change",
    ["expired", "generation", "closed", "denied", "target", "operation", "nested"],
)
def test_invalidated_authorization_never_reaches_adapter(change):
    a, native, now, row = listed()
    p = a.propose("window.close", row)
    permit = a.approve(p)
    if change == "expired":
        now[0] += 121
    elif change == "generation":
        a.invalidate()
    elif change == "closed":
        a.invalidate(close=True)
    elif change == "denied":
        a.deny()
    elif change == "target":
        object.__setattr__(p, "target", replace(row, number=2))
    elif change == "operation":
        object.__setattr__(p, "operation", "application.open")
    else:
        object.__setattr__(p.target.identity, "pid", 999)
    result = a.runtime.execute(
        "window.close", CapabilityInput({"proposal": p, "permit": permit})
    )
    assert result.output.effect is Effect.BLOCKED
    assert native.calls == [("list",)]


def test_immutable_reference_is_not_replaceable_and_inventory_expires():
    a, native, now, row = listed()
    with pytest.raises(ValueError):
        a.propose("window.close", replace(row))
    now[0] += 121
    with pytest.raises(ValueError):
        a.propose("window.close", row)
    assert native.calls == [("list",)]


@pytest.mark.parametrize("values", [(WINDOW, WINDOW), (WINDOW,) * 21, ("malformed",)])
def test_bad_or_unbounded_list_fails_closed(values):
    native = FakeWindows()
    native.values = values
    a = WindowsActions(native)
    result = execute(a, a.propose("window.list"))
    assert not result.success and result.output.effect is Effect.INDETERMINATE
    assert not result.output.windows


def test_native_enumeration_reaches_verified_window_after_256_handles(monkeypatch):
    native = NativeWindows()
    monkeypatch.setattr(native, "_load", lambda: None)

    def enumerate_windows(callback, unused):
        for hwnd in range(1, 401):
            if not callback(hwnd, 0):
                return False
        return True

    native._user = SimpleNamespace(EnumWindows=enumerate_windows)
    monkeypatch.setattr(native, "inspect", lambda hwnd: WINDOW if hwnd == 300 else None)
    values, limited = native.enumerate()
    assert values == (WINDOW,)
    assert limited is False


@pytest.mark.parametrize(
    "reason",
    [
        "missing",
        "pid",
        "created",
        "thread",
        "window_class",
        "executable",
        "application",
        "protected",
    ],
)
def test_native_revalidation_blocks_changed_target(monkeypatch, reason):
    native = NativeWindows()
    calls = []
    monkeypatch.setattr(native, "_load", lambda: None)
    native._user = SimpleNamespace(PostMessageW=lambda *args: calls.append(args))
    current = (
        None
        if reason in ("missing", "protected")
        else replace(
            WINDOW,
            **{
                reason: {
                    "pid": 201,
                    "created": 124.0,
                    "thread": 301,
                    "window_class": "other",
                    "executable": "other",
                    "application": "calculator",
                }[reason],
            },
        )
    )
    monkeypatch.setattr(native, "inspect", lambda hwnd: current)
    assert native.close(WINDOW) is Effect.MISMATCH
    assert not calls


@pytest.mark.parametrize(
    "after,effect",
    [
        ("same", Effect.DISPATCHED),
        ("gone", Effect.ABSENT),
        ("unknown", Effect.INDETERMINATE),
        ("changed", Effect.INDETERMINATE),
        ("rejected", Effect.FAILED),
    ],
)
def test_single_native_dispatch_reports_only_observed_effect(
    monkeypatch, after, effect
):
    native = NativeWindows()
    calls = []
    monkeypatch.setattr(native, "_load", lambda: None)
    monkeypatch.setattr("iris.windows_native.time.sleep", lambda n: None)

    def inspect(hwnd):
        if not calls:
            return WINDOW
        if after == "unknown":
            return None
        return replace(WINDOW, created=555.0) if after == "changed" else WINDOW

    def post(*args):
        calls.append(args)
        return after != "rejected"

    native._user = SimpleNamespace(
        PostMessageW=post, IsWindow=lambda hwnd: after != "gone"
    )
    monkeypatch.setattr(native, "inspect", inspect)
    assert native.close(WINDOW) is effect
    assert calls == [(WINDOW.hwnd, 0x10, 0, 0)]


@pytest.mark.parametrize(
    "message",
    [
        "No abras calculadora",
        "No abre calculadora",
        "Si abres calculadora",
        '"Abre calculadora"',
        "«Abre calculadora»",
        "Abre calculadora y notepad",
        "Abre todas las ventanas",
        "Cierra todas las ventanas",
        "Cierra notepad",
        "Abre calculadora de Ana",
        "Ejecuta calc.exe",
        "Abre C:\\file.exe",
    ],
)
def test_unresolved_requests_do_not_reach_model_or_adapter(message):
    p = Provider()
    native = FakeWindows()
    chat = DesktopChat(p, windows_actions=WindowsActions(native))
    assert chat.send(message) is WindowsIntent.CLARIFY
    assert not chat.busy and not native.calls and not p.calls


def test_model_free_desktop_select_and_denial():
    p = Provider()
    native = FakeWindows()
    chat = DesktopChat(p, windows_actions=WindowsActions(native))
    assert chat.send("Abre calculadora") is WindowsIntent.OPEN
    assert finish(chat).windows.effect is Effect.DISPATCHED
    assert chat.send("Lista ventanas") is WindowsIntent.LIST
    assert chat.action_consent(False).windows.effect is Effect.DENIED
    assert native.calls == [("open", "calculator")]
    chat.send("Lista ventanas")
    chat.action_consent(True)
    assert finish(chat).windows.windows == chat.window_rows
    chat.send("Cierra ventana")
    with pytest.raises(ConversationBusyError):
        chat.send("Abre notepad")
    chat.select_window(chat.window_rows[0])
    chat.action_consent(False)
    assert native.calls == [("open", "calculator"), ("list",)]
    chat.send("Cierra ventana")
    chat.select_window(chat.window_rows[0])
    chat.action_consent(True)
    assert finish(chat).windows.effect is Effect.DISPATCHED
    assert len(native.calls) == 3 and not p.calls and chat.session is None


def test_model_text_cannot_dispatch_and_local_actions_do_not_commit():
    p = Provider()
    native = FakeWindows()
    chat = DesktopChat(p, windows_actions=WindowsActions(native))
    chat.refresh()
    finish(chat)
    chat.select("uno")
    p.answer = "Abre calculadora"
    chat.send("Hola")
    finish(chat)
    before = chat.session.messages
    assert not native.calls
    chat.send("Abre notepad")
    finish(chat)
    assert chat.session.messages == before and len(p.calls) == 1


def test_close_and_reset_invalidate_selection():
    native = FakeWindows()
    chat = DesktopChat(Provider(), windows_actions=WindowsActions(native))
    chat.send("Lista ventanas")
    chat.action_consent(True)
    finish(chat)
    row = chat.window_rows[0]
    chat.reset()
    with pytest.raises(ValueError):
        chat.windows_actions.propose("window.close", row)
    chat.send("Lista ventanas")
    chat.close()
    with pytest.raises(ValueError):
        chat.action_consent(True)
    assert native.calls == [("list",)]
