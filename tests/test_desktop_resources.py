"""WP086: only explicit human inputs can offer one local observation."""

import json
import sys
import threading
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_desktop import Provider, finish

from iris.capabilities import (
    CapabilityRegistry,
    CapabilityResult,
    CapabilityRuntime,
    SystemResourceObservation,
    SystemStatusTool,
)
from iris.desktop_chat import DesktopChat, ResourcePhase
from iris.intelligence import (
    ContextBindingError,
    ConversationBusyError,
    ConversationContextBinder,
    ConversationLimitError,
    IntelligenceStatus,
)
from iris.intelligence.providers import OllamaProvider
from iris.intelligence.resource_intent import ResourceIntent
from iris.intelligence.system_awareness import ConversationalSystemAwareness

QUESTION = "¿Puedes revisar mi CPU y RAM?"
EXPLANATION = (
    QUESTION + "\nInterpreta la lectura en una frase de hasta 30 palabras. "
    "Limita la respuesta a los datos medidos."
)
NOW = datetime(2026, 12, 19, 16, tzinfo=UTC)


class LocalProvider(Provider):
    def chat_with_context(self, request):
        request.context._assert_claimed()
        return self.chat(request)


class Fixture:
    def __init__(self, *, selected=True, provider=None):
        self.provider = LocalProvider() if provider is None else provider
        self.now = NOW
        self.calls = []
        self.metrics = {"cpu_percent": 19.5, "ram_used_gb": 5, "ram_total_gb": 16}
        self.tool = SystemStatusTool(
            system_info_provider=lambda: self.metrics, clock=lambda: NOW
        )
        self.runtime = CapabilityRuntime(CapabilityRegistry([self.tool]))
        execute = self.runtime.execute

        def record(name, data):
            self.calls.append((name, dict(data.payload), threading.get_ident()))
            return execute(name, data)

        self.runtime.execute = record
        self.chat = DesktopChat(
            self.provider,
            awareness_factory=lambda: ConversationalSystemAwareness(
                capability_runtime=self.runtime,
                clock=lambda: self.now,
                context_binder=ConversationContextBinder(clock=lambda: self.now),
            ),
        )
        if selected:
            self.chat.refresh()
            finish(self.chat)
            self.chat.select("uno")

    def capture(self):
        assert self.chat.send(QUESTION) is ResourceIntent.MATCH
        assert self.chat.phase is ResourcePhase.ASK_OBSERVATION
        self.chat.observation_consent(True)
        assert self.chat.phase is ResourcePhase.OBSERVING
        return finish(self.chat)


@pytest.mark.parametrize(
    "message,intent",
    [
        ("Revisa mi equipo", ResourceIntent.CLARIFY_LOCAL_RESOURCE),
        ("¿Puedes revisar mi RAM o explicarme qué es?", ResourceIntent.AMBIGUOUS),
        ("Revisa mi CPU", ResourceIntent.MATCH),
        ("¿Cuánta RAM estoy usando?", ResourceIntent.MATCH),
    ],
)
def test_preliminary_routing_does_no_work(message, intent):
    f = Fixture(selected=False)
    assert f.chat.send(message) is intent
    if intent is ResourceIntent.MATCH:
        with pytest.raises(ConversationBusyError):
            f.chat.send(QUESTION)
        f.chat.observation_consent(False)
        assert f.chat.phase is ResourcePhase.DENIED
    with pytest.raises(ConversationBusyError):
        f.chat.observation_consent(True)
    assert not f.calls and not f.provider.threads and f.chat.poll() is None


@pytest.mark.parametrize(
    "message",
    [
        "¿Qué es la RAM?",
        "No revises mi RAM",
        "¿Qué pasaría si mi RAM estuviera llena?",
        "«Revisa mi CPU»",
        "Revisa la RAM de Ana",
        "Revisa mi CPU y apaga el equipo",
    ],
)
def test_ordinary_chat_and_generated_request_cannot_trigger_a_read(message):
    f = Fixture()
    f.provider.answer = QUESTION
    assert f.chat.send(message) is ResourceIntent.NO_MATCH
    assert not finish(f.chat).error
    assert not f.calls and f.provider.calls[0].context is None
    assert f.chat.session.messages[-1].content == QUESTION


