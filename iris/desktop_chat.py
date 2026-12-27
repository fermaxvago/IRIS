"""Single-flight desktop coordination. Only the UI thread consumes results."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum, auto
from queue import Empty, Queue
from threading import Thread

from iris.capabilities import (
    CapabilityInput,
    CapabilityNotFoundError,
    SystemResourceObservation,
)
from iris.capabilities.windows_actions import (
    ActionProposal,
    Effect,
    WindowReference,
    WindowsActions,
    WindowsOutcome,
)
from iris.intelligence import (
    MAX_OUTPUT_TOKENS,
    MAX_USER_CHARACTERS,
    ContextBindingError,
    ContextDisclosureProposal,
    ConversationalIntelligenceProvider,
    ConversationBusyError,
    ConversationLimitError,
    ConversationSession,
    IntelligenceResult,
    IntelligenceRuntime,
    ModelCapability,
    ModelDescriptor,
    ModelLocation,
    ModelNotFoundError,
    ModelUnavailableError,
    ProviderContractError,
    ProviderRegistry,
    UnsupportedConversationError,
)
from iris.intelligence.providers import OllamaOperationalError
from iris.intelligence.resource_intent import ResourceIntent, recognize_resource_intent
from iris.intelligence.system_awareness import ConversationalSystemAwareness
from iris.windows_intent import WindowsIntent, recognize_windows
from iris.windows_native import NativeWindows

_CONNECTION = "No se pudo conectar con Ollama. Comprueba el servicio y actualiza."
_TIMEOUT = "Ollama no respondió a tiempo."
_PROTOCOL = "Ollama devolvió una respuesta inválida."
_MISSING = "El modelo ya no está instalado. Actualiza la lista."
_BUSY = "Hay una operación en curso."
_INTERNAL = "Error interno. No se pudo completar la operación."
_FAILURES = {
    "provider_unavailable": _CONNECTION,
    "timeout": _TIMEOUT,
    "protocol_error": _PROTOCOL,
    "incomplete_generation": "Ollama devolvió una respuesta incompleta.",
    "model_not_found": _MISSING,
}


class ResourcePhase(Enum):
    ASK_OBSERVATION = auto()
    DENIED = auto()
    OBSERVING = auto()
    COMPLETE = auto()
    PARTIAL = auto()
    OBSERVATION_FAILED = auto()
    ASK_DISCLOSURE = auto()
    DECLINED = auto()
    EXPLAINING = auto()
    EXPLAINED = auto()
    EXPLANATION_FAILED = auto()


@dataclass(frozen=True)
class Notice:
    text: str
    error: bool = False
    models: tuple[str, ...] | None = None
    provider_status: str | None = None
    reading: SystemResourceObservation | None = None
    phase: ResourcePhase | None = None
    windows: WindowsOutcome | None = None


def _windows_notice(result: WindowsOutcome) -> Notice:
    labels = {
        Effect.CONFIRMED: "Lista local verificada de Calculadora y Bloc de notas.",
        Effect.DISPATCHED: "Solicitud enviada a Windows. El efecto no está confirmado.",
        Effect.BLOCKED: "Operación bloqueada. El permiso caducó o dejó de corresponder.",
        Effect.MISMATCH: "La ventana cambió o ya no es verificable. No se solicitó el cierre.",
        Effect.FAILED: "Windows rechazó la solicitud o la aplicación no está disponible.",
        Effect.ABSENT: "El objetivo ya no se observa. Esto no demuestra que se guardó el trabajo.",
        Effect.INDETERMINATE: "Resultado indeterminado. Comprueba la aplicación.",
        Effect.DENIED: "Operación cancelada. No se enviará ninguna solicitud.",
    }
    return Notice(
        labels[result.effect],
        result.effect
        in {
            Effect.BLOCKED,
            Effect.MISMATCH,
            Effect.FAILED,
            Effect.INDETERMINATE,
        },
        windows=result,
    )


def _failure(kind: object) -> Notice:
    if not isinstance(kind, str):
        return Notice("Falló la solicitud a Ollama.", True)
    status = {"provider_unavailable": "No disponible", "timeout": "Sin respuesta"}.get(
        kind
    )
    return Notice(
        _FAILURES.get(kind, "Ollama rechazó la solicitud."),
        True,
        provider_status=status,
    )


def _work(operation: Callable[[], Notice], mailbox: Queue[Notice]) -> None:
    """Do not retain exceptions, transport payloads or any reference to Tk."""
    try:
        notice = operation()
    except OllamaOperationalError as exc:
        notice = _failure(exc.failure_kind)
    except ModelNotFoundError:
        notice = Notice(_MISSING, True)
    except ModelUnavailableError:
        notice = Notice("Modelo no disponible. Actualiza la lista.", True)
    except UnsupportedConversationError:
        notice = Notice("El modelo no admite conversación.", True)
    except ProviderContractError:
        notice = Notice(_PROTOCOL, True)
    except ContextBindingError:
        notice = Notice("La propuesta caducó o dejó de corresponder a la sesión.", True)
    except ConversationBusyError:
        notice = Notice(_BUSY, True)
    except ConversationLimitError:
        notice = Notice(
            "Límite de contexto. Revisa la continuidad o reinicia la sesión.", True
        )
    except Exception:
        notice = Notice(_INTERNAL, True)
    mailbox.put_nowait(notice)


def _discover(provider: ConversationalIntelligenceProvider) -> Notice:
    models = provider.list_models()
    ids: set[str] = set()
    compatible = []
    if not isinstance(models, tuple):
        raise ProviderContractError()
    for model in models:
        if (
            not isinstance(model, ModelDescriptor)
            or model.provider_id != provider.provider_id
            or model.model_id in ids
            or any(unicodedata.category(c).startswith("C") for c in model.model_id)
        ):
            raise ProviderContractError()
        ids.add(model.model_id)
        if (
            model.available
            and model.location is ModelLocation.LOCAL
            and ModelCapability.CONVERSATION in model.capabilities
        ):
            compatible.append(model.model_id)
    return Notice(
        "Elige un modelo para conversar."
        if compatible
        else "No hay modelos compatibles disponibles.",
        models=tuple(sorted(compatible)),
    )


def _observe(awareness: ConversationalSystemAwareness) -> Notice:
    try:
        reading = awareness.observe()
    except CapabilityNotFoundError:
        return Notice("system.status no está disponible.", True)
    except Exception:
        return Notice("Falló la lectura local o los datos no son válidos.", True)
    if not reading.complete:
        return Notice(
            "Lectura parcial. No se enviará al modelo.",
            reading=reading,
            phase=ResourcePhase.PARTIAL,
        )
    return Notice(
        "Lectura local completa.", reading=reading, phase=ResourcePhase.COMPLETE
    )


def _turn_notice(
    session: ConversationSession,
    result: IntelligenceResult,
    *,
    explanation: bool = False,
) -> Notice:
    if not result.success:
        kind = result.metadata.get("failure_kind")
        count = result.metadata.get("ollama.eval_count")
        if (
            explanation
            and kind == "incomplete_generation"
            and result.metadata.get("ollama.done_reason") == "length"
            and type(count) is int
            and count == MAX_OUTPUT_TOKENS
        ):
            return Notice(
                f"Ollama alcanzó el límite de {MAX_OUTPUT_TOKENS} tokens antes de terminar. "
                "La lectura local sigue disponible.",
                True,
            )
        return _failure(kind)
    text = "Respuesta confirmada."
    if session.last_commit_evictions:
        text += f" Turnos antiguos retirados: {session.last_commit_evictions}."
    return Notice(text)


class DesktopChat:
    """One window, one explicit model and at most one pending operation."""

    def __init__(
        self,
        provider: ConversationalIntelligenceProvider,
        *,
        awareness_factory: Callable[
            [], ConversationalSystemAwareness
        ] = ConversationalSystemAwareness,
        windows_actions: WindowsActions | None = None,
    ) -> None:
        self.provider = provider
        self.runtime = IntelligenceRuntime(ProviderRegistry([provider]))
        self.session: ConversationSession | None = None
        self.models: tuple[str, ...] = ()
        self.provider_status = "Sin comprobar"
        self.closed = False
        self._mailbox: Queue[Notice] | None = None
        self._discovering = False
        self._awareness_factory = awareness_factory
        self.phase: ResourcePhase | None = None
        self._question = ""
        self._awareness: ConversationalSystemAwareness | None = None
        self.reading: SystemResourceObservation | None = None
        self._proposal: ContextDisclosureProposal | None = None
        self.windows_actions = windows_actions or WindowsActions(NativeWindows())
        self.window_rows: tuple[WindowReference, ...] = ()
        self.action_proposal: ActionProposal | None = None
        self.selecting_window = False
        self._local_running: str | None = None
        self.windows_outcome: WindowsOutcome | None = None

    def _clear_windows(self) -> None:
        self.windows_actions.invalidate()
        self.window_rows = ()
        self.action_proposal = None
        self.selecting_window = False
        self.windows_outcome = None

    def select_window(self, reference: WindowReference) -> ActionProposal:
        if self.closed or not self.selecting_window:
            raise ValueError("No hay selección pendiente.")
        self.selecting_window = False
        self.action_proposal = self.windows_actions.propose("window.close", reference)
        return self.action_proposal

    def action_consent(self, approved: bool) -> Notice | None:
        proposal = self.action_proposal
        if self.closed or (proposal is None and not self.selecting_window):
            raise ValueError("No hay operación pendiente.")
        self.selecting_window = False
        self.action_proposal = None
        if approved is not True or proposal is None:
            self.windows_actions.deny()
            return _windows_notice(
                WindowsOutcome(
                    proposal.operation if proposal else "window.close", Effect.DENIED
                )
            )
        try:
            permit = self.windows_actions.approve(proposal)
        except ValueError:
            return _windows_notice(WindowsOutcome(proposal.operation, Effect.BLOCKED))
        self._local_running = proposal.operation

        def execute() -> Notice:
            result = self.windows_actions.runtime.execute(
                proposal.operation,
                CapabilityInput({"proposal": proposal, "permit": permit}),
            )
            if not isinstance(result.output, WindowsOutcome):
                raise ValueError("invalid Windows outcome")
            return _windows_notice(result.output)

        self._start(execute)
        return None

    def _clear_resource(self) -> None:
        self.phase = None
        self._question = ""
        self.reading = None
        self._awareness = None
        self._proposal = None

    @property
    def busy(self) -> bool:
        return (
            self._mailbox is not None
            or self.action_proposal is not None
            or self.selecting_window
            or self.phase
            in (
                ResourcePhase.ASK_OBSERVATION,
                ResourcePhase.ASK_DISCLOSURE,
            )
        )

    @property
    def can_send(self) -> bool:
        return (
            not self.closed
            and not self.busy
            and self.session is not None
            and self.session.model_id in self.models
        )

    def _idle(self) -> None:
        if self.closed or self.busy:
            raise ConversationBusyError(_BUSY)

    def _start(self, operation: Callable[[], Notice]) -> None:
        mailbox: Queue[Notice] = Queue(maxsize=1)
        # Each operation gets a private delivery channel. Closing detaches it,
        # even when the provider is still blocked in a synchronous request.
        worker = Thread(target=_work, args=(operation, mailbox), daemon=True)
        try:
            worker.start()
        except RuntimeError:
            mailbox.put_nowait(Notice(_INTERNAL, True))
        self._mailbox = mailbox

    def refresh(self) -> None:
        self._idle()
        self._clear_windows()
        self._clear_resource()
        provider = self.provider
        self._start(lambda: _discover(provider))
        self._discovering = True
        self.provider_status = "Comprobando…"

    def select(self, model: str) -> None:
        self._idle()
        if model not in self.models:
            raise ModelNotFoundError()
        if self.session is None or self.session.model_id != model:
            self._clear_windows()
            self._clear_resource()
            self.session = ConversationSession(
                self.runtime, provider_id=self.provider.provider_id, model_id=model
            )

    def reset(self) -> None:
        self._idle()
        self._clear_windows()
        self._clear_resource()
        if self.session is not None:
            self.session.reset()

    def continuity(self, enabled: bool) -> None:
        self._idle()
        if self.session is not None:
            self.session.set_continuity(enabled)

    def send(self, message: str) -> ResourceIntent | WindowsIntent:
        self._idle()
        if not message.strip() or len(message) > MAX_USER_CHARACTERS:
            raise ValueError("Mensaje vacío o demasiado largo.")
        command = recognize_windows(message)
        if command.intent is WindowsIntent.CLOSE:
            self._clear_resource()
            self.selecting_window = True
            return command.intent
        self._clear_windows()
        if command.intent is not WindowsIntent.NONE:
            self._clear_resource()
            if command.intent is WindowsIntent.OPEN:
                self.action_proposal = self.windows_actions.propose(
                    "application.open", command.application
                )
                self.action_consent(
                    True
                )  # Exact affirmative user command authorizes this bounded launch.
            elif command.intent is WindowsIntent.LIST:
                self.action_proposal = self.windows_actions.propose("window.list")
            return command.intent
        intent = recognize_resource_intent(message)
        self._clear_resource()
        if intent is ResourceIntent.MATCH:
            self._question = message
            self.phase = ResourcePhase.ASK_OBSERVATION
            return intent
        if intent is not ResourceIntent.NO_MATCH:
            return intent
        session = self.session
        if session is None or not self.can_send:
            raise ModelUnavailableError()
        self._start(lambda: _turn_notice(session, session.send(message)))
        return intent

    def observation_consent(self, approved: bool) -> None:
        if self.phase is not ResourcePhase.ASK_OBSERVATION:
            raise ConversationBusyError("No hay consulta pendiente.")
        if approved is not True:
            self._clear_resource()
            self.phase = ResourcePhase.DENIED
            return
        self.phase = ResourcePhase.OBSERVING
        try:
            awareness = self._awareness = self._awareness_factory()
        except Exception:
            self._clear_resource()
            self.phase = ResourcePhase.OBSERVATION_FAILED
            return
        self._start(lambda: _observe(awareness))

    def preview(self) -> ContextDisclosureProposal:
        self._idle()
        if (
            self.phase is not ResourcePhase.COMPLETE
            or self._awareness is None
            or self.session is None
            or not self.can_send
            or self.reading is None
        ):
            raise ContextBindingError("No hay una lectura disponible para explicar.")
        question = (
            f"{self._question}\n"
            "Interpreta la lectura en una frase de hasta 30 palabras. "
            "Limita la respuesta a los datos medidos."
        )
        proposal = self._awareness.propose(self.session, question, self.reading)
        self._proposal = proposal
        self.phase = ResourcePhase.ASK_DISCLOSURE
        return proposal

    def disclosure_consent(
        self, proposal: ContextDisclosureProposal, approved: bool
    ) -> None:
        if self.phase is not ResourcePhase.ASK_DISCLOSURE:
            raise ConversationBusyError("No hay propuesta pendiente.")
        awareness, session = self._awareness, self.session
        pending = self._proposal
        self._proposal = self._awareness = None
        self._question = ""
        if approved is not True:
            self.phase = ResourcePhase.DECLINED
            return
        if (
            proposal is not pending
            or awareness is None
            or session is None
            or session is not proposal.session
            or session.model_id not in self.models
        ):
            self.phase = ResourcePhase.EXPLANATION_FAILED
            raise ContextBindingError("La propuesta ya no es válida.")
        self.phase = ResourcePhase.EXPLAINING
        self._start(
            lambda: _turn_notice(
                session, awareness.send_approved(session, proposal), explanation=True
            )
        )

    def poll(self) -> Notice | None:
        if self._mailbox is None:
            return None
        try:
            notice = self._mailbox.get_nowait()
        except Empty:
            return None
        self._mailbox = None
        if self._local_running is not None:
            outcome = notice.windows or WindowsOutcome(
                self._local_running, Effect.INDETERMINATE
            )
            self._local_running = None
            self.windows_outcome = outcome
            self.window_rows = outcome.windows
            return _windows_notice(outcome)
        if self.phase is ResourcePhase.OBSERVING:
            self.reading = notice.reading
            self.phase = notice.phase or ResourcePhase.OBSERVATION_FAILED
            if self.phase is not ResourcePhase.COMPLETE or not self.can_send:
                self._awareness = None
                self._question = ""
            return replace(notice, phase=self.phase)
        if self.phase is ResourcePhase.EXPLAINING:
            self.phase = (
                ResourcePhase.EXPLANATION_FAILED
                if notice.error
                else ResourcePhase.EXPLAINED
            )
            notice = replace(notice, phase=self.phase)
        if self._discovering:
            self._discovering = False
            self.models = notice.models or ()
            self.provider_status = "No disponible" if notice.error else "Disponible"
            if self.session and self.session.model_id in self.models:
                return Notice("Modelo seleccionado: " + self.session.model_id)
        elif notice.provider_status is not None:
            self.provider_status = notice.provider_status
        elif not notice.error:
            self.provider_status = "Disponible"
        return notice

    def close(self) -> None:
        self.closed = True
        self.windows_actions.invalidate(close=True)
        self.window_rows = ()
        self.action_proposal = None
        self.selecting_window = False
        self._clear_resource()
        self._mailbox = None
        self.session = None
