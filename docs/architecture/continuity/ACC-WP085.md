# IRIS — ARCHITECTURE CONTINUITY CHECKPOINT — ACC-WP085

**Represented canonical `main`:** `533d831912fc2912e7097064894fd8957456e9e3`

**Represented Git tree:** `04316f67a4fc939aa128a317eb9d5c4c752fa0a2`

**Checkpoint date:** 2026-12-19

**Previous checkpoint:** [ACC-WP080](ACC-WP080.md)

**Succession foundation:** [ARCHITECT-SUCCESSION-FOUNDATIONS](ARCHITECT-SUCCESSION-FOUNDATIONS.md)

## 0. How to read this checkpoint

This is a historical record of canonical IRIS **after the WP085 merge and before
this documentation commit**. The later ACC-WP085 branch, PR, and eventual merge
are outside the represented state. **FROZEN** denotes inherited authority and
contract boundaries; **CURRENT** denotes facts verified at the represented
commit; **FORWARD** denotes questions or risks without implementation authority.
Git objects and production source take precedence over PR prose. Automated CI,
controlled widget tests, and physical local inference establish different kinds
of evidence. ACC documentation preserves knowledge continuity; it transfers no
architectural, execution, publication, merge, or successor-work authority.

# PART I — CANONICAL GIT IDENTITY AND INTEGRATION LINEAGE

## 1. Anchor and predecessor publication

