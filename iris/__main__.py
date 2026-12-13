"""Current terminal entry point for IRIS."""

from __future__ import annotations

import argparse
import sys
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from time import monotonic
from typing import BinaryIO
from uuid import uuid4

from iris.capabilities import CapabilityRuntime
from iris.context import ContextEngine
from iris.core.request import Request
from iris.dispatch import CommandDispatcher, Dispatcher
from iris.intelligence import (
    MAX_CONTEXT_CHARACTERS,
    MAX_PREVIOUS_TURNS,
    ContextBindingError,
    ConversationBindingError,
    ConversationBusyError,
    ConversationDiscoveryContractError,
    ConversationDiscoveryError,
    ConversationLimitError,
    ConversationRouteBinder,
    ConversationRouteContractError,
    ConversationSession,
    IntelligenceRouteStatus,
    IntelligenceRuntime,
    ModelNotFoundError,
    ModelUnavailableError,
    ProviderContractError,
    ProviderNotFoundError,
    ProviderRegistry,
    UnsupportedConversationError,
)
from iris.intelligence.providers import OllamaOperationalError, OllamaProvider
from iris.intelligence.resource_comparison import (
    LocalResourceComparison,
    ResourceComparisonError,
    ResourceDelta,
)
from iris.intelligence.resource_comparison_intent import (
    ComparisonIntent,
    recognize_resource_comparison_intent,
)
from iris.intelligence.resource_intent import (
    ResourceIntent,
    recognize_resource_intent,
)
from iris.intelligence.system_awareness import (
    ConversationalSystemAwareness,
    SystemAwarenessError,
)
from iris.memory import ScopeKind
from iris.planning import (
    DeterministicPlanner,
    Goal,
    GoalProvenance,
    GoalScope,
    Plan,
    Planner,
    PlanningContextRequirement,
    PlanningReason,
    PlanningRequest,
    PlanningResult,
    PlanningStatus,
    PlanStep,
)
from iris.planning.context_stdin import (
    ContextInputError,
    SubmittedContextItem,
    build_context_snapshot,
    read_context_input,
)
from iris.planning.deterministic import _missing_context_requirements, _objective_key
from iris.planning.discovery_json import (
    catalog_json_document,
    requirements_json_document,
)
from iris.planning.guided_study import guide_study_step, validated_study_selection
from iris.planning.initial_readiness import (
    inspect_initial_readiness,
    readiness_json_document,
    show_initial_readiness,
)
from iris.planning.models import _constraint_conflicts
from iris.planning.public_json import planning_json_document
from iris.planning.strategy_manifest import (
    StrategyDescriptor,
    StrategyManifest,
    built_in_manifest,
)
from iris.router import DeterministicRouter
from iris.router.contracts import Router
from iris.router.models import RouteDecision


def main(
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    router: Router[Request, RouteDecision] | None = None,
    dispatcher: Dispatcher | None = None,
    chat_session: ConversationSession | None = None,
    system_awareness: ConversationalSystemAwareness | None = None,
    comparison_runtime: CapabilityRuntime | None = None,
    comparison_monotonic_clock: Callable[[], float] = monotonic,
    comparison_utc_clock: Callable[[], datetime] | None = None,
) -> None:
    """Run the minimal interactive CLI.

    Input/output callables are injectable so the real command loop can be
    verified without replacing the interface or adding a CLI framework.
    """

    active_router = router or DeterministicRouter()
    active_dispatcher = dispatcher or CommandDispatcher()

    output_fn("IRIS v0.1 iniciando...")
    output_fn("Hola Fernando. Soy IRIS.")
    output_fn("Modo: local")
    output_fn("Escribe 'estado', 'ayuda' o 'salir'.")

    if chat_session is not None:
        _chat_loop(
            chat_session,
            input_fn,
            output_fn,
            system_awareness,
            comparison_runtime=comparison_runtime,
            comparison_monotonic_clock=comparison_monotonic_clock,
            comparison_utc_clock=comparison_utc_clock,
        )

    while True:
        try:
            user_input = input_fn("IRIS> ")
        except (EOFError, KeyboardInterrupt):
            output_fn("\nIRIS apagándose.")
            break

        request = Request(content=user_input, source="cli")
        decision = active_router.route(request)
        result = active_dispatcher.dispatch(request, decision)
        output_fn(result.output)

        if result.exit_requested:
            break


def _chat_loop(
    session: ConversationSession,
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
    system_awareness: ConversationalSystemAwareness | None = None,
    *,
    comparison_runtime: CapabilityRuntime | None = None,
    comparison_monotonic_clock: Callable[[], float] = monotonic,
    comparison_utc_clock: Callable[[], datetime] | None = None,
) -> None:
    comparison = LocalResourceComparison(
        session,
        capability_runtime=comparison_runtime,
        monotonic_clock=comparison_monotonic_clock,
        utc_clock=comparison_utc_clock,
    )
    try:
        _chat_loop_active(session, input_fn, output_fn, system_awareness, comparison)
    finally:
        comparison.cancel()


