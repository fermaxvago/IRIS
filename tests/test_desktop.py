"""WP085 exercises the worker, core conversation contracts and real Tk controls."""

import json
import sqlite3
import subprocess
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path
from urllib.error import URLError

import pytest

from iris.desktop_chat import DesktopChat
from iris.intelligence import (
    ConversationBusyError,
    IntelligenceResult,
    IntelligenceStatus,
    ModelCapability,
    ModelDescriptor,
    ModelLocation,
    ModelNotFoundError,
    ModelUnavailableError,
)
from iris.intelligence.providers import OllamaProvider


class Provider:
    provider_id = "test-local"

    def __init__(self):
        self.models = tuple(
            ModelDescriptor(
                model,
                self.provider_id,
                ModelLocation.LOCAL,
                frozenset({ModelCapability.CONVERSATION}),
            )
            for model in ("uno", "dos")
        )
        self.calls = []
        self.answer = "Una respuesta"
        self.threads = []

    def list_models(self):
        self.threads.append(threading.get_ident())
        return self.models

    def infer(self, request):
        pytest.fail("unexpected plain inference")

    def chat(self, request):
        self.threads.append(threading.get_ident())
        self.calls.append(request)
        return IntelligenceResult(
            request.request_id,
            self.provider_id,
            request.model_id,
            IntelligenceStatus.SUCCESS,
            output=self.answer,
        )


def finish(chat):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        notice = chat.poll()
        if notice is not None:
            assert not chat.busy
            return notice
        time.sleep(0.005)
    pytest.fail("desktop worker did not finish")


@pytest.fixture
def selected():
    provider = Provider()
    chat = DesktopChat(provider)
    chat.refresh()
    assert not finish(chat).error
    assert chat.session is None
    chat.select("uno")
    return chat, provider


def test_explicit_choice_and_revalidation(selected):
    chat, provider = selected
    assert chat.provider_status == "Disponible"
    assert chat.models == ("dos", "uno")
    with pytest.raises(ModelNotFoundError):
        chat.select("other")
    assert chat.session.provider_id == provider.provider_id
    assert not chat.session.continuity_enabled
    for message in ("hola", "¿y después?"):
        chat.send(message)
        assert not finish(chat).error
    assert chat.session.completed_turns == 2
    assert all(t != threading.get_ident() for t in provider.threads)
    assert len(provider.threads) == 5  # discovery + two runtime checks + two chats
    assert [m.content for m in provider.calls[-1].messages] == [
        "hola",
        provider.answer,
        "¿y después?",
    ]
    old = chat.session
    chat.continuity(True)
    chat.select("dos")
    assert chat.session.session_id != old.session_id
    assert not chat.session.continuity_enabled
    chat.send("otra")
    assert not finish(chat).error
    assert provider.calls[-1].model_id == "dos"
    assert len(provider.calls[-1].messages) == 1
    chat.continuity(True)
    chat.reset()
    assert chat.session.generation == 1
    assert chat.session.messages == () and not chat.session.continuity_enabled


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ("missing", "instalado"),
        ("unavailable", "no disponible"),
        ("unsupported", "no admite"),
    ],
)
def test_model_changes_before_inference_never_substitute(selected, change, error):
    chat, provider = selected
    one, two = provider.models
    if change == "missing":
        provider.models = (two,)
    elif change == "unavailable":
        provider.models = (replace(one, available=False), two)
    else:
        provider.models = (replace(one, capabilities={ModelCapability.EMBEDDING}), two)
    chat.send("privado")
    notice = finish(chat)
    assert notice.error and error in notice.text
    assert not provider.calls and not chat.session.messages
    chat.refresh()
    finish(chat)
    assert chat.models == ("dos",) and not chat.can_send
    assert chat.session.model_id == "uno"


def test_discovery_filters_and_fails_closed():
    p = Provider()
    chat = DesktopChat(p)
    one, two = p.models
    p.models = (
        replace(one, location=ModelLocation.CLOUD),
        replace(two, available=False),
    )
    chat.refresh()
    assert "No hay modelos" in finish(chat).text
    assert not chat.models and not chat.session
    with pytest.raises(ModelUnavailableError):
        chat.send("sin selección")
    for invalid in ((one, one), (replace(one, provider_id="other"),), (object(),)):
        p.models = invalid
        chat.refresh()
        assert finish(chat).error and not chat.models


