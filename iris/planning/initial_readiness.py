"""One explicit, non-executing inspection of a newly created conceptual Plan."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace

from iris.plan_control import (
    ControlDecision,
    ControlDecisionKind,
    ControlReason,
    PlanRunController,
    validate_control_decision_current,
)
from iris.plan_runs import (
    PlanRun,
    PlanRunCondition,
    PlanRunConditionResult,
    PlanRunFactory,
    StepAvailability,
    StepAvailabilityResult,
    StepProgressState,
    derive_availability,
    derive_run_condition,
    validate_plan_run,
)
from iris.planning.models import PlanningRequest, PlanningResult, PlanningStatus


@dataclass(frozen=True, slots=True)
class InitialReadiness:
    plan_run: PlanRun
    run_condition: PlanRunConditionResult
    step_availability: tuple[StepAvailabilityResult, ...]
    control_decision: ControlDecision


def inspect_initial_readiness(
    result: PlanningResult,
    *,
    factory: PlanRunFactory | None = None,
    controller: PlanRunController | None = None,
) -> InitialReadiness | None:
    """Build and validate one revision-zero Run and one current decision."""

    if type(result) is not PlanningResult or replace(result) != result:
        raise ValueError("invalid Planning result")
    if result.status is not PlanningStatus.PLAN_CREATED:
        if result.plan is not None:
            raise ValueError("non-plan result contains a Plan")
        return None
    plan = result.plan
    if plan is None:
        raise ValueError("PLAN_CREATED requires a Plan")
    run = (factory or PlanRunFactory()).create(plan)
    if type(run) is not PlanRun or replace(run) != run:
        raise ValueError("invalid initial Run")
    validate_plan_run(plan, run)
    if (
        run.plan_id != plan.plan_id
        or run.goal_id != result.goal_id
        or run.revision != 0
        or run.observations
        or run.blockers
        or len(run.step_progress) != len(plan.steps)
        or any(
            progress.state is not StepProgressState.NOT_STARTED or progress.evidence_ids
            for progress in run.step_progress
        )
    ):
        raise ValueError("Run is not an untouched initial revision")
    availability = derive_availability(plan, run)
    condition = derive_run_condition(plan, run)
    decision = (controller or PlanRunController()).decide(plan, run)
    if (
        type(condition) is not PlanRunConditionResult
        or replace(condition) != condition
        or type(decision) is not ControlDecision
        or replace(decision) != decision
        or any(
            type(item) is not StepAvailabilityResult or replace(item) != item
            for item in availability
        )
    ):
        raise ValueError("noncanonical readiness projection")
    validate_control_decision_current(plan, run, decision)
    ready = tuple(
        item.step_id
        for item in availability
        if item.availability is StepAvailability.READY
    )
    if (
        condition.run_id != run.run_id
        or condition.revision != run.revision
        or condition.condition is not PlanRunCondition.OPEN
        or {item.step_id for item in availability}
        != {step.step_id for step in plan.steps}
        or len(availability) != len(plan.steps)
        or availability != derive_availability(plan, run)
        or condition != derive_run_condition(plan, run)
        or decision.candidate_step_ids != tuple(sorted(ready))
        or decision.active_step_ids
        or (
            len(ready) == 1
            and (
                decision.kind is not ControlDecisionKind.STEP_SELECTED
                or decision.reason is not ControlReason.ONLY_READY_STEP
                or decision.selected_step_id != ready[0]
            )
        )
        or (
            len(ready) > 1
            and not (
                (
                    decision.kind is ControlDecisionKind.SELECTION_UNRESOLVED
                    and decision.reason is ControlReason.MULTIPLE_READY_UNRESOLVED
                )
                or (
                    decision.kind is ControlDecisionKind.STEP_SELECTED
                    and decision.reason is ControlReason.POLICY_SELECTED
                    and decision.selected_step_id in ready
                )
            )
        )
    ):
        raise ValueError("inconsistent initial readiness")
    return InitialReadiness(run, condition, availability, decision)


def readiness_json_document(
    planning_json: str,
    request: PlanningRequest,
    result_source: PlanningResult,
    readiness: InitialReadiness | None,
) -> str:
    """Wrap the existing validated Planning JSON without changing its contents."""

    planning = json.loads(planning_json)
    if type(planning) is not dict or set(planning) != {
        "format_version",
        "input",
        "planning_request",
        "planning_result",
    }:
        raise ValueError("invalid canonical Planning JSON")
    if (
        planning["format_version"] != "1.0"
        or planning["planning_request"] != request.to_data()
        or planning["planning_result"] != result_source.to_trace()
    ):
        raise ValueError("Planning JSON does not match the evaluated request")
    result = planning["planning_result"]
    if type(result) is not dict:
        raise ValueError("invalid canonical Planning result JSON")
    if (result.get("status") == PlanningStatus.PLAN_CREATED.value) != (
        readiness is not None
    ):
        raise ValueError("readiness does not match Planning status")
    if readiness is None:
        initial: dict[str, object] | None = None
    else:
        run = readiness.plan_run
        condition = readiness.run_condition
        decision = readiness.control_decision
        if (
            result.get("goal_id") != run.goal_id
            or type(result.get("plan")) is not dict
            or result["plan"].get("plan_id") != run.plan_id
            or condition.run_id != run.run_id
            or decision.run_id != run.run_id
            or decision.plan_id != run.plan_id
        ):
            raise ValueError("readiness JSON identities do not match Planning")
        initial = {
            "plan_run": run.to_data(),
            "run_condition": condition.to_data(),
            "step_availability": [
                item.to_data() for item in readiness.step_availability
            ],
            "control_decision": decision.to_data(),
        }
        expected = {
            "plan_run": {
                "run_id",
                "plan_id",
                "goal_id",
                "revision",
                "created_at",
                "updated_at",
                "step_progress",
                "observations",
                "blockers",
            },
            "run_condition": {"run_id", "revision", "condition"},
            "control_decision": {
                "plan_id",
                "run_id",
                "observed_revision",
                "kind",
                "reason",
                "provenance",
                "candidate_step_ids",
                "selected_step_id",
                "active_step_ids",
            },
        }
        for key, fields in expected.items():
            value = initial[key]
            if not isinstance(value, dict) or set(value) != fields:
                raise ValueError("unexpected readiness fields")
        run_data = initial["plan_run"]
        decision_data = initial["control_decision"]
        assert isinstance(run_data, dict) and isinstance(decision_data, dict)
        progress_data = run_data["step_progress"]
        provenance_data = decision_data["provenance"]
        if (
            type(progress_data) is not list
            or len(progress_data) != len(run.step_progress)
            or any(
                type(item) is not dict
                or set(item) != {"step_id", "state", "changed_at", "evidence_ids"}
                for item in progress_data
            )
            or run_data["observations"] != []
            or run_data["blockers"] != []
            or not isinstance(provenance_data, dict)
            or set(provenance_data)
            != {"controller_id", "controller_version", "policy_id", "policy_version"}
            or run_data["run_id"] != run.run_id
            or run_data["plan_id"] != run.plan_id
            or run_data["goal_id"] != run.goal_id
            or run_data["revision"] != run.revision
            or run_data["created_at"] != run.created_at.isoformat()
            or run_data["updated_at"] != run.updated_at.isoformat()
            or any(
                item["step_id"] != source.step_id
                or item["state"] != source.state.value
                or item["changed_at"] != source.changed_at.isoformat()
                or item["evidence_ids"] != []
                for item, source in zip(progress_data, run.step_progress, strict=True)
            )
            or initial["run_condition"]
            != {
                "run_id": condition.run_id,
                "revision": condition.revision,
                "condition": condition.condition.value,
            }
            or decision_data["plan_id"] != decision.plan_id
            or decision_data["run_id"] != decision.run_id
            or decision_data["observed_revision"] != decision.observed_revision
            or decision_data["kind"] != decision.kind.value
            or decision_data["reason"] != decision.reason.value
            or decision_data["candidate_step_ids"] != list(decision.candidate_step_ids)
            or decision_data["selected_step_id"] != decision.selected_step_id
            or decision_data["active_step_ids"] != list(decision.active_step_ids)
            or provenance_data
            != {
                "controller_id": decision.provenance.controller_id,
                "controller_version": decision.provenance.controller_version,
                "policy_id": decision.provenance.policy_id,
                "policy_version": decision.provenance.policy_version,
            }
        ):
            raise ValueError("unexpected nested readiness fields")
        if type(initial["step_availability"]) is not list or any(
            type(item) is not dict
            or set(item)
            != {
                "step_id",
                "availability",
                "explicit_blocker_ids",
                "failed_dependency_ids",
                "pending_dependency_ids",
            }
            for item in initial["step_availability"]
        ):
            raise ValueError("unexpected availability fields")
        availability_data = initial["step_availability"]
        if len(availability_data) != len(readiness.step_availability) or any(
            item["step_id"] != source.step_id
            or item["availability"] != source.availability.value
            or item["explicit_blocker_ids"] != list(source.explicit_blocker_ids)
            or item["failed_dependency_ids"] != list(source.failed_dependency_ids)
            or item["pending_dependency_ids"] != list(source.pending_dependency_ids)
            for item, source in zip(
                availability_data, readiness.step_availability, strict=True
            )
        ):
            raise ValueError("availability serialization mismatch")
    document: dict[str, object] = {
        "document_type": "planning_initial_readiness",
        "format_version": "1.0",
        "planning": planning,
        "initial_readiness": initial,
    }
    return json.dumps(
        document, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    )


def show_initial_readiness(
    result: PlanningResult,
    readiness: InitialReadiness | None,
    output_fn: Callable[[str], None],
    safe_text: Callable[[str], str],
) -> None:
    """Prepare all terminal lines before emitting the inspection."""

    lines = [f"Planning: {result.status.value} / {result.reason.value}"]
    if readiness is None:
        lines.append("Disponibilidad inicial: no hay Plan; no se creó PlanRun.")
    else:
        run = readiness.plan_run
        lines.extend(
            (
                f"Plan: {run.plan_id} | Goal: {run.goal_id}",
                f"PlanRun inicial: {run.run_id} | revisión: {run.revision}",
            )
        )
        for item in readiness.step_availability:
            pending = ", ".join(item.pending_dependency_ids) or "ninguna"
            failed = ", ".join(item.failed_dependency_ids) or "ninguna"
            lines.append(
                f"Paso {item.step_id}: {item.availability.value}; "
                f"dependencias pendientes: {pending}; fallidas: {failed}"
            )
        decision = readiness.control_decision
        lines.extend(
            (
                f"Condición inicial: {readiness.run_condition.condition.value}",
                f"Control: {decision.kind.value} / {decision.reason.value}",
                "Candidatos: " + (", ".join(decision.candidate_step_ids) or "ninguno"),
                "Paso seleccionado: " + (decision.selected_step_id or "ninguno"),
            )
        )
    lines.append("No se ejecutó ni autorizó ninguna acción.")
    for line in lines:
        output_fn(safe_text(line))