def _chat_loop_active(
    session: ConversationSession,
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
    system_awareness: ConversationalSystemAwareness | None,
    comparison: LocalResourceComparison,
) -> None:
    output_fn(
        f"Chat local: {session.provider_id}/{session.model_id}. "
        "Usa /reiniciar para borrar la sesión o /salir para volver a IRIS."
    )
    while True:
        try:
            content = input_fn("IRIS chat> ")
        except (EOFError, KeyboardInterrupt):
            output_fn("Chat interrumpido. Volviendo a IRIS.")
            return
        command = content.strip()
        if command == "/salir":
            output_fn("Saliendo del chat. Volviendo a IRIS.")
            return
        if command == "/diagnostico":
            try:
                snapshot = session.diagnostic_snapshot()
            except ConversationBusyError:
                output_fn("Diagnóstico no disponible: la conversación está ocupada.")
                continue
            output_fn("Diagnóstico de conversación (sin comprobar disponibilidad):")
            output_fn(
                "Proveedor vinculado: "
                + _safe_terminal_text(snapshot.provider_id, allow_newline=False)
            )
            output_fn(
                "Modelo vinculado: "
                + _safe_terminal_text(snapshot.model_id, allow_newline=False)
            )
            output_fn(f"Turnos activos: {snapshot.active_turns}/{MAX_PREVIOUS_TURNS}")
            output_fn(
                f"Caracteres activos: {snapshot.active_characters}/"
                f"{MAX_CONTEXT_CHARACTERS} (solo mensajes retenidos; no son tokens)"
            )
            state = "activada" if snapshot.continuity_enabled else "desactivada"
            output_fn(f"Continuidad: {state}")
            output_fn(
                f"Revisión: {snapshot.revision}; generación: {snapshot.generation}"
            )
            output_fn("Disponibilidad actual del proveedor/modelo: no comprobada.")
            continue
        if command == "/reiniciar":
            session.reset()
            comparison.cancel()
            output_fn("Conversación temporal reiniciada.")
            output_fn("Continuidad desactivada.")
            continue
        if command == "/continuidad estado":
            state = "activada" if session.continuity_enabled else "desactivada"
            output_fn(f"Continuidad {state}; {session.completed_turns} turnos activos.")
            continue
        if command == "/continuidad activar":
            session.set_continuity(True)
            output_fn(
                "Continuidad activada. Los turnos antiguos podrán retirarse del "
                "contexto activo tras una respuesta válida; no se resumirán ni conservarán."
            )
            continue
        if command == "/continuidad desactivar":
            session.set_continuity(False)
            output_fn(
                "Continuidad desactivada. Los turnos ya retirados no se recuperan."
            )
            continue
        if command == "/continuidad" or command.startswith("/continuidad "):
            output_fn("Uso: /continuidad estado|activar|desactivar")
            continue
        parts = command.split(maxsplit=1)
        if parts and parts[0] == "/comparar":
            if _comparison_command(command, comparison, input_fn, output_fn):
                return
            continue
        if parts and parts[0] == "/recursos":
            if len(parts) == 1 or not parts[1].strip():
                output_fn("Uso: /recursos <pregunta sobre CPU y RAM>")
                continue
            if _resource_consultation(
                session, parts[1], input_fn, output_fn, system_awareness
            ):
                return
            continue
        if not command.startswith("/"):
            comparison_intent = recognize_resource_comparison_intent(content)
            if comparison_intent is ComparisonIntent.MATCH:
                if _compare_now(comparison, input_fn, output_fn):
                    return
                continue
            if comparison_intent is ComparisonIntent.CLARIFY:
                output_fn(
                    "Para comparar, pide explícitamente el uso actual de CPU o RAM "
                    "respecto a la base temporal; por ejemplo: "
                    '"¿Estoy usando más RAM que antes?". '
                    "Necesitas una base creada con /comparar base."
                )
                continue
            if comparison_intent is ComparisonIntent.REJECT:
                output_fn(
                    "Esa comparación no es compatible con la base local de CPU/RAM. "
                    "Solo puedo comparar dos lecturas puntuales autorizadas de este chat."
                )
                continue
        intent = (
            recognize_resource_intent(content)
            if not command.startswith("/")
            else ResourceIntent.NO_MATCH
        )
        if intent is ResourceIntent.CLARIFY_LOCAL_RESOURCE:
            output_fn(
                "Puedo consultar el uso actual de CPU y RAM de este equipo. "
                "Si eso es lo que necesitas, escribe una petición específica, "
                'por ejemplo: "Consulta cuánta RAM estoy usando".'
            )
            try:
                clarification = input_fn("Pregunta específica sobre CPU/RAM> ")
            except (EOFError, KeyboardInterrupt):
                output_fn("Aclaración cancelada. Volviendo a IRIS.")
                return
            if clarification.strip().startswith("/") or (
                recognize_resource_intent(clarification) is not ResourceIntent.MATCH
            ):
                output_fn(
                    "Aclaración cancelada; no se observaron recursos "
                    "ni se modificó el historial."
                )
                continue
            content = clarification
            intent = ResourceIntent.MATCH
        if intent is ResourceIntent.AMBIGUOUS:
            output_fn(
                "¿Quieres consultar el estado local de CPU/RAM o solo una explicación?"
            )
            try:
                clarification = input_fn("¿Consultar recursos locales? [sí/no]> ")
            except (EOFError, KeyboardInterrupt):
                output_fn("Consulta cancelada. Volviendo a IRIS.")
                return
            if clarification.strip().casefold() not in ("si", "sí"):
                output_fn("No se consultaron recursos; historial sin cambios.")
                continue
            intent = ResourceIntent.MATCH
        if intent is ResourceIntent.MATCH:
            output_fn("IRIS puede tomar una lectura local de CPU y RAM.")
            try:
                approval = input_fn(
                    "¿Autorizas observar estos recursos ahora? [sí/no]> "
                )
            except (EOFError, KeyboardInterrupt):
                output_fn("Observación no autorizada. Volviendo a IRIS.")
                return
            if approval.strip().casefold() not in ("si", "sí"):
                output_fn("Observación no autorizada; historial sin cambios.")
                continue
            if _resource_consultation(
                session, content, input_fn, output_fn, system_awareness
            ):
                return
            continue
        try:
            if not _ensure_conversation_window(session, content, input_fn, output_fn):
                continue
            result = session.send(content)
        except ConversationLimitError as exc:
            output_fn(f"Límite de chat: {exc}")
            continue
        except (
            ModelNotFoundError,
            ModelUnavailableError,
            ProviderNotFoundError,
            UnsupportedConversationError,
            ProviderContractError,
            OllamaOperationalError,
        ) as exc:
            output_fn(f"Chat no disponible: {_safe_terminal_text(str(exc))}")
            continue
        except ValueError as exc:
            output_fn(f"Mensaje inválido: {_safe_terminal_text(str(exc))}")
            continue
        except KeyboardInterrupt:
            output_fn("Inferencia interrumpida; historial sin cambios.")
            continue
        if not result.success:
            output_fn(
                f"Chat falló: {_failure_explanation(result.metadata)}"
                f"{_generation_diagnostic(result.metadata)}; "
                "historial sin cambios (no se confirmó un turno)."
            )
            continue
        if result.output is None:
            raise ProviderContractError("successful chat result lacks output")
        output_fn(_safe_terminal_text(result.output))
        _report_rollover(session, output_fn)