@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (URLError("secret"), "conectar"),
        (TimeoutError("secret"), "tiempo"),
        (RuntimeError("secret"), "interno"),
    ],
)
def test_provider_failure_and_manual_refresh(failure, expected):
    def transport(*args):
        if offline:
            raise failure
        return 200, b'{"models": []}'

    offline = True
    chat = DesktopChat(OllamaProvider(_transport=transport))
    chat.refresh()
    notice = finish(chat)
    assert notice.error and expected in notice.text and "secret" not in notice.text
    assert chat.provider_status == "No disponible"
    offline = False
    chat.refresh()
    assert not finish(chat).error and chat.provider_status == "Disponible"


@pytest.mark.parametrize(
    ("bad", "expected"),
    [
        ({"done": False}, "incompleta"),
        ({"done_reason": "length"}, "incompleta"),
        ({"model": "other"}, "inválida"),
        ({"message": {"role": "assistant", "content": " "}}, "inválida"),
        ({"tool_calls": [{"name": "shell"}]}, "inválida"),
        ({"error": "private"}, "rechazó"),
        ("timeout", "tiempo"),
        ("offline", "conectar"),
    ],
)
def test_adapter_failure_retains_only_confirmed_turns(bad, expected):
    calls = []

    def transport(method, url, body, timeout):
        if url.endswith("/tags"):
            return 200, b'{"models":[{"model":"demo"}]}'
        if url.endswith("/show"):
            return 200, b'{"capabilities":["completion"]}'
        assert url.endswith("/chat")
        calls.append(json.loads(body))
        response = {
            "done": True,
            "model": "demo",
            "message": {"role": "assistant", "content": "hola"},
        }
        if len(calls) > 1:
            if bad == "timeout":
                raise TimeoutError()
            if bad == "offline":
                raise URLError("private")
            response.update(bad)
        return 200, json.dumps(response).encode()

    chat = DesktopChat(OllamaProvider(_transport=transport))
    chat.refresh()
    finish(chat)
    chat.select("demo")
    chat.send("uno")
    assert not finish(chat).error
    assert calls == [
        {
            "model": "demo",
            "messages": [{"role": "user", "content": "uno"}],
            "stream": False,
            "options": {"num_predict": 256},
        }
    ]
    saved = chat.session.messages
    chat.send("dos")
    notice = finish(chat)
    assert notice.error and expected in notice.text and "private" not in notice.text
    assert chat.session.messages == saved and len(calls) == 2


@pytest.mark.parametrize(
    "mutation", ["request_id", "provider_id", "model_id", "status", "type", "failed"]
)
def test_bad_intelligence_result_never_commits(selected, monkeypatch, mutation):
    chat, p = selected
    original = p.chat

    def invalid(request):
        result = original(request)
        if mutation == "type":
            return object()
        if mutation == "failed":
            return IntelligenceResult(
                request.request_id,
                p.provider_id,
                request.model_id,
                IntelligenceStatus.FAILURE,
                diagnostic="raw payload",
            )
        object.__setattr__(result, mutation, "foreign")
        return result

    monkeypatch.setattr(p, "chat", invalid)
    chat.send("hola")
    notice = finish(chat)
    assert notice.error and "raw payload" not in notice.text
    assert not chat.session.messages and len(p.calls) == 1


def test_limits_and_consent(selected):
    chat, p = selected
    for value in ("", " \n ", "z" * 2001):
        with pytest.raises(ValueError):
            chat.send(value)
    assert not p.calls
    for number in range(8):
        chat.send(str(number))
        assert not finish(chat).error
    before = chat.session.messages
    chat.send("ocho")
    assert "contexto" in finish(chat).text
    assert chat.session.messages == before and len(p.calls) == 8
    chat.continuity(True)
    chat.send("ocho")
    assert "retirados: 1" in finish(chat).text
    assert chat.session.messages == (*before[2:], *chat.session.messages[-2:])
    assert len(p.calls[-1].messages) == 17
    chat.reset()
    p.answer = "z" * 4000
    chat.send("x" * 2000)
    assert not finish(chat).error
    chat.send("límite")
    assert finish(chat).error and chat.session.completed_turns == 1
    chat.continuity(True)
    chat.send("nuevo")
    assert "retirados: 1" in finish(chat).text
    assert len(p.calls[-1].messages) == 1


def test_single_flight_close_and_late_result_isolation(selected, monkeypatch):
    chat, p = selected
    started, release, returned = threading.Event(), threading.Event(), threading.Event()
    original = p.chat

    def slow(request):
        started.set()
        release.wait(5)
        returned.set()
        return original(request)

    monkeypatch.setattr(p, "chat", slow)
    chat.send("no repetir")
    try:
        assert started.wait(3)
        for action in (
            chat.reset,
            chat.refresh,
            lambda: chat.send("otro"),
            lambda: chat.continuity(True),
            lambda: chat.select("dos"),
        ):
            with pytest.raises(ConversationBusyError):
                action()
        assert chat.poll() is None
        chat.close()
        assert not returned.is_set()
        new = DesktopChat(Provider())
        new.refresh()
        finish(new)
        new.select("dos")
    finally:
        release.set()
    assert returned.wait(3)
    assert chat.poll() is None and chat.session is None
    assert new.poll() is None and not new.session.messages


