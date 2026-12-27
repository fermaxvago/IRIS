"""Bounded desktop capabilities with process-local, single-use authorization.

Only the trusted UI may call approve after an actual human decision. This is
not a sandbox against malicious Python code running inside IRIS.
"""

from __future__ import annotations

import math
import time
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import StrEnum
from threading import Lock
from typing import Protocol

from iris.capabilities.models import (
    CapabilityDescriptor,
    CapabilityInput,
    CapabilityKind,
    CapabilityResult,
)
from iris.capabilities.registry import CapabilityRegistry
from iris.capabilities.runtime import CapabilityRuntime

APPLICATIONS = frozenset({"calculator", "notepad"})
OPERATIONS = frozenset({"application.open", "window.list", "window.close"})
MAX_WINDOWS = 20
LIFETIME = 120.0


def safe_title(text: str) -> str:
    return "".join(c for c in text[:160] if not unicodedata.category(c).startswith("C"))


class Effect(StrEnum):
    CONFIRMED = "confirmed"
    DISPATCHED = "dispatched"
    BLOCKED = "blocked"
    MISMATCH = "target_mismatch"
    FAILED = "failed"
    ABSENT = "target_no_longer_observed"
    INDETERMINATE = "indeterminate"
    DENIED = "denied"


@dataclass(frozen=True)
class WindowIdentity:
    hwnd: int
    pid: int
    created: float
    thread: int
    window_class: str
    executable: str
    application: str
    title: str

    def __post_init__(self) -> None:
        if any(
            type(n) is not int or n <= 0 for n in (self.hwnd, self.pid, self.thread)
        ):
            raise ValueError("invalid native identity")
        if (
            type(self.created) is not float
            or not math.isfinite(self.created)
            or self.created <= 0
        ):
            raise ValueError("invalid process creation time")
        if (
            self.application not in APPLICATIONS
            or not self.executable
            or not self.window_class
        ):
            raise ValueError("unverified application")
        if not isinstance(self.title, str) or safe_title(self.title) != self.title:
            raise ValueError("unsafe title")

    def same_target(self, other: WindowIdentity) -> bool:
        # The title is presentation data. The remaining fields are revalidated.
        return replace(self, title="") == replace(other, title="")


@dataclass(frozen=True)
class WindowReference:
    generation: int
    number: int
    identity: WindowIdentity


@dataclass(frozen=True)
class WindowsOutcome:
    operation: str
    effect: Effect
    windows: tuple[WindowReference, ...] = ()
    limited: bool = False


@dataclass(frozen=True)
class ActionProposal:
    operation: str
    target: str | WindowReference | None
    generation: int
    expires: float


class WindowsAdapter(Protocol):
    def launch(self, application: str) -> Effect: ...
    def enumerate(self) -> tuple[tuple[WindowIdentity, ...], bool]: ...
    def close(self, identity: WindowIdentity) -> Effect:
        """Revalidate current identity and policy immediately before one dispatch."""
        ...