def _comparison_command(
    command: str,
    comparison: LocalResourceComparison,
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
) -> bool:
    """Handle only explicit local comparisons; true means leave chat mode."""

    if command == "/comparar estado":
        try:
            active = comparison.status()
        except ResourceComparisonError as exc:
            output_fn(f"Base no disponible: {_safe_terminal_text(str(exc))}.")
            return False
        output_fn("Base temporal activa." if active else "No hay base temporal válida.")
        return False
    if command == "/comparar cancelar":
        comparison.cancel()
        output_fn("Base temporal descartada.")
        return False
    if command not in ("/comparar base", "/comparar ahora"):
        output_fn("Uso: /comparar base|ahora|estado|cancelar")
        return False
    if command == "/comparar ahora":
        return _compare_now(comparison, input_fn, output_fn)
    try:
        stamp = comparison.stamp()
    except ResourceComparisonError as exc:
        output_fn(f"Comparación no disponible: {_safe_terminal_text(str(exc))}.")
        return False
    output_fn(
        "Se tomará una lectura local de CPU/RAM y se conservará solo en "
        "memoria de este chat, hasta 10 minutos, para una comparación explícita. "
        "No se enviará al modelo."
    )
    prompt = "¿Autorizas esta lectura y retención temporal? [sí/no]> "
    try:
        answer = input_fn(prompt)
    except (EOFError, KeyboardInterrupt):
        output_fn("Comparación no autorizada. Volviendo a IRIS.")
        return True
    if answer.strip().casefold() not in ("si", "sí"):
        output_fn("Comparación no autorizada; no se tomó ninguna lectura nueva.")
        return False
    try:
        observation = comparison.establish(stamp)
        output_fn(
            "Base temporal guardada en memoria (system.status): "
            f"CPU {observation.cpu_percent} %, RAM usada "
            f"{observation.ram_used_gb} GiB / {observation.ram_total_gb} GiB; "
            f"captura UTC {observation.captured_at.isoformat()}."
        )
    except ResourceComparisonError as exc:
        output_fn(f"Comparación no disponible: {_safe_terminal_text(str(exc))}.")
    return False


def _compare_now(
    comparison: LocalResourceComparison,
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
) -> bool:
    """Share WP072's second-reading authorization and execution path."""

    try:
        stamp = comparison.stamp()
        if not comparison.status():
            output_fn("No hay base temporal válida; usa /comparar base primero.")
            return False
    except ResourceComparisonError as exc:
        output_fn(f"Comparación no disponible: {_safe_terminal_text(str(exc))}.")
        return False
    output_fn(
        "Se tomará una nueva lectura local de CPU y RAM para compararla con "
        "la base temporal de este chat. El resultado quedará aquí y no se "
        "enviará al modelo. Una comparación exitosa consumirá la base."
    )
    try:
        answer = input_fn("¿Autorizas esta segunda lectura? [sí/no]> ")
    except (EOFError, KeyboardInterrupt):
        output_fn("Comparación no autorizada. Volviendo a IRIS.")
        return True
    if answer.strip().casefold() not in ("si", "sí"):
        output_fn("Comparación no autorizada; no se tomó ninguna lectura nueva.")
        return False
    try:
        delta = comparison.compare_now(stamp)
        _show_resource_delta(delta, output_fn)
    except ResourceComparisonError as exc:
        output_fn(f"Comparación no disponible: {_safe_terminal_text(str(exc))}.")
    return False


def _show_resource_delta(
    delta: ResourceDelta, output_fn: Callable[[str], None]
) -> None:
    """Render only the two readings and their arithmetic differences."""

    output_fn("Comparación local de dos observaciones (system.status):")
    output_fn(
        f"Base UTC {delta.baseline.captured_at.isoformat()}: "
        f"CPU {delta.baseline.cpu_percent} %, RAM usada "
        f"{delta.baseline.ram_used_gb} GiB / {delta.baseline.ram_total_gb} GiB."
    )
    output_fn(
        f"Actual UTC {delta.current.captured_at.isoformat()}: "
        f"CPU {delta.current.cpu_percent} %, RAM usada "
        f"{delta.current.ram_used_gb} GiB / {delta.current.ram_total_gb} GiB."
    )
    output_fn(
        f"Diferencia CPU: {delta.cpu_delta_pp:+.1f} puntos porcentuales; "
        f"RAM usada: {delta.ram_delta_gib:+.2f} GiB."
    )
    output_fn("Son dos mediciones puntuales; no establecen tendencia ni causa.")