def test_exactly_one_structured_capture_without_model():
    f = Fixture(selected=False)
    notice = f.capture()
    assert notice.phase is ResourcePhase.COMPLETE
    assert notice.reading == SystemResourceObservation(19.5, 5.0, 16.0, NOW)
    assert len(f.calls) == 1
    name, payload, worker = f.calls[0]
    assert (name, payload) == ("system.status", {"output_mode": "structured"})
    assert worker != threading.get_ident()
    with pytest.raises(ConversationBusyError):
        f.chat.observation_consent(True)
    with pytest.raises(ContextBindingError):
        f.chat.preview()
    assert not f.provider.threads and f.chat.session is None
    f.chat.reset()
    assert f.chat.reading is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("cpu_percent", None),
        ("cpu_percent", True),
        ("ram_used_gb", 20),
        ("ram_total_gb", -1),
    ],
)
def test_partial_is_local_only(field, value):
    f = Fixture()
    f.metrics[field] = value
    notice = f.capture()
    assert notice.phase is ResourcePhase.PARTIAL
    assert getattr(notice.reading, field) is None
    assert (field in notice.reading.invalid_fields) == (value is not None)
    with pytest.raises(ContextBindingError):
        f.chat.preview()
    assert len(f.calls) == 1 and not f.provider.calls and not f.chat.session.messages


@pytest.mark.parametrize(
    "fault", ["unregistered", "failed", "wrong", "malformed", "foreign"]
)
def test_observation_failure_never_falls_back(fault):
    f = Fixture()
    reading = SystemResourceObservation(15.0, 4.0, 16.0, NOW)
    object.__setattr__(reading, "cpu_percent", -1.0)
    if fault == "unregistered":
        f.runtime._registry = CapabilityRegistry()
    else:
        f.tool.execute = lambda data: {
            "failed": CapabilityResult.failed("system.status", diagnostic="SECRET"),
            "wrong": CapabilityResult.succeeded("system.status", output="SECRET"),
            "malformed": CapabilityResult.succeeded("system.status", output=reading),
            "foreign": CapabilityResult.succeeded("other", output=reading),
        }[fault]
    notice = f.capture()
    assert notice.phase is ResourcePhase.OBSERVATION_FAILED
    assert notice.error and "SECRET" not in notice.text and notice.reading is None
    assert len(f.calls) == 1 and not f.provider.calls and not f.chat.session.messages


def test_disclosure_bound_to_exact_turn_and_consumed_once():
    f = Fixture()
    chat = f.chat
    chat.send("hola")
    finish(chat)
    before = chat.session.messages
    f.capture()
    proposal = chat.preview()
    assert proposal.window.history == before
    assert proposal.provider_id == f.provider.provider_id and proposal.model_id == "uno"
    assert proposal.content == EXPLANATION
    assert len(f.provider.calls) == 1 and chat.session.messages == before
    assert chat.phase is ResourcePhase.ASK_DISCLOSURE
    for action in (
        chat.reset,
        chat.refresh,
        lambda: chat.select("dos"),
        lambda: chat.continuity(True),
        lambda: chat.send("hola"),
    ):
        with pytest.raises(ConversationBusyError):
            action()
    chat.disclosure_consent(proposal, True)
    assert chat.phase is ResourcePhase.EXPLAINING
    assert finish(chat).phase is ResourcePhase.EXPLAINED
    request = f.provider.calls[-1]
    assert request.messages[:-1] == before
    assert request.messages[-1].content == proposal.content
    assert request.context.section == proposal.payload.section
    assert request.context.item_ids == proposal.item_ids
    assert chat.session.completed_turns == 2
    with pytest.raises(ConversationBusyError):
        chat.disclosure_consent(proposal, True)
    chat.send("sigue")
    finish(chat)
    assert len(f.calls) == 1 and len(f.provider.calls) == 3
    assert f.provider.calls[-1].context is None