class WindowsActions:
    """One desktop owns one ephemeral inventory and authorization issuer."""

    def __init__(
        self, adapter: WindowsAdapter, *, clock: Callable[[], float] = time.monotonic
    ):
        self.adapter = adapter
        self.clock = clock
        self._lock = Lock()
        self._generation = 0
        self._windows: tuple[WindowReference, ...] = ()
        self._inventory_expires = 0.0
        self._pending: ActionProposal | None = None
        self._seal: ActionProposal | None = None
        self._permit: object | None = None
        self._closed = False
        self.runtime = CapabilityRuntime(
            CapabilityRegistry(
                _WindowsTool(self, operation) for operation in sorted(OPERATIONS)
            )
        )

    def invalidate(self, *, close: bool = False) -> None:
        with self._lock:
            self._generation += 1
            self._windows = ()
            self._pending = self._seal = None
            self._permit = None
            self._closed = self._closed or close

    def propose(
        self, operation: str, target: str | WindowReference | None = None
    ) -> ActionProposal:
        with self._lock:
            if self._closed or operation not in OPERATIONS:
                raise ValueError("operation unavailable")
            if operation == "application.open" and (
                type(target) is not str or target not in APPLICATIONS
            ):
                raise ValueError("application unavailable")
            if operation == "window.list" and target is not None:
                raise ValueError("unexpected target")
            if operation == "window.close" and (
                not isinstance(target, WindowReference)
                or not any(target is w for w in self._windows)
                or target.generation != self._generation
                or self.clock() >= self._inventory_expires
            ):
                raise ValueError("selection expired or unknown")
            self._permit = None
            self._pending = ActionProposal(
                operation, target, self._generation, self.clock() + LIFETIME
            )
            # Independent copy detects explicit mutation of frozen nested objects.
            copied = (
                replace(target, identity=replace(target.identity))
                if isinstance(target, WindowReference)
                else target
            )
            self._seal = replace(self._pending, target=copied)
            return self._pending

    def approve(self, proposal: ActionProposal) -> object:
        """Trusted UI calls only after displaying and approving this proposal."""
        with self._lock:
            if not self._valid(proposal) or self._permit is not None:
                raise ValueError("approval invalid")
            self._permit = object()
            return self._permit

    def deny(self) -> None:
        with self._lock:
            self._pending = self._seal = None
            self._permit = None

    def _valid(self, proposal: ActionProposal) -> bool:
        return (
            not self._closed
            and proposal is self._pending
            and proposal == self._seal
            and proposal.generation == self._generation
            and self.clock() < proposal.expires
            and (
                proposal.operation != "window.close"
                or self.clock() < self._inventory_expires
            )
        )

    def _execute(self, operation: str, data: CapabilityInput) -> CapabilityResult:
        with self._lock:
            proposal = self._pending
            valid = (
                set(data.payload) == {"proposal", "permit"}
                and proposal is not None
                and data.payload["proposal"] is proposal
                and self._valid(proposal)
                and proposal.operation == operation
                and self._permit is not None
                and data.payload["permit"] is self._permit
            )
            # Every attempt consumes authority, including malformed invocations.
            self._pending = self._seal = None
            self._permit = None
            generation = self._generation
        if not valid or proposal is None:
            return self._result(operation, Effect.BLOCKED)
        try:
            if operation == "application.open":
                assert isinstance(proposal.target, str)
                effect = self.adapter.launch(proposal.target)
            elif operation == "window.close":
                assert isinstance(proposal.target, WindowReference)
                effect = self.adapter.close(proposal.target.identity)
            else:
                values, limited = self.adapter.enumerate()
                if not isinstance(values, tuple) or len(values) > MAX_WINDOWS:
                    raise ValueError("invalid enumeration")
                for value in values:
                    if not isinstance(value, WindowIdentity) or replace(value) != value:
                        raise ValueError("invalid window")
                if (
                    len({v.hwnd for v in values}) != len(values)
                    or type(limited) is not bool
                ):
                    raise ValueError("ambiguous enumeration")
                with self._lock:
                    if self._closed or self._generation != generation:
                        return self._result(operation, Effect.BLOCKED)
                    self._generation += 1
                    self._windows = tuple(
                        WindowReference(self._generation, i + 1, w)
                        for i, w in enumerate(values)
                    )
                    self._inventory_expires = self.clock() + LIFETIME
                    return CapabilityResult.succeeded(
                        operation,
                        output=WindowsOutcome(
                            operation, Effect.CONFIRMED, self._windows, limited
                        ),
                    )
            if not isinstance(effect, Effect):
                raise ValueError("invalid effect")
            return self._result(operation, effect)
        except Exception:
            return self._result(operation, Effect.INDETERMINATE)

    @staticmethod
    def _result(operation: str, effect: Effect) -> CapabilityResult:
        output = WindowsOutcome(operation, effect)
        if effect in (Effect.CONFIRMED, Effect.DISPATCHED, Effect.ABSENT):
            return CapabilityResult.succeeded(operation, output=output)
        return CapabilityResult.failed(
            operation, output=output, diagnostic=effect.value
        )


class _WindowsTool:
    def __init__(self, owner: WindowsActions, operation: str):
        self.owner = owner
        self.descriptor = CapabilityDescriptor(
            operation, "Explicit bounded Windows operation", CapabilityKind.TOOL
        )

    def execute(self, data: CapabilityInput) -> CapabilityResult:
        return self.owner._execute(self.descriptor.capability_id, data)