def _resource_consultation(
    session: ConversationSession,
    question: str,
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
    system_awareness: ConversationalSystemAwareness | None,
) -> bool:
    """Run the existing one-capture, one-disclosure CLI flow for either entry.

    Return true only when an interrupted disclosure should leave chat mode.
    The caller owns any preliminary observation confirmation.
    """

    if not _ensure_conversation_window(session, question, input_fn, output_fn):
        return False
    awareness = system_awareness or ConversationalSystemAwareness()
    try:
        consultation = awareness.prepare(session, question)
    except (
        SystemAwarenessError,
        ContextBindingError,
        ConversationLimitError,
        ValueError,
    ) as exc:
        output_fn(
            f"Consulta de recursos no disponible: {_safe_terminal_text(str(exc))}"
        )
        return False
    observation = consultation.observation
    output_fn("IRIS — Observación local (system.status):")
    output_fn(f"CPU: {_format_resource(observation.cpu_percent, '%')}")
    output_fn(f"RAM utilizada: {_format_resource(observation.ram_used_gb, 'GiB')}")
    output_fn(f"RAM total: {_format_resource(observation.ram_total_gb, 'GiB')}")
    output_fn(f"Captura (UTC): {observation.captured_at.isoformat()}")
    if consultation.proposal is None:
        missing = (
            name
            for name in ("cpu_percent", "ram_used_gb", "ram_total_gb")
            if getattr(observation, name) is None
        )
        output_fn(
            "Medición incompleta o inválida ("
            + ", ".join(missing)
            + "); no se enviará contexto al modelo."
        )
        return False
    proposal = consultation.proposal
    output_fn(
        "Divulgación propuesta al modelo local "
        f"{_safe_terminal_text(proposal.provider_id)}/"
        f"{_safe_terminal_text(proposal.model_id)}:"
    )
    output_fn(
        "Se enviarán estos datos y metadatos exactos como información, no instrucciones:"
    )
    output_fn(_safe_terminal_text(proposal.payload.section))
    try:
        answer = input_fn("¿Autorizas esta divulgación para un turno? [sí/no]> ")
    except (EOFError, KeyboardInterrupt):
        output_fn("Divulgación no autorizada. Volviendo a IRIS.")
        return True
    if answer.strip().casefold() not in ("si", "sí"):
        output_fn("Divulgación no autorizada; historial sin cambios.")
        return False
    try:
        result = awareness.send_approved(session, proposal)
    except ContextBindingError:
        output_fn(
            "Divulgación no válida: la propuesta o aprobación ya no corresponde "
            "al turno; la observación local se mostró, pero no se confirmó un turno."
        )
        return False
    except (
        ConversationLimitError,
        ModelNotFoundError,
        ModelUnavailableError,
        ProviderNotFoundError,
        UnsupportedConversationError,
        ProviderContractError,
        OllamaOperationalError,
        ValueError,
    ) as exc:
        output_fn(
            f"Explicación no disponible: {_safe_terminal_text(str(exc))}; historial sin cambios."
        )
        return False
    except KeyboardInterrupt:
        output_fn("Inferencia interrumpida; historial sin cambios.")
        return False
    if not result.success:
        output_fn(
            f"Modelo falló: {_failure_explanation(result.metadata)}"
            f"{_generation_diagnostic(result.metadata)}; "
            "historial sin cambios (no se confirmó un turno)."
        )
        return False
    if result.output is None:
        raise ProviderContractError("successful chat result lacks output")
    output_fn(_safe_terminal_text(result.output))
    _report_rollover(session, output_fn)
    return False


def _ensure_conversation_window(
    session: ConversationSession,
    content: str,
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
) -> bool:
    """Offer one session-policy choice before inference or resource capture."""

    try:
        session.prepare_window(content)
        return True
    except ConversationLimitError as exc:
        if not session.can_rollover(content):
            output_fn(f"Límite de chat: {exc}")
            return False
        output_fn(
            "La ventana activa está llena. Continuar retirará turnos completos "
            "antiguos solo después de una respuesta válida; no se conservarán."
        )
        try:
            answer = input_fn("¿Activar continuidad para esta sesión? [sí/no]> ")
        except (EOFError, KeyboardInterrupt):
            output_fn("Continuidad no autorizada; historial sin cambios.")
            return False
        if answer.strip().casefold() not in ("si", "sí"):
            output_fn("Continuidad no autorizada; historial sin cambios.")
            return False
        session.set_continuity(True)
        output_fn("Continuidad activada para esta sesión temporal.")
        return True
    except ValueError as exc:
        output_fn(f"Mensaje inválido: {_safe_terminal_text(str(exc))}")
        return False


def _report_rollover(
    session: ConversationSession, output_fn: Callable[[str], None]
) -> None:
    if session.last_commit_evictions:
        count = session.last_commit_evictions
        action = (
            "se retiró 1 turno antiguo"
            if count == 1
            else f"se retiraron {count} turnos antiguos"
        )
        output_fn(f"Contexto actualizado: {action} de la ventana activa.")


def _safe_terminal_text(
    value: str, *, encoding: str | None = None, allow_newline: bool = True
) -> str:
    """Escape control and formatting characters in untrusted model text."""

    safe = "".join(
        character
        if (character == "\n" and allow_newline)
        or not unicodedata.category(character).startswith("C")
        else ascii(character)[1:-1]
        for character in value
    )
    # Windows terminals may use a legacy code page. Preserve the transcript and
    # render unencodable characters visibly instead of crashing the CLI.
    codec = encoding or sys.stdout.encoding or "utf-8"
    return safe.encode(codec, errors="backslashreplace").decode(codec)


def _format_resource(value: float | None, unit: str) -> str:
    return "No disponible" if value is None else f"{value} {unit}"


def _generation_diagnostic(metadata: Mapping[str, object]) -> str:
    """Display only validated operational facts, never prompts or reasoning."""

    details: list[str] = []
    reason = metadata.get("ollama.done_reason")
    if isinstance(reason, str) and reason in ("stop", "length"):
        details.append(f"fin={reason}")
    for key, label in (
        ("ollama.eval_count", "tokens generados"),
        ("ollama.prompt_eval_count", "tokens de entrada"),
    ):
        value = metadata.get(key)
        if (
            isinstance(value, int)
            and not isinstance(value, bool)
            and 0 <= value <= 1_000_000_000
        ):
            details.append(f"{label}={value}")
    return " [" + ", ".join(details) + "]" if details else ""


def _failure_explanation(metadata: Mapping[str, object]) -> str:
    """Explain only known failure categories; metadata is not trusted prose."""

    kind = metadata.get("failure_kind")
    explanations = {
        "provider_unavailable": "No se pudo contactar al proveedor",
        "timeout": "La operación superó el tiempo de espera",
        "incomplete_generation": "No se obtuvo una respuesta completa y utilizable",
        "unsupported_direct_mode": "El modelo no admite el modo directo solicitado",
        "protocol_error": "La respuesta del proveedor incumplió el contrato esperado",
        "model_not_found": "El proveedor no expuso el modelo seleccionado",
    }
    return (
        explanations.get(
            kind, "La operación falló; no se estableció una causa específica"
        )
        if isinstance(kind, str)
        else "La operación falló; no se estableció una causa específica"
    )