@pytest.mark.parametrize(
    "reason,count,diagnostic",
    [
        ("stop", 32, None),
        ("length", 256, "límite de 256 tokens"),
        ("length", None, "incompleta"),
        ("length", 255, "incompleta"),
        ("length", 257, "incompleta"),
        ("other", 256, "incompleta"),
        ("length", "256", "inválida"),
    ],
)
def test_ollama_explanation_commits_only_complete_approved_turns(
    reason, count, diagnostic
):
    calls = []

    def transport(method, url, body, timeout):
        if url.endswith("/tags"):
            return 200, b'{"models":[{"model":"uno"}]}'
        if url.endswith("/show"):
            return 200, b'{"capabilities":["completion"]}'
        assert url.endswith("/chat")
        calls.append(json.loads(body))
        response = {
            "model": "uno",
            "done": True,
            "done_reason": "stop",
            "message": {"role": "assistant", "content": "Hola"},
        }
        if len(calls) > 1:
            response["done_reason"] = reason
            if count is not None:
                response["eval_count"] = count
            response["message"]["content"] = "Texto de prueba"
        return 200, json.dumps(response).encode()

    f = Fixture(provider=OllamaProvider(_transport=transport))
    chat = f.chat
    chat.send("hola")
    assert not finish(chat).error
    before = chat.session.messages
    revision = chat.session.revision
    reading = f.capture().reading
    proposal = chat.preview()
    assert proposal.content == EXPLANATION and proposal.window.history == before
    assert len(calls) == 1
    chat.disclosure_consent(proposal, True)
    notice = finish(chat)
    with pytest.raises(ConversationBusyError):
        chat.disclosure_consent(proposal, True)
    assert len(f.calls) == 1 and len(calls) == 2
    assert calls[-1] == {
        "model": proposal.model_id,
        "stream": False,
        "options": {"num_predict": 256},
        "messages": [
            {"role": "user", "content": "hola"},
            {"role": "assistant", "content": "Hola"},
            {"role": "user", "content": proposal.content + proposal.payload.section},
        ],
    }
    assert chat.reading == reading
    if diagnostic is None:
        assert notice.phase is ResourcePhase.EXPLAINED and not notice.error
        assert chat.session.revision == revision + 1
        assert chat.session.messages[:-2] == before
        assert [m.content for m in chat.session.messages[-2:]] == [
            EXPLANATION,
            "Texto de prueba",
        ]
    else:
        assert notice.phase is ResourcePhase.EXPLANATION_FAILED and notice.error
        assert diagnostic in notice.text and "Texto de prueba" not in notice.text
        assert chat.session.messages == before and chat.session.revision == revision


@pytest.mark.parametrize(
    "change",
    [
        "denied",
        "expired",
        "changed",
        "reset",
        "unavailable",
        "incomplete",
        "failure",
        "forged",
        "foreign",
    ],
)
def test_disclosure_failures_keep_observation_out_of_history(change):
    f = Fixture()
    chat = f.chat
    reading = f.capture().reading
    proposal = chat.preview()
    if change == "expired":
        f.now += timedelta(minutes=3)
    elif change == "changed":
        object.__setattr__(proposal, "content", "otro")
    elif change == "reset":
        chat.session.reset()
    elif change == "unavailable":
        f.provider.models = ()
    elif change in ("incomplete", "failure", "foreign"):

        def fail(request):
            result = f.provider.chat(request)
            if change == "foreign":
                return replace(result, request_id="other")
            return replace(
                result,
                status=IntelligenceStatus.FAILURE,
                output=None,
                diagnostic="SECRET",
                metadata={
                    "failure_kind": "incomplete_generation"
                    if change == "incomplete"
                    else "timeout"
                },
            )

        f.provider.chat_with_context = fail
    if change == "forged":
        with pytest.raises(ContextBindingError):
            chat.disclosure_consent(replace(proposal), True)
    else:
        chat.disclosure_consent(proposal, change != "denied")
        if change == "denied":
            assert chat.phase is ResourcePhase.DECLINED and chat.poll() is None
        else:
            notice = finish(chat)
            assert notice.phase is ResourcePhase.EXPLANATION_FAILED and notice.error
            assert "SECRET" not in notice.text
            if change == "incomplete":
                assert "incompleta" in notice.text
    assert len(f.provider.calls) == int(change in ("failure", "incomplete", "foreign"))
    assert chat.reading == reading and not chat.session.messages
    with pytest.raises(ConversationBusyError):
        chat.disclosure_consent(proposal, True)


def test_limits_do_not_prevent_local_display_or_retire_history_without_consent():
    f = Fixture()
    for i in range(8):
        f.chat.send(str(i))
        finish(f.chat)
    saved = f.chat.session.messages
    assert f.capture().reading.complete
    with pytest.raises(ConversationLimitError):
        f.chat.preview()
    assert f.chat.session.messages == saved
    f.chat.continuity(True)
    proposal = f.chat.preview()
    f.chat.disclosure_consent(proposal, True)
    assert finish(f.chat).phase is ResourcePhase.EXPLAINED
    assert f.chat.session.last_commit_evictions == 1


