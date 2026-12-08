"""Public and adversarial initial Planning readiness integration."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from iris import __main__ as cli
from iris.memory import MemoryScope, ScopeKind
from iris.plan_control import ControlDecisionKind, PlanRunController
from iris.plan_runs import (
    PlanRunConditionResult,
    PlanRunFactory,
    StepAvailability,
    StepProgressState,
)
from iris.planning import (
    Plan,
    PlanningContextRequirement,
    PlanningReason,
    PlanningResult,
    PlanningStatus,
    PlanStep,
)
from iris.planning.initial_readiness import (
    inspect_initial_readiness,
)
from iris.planning.strategy_manifest import built_in_manifest

NOW = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    "strategy", ("estudio", "revision_compatibilidad", "revision_seguridad")
)
def test_real_cli_inspects_all_registered_strategies(strategy: str) -> None:
    output: list[str] = []
    cli.entrypoint(
        [
            "planificar",
            "--estrategia",
            strategy,
            "--inspeccionar-inicio",
            "--formato",
            "json",
        ],
        output_fn=output.append,
    )
    assert len(output) == 1
    document = json.loads(output[0])
    assert set(document) == {
        "document_type",
        "format_version",
        "planning",
        "initial_readiness",
    }
    assert document["document_type"] == "planning_initial_readiness"
    assert document["format_version"] == "1.0"
    assert document["planning"]["input"] == {
        "mode": "strategy_id",
        "strategy_id": strategy,
    }
    result = document["planning"]["planning_result"]
    initial = document["initial_readiness"]
    run = initial["plan_run"]
    decision = initial["control_decision"]
    assert run["plan_id"] == result["plan"]["plan_id"] == decision["plan_id"]
    assert run["goal_id"] == result["goal_id"]
    assert run["run_id"] == initial["run_condition"]["run_id"] == decision["run_id"]
    assert (
        run["revision"]
        == initial["run_condition"]["revision"]
        == decision["observed_revision"]
        == 0
    )
    assert all(
        item["state"] == StepProgressState.NOT_STARTED for item in run["step_progress"]
    )
    assert not run["observations"] and not run["blockers"]
    assert initial["run_condition"]["condition"] == "open"
    assert [item["availability"] for item in initial["step_availability"]] == [
        "ready",
        "waiting_dependencies",
        "waiting_dependencies",
        "waiting_dependencies",
    ]
    assert decision["kind"] == "step_selected"
    assert decision["selected_step_id"] == "a"


def test_objective_mode_and_nonplan_preserve_planning() -> None:
    for objective, expected in (
        ("Preparar una sesión de estudio", "plan_created"),
        ("Objetivo sin estrategia", "unsatisfiable"),
    ):
        output: list[str] = []
        cli.entrypoint(
            [
                "planificar",
                "--objetivo",
                objective,
                "--inspeccionar-inicio",
                "--formato",
                "json",
            ],
            output_fn=output.append,
        )
        document = json.loads(output[0])
        assert document["planning"]["input"] == {"mode": "objective"}
        assert document["planning"]["planning_result"]["status"] == expected
        assert (document["initial_readiness"] is not None) == (
            expected == "plan_created"
        )


def test_text_output_is_explicit_and_nonexecuting() -> None:
    output: list[str] = []
    cli.entrypoint(
        ["planificar", "--estrategia", "estudio", "--inspeccionar-inicio"],
        output_fn=output.append,
    )
    joined = "\n".join(output)
    assert "PlanRun inicial:" in joined
    assert "Paso b: waiting_dependencies; dependencias pendientes: a" in joined
    assert "Control: step_selected / only_ready_step" in joined
    assert "No se ejecutó ni autorizó ninguna acción." in joined


def test_multiroot_abstains_without_policy() -> None:
    plan = Plan(
        "plan-test",
        "goal-test",
        (),
        (PlanStep("a", "A", "A esperado"), PlanStep("b", "B", "B esperado")),
    )
    result = PlanningResult(
        "result-test",
        "request-test",
        "goal-test",
        PlanningStatus.PLAN_CREATED,
        PlanningReason.DECOMPOSITION_CREATED,
        NOW,
        plan,
    )
    readiness = inspect_initial_readiness(
        result,
        factory=PlanRunFactory(clock=lambda: NOW, run_id_factory=lambda: "run-test"),
    )
    assert readiness is not None
    assert readiness.control_decision.kind is ControlDecisionKind.SELECTION_UNRESOLVED
    assert readiness.control_decision.selected_step_id is None
    assert {item.availability for item in readiness.step_availability} == {
        StepAvailability.READY
    }


@pytest.mark.parametrize(
    ("status", "reason"),
    (
        (PlanningStatus.NO_PLAN_REQUIRED, PlanningReason.DECOMPOSITION_UNNECESSARY),
        (PlanningStatus.INSUFFICIENT_CONTEXT, PlanningReason.MISSING_REQUIRED_CONTEXT),
        (PlanningStatus.UNSATISFIABLE, PlanningReason.NO_REGISTERED_STRATEGY),
    ),
)
def test_nonplan_never_constructs_run_or_decides(
    status: PlanningStatus, reason: PlanningReason
) -> None:
    result = PlanningResult(
        "result-test",
        "request-test",
        "goal-test",
        status,
        reason,
        NOW,
        missing_context=(
            PlanningContextRequirement("task", "topic", MemoryScope(ScopeKind.GLOBAL)),
        )
        if status is PlanningStatus.INSUFFICIENT_CONTEXT
        else (),
    )

    class ForbiddenFactory(PlanRunFactory):
        def create(self, selected: Plan):
            raise AssertionError("factory called for a non-plan result")

    class ForbiddenController(PlanRunController):
        def decide(self, selected: Plan, run):
            raise AssertionError("controller called for a non-plan result")

    assert (
        inspect_initial_readiness(
            result, factory=ForbiddenFactory(), controller=ForbiddenController()
        )
        is None
    )


def test_rejects_foreign_run_and_stale_decision() -> None:
    plan = Plan("plan-test", "goal-test", (), (PlanStep("a", "A", "A esperado"),))
    result = PlanningResult(
        "result-test",
        "request-test",
        "goal-test",
        PlanningStatus.PLAN_CREATED,
        PlanningReason.DECOMPOSITION_CREATED,
        NOW,
        plan,
    )

    class ForeignFactory(PlanRunFactory):
        def create(self, selected: Plan):  # type: ignore[no-untyped-def]
            return replace(
                super().create(selected), run_id="foreign", plan_id="foreign"
            )

    class StaleController(PlanRunController):
        def decide(self, selected: Plan, run):  # type: ignore[no-untyped-def]
            return replace(super().decide(selected, run), observed_revision=1)

    with pytest.raises(ValueError):
        inspect_initial_readiness(result, factory=ForeignFactory(clock=lambda: NOW))
    with pytest.raises(ValueError):
        inspect_initial_readiness(
            result,
            factory=PlanRunFactory(
                clock=lambda: NOW, run_id_factory=lambda: "run-test"
            ),
            controller=StaleController(),
        )


@pytest.mark.parametrize("mutation", ("revision", "progress"))
def test_rejects_invalid_initial_run(mutation: str) -> None:
    plan = Plan("plan-test", "goal-test", (), (PlanStep("a", "A", "A esperado"),))
    result = PlanningResult(
        "result-test",
        "request-test",
        "goal-test",
        PlanningStatus.PLAN_CREATED,
        PlanningReason.DECOMPOSITION_CREATED,
        NOW,
        plan,
    )

    class InvalidFactory(PlanRunFactory):
        def create(self, selected: Plan):  # type: ignore[no-untyped-def]
            run = super().create(selected)
            if mutation == "revision":
                return replace(run, revision=1)
            return replace(run, step_progress=())

    with pytest.raises(ValueError):
        inspect_initial_readiness(result, factory=InvalidFactory(clock=lambda: NOW))


def test_rejects_foreign_availability(monkeypatch: pytest.MonkeyPatch) -> None:
    from iris.planning import initial_readiness as integration

    plan = Plan("plan-test", "goal-test", (), (PlanStep("a", "A", "A esperado"),))
    result = PlanningResult(
        "result-test",
        "request-test",
        "goal-test",
        PlanningStatus.PLAN_CREATED,
        PlanningReason.DECOMPOSITION_CREATED,
        NOW,
        plan,
    )
    original = integration.derive_availability

    def foreign_availability(selected: Plan, run):  # type: ignore[no-untyped-def]
        return tuple(
            replace(item, step_id="foreign") for item in original(selected, run)
        )

    monkeypatch.setattr(integration, "derive_availability", foreign_availability)
    with pytest.raises(ValueError, match="inconsistent initial readiness"):
        inspect_initial_readiness(result, factory=PlanRunFactory(clock=lambda: NOW))


@pytest.mark.parametrize(
    "arguments",
    [
        ["--listar", "--inspeccionar-inicio"],
        ["--requisitos", "estudio", "--inspeccionar-inicio"],
        ["--estrategia", "estudio", "--inspeccionar-inicio", "--inspeccionar-inicio"],
    ],
)
def test_invalid_modes_fail_before_planning(arguments: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        cli.entrypoint(["planificar", *arguments])
    assert error.value.code == 2


@pytest.mark.parametrize("entry", ("module", "console"))
def test_real_subprocess_inspection(entry: str) -> None:
    prefix = (
        [sys.executable, "-m", "iris"]
        if entry == "module"
        else [
            str(
                Path(sys.executable).with_name(
                    "iris.exe" if sys.platform == "win32" else "iris"
                )
            )
        ]
    )
    completed = subprocess.run(
        [
            *prefix,
            "planificar",
            "--estrategia",
            "estudio",
            "--inspeccionar-inicio",
            "--formato",
            "json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert completed.stderr == ""
    assert (
        json.loads(completed.stdout)["initial_readiness"]["control_decision"]["kind"]
        == "step_selected"
    )


def test_malformed_planning_serialization_emits_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output: list[str] = []
    monkeypatch.setattr(cli, "planning_json_document", lambda *args, **kwargs: "{}")
    with pytest.raises(SystemExit):
        cli.entrypoint(
            [
                "planificar",
                "--estrategia",
                "estudio",
                "--inspeccionar-inicio",
                "--formato",
                "json",
            ],
            output_fn=output.append,
        )
    assert output == []


def test_misleading_condition_serialization_emits_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output: list[str] = []
    original = PlanRunConditionResult.to_data

    def misleading_condition(self: PlanRunConditionResult) -> dict[str, object]:
        data = original(self)
        data["condition"] = "closed"
        return data

    monkeypatch.setattr(PlanRunConditionResult, "to_data", misleading_condition)
    with pytest.raises(SystemExit):
        cli.entrypoint(
            [
                "planificar",
                "--estrategia",
                "estudio",
                "--inspeccionar-inicio",
                "--formato",
                "json",
            ],
            output_fn=output.append,
        )
    assert output == []


def test_production_manifest_unchanged() -> None:
    assert tuple(item.strategy_id for item in built_in_manifest().entries) == (
        "estudio",
        "revision_compatibilidad",
        "revision_seguridad",
    )