def _planning_objective(value: str) -> str:
    """Validate a single literal objective before constructing Planning state."""

    if any(unicodedata.category(character).startswith("C") for character in value):
        raise argparse.ArgumentTypeError("el objetivo contiene caracteres de control")
    objective = value.strip()
    if not objective:
        raise argparse.ArgumentTypeError("el objetivo no puede estar vacío")
    if len(objective) > 160:
        raise argparse.ArgumentTypeError("el objetivo excede 160 caracteres")
    return objective


def _planning_model_id(value: str) -> str:
    if (
        not value
        or value != value.strip()
        or len(value) > 160
        or any(unicodedata.category(character).startswith("C") for character in value)
    ):
        raise argparse.ArgumentTypeError("identificador de modelo inválido")
    return value


def _validated_planning_result(
    value: object, request: PlanningRequest
) -> PlanningResult:
    """Reject a foreign or mutated result before presenting any success."""

    if type(value) is not PlanningResult:
        raise ValueError("planner returned a noncanonical result")
    if replace(value) != value:
        raise ValueError("planner returned a malformed result")
    if (
        value.planning_request_id != request.planning_request_id
        or value.goal_id != request.goal.goal_id
        or value.created_at < request.created_at
    ):
        raise ValueError("planner result does not match this request")
    if (
        value.reason is PlanningReason.CONFLICTING_CONSTRAINTS
        and not request.goal.constraints
    ):
        raise ValueError("planner reported conflicts without supplied constraints")
    plan = value.plan
    if plan is not None:
        if (
            type(plan) is not Plan
            or replace(plan) != plan
            or plan.goal_id != request.goal.goal_id
            or any(replace(step) != step for step in plan.steps)
        ):
            raise ValueError("planner returned a noncanonical plan")
    return value


def _validated_selected_result(
    result: PlanningResult, request: PlanningRequest, descriptor: StrategyDescriptor
) -> None:
    """Bind a selected rule to the plan actually returned by the planner."""

    rule = descriptor.rule
    if _objective_key(request.goal.objective) != _objective_key(rule.objective):
        raise ValueError("selected strategy objective is inconsistent")
    conflicts = _constraint_conflicts(request.goal.constraints)
    if conflicts:
        if (
            result.status is not PlanningStatus.UNSATISFIABLE
            or result.reason is not PlanningReason.CONFLICTING_CONSTRAINTS
            or result.constraint_conflicts != conflicts
        ):
            raise ValueError("selected strategy constraints are inconsistent")
        return
    missing = _missing_context_requirements(rule, request.context)
    if missing:
        if (
            result.status is not PlanningStatus.INSUFFICIENT_CONTEXT
            or result.reason is not PlanningReason.MISSING_REQUIRED_CONTEXT
            or result.missing_context != missing
        ):
            raise ValueError("selected strategy result is inconsistent")
    elif rule.steps:
        if (
            result.status is not PlanningStatus.PLAN_CREATED
            or result.reason is not PlanningReason.DECOMPOSITION_CREATED
            or result.plan is None
            or result.plan.steps != rule.steps
            or result.plan.assumptions != rule.assumptions
        ):
            raise ValueError("selected strategy plan is inconsistent")
    elif (
        result.status is not PlanningStatus.NO_PLAN_REQUIRED
        or result.reason is not PlanningReason.DECOMPOSITION_UNNECESSARY
    ):
        raise ValueError("selected strategy result is inconsistent")


def _validated_objective_result(
    result: PlanningResult, request: PlanningRequest, manifest: StrategyManifest
) -> None:
    """Apply the planner's objective match to JSON result validation."""

    objective_key = _objective_key(request.goal.objective)
    match = next(
        (
            descriptor
            for descriptor in manifest.entries
            if _objective_key(descriptor.rule.objective) == objective_key
        ),
        None,
    )
    if match is not None:
        _validated_selected_result(result, request, match)
        return
    conflicts = _constraint_conflicts(request.goal.constraints)
    if conflicts:
        if (
            result.status is not PlanningStatus.UNSATISFIABLE
            or result.reason is not PlanningReason.CONFLICTING_CONSTRAINTS
            or result.constraint_conflicts != conflicts
        ):
            raise ValueError("objective result contradicts constraint precedence")
    elif (
        result.status is not PlanningStatus.UNSATISFIABLE
        or result.reason is not PlanningReason.NO_REGISTERED_STRATEGY
    ):
        raise ValueError("objective result contradicts registered rules")


def _format_planning_requirement(item: PlanningContextRequirement) -> str:
    scope = item.scope.kind.value
    if item.scope.identifier is not None:
        scope += ":" + item.scope.identifier
    return (
        "kind="
        + _safe_terminal_text(item.kind, allow_newline=False)
        + ", key="
        + _safe_terminal_text(item.key, allow_newline=False)
        + ", scope="
        + _safe_terminal_text(scope, allow_newline=False)
    )


def _show_planning_requirements(
    descriptor: StrategyDescriptor, output_fn: Callable[[str], None]
) -> None:
    output_fn(
        "Estrategia: "
        + _safe_terminal_text(descriptor.strategy_id, allow_newline=False)
    )
    output_fn(
        "Objetivo: "
        + _safe_terminal_text(descriptor.rule.objective, allow_newline=False)
    )
    if not descriptor.rule.required_context:
        output_fn("Requisitos de contexto: ninguno.")
        return
    output_fn("Requisitos de contexto:")
    for item in descriptor.rule.required_context:
        output_fn("- " + _format_planning_requirement(item))


