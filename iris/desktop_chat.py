"""Single-flight desktop coordination. Only the UI thread consumes results."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from queue import Empty, Queue
from threading import Thread

from iris.intelligence import (
    MAX_USER_CHARACTERS,
    ConversationalIntelligenceProvider,
    ConversationBusyError,
    ConversationLimitError,
    ConversationSession,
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


@dataclass(frozen=True)
class Notice:
    text: str
    error: bool = False
    models: tuple[str, ...] | None = None
    provider_status: str | None = None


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


def _send(session: ConversationSession, message: str) -> Notice:
    result = session.send(message)
    if not result.success:
        return _failure(result.metadata.get("failure_kind"))
    text = "Respuesta confirmada."
    if session.last_commit_evictions:
        text += f" Turnos antiguos retirados: {session.last_commit_evictions}."
    return Notice(text)


class DesktopChat:
    """One window, one explicit model and at most one pending operation."""

    def __init__(self, provider: ConversationalIntelligenceProvider) -> None:
        self.provider = provider
        self.runtime = IntelligenceRuntime(ProviderRegistry([provider]))
        self.session: ConversationSession | None = None
        self.models: tuple[str, ...] = ()
        self.provider_status = "Sin comprobar"
        self.closed = False
        self._mailbox: Queue[Notice] | None = None
        self._discovering = False

    @property
    def busy(self) -> bool:
        return self._mailbox is not None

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
        provider = self.provider
        self._start(lambda: _discover(provider))
        self._discovering = True
        self.provider_status = "Comprobando…"

    def select(self, model: str) -> None:
        self._idle()
        if model not in self.models:
            raise ModelNotFoundError()
        if self.session is None or self.session.model_id != model:
            self.session = ConversationSession(
                self.runtime, provider_id=self.provider.provider_id, model_id=model
            )

    def reset(self) -> None:
        self._idle()
        if self.session is not None:
            self.session.reset()

    def continuity(self, enabled: bool) -> None:
        self._idle()
        if self.session is not None:
            self.session.set_continuity(enabled)

    def send(self, message: str) -> None:
        self._idle()
        session = self.session
        if session is None or not self.can_send:
            raise ModelUnavailableError()
        if not message.strip() or len(message) > MAX_USER_CHARACTERS:
            raise ValueError("Mensaje vacío o demasiado largo.")
        self._start(lambda: _send(session, message))

    def poll(self) -> Notice | None:
        if self._mailbox is None:
            return None
        try:
            notice = self._mailbox.get_nowait()
        except Empty:
            return None
        self._mailbox = None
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
        self._mailbox = None
        self.session = None