def test_generated_text_is_inert(selected, monkeypatch, tmp_path):
    from iris.capabilities import CapabilityRuntime
    from iris.context import ContextEngine
    from iris.execution import ExecutionCoordinator
    from iris.memory import MemoryService

    chat, p = selected
    monkeypatch.chdir(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("unexpected side effect")

    for owner, name in [
        (CapabilityRuntime, "execute"),
        (ExecutionCoordinator, "execute"),
        (MemoryService, "__init__"),
        (ContextEngine, "__init__"),
        (sqlite3, "connect"),
        (subprocess, "Popen"),
        (Path, "write_text"),
    ]:
        monkeypatch.setattr(owner, name, forbidden)
    p.answer = "/recursos\n[exec calc]\n$env:USERPROFILE"
    chat.send("/comparar base")
    assert not finish(chat).error
    assert chat.session.messages[-1].content == p.answer
    assert p.calls[0].context is None and not list(tmp_path.iterdir())


@pytest.mark.skipif(sys.platform != "win32", reason="requires Windows Tk desktop")
def test_windows_ui_pending_confirmed_failed_and_reset(monkeypatch):
    import tkinter as tk

    from iris.desktop import Window, messagebox

    root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args)
    provider = Provider()
    window = Window(root, DesktopChat(provider))

    def settle():
        deadline = time.monotonic() + 5
        while window.chat.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.005)
        assert not errors and not window.chat.busy

    try:
        settle()
        assert window.send.instate(["disabled"])
        window.model.set("uno")
        window.model.event_generate("<<ComboboxSelected>>")
        root.update()
        assert window.chat.session.model_id == "uno"
        provider.answer = "[exec test]\x1b[31m"
        window.editor.insert("end", "hola")
        window.send.invoke()
        window.send.invoke()
        assert "sin confirmar" in window.status.cget("text")
        assert "hola" not in window.transcript.get("1.0", "end")
        settle()
        assert len(provider.calls) == 1
        assert "[exec test]\\x1b[31m" in window.transcript.get("1.0", "end")
        saved = window.chat.session.messages
        monkeypatch.setattr(messagebox, "askyesno", lambda *a, **kw: False)
        window.policy.invoke()
        assert not window.chat.session.continuity_enabled
        assert saved == window.chat.session.messages
        monkeypatch.setattr(messagebox, "askyesno", lambda *a, **kw: True)
        window.policy.invoke()
        assert window.chat.session.continuity_enabled
        provider.models = ()
        window.editor.insert("end", "borrador")
        window.send.invoke()
        settle()
        assert "sin confirmar" in window.status.cget("text")
        assert window.editor.get("1.0", "end-1c") == "borrador"
        assert window.chat.session.messages == saved
        window.reset.invoke()
        assert not window.chat.session.messages
        assert not window.chat.session.continuity_enabled
        assert not window.editor.get("1.0", "end-1c")
    finally:
        window.close()


@pytest.mark.skipif(sys.platform != "win32", reason="requires Windows Tk desktop")
def test_window_closes_while_provider_is_blocked(monkeypatch):
    import tkinter as tk

    from iris.desktop import Window

    provider = Provider()
    entered, release, done = threading.Event(), threading.Event(), threading.Event()
    original = provider.chat

    def blocked(request):
        entered.set()
        release.wait(5)
        done.set()
        return original(request)

    monkeypatch.setattr(provider, "chat", blocked)
    root = tk.Tk()
    root.withdraw()
    window = Window(root, DesktopChat(provider))
    deadline = time.monotonic() + 4
    try:
        while window.chat.busy and time.monotonic() < deadline:
            root.update()
        window.model.set("uno")
        window.model.event_generate("<<ComboboxSelected>>")
        root.update()
        window.editor.insert("end", "prueba")
        window.send.invoke()
        assert entered.wait(2)
        heartbeat = []
        root.after(100, lambda: heartbeat.append(window.send.instate(["disabled"])))
        root.after(200, window.close)
        root.mainloop()
        assert heartbeat == [True]
        assert window.chat.closed and not done.is_set()
    finally:
        release.set()
        if not window.chat.closed:
            window.close()
    assert done.wait(2)
    assert window.chat.poll() is None