def _show_planning_result(
    request: PlanningRequest,
    result: PlanningResult,
    output_fn: Callable[[str], None],
) -> None:
    output_fn(
        "Objetivo: " + _safe_terminal_text(request.goal.objective, allow_newline=False)
    )
    if result.status is PlanningStatus.PLAN_CREATED:
        assert result.plan is not None
        output_fn("Plan conceptual propuesto:")
        for step in result.plan.steps:
            output_fn(
                f"{_safe_terminal_text(step.step_id, allow_newline=False)}. "
                + _safe_terminal_text(step.objective, allow_newline=False)
            )
            output_fn(
                "   Resultado esperado: "
                + _safe_terminal_text(step.expected_outcome, allow_newline=False)
            )
        output_fn("No se ejecutó ninguna acción ni se completó la tarea.")
    elif result.status is PlanningStatus.NO_PLAN_REQUIRED:
        output_fn(
            "La estrategia registrada no requiere descomposición; "
            "esto no confirma que la tarea esté completada."
        )
    elif result.status is PlanningStatus.INSUFFICIENT_CONTEXT:
        output_fn(
            "La estrategia configurada requiere información no proporcionada; "
            "no se consultó contexto automáticamente."
        )
        for item in result.missing_context:
            output_fn("- " + _format_planning_requirement(item))
    elif result.reason is PlanningReason.NO_REGISTERED_STRATEGY:
        output_fn(
            "No hay una estrategia registrada para este objetivo; "
            "esto no significa que sea imposible."
        )
    elif result.reason is PlanningReason.CONFLICTING_CONSTRAINTS:
        output_fn(
            "Las restricciones proporcionadas son incompatibles; no se creó plan."
        )
    else:
        raise ValueError("unrecognized planning result")


def _run_explicit_planning(
    objective: str,
    output_fn: Callable[[str], None],
    *,
    planner: Planner | None = None,
    clock: Callable[[], datetime] | None = None,
    id_factory: Callable[[], str] | None = None,
    manifest: StrategyManifest | None = None,
    selected: StrategyDescriptor | None = None,
    json_format: bool = False,
    context_items: tuple[SubmittedContextItem, ...] | None = None,
    context_engine: ContextEngine | None = None,
    inspect_start: bool = False,
    guide_start: bool = False,
    guided_model_id: str | None = None,
    input_fn: Callable[[str], str] = input,
    guided_runtime_factory: Callable[[], IntelligenceRuntime] | None = None,
) -> None:
    """Build one traceable request, evaluate once, render, then stop."""

    now = clock or (lambda: datetime.now(UTC))
    new_id = id_factory or (lambda: uuid4().hex)
    json_text: str | None = None
    guided_step: PlanStep | None = None
    try:
        request_id, goal_id, planning_request_id = (
            new_id(),
            new_id(),
            new_id(),
        )
        if len({request_id, goal_id, planning_request_id}) != 3:
            raise ValueError("planning identities must be distinct")
        user_request = Request(
            content=selected.strategy_id if selected is not None else objective,
            source="cli",
            request_id=request_id,
            metadata=(
                {"input_mode": "strategy_id", "strategy_id": selected.strategy_id}
                if selected is not None
                else {}
            ),
        )
        goal = Goal(
            goal_id=goal_id,
            objective=objective,
            scope=GoalScope(ScopeKind.TASK, user_request.request_id),
            provenance=GoalProvenance("request", user_request.request_id, None),
        )
        context_snapshot = None
        if context_items is not None:
            if selected is None or not json_format:
                raise ValueError("context submission requires JSON strategy selection")
            context_snapshot = build_context_snapshot(
                request_id=user_request.request_id,
                items=context_items,
                candidate_id_factory=new_id,
                created_at=now(),
                engine=context_engine
                if context_engine is not None
                else ContextEngine(),
            )
            if any(
                item.candidate_id in {request_id, goal_id, planning_request_id}
                for item in context_snapshot.items
            ):
                raise ValueError("candidate identity overlaps Planning identities")
        planning_request = PlanningRequest(
            planning_request_id=planning_request_id,
            goal=goal,
            created_at=now(),
            context=context_snapshot,
        )
        selected_planner: Planner = planner or DeterministicPlanner(
            (manifest or built_in_manifest()).rules, clock=now
        )
        result = _validated_planning_result(
            selected_planner.plan(planning_request), planning_request
        )
        if selected is not None:
            _validated_selected_result(result, planning_request, selected)
        if inspect_start and selected is None:
            _validated_objective_result(
                result, planning_request, manifest or built_in_manifest()
            )
        readiness = (
            inspect_initial_readiness(result) if inspect_start or guide_start else None
        )
        if guide_start:
            if selected is None:
                raise ValueError("guided study requires a selected strategy")
            guided_step = validated_study_selection(selected, result, readiness)
        if json_format:
            if selected is None and not inspect_start:
                _validated_objective_result(
                    result, planning_request, manifest or built_in_manifest()
                )
            json_text = planning_json_document(
                user_request,
                planning_request,
                result,
                strategy_id=None if selected is None else selected.strategy_id,
            )
            if type(json_text) is not str:
                raise ValueError("JSON serializer returned a non-string")
            if inspect_start:
                json_text = readiness_json_document(
                    json_text, planning_request, result, readiness
                )
    except ValueError as exc:
        raise SystemExit(
            "Planificación no disponible: contrato de planificación inválido."
        ) from exc
    except Exception as exc:
        if not json_format and not inspect_start and not guide_start:
            raise
        diagnostic = (
            "Planificación no disponible: inspección inicial inválida."
            if inspect_start or guide_start
            else "Planificación no disponible: salida JSON inválida."
        )
        raise SystemExit(diagnostic) from exc
    if guide_start:
        assert guided_step is not None
        guide_study_step(
            guided_step,
            input_fn=input_fn,
            output_fn=output_fn,
            safe_text=lambda value: _safe_terminal_text(value, allow_newline=True),
            model_id=guided_model_id,
            runtime_factory=guided_runtime_factory,
        )
        return
    if json_text is not None:
        output_fn(json_text)
        return
    if selected is not None:
        output_fn(
            "Estrategia seleccionada: "
            + _safe_terminal_text(selected.strategy_id, allow_newline=False)
        )
    _show_planning_result(planning_request, result, output_fn)
    if inspect_start:
        show_initial_readiness(
            result,
            readiness,
            output_fn,
            lambda value: _safe_terminal_text(value, allow_newline=False),
        )