@pytest.mark.parametrize("action", ["reset", "select", "close"])
def test_session_changes_discard_offer(action):
    f = Fixture()
    f.capture()
    if action == "select":
        f.chat.select("dos")
    elif action == "reset":
        f.chat.reset()
    else:
        proposal = f.chat.preview()
        f.chat.close()
        with pytest.raises(ConversationBusyError):
            f.chat.disclosure_consent(proposal, True)
    assert f.chat.reading is None
    with pytest.raises((ContextBindingError, ConversationBusyError)):
        f.chat.preview()
    assert not f.provider.calls


@pytest.mark.parametrize("explain", [False, True])
def test_close_detaches_pending_work(explain):
    f = Fixture()
    entered, release, done = threading.Event(), threading.Event(), threading.Event()

    def blocked(request):
        entered.set()
        release.wait(5)
        done.set()
        raise RuntimeError("late")

    if explain:
        f.capture()
        f.provider.chat_with_context = blocked
        f.chat.disclosure_consent(f.chat.preview(), True)
    else:
        f.tool.execute = blocked
        f.chat.send(QUESTION)
        f.chat.observation_consent(True)
    try:
        assert entered.wait(3)
        for action in (
            f.chat.reset,
            lambda: f.chat.send("otro"),
            lambda: f.chat.select("dos"),
        ):
            with pytest.raises(ConversationBusyError):
                action()
        f.chat.close()
        assert not done.is_set()
    finally:
        release.set()
    assert done.wait(3)
    assert f.chat.poll() is None and f.chat.reading is None and f.chat.session is None


@pytest.mark.skipif(sys.platform != "win32", reason="requires Windows Tk desktop")
def test_window_local_only_and_separate_disclosure(monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    from iris.desktop import Window, messagebox

    root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args)
    f = Fixture(selected=False)
    w = Window(root, f.chat)

    def settle():
        deadline = time.monotonic() + 5
        while w.chat.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.005)
        assert not errors and not w.chat.busy

    def submit():
        w.editor.delete("1.0", "end")
        w.editor.insert("end", QUESTION)
        root.update()
        w.send.invoke()
        settle()

    try:
        settle()
        monkeypatch.setattr(messagebox, "askyesno", lambda *a, **kw: False)
        submit()
        assert not f.calls and "denegada" in w.status.cget("text")
        monkeypatch.setattr(messagebox, "askyesno", lambda *a, **kw: True)
        f.metrics["cpu_percent"] = False
        submit()
        assert "dato inválido" in w.metrics.cget(
            "text"
        ) and "Parcial" in w.metrics.cget("text")
        assert not w.explain.grid_info() and not f.provider.calls
        f.metrics["cpu_percent"] = 19.5
        w.model.set("uno")
        w.model.event_generate("<<ComboboxSelected>>")
        root.update()
        submit()
        text = w.metrics.cget("text")
        assert all(
            value in text
            for value in (
                "19.5 %",
                "5.0 GiB",
                "16.0 GiB",
                NOW.isoformat(),
                "system.status",
            )
        )
        assert not f.chat.session.messages and not f.provider.calls
        previews = []

        def decide(approve):
            dialog = next(
                child
                for child in root.winfo_children()
                if isinstance(child, tk.Toplevel)
            )
            frame = dialog.winfo_children()[0]
            preview = next(c for c in frame.winfo_children() if isinstance(c, tk.Text))
            previews.append(preview.get("1.0", "end-1c"))
            if not approve:
                dialog.destroy()
                return
            button = next(
                b
                for c in frame.winfo_children()
                for b in c.winfo_children()
                if isinstance(b, ttk.Button) and b.cget("text") == "Autorizar envío"
            )
            button.invoke()

        root.after(50, decide, False)
        w.explain.invoke()
        assert f.chat.phase is ResourcePhase.DECLINED and not f.provider.calls
        submit()
        w.editor.insert("end", "otro borrador")
        root.after(50, decide, True)
        w.explain.invoke()
        settle()
        assert len(f.provider.calls) == 1 and len(previews) == 2
        assert EXPLANATION in previews[0]
        assert EXPLANATION + f.provider.calls[0].context.section in previews[-1]
        assert f.provider.answer in w.transcript.get("1.0", "end")
        assert w.editor.get("1.0", "end-1c") == "otro borrador"
        w.reset.invoke()
        assert not w.local.grid_info() and not w.chat.session.messages
    finally:
        w.close()