**CURRENT:** canonical merge `533d831912fc2912e7097064894fd8957456e9e3`
has tree `04316f67a4fc939aa128a317eb9d5c4c752fa0a2` and ordered parents
`8a7a7ff3784a470465416111f5c6d036d2207f83` (post-WP084 `main`) and
`a397bf37b9f692c7ab96c1a8b9a45dd2ffe6fae8` (WP085 implementation).
Their merge base is the first parent; the implementation and merge trees match,
while the commits remain distinct. [PR #97](https://github.com/fermaxvago/IRIS/pull/97)
is merged. Its [post-merge push CI](https://github.com/fermaxvago/IRIS/actions/runs/50538390441)
completed successfully on this canonical merge.

[ACC-WP080](ACC-WP080.md) represents post-WP080 canonical
`69dd93636f0e5d3fe3f7610781122a27c9df9c96`, tree
`34dfdbfa7d82a6a975aa310fdd9e6639a4a4df6b`. Its **later publication**
was [PR #92](https://github.com/fermaxvago/IRIS/pull/92), implementation
`88b3913e0ccef7c81780064a2ef14f043d441a83`, merged as
`f8632a7dd5ac90cb387678055fd66ed020c53bd1`, tree
`f24212c9327ff26ace34f063c6cb65bb1df5647e`. The ordered parents were
`69dd93636f0e5d3fe3f7610781122a27c9df9c96` and
`88b3913e0ccef7c81780064a2ef14f043d441a83`; their merge base was the
first parent. The ACC-WP080 publication is part of the lineage *between*
checkpoints, not part of the state ACC-WP080 itself represented.
[PR CI 43762024423](https://github.com/fermaxvago/IRIS/actions/runs/43762024423)
and [post-publication push CI 43764305822](https://github.com/fermaxvago/IRIS/actions/runs/43764305822)
both completed successfully on their respective implementation and merge
revisions.

## 2. Verified WP081–WP085 merge genealogy

For each row, the canonical merge has exactly the two ordered parents shown;
the merge base of the implementation head and first parent is that first
parent. Implementation and canonical merge trees were independently read from
Git and are equal in these five rows. PR titles and merged status were checked
against GitHub, rather than inferred solely from commit subjects.

| Stage and PR title | Canonical base / first parent | Final implementation / second parent | Canonical merge | Implementation and merge tree |
| --- | --- | --- | --- | --- |
| [WP081 #93](https://github.com/fermaxvago/IRIS/pull/93) — Bounded Specialized Production Planning | `f8632a7dd5ac90cb387678055fd66ed020c53bd1` | `d375f87693e2e4329ad05daaadc9f0b6964a375c` | `a9fecda947169db2e51c3959183e0d98b44ae72f` | `5e0792e75d6b37fe14838546b4ace38e0b8fc42e` |
| [WP082 #94](https://github.com/fermaxvago/IRIS/pull/94) — Canonical README Reconciliation and Documentation Integrity | `a9fecda947169db2e51c3959183e0d98b44ae72f` | `2ceedad3f6b65ca91d46fc07de2a5f8caa5df88c` | `7442e20f75e5d13bde437176f07fae9f6b4ea30f` | `9ececc4ac52347dd7701b67d8ad5e2e943e94bd1` |
| [WP083 #95](https://github.com/fermaxvago/IRIS/pull/95) — Bounded Planning Initial Readiness Inspection | `7442e20f75e5d13bde437176f07fae9f6b4ea30f` | `460331368fffdb08fc6396d1643d1488fe88b82a` | `9273e01037d3b5a5eb2a1aee5972c48ab7d3c190` | `7bb02b868a3e21cff23cc89020d4b8014e92bee0` |
| [WP084 #96](https://github.com/fermaxvago/IRIS/pull/96) — Guided Initial Study Step with Optional Approved Local AI | `9273e01037d3b5a5eb2a1aee5972c48ab7d3c190` | `3a92d0ae6279807ea9577e2d34ae127fda9cde28` | `8a7a7ff3784a470465416111f5c6d036d2207f83` | `fd68d9f3c1efd811badab6dea863d02e380c7089` |
| [WP085 #97](https://github.com/fermaxvago/IRIS/pull/97) — Windows conversational interface with local Intelligence | `8a7a7ff3784a470465416111f5c6d036d2207f83` | `a397bf37b9f692c7ab96c1a8b9a45dd2ffe6fae8` | `533d831912fc2912e7097064894fd8957456e9e3` | `04316f67a4fc939aa128a317eb9d5c4c752fa0a2` |

Principal changed files, from each canonical merge against its first parent:

| Stage | Files |
| --- | --- |
| WP081 | `README.md`, `iris/planning/review_strategies.py`, `iris/planning/strategy_manifest.py`, `tests/test_planning_context_requirements.py`, `tests/test_planning_discovery_json.py`, `tests/test_planning_strategy_manifest.py`, `tests/test_wp081_review_strategies.py` |
| WP082 | `README.md` only |
| WP083 | `README.md`, `iris/__main__.py`, `iris/planning/initial_readiness.py`, `tests/test_wp083_initial_readiness.py` |
| WP084 | `README.md`, `iris/__main__.py`, `iris/planning/guided_study.py`, `tests/test_wp084_guided_study.py` |
| WP085 | `README.md`, `iris/desktop.py`, `iris/desktop_chat.py`, `packaging/windows-requirements.txt`, `pyproject.toml`, `tests/test_desktop.py` |

An implementation commit is not a PR; a synthetic PR CI merge checkout is
neither its implementation head nor the later canonical Git merge. Equal trees
in the table do not imply equal commits. This checkpoint's documentation commit
will likewise be a later, distinct identity.

# PART II — ARCHITECTURAL EVOLUTION

## 3. Inherited post-WP080 foundation

**FROZEN:** [ACC-WP080](ACC-WP080.md) records deterministic conceptual
Planning, exact registered strategy selection, bounded public JSON, declared
requirements and an explicit caller-context path through `ContextEngine`.
Caller context carries `CALLER` provenance and unknown epistemic status, not
verified knowledge. It neither authorizes execution nor persists as Memory.
That checkpoint predates the two later review strategies, readiness inspection,
guided study interaction and desktop chat. Its historical `CURRENT` statements
must not be read as assertions about the post-WP085 catalog.

## 4. WP081 — specialized production Planning

**CURRENT:** the single [production manifest](../../../iris/planning/strategy_manifest.py)
registers exactly `estudio`, `revision_compatibilidad`, and
`revision_seguridad` in sorted ID order. The latter two are separate
[rules](../../../iris/planning/review_strategies.py) for preparing *manual*
compatibility and security reviews. Each rule has four conceptual steps with
`a → b → c → d` dependencies, no required context, no assumptions and no
executable handling. `estudio` retains its four-step study-session template.
The CLI supports exact ID selection and objective-based rule matching;
catalog and requirement discovery expose registered metadata. The bounded
`--contexto-stdin` route remains available only for a strategy declaring
requirements. All three production entries declare none, so positive
context-submission tests use synthetic rules, not production personalization.
These strategies organize future human review; they do not read a repository,
run tests or scans, verify compatibility or security, or approve a merge.

## 5. WP082 — documentation integrity

**CURRENT:** WP082 changed [README.md](../../../README.md) only. It reconciled
current product claims with source, including the existing internal
`PlanRunController`, Planning's conceptual nature, supported CLI access, model
and context limits, and security boundaries. Documentation fidelity improved;
no runtime behavior, contract, strategy or operational authority was added.

## 6. WP083 — initial readiness inspection

**CURRENT:** the explicit `planificar --estrategia ID --inspeccionar-inicio`
and objective-input variant reuse one validated Planning result. The
[composition](../../../iris/planning/initial_readiness.py) creates one
ephemeral revision-zero `PlanRun` only for `PLAN_CREATED`, validates untouched
`NOT_STARTED` progress, derives step availability and Run condition, and
obtains and validates one current Control decision. Its opt-in JSON document
is `planning_initial_readiness / 1.0`, containing the unchanged Planning JSON
and nullable `initial_readiness`. Valid no-plan, insufficient-context and
unsatisfiable results preserve their status with null readiness. The CLI also
renders a human inspection. `READY` and `STEP_SELECTED` describe initial
availability and selection, not an activated step, progress transition,
recorded evidence or execution.

## 7. WP084 — bounded first-step study guidance

**CURRENT:** `planificar --estrategia estudio --guiar-inicio` reuses the
validated Planning result and WP083 inspection. The
[guided-study component](../../../iris/planning/guided_study.py) proceeds only
when Control currently selects canonical READY step `a`. It collects bounded
topic and desired-outcome text, then gives a deterministic clarification
activity even without Ollama. With explicit `--asistencia-ia --modelo ID`, it
shows the exact proposed message and model, asks approval, then may send one
bounded conversation request through the existing Intelligence runtime.
Decline or provider failure preserves the deterministic preparation. Guidance
is informational; neither user input nor model output completes step `a`,
advances PlanRun, creates evidence, persists study state or activates tools.

## 8. WP085 — Windows conversational interface

**CURRENT:** [Tkinter/ttk window](../../../iris/desktop.py) provides provider
status, explicit compatible-model selection, scrollable transcript, bounded
input, busy indication, reset and continuity controls. The installed
`iris-desktop` GUI script is declared in [pyproject.toml](../../../pyproject.toml);
[README.md](../../../README.md) documents direct `IRIS.exe` launch from an
onedir Windows distribution. The separate
[packaging requirements](../../../packaging/windows-requirements.txt) pin
Windows build tooling; Ollama and its models are separately installed.

[DesktopChat](../../../iris/desktop_chat.py) coordinates one synchronous
operation at a time through a daemon worker and private one-slot queue. Only
the UI thread polls and updates widgets. It creates
`IntelligenceRuntime(ProviderRegistry([provider]))` and delegates confirmed
turns, limits, rollover and reset to `ConversationSession`. The actual provider
is `OllamaProvider`; model discovery filters installed, available, local,
conversation-capable models. Selection is explicit, and the runtime revalidates
identity and availability before inference. There is no silent model switch,
download, provider fallback or token streaming. A changed model receives a
new session.

The pending message stays outside confirmed transcript history. A failed
request does not fabricate a reply or commit a turn. Continuity begins disabled;
older confirmed turns can be retired on a successful turn only under an
explicitly enabled policy, after a UI consent explanation. Refusal retains
history. Reset clears the temporary session. Closing detaches the window from
the worker without waiting indefinitely, but does not guarantee cancellation
of a provider request already in flight. Chat is not persisted by this UI.
The software limits are 2,000 user characters, eight previous turns, 6,000
conversation characters and 256 requested output tokens; these are request
contracts, not the model's measured context window or quality.

# PART III — CURRENT ARCHITECTURAL INVENTORY

## 9. Owners, access and composition

| Component | Verified responsibility and access | Boundary |
| --- | --- | --- |
| [CLI](../../../iris/__main__.py) | Public terminal commands, explicit Planning modes, readiness and study guidance | CLI selection is not general autonomous agency |
| [Desktop UI](../../../iris/desktop.py) and [coordination](../../../iris/desktop_chat.py) | Public Windows chat controls, background wait, presentation | No GUI-owned Intelligence runtime or tool dispatcher |
| [ConversationSession](../../../iris/intelligence/conversation.py) | Internal in-memory confirmed pairs, generation, limits, rollover, reset | Displayed draft is not committed history or persistent Memory |
| [IntelligenceRuntime](../../../iris/intelligence/runtime.py), [ProviderRegistry](../../../iris/intelligence/registry.py), [OllamaProvider](../../../iris/intelligence/providers/ollama.py) | Validated provider/model conversation path; configured local service | Model text grants no system authority; availability does not guarantee quality |
| [Planning manifest](../../../iris/planning/strategy_manifest.py), [deterministic planner](../../../iris/planning/deterministic.py), [initial inspection](../../../iris/planning/initial_readiness.py) | Registered conceptual rules, one result, optional ephemeral readiness | Planning result is not PlanRun progress or execution |
| [PlanRun](../../../iris/plan_runs), [Control](../../../iris/plan_control), [Execution](../../../iris/execution) | Separate internal Run-state, decision and bounded execution contracts | Coexistence does not wire the desktop chat to plan execution |
| [Capabilities](../../../iris/capabilities), [Memory](../../../iris/memory), [Context](../../../iris/context) | Independently bounded operational, persistence and snapshot contracts | Chat does not automatically call tools, load Memory or disclose snapshots |
| [Continuity documents](LATEST.md) | Historical evidence and succession pointer | No runtime or merge authority |

Existing internal PlanRun, Control, Execution and Capability mechanisms must
be evaluated at their own caller and authorization boundaries. The desktop
conversation path uses the Intelligence and ConversationSession owners; it
does not silently integrate those other mechanisms. The larger IRIS product
milestone 0.1 is broader than the current technical package version `0.1.0`.

# PART IV — AUTHORITY, PRIVACY AND SAFETY BOUNDARIES

## 10. FROZEN distinctions

```text
user intent                 != model-generated text
model-generated text        != tool instruction or authorization
registered strategy        != verified review
Planning proposal           != PlanRun progress
Control selection           != execution permission
observed resource           != authority to disclose it
ContextSnapshot             != persistent Memory
caller-supplied context     != verified factual knowledge
confirmed chat turn         != real-world task completion
CI success                  != physical deployment validation
```

**CURRENT:** desktop model selection is explicit, with no provider
substitution. Previous confirmed turns can be transmitted within the bounded
conversation request; no persistent personal Memory, local files, Context
snapshots or unrelated resources are automatically attached. The GUI does not
interpret generated text as actions or call tools from it. Busy operations
block conflicting session controls; worker output is delivered through a
private mailbox and cannot directly update widgets. Errors are presented as
failures without invented assistant success. The continuation policy concerns
temporary history retirement only, not permanent storage or wider access.

**FROZEN:** resource observation and disclosure approvals elsewhere in IRIS
remain distinct from chat and Planning permissions. A Plan, a READY step, a
model recommendation or a test fixture cannot grant operational authority.
Human approval and separately validated execution contracts remain necessary
where the corresponding operation exists. This checkpoint grants none.

# PART V — VERIFICATION AND PHYSICAL EVIDENCE

## 11. Automated and CI ledger

GitHub run metadata showed `completed/success` for these exact PR heads and
post-merge push revisions. The quality-job logs give the listed pytest counts;
Ruff lint and format, strict mypy, wheel and sdist completed successfully in
each listed PR run. PR CI uses a synthetic merge checkout, not the final
canonical merge. The post-merge run is a separate `push` event.

| Stage | PR CI on implementation head | PR pytest | Post-merge CI on canonical merge |
| --- | --- | --- | --- |
| WP081 | [43779571299](https://github.com/fermaxvago/IRIS/actions/runs/43779571299) on `d375f87693e2e4329ad05daaadc9f0b6964a375c` | 3,049 passed, 1 skipped | [45096528137](https://github.com/fermaxvago/IRIS/actions/runs/45096528137) on `a9fecda947169db2e51c3959183e0d98b44ae72f`, success |
| WP082 | [45684612678](https://github.com/fermaxvago/IRIS/actions/runs/45684612678) on `2ceedad3f6b65ca91d46fc07de2a5f8caa5df88c` | 3,049 passed, 1 skipped | [45692724376](https://github.com/fermaxvago/IRIS/actions/runs/45692724376) on `7442e20f75e5d13bde437176f07fae9f6b4ea30f`, success |
| WP083 | [46974531606](https://github.com/fermaxvago/IRIS/actions/runs/46974531606) on `460331368fffdb08fc6396d1643d1488fe88b82a` | 3,070 passed, 1 skipped | [48092472245](https://github.com/fermaxvago/IRIS/actions/runs/48092472245) on `9273e01037d3b5a5eb2a1aee5972c48ab7d3c190`, success |
| WP084 | [49025868328](https://github.com/fermaxvago/IRIS/actions/runs/49025868328) on `3a92d0ae6279807ea9577e2d34ae127fda9cde28` | 3,118 passed, 1 skipped | [49122158767](https://github.com/fermaxvago/IRIS/actions/runs/49122158767) on `8a7a7ff3784a470465416111f5c6d036d2207f83`, success |
| WP085 | [50521979259](https://github.com/fermaxvago/IRIS/actions/runs/50521979259) on `a397bf37b9f692c7ab96c1a8b9a45dd2ffe6fae8` | 3,143 passed, 3 skipped (Ubuntu) | [50538390441](https://github.com/fermaxvago/IRIS/actions/runs/50538390441) on `533d831912fc2912e7097064894fd8957456e9e3`, success; 3,143 passed, 3 skipped |

The opt-in physical Ollama integration is skipped by ordinary CI. Two WP085
Windows Tk tests were also skipped on Ubuntu, but were run on Windows locally.
The [desktop tests](../../../tests/test_desktop.py),
[guided-study tests](../../../tests/test_wp084_guided_study.py),
[readiness tests](../../../tests/test_wp083_initial_readiness.py) and
[strategy tests](../../../tests/test_wp081_review_strategies.py) establish
controlled behaviors within their own boundaries. CI cannot establish a
Windows graphical launch, available local model, physical inference or
universal performance.

## 12. WP085 physically reported evidence and limits

The [WP085 PR A–F report](https://github.com/fermaxvago/IRIS/pull/97) records
owner-authorized tests with synthetic, nonpersonal prompts. This physical
account is reported evidence tied to the reviewed implementation, rather than
a claim that CI itself exercised Ollama. The workstation was Windows 11 Home
build 26200, Intel Core Ultra 9 185H, 32 GiB RAM, NVIDIA RTX 4070 Laptop GPU,
Ollama 0.40.22, and explicit `qwen3:8b` (8.2B, Q4_K_M) selection. The GPU
sample showed 8,188 MiB total and `ollama ps` reported 5.6 GB and 100% GPU
placement for this workload.

The packaged Windows `IRIS.exe` opened directly without PowerShell, discovered
the local Ollama model and required explicit selection. With temporary
continuity initially disabled, the visible two-turn exchange was:

> User: La clave ficticia es NUBE. Responde solo OK.
>
> IRIS: OK
>
> User: ¿Cuál era la clave ficticia? Responde solo con la palabra.
>
> IRIS: NUBE

Both pairs appeared as confirmed turns. Closing and reopening the packaged
application showed an empty draft and transcript, no selected model and
continuity disabled. A separate instrumented Tk session using the production
window, coordinator and real Ollama provider repeated those prompts: response
one took **4.791 s**, response two **3.839 s**. Tk callbacks continued while
waiting, with observed maximum gaps of 78 ms and 65 ms respectively. These
times describe only the reported machine and workload.

A separate live Tk test reached the 6,000-character conversation limit,
preserved two confirmed pairs when rollover was disabled, then explicitly
enabled continuity and confirmed one old turn retired on successful resend.
Controlled widget tests separately cover the consent dialog and refusal.
Another live Tk test closed the window during pending inference without a UI
callback error or indefinite wait; **provider-side cancellation was not
established**. A loopback no-listener test demonstrated an understandable
unavailable-service path without shutting down the actual Ollama service.

Physical results were not uniformly successful: an initial opt-in integration
run overlapped the packaged exercise and hit a **120-second timeout** on plain
generation, although its two-turn test passed. A trailing-space padded trial
returned an incomplete response; IRIS rejected it without a committed turn.
The corrected test probe and an isolated integration rerun later passed both
tests in **19.32 s** total. Causes of the timeout and incomplete generation
were not isolated. Physical packaged testing, instrumented Tk tests, controlled
unit tests and Ubuntu CI must not be collapsed into a universal reliability or
deployment claim. Neither model quality nor general hardware performance is
proven by these observations.

# PART VI — ARCHITECTURAL CONTINUITY AND FORWARD CONSIDERATIONS

## 13. Current stopping point and confirmed limitations

**CURRENT:** IRIS has a usable bounded Windows chat surface over an explicit
local model, plus separate conceptual Planning, initial readiness inspection
and first-step study guidance. The desktop chat does not provide automatic
tool execution, calendar access, persistent personal memory, voice or vision,
streaming inference, autonomous agents, or an unrestricted general permission
system. The Planning catalog's three production strategies have no declared
context requirements and do not inspect code or complete review work. WP084
guidance is restricted to the canonical first study step and is not progress
recording. The current technical distribution version is `0.1.0`; the wider
IRIS Product Milestone 0.1 has not been established as fully accepted by this
checkpoint.

## 14. FORWARD questions, without authorization

- What explicit user authority and tool boundaries would be required before
  conversation could request a separately authorized operation?
- What consent, retention, deletion and provenance rules would govern any
  future persistent personal Memory or connected calendar access?
- What additional Windows environments and installed models would be needed
  for broader product acceptance and performance claims?
- How should future UI integration preserve the separation of Planning,
  current Control decisions, PlanRun progress and actual execution?

These are questions for separate architectural review, not implementation
directives. ACC-WP085 does **not** authorize WP086 or any other successor.

## 15. Recovery procedure for a future Architect

1. Fetch live `main` and compare its SHA and tree before applying any
   statement labeled **CURRENT** to a later repository state.
2. Read [LATEST.md](LATEST.md) and the immutable [ACC-WP080](ACC-WP080.md),
   then verify the ACC-WP080 publication merge and the five WP merge objects,
   ordered parents, trees, merge bases and PR identities in Part I.
3. Inspect production source for the manifest, Planning/Control/PlanRun
   composition, guided study, desktop coordination, session and provider
   boundaries. Do not infer integration merely from module names.
4. Match each CI run to its event and evaluated revision. Keep automated,
   controlled Windows and reported physical Ollama evidence separate.
5. Reassess confirmed limitations and forward risks without treating this
   checkpoint as a permission grant. Require independent authorization for
   functionality, publication or merge.

## FINAL CONTINUITY STATEMENT

At canonical post-WP085 `main` **`533d831912fc2912e7097064894fd8957456e9e3`**,
IRIS combines a bounded Windows conversational interface with existing
Intelligence and temporary ConversationSession contracts, while retaining the
separate conceptual Planning, readiness, Control, PlanRun and Execution
boundaries. WP081 supplied specialized manual-review preparation strategies;
WP082 corrected README claims; WP083 exposed ephemeral initial readiness;
WP084 guided only study step `a`; WP085 opened explicit local-model chat to a
Windows user. **Generated text is not authority, readiness is not execution,
and a confirmed conversation is not a completed real-world task.** This
checkpoint records that state and stops before successor implementation.