def entrypoint(
    argv: Sequence[str] | None = None,
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    planning_planner: Planner | None = None,
    planning_clock: Callable[[], datetime] | None = None,
    planning_id_factory: Callable[[], str] | None = None,
    planning_manifest: StrategyManifest | None = None,
    planning_context_stream: BinaryIO | None = None,
    planning_context_engine: ContextEngine | None = None,
    guided_runtime_factory: Callable[[], IntelligenceRuntime] | None = None,
) -> None:
    """Parse explicit commands while preserving bare legacy IRIS."""

    arguments = sys.argv[1:] if argv is None else argv
    if not arguments:
        main(input_fn=input_fn, output_fn=output_fn)
        return
    parser = argparse.ArgumentParser(prog="iris")
    commands = parser.add_subparsers(dest="command", required=True)
    chat = commands.add_parser("chat", help="conversación textual local con Ollama")
    selection = chat.add_mutually_exclusive_group(required=True)
    selection.add_argument("--model", help="modelo Ollama instalado")
    selection.add_argument(
        "--select", action="store_true", help="recomendar un modelo local"
    )
    chat.add_argument(
        "--direct",
        action="store_true",
        help="generación directa si el modelo la admite",
    )
    planning = commands.add_parser(
        "planificar", help="plan conceptual limitado, sin ejecución"
    )
    modes = planning.add_mutually_exclusive_group(required=True)
    modes.add_argument(
        "--objetivo",
        action="append",
        type=_planning_objective,
        help="objetivo explícito (máximo 160 caracteres)",
    )
    modes.add_argument(
        "--listar",
        action="append_const",
        const=True,
        help="listar estrategias incorporadas",
    )
    modes.add_argument(
        "--estrategia", action="append", help="identificador exacto de estrategia"
    )
    modes.add_argument(
        "--requisitos", action="append", help="mostrar requisitos de una estrategia"
    )
    planning.add_argument(
        "--formato", action="append", choices=("json",), help="salida JSON 1.0"
    )
    planning.add_argument(
        "--contexto-stdin",
        action="append_const",
        const=True,
        help="leer contexto JSON explícito para una estrategia que declare requisitos",
    )
    planning.add_argument(
        "--inspeccionar-inicio",
        action="append_const",
        const=True,
        help="inspeccionar el PlanRun inicial sin ejecutar pasos",
    )
    planning.add_argument(
        "--guiar-inicio",
        action="append_const",
        const=True,
        help="preparar el primer paso conceptual de estudio sin registrar progreso",
    )
    planning.add_argument(
        "--asistencia-ia",
        action="append_const",
        const=True,
        help="solicitar una sugerencia local tras aprobar el mensaje exacto",
    )
    planning.add_argument(
        "--modelo",
        action="append",
        type=_planning_model_id,
        help="modelo Ollama explícito para --asistencia-ia",
    )
    parsed = parser.parse_args(arguments)
    if parsed.command == "planificar":
        if parsed.guiar_inicio is not None:
            if len(parsed.guiar_inicio) != 1:
                parser.error("especifica --guiar-inicio una sola vez")
            if (
                parsed.estrategia is None
                or parsed.objetivo is not None
                or parsed.listar is not None
                or parsed.requisitos is not None
                or parsed.inspeccionar_inicio is not None
                or parsed.formato is not None
                or parsed.contexto_stdin is not None
            ):
                parser.error("--guiar-inicio requiere solo --estrategia estudio")
        if parsed.asistencia_ia is not None:
            if len(parsed.asistencia_ia) != 1 or parsed.guiar_inicio is None:
                parser.error("--asistencia-ia requiere --guiar-inicio una sola vez")
            if parsed.modelo is None or len(parsed.modelo) != 1:
                parser.error("--asistencia-ia requiere exactamente un --modelo")
        elif parsed.modelo is not None:
            parser.error("--modelo requiere --asistencia-ia")
        if parsed.objetivo is not None and len(parsed.objetivo) != 1:
            parser.error("especifica exactamente un --objetivo")
        if parsed.listar is not None and len(parsed.listar) != 1:
            parser.error("especifica --listar una sola vez")
        if parsed.estrategia is not None and len(parsed.estrategia) != 1:
            parser.error("especifica exactamente una --estrategia")
        if parsed.requisitos is not None and len(parsed.requisitos) != 1:
            parser.error("especifica exactamente un --requisitos")
        if parsed.formato is not None:
            if len(parsed.formato) != 1:
                parser.error("especifica --formato una sola vez")
        if parsed.contexto_stdin is not None:
            if len(parsed.contexto_stdin) != 1:
                parser.error("especifica --contexto-stdin una sola vez")
            if parsed.estrategia is None or parsed.formato is None:
                parser.error("--contexto-stdin requiere --estrategia y --formato json")
        if parsed.inspeccionar_inicio is not None:
            if len(parsed.inspeccionar_inicio) != 1:
                parser.error("especifica --inspeccionar-inicio una sola vez")
            if parsed.listar is not None or parsed.requisitos is not None:
                parser.error("--inspeccionar-inicio requiere --objetivo o --estrategia")
        try:
            manifest = planning_manifest or built_in_manifest()
            manifest = StrategyManifest(manifest.entries)
        except (AttributeError, TypeError, ValueError) as exc:
            raise SystemExit(
                "Planificación no disponible: manifiesto inválido."
            ) from exc
        if parsed.listar is not None:
            if parsed.formato is not None:
                try:
                    document = catalog_json_document(manifest)
                except Exception as exc:
                    raise SystemExit(
                        "Planificación no disponible: catálogo JSON inválido."
                    ) from exc
                output_fn(document)
                return
            for descriptor in manifest.entries:
                output_fn(
                    "Estrategia: "
                    + _safe_terminal_text(descriptor.strategy_id, allow_newline=False)
                    + " — "
                    + _safe_terminal_text(descriptor.description, allow_newline=False)
                    + " | Objetivo: "
                    + _safe_terminal_text(
                        descriptor.rule.objective, allow_newline=False
                    )
                )
            return
        if parsed.requisitos is not None:
            requirement_descriptor = manifest.resolve(parsed.requisitos[0])
            if requirement_descriptor is None:
                parser.error("identificador de estrategia no registrado")
            if parsed.formato is not None:
                try:
                    document = requirements_json_document(
                        manifest, requirement_descriptor.strategy_id
                    )
                except Exception as exc:
                    raise SystemExit(
                        "Planificación no disponible: requisitos JSON inválidos."
                    ) from exc
                output_fn(document)
                return
            _show_planning_requirements(requirement_descriptor, output_fn)
            return
        selected = None
        if parsed.estrategia is not None:
            selected = manifest.resolve(parsed.estrategia[0])
            if selected is None:
                parser.error("identificador de estrategia no registrado")
            if parsed.guiar_inicio is not None and selected.strategy_id != "estudio":
                parser.error("--guiar-inicio solo admite la estrategia estudio")
        context_items = None
        if parsed.contexto_stdin is not None:
            if selected is None or not selected.rule.required_context:
                parser.error("la estrategia no declara requisitos de contexto")
            try:
                requirements_json_document(manifest, selected.strategy_id)
            except Exception as exc:
                raise SystemExit(
                    "Planificación no disponible: manifiesto inválido."
                ) from exc
            try:
                context_items = read_context_input(
                    planning_context_stream
                    if planning_context_stream is not None
                    else sys.stdin.buffer,
                    selected,
                )
            except ContextInputError:
                parser.error("documento de contexto inválido")
            except Exception as exc:
                raise SystemExit(
                    "Planificación no disponible: lectura de contexto fallida."
                ) from exc
        _run_explicit_planning(
            selected.rule.objective if selected is not None else parsed.objetivo[0],
            output_fn,
            planner=planning_planner,
            clock=planning_clock,
            id_factory=planning_id_factory,
            manifest=manifest,
            selected=selected,
            json_format=parsed.formato is not None,
            context_items=context_items,
            context_engine=planning_context_engine,
            inspect_start=parsed.inspeccionar_inicio is not None,
            guide_start=parsed.guiar_inicio is not None,
            guided_model_id=parsed.modelo[0] if parsed.modelo is not None else None,
            input_fn=input_fn,
            guided_runtime_factory=guided_runtime_factory
            or (lambda: IntelligenceRuntime(ProviderRegistry([OllamaProvider()]))),
        )
        return
    if parsed.command == "chat":
        provider = (
            OllamaProvider(direct_generation=True)
            if parsed.direct
            else OllamaProvider()
        )
        registry = ProviderRegistry([provider])
        if parsed.select:
            session = _select_chat_session(registry, input_fn, output_fn)
            if session is not None and parsed.direct:
                try:
                    provider.verify_direct_model(session.model_id)
                except OllamaOperationalError as exc:
                    output_fn(
                        f"Modo directo no disponible: {_safe_terminal_text(str(exc))}"
                    )
                    return
            main(input_fn=input_fn, output_fn=output_fn, chat_session=session)
            return
        runtime = IntelligenceRuntime(registry)
        if parsed.direct:
            try:
                provider.verify_direct_model(parsed.model)
            except OllamaOperationalError as exc:
                output_fn(
                    f"Modo directo no disponible: {_safe_terminal_text(str(exc))}"
                )
                return
        main(
            input_fn=input_fn,
            output_fn=output_fn,
            chat_session=ConversationSession(
                runtime,
                provider_id=provider.provider_id,
                model_id=parsed.model,
            ),
        )


def _select_chat_session(
    registry: ProviderRegistry,
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
) -> ConversationSession | None:
    """Recommend, confirm and revalidate before creating a temporary chat."""

    binder = ConversationRouteBinder(registry)
    try:
        proposal = binder.propose()
    except (
        ConversationDiscoveryError,
        ConversationDiscoveryContractError,
        ConversationRouteContractError,
    ) as exc:
        output_fn(f"Selección no disponible: {_safe_terminal_text(str(exc))}")
        return None
    output_fn(_safe_terminal_text(proposal.explanation))
    if proposal.route.status is IntelligenceRouteStatus.UNSATISFIED:
        output_fn("No hay un modelo local compatible; no se creó una sesión.")
        return None
    identity = proposal.selected_identity
    if identity is None:
        raise RuntimeError("satisfied route lacks a selected identity")
    while True:
        try:
            answer = input_fn(
                "¿Usar "
                f"{_safe_terminal_text(identity[0])}/"
                f"{_safe_terminal_text(identity[1])} para un chat temporal? [si/no]> "
            )
        except (EOFError, KeyboardInterrupt):
            output_fn("Selección cancelada; no se creó una sesión.")
            return None
        if answer.strip().lower() == "no":
            output_fn("Selección cancelada; no se creó una sesión.")
            return None
        if answer.strip().lower() == "si":
            break
        output_fn("Responde 'si' o 'no'.")
    try:
        session = binder.bind(proposal)
    except (
        ConversationDiscoveryError,
        ConversationDiscoveryContractError,
        ConversationBindingError,
    ) as exc:
        output_fn(f"Revalidación falló: {_safe_terminal_text(str(exc))}")
        return None
    output_fn(
        f"Modelo confirmado: {_safe_terminal_text(session.provider_id)}/"
        f"{_safe_terminal_text(session.model_id)}. "
        "El chat comenzará al enviar un mensaje."
    )
    return session


if __name__ == "__main__":
    entrypoint()
