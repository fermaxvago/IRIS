# IRIS

IRIS is an early-stage personal intelligent system for computing, automation,
and device interaction. It is not an autonomous assistant; its local chat mode
generates text only and does not authorize actions.

## Current state

IRIS 0.1 currently provides:

- a local interactive terminal interface;
- a Windows desktop chat window with explicit model selection;
- `estado`, `ayuda`, and `salir` commands;
- best-effort host information for CPU, memory, disk, battery, operating system,
  Python version, device name, and time;
- typed `Request` and `RouteDecision` models;
- deterministic routing for the current terminal commands;
- a separate command-dispatch boundary that coordinates routing decisions;
- an explicit registry and runtime for executable capabilities;
- a structured capability result model for inspectable success and failure;
- `system.status` as the first registered technical tool;
- provider-independent contracts, models, registry, and runtime for future
  generative intelligence;
- an optional Ollama provider for explicit local model discovery and text
  inference through that Intelligence boundary;
- a bounded, in-memory local chat session using an explicitly selected Ollama
  model, with no tools or automatic continuation;
- typed intelligence needs, routable resources, hard-constraint candidate
  resolution, and a deterministic replaceable routing policy;
- structured `EXACT`, `DEGRADED`, and `UNSATISFIED` intelligence routes;
- explicit local memory persistence through a domain service and versioned
  SQLite backend, with provenance, temporal validity, lifecycle and relations;
- work-subject-scoped, bounded Context snapshots built deterministically from
  explicitly supplied, traceable evidence;
- a deterministic single-step Orchestrator that binds WorkSubject, exact
  ContextSnapshot, explicit needs, and availability into traceable decisions;
- a single-step Execution Coordinator with explicit handlers for system,
  memory, capability, and intelligence decisions;
- immutable execution requests/results with end-to-end identity, structured
  failures, and an explicit side-effect boundary;
- explicit adaptation of PLAN_STEP execution results into raw, append-only
  PlanRun observations without outcome interpretation or progress mutation;
- bounded recording of one WP025 execution result as exactly one canonical
  PlanRun observation and one immutable Run revision, without changing
  StepProgress or continuing execution;
- complete structural collection of one PlanStep's canonical evidence from an
  explicitly supplied immutable Run revision, followed by exactly one existing
  outcome-evaluator invocation and no Run mutation;
- immutable PlanStep outcome assessments over explicitly selected, canonical
  PlanRun evidence, with a conservative replaceable evaluator;
- immutable StepProgress transition decisions that separate assessment
  applicability, operational policy, and future progress mutation;
- bounded PlanRun progress advancement that applies one StepProgressUpdate,
  derives one new immutable Run revision, makes one post-mutation control
  decision, and stops;
- immutable Goal, Plan, and PlanStep representations with explicit constraints,
  success criteria, assumptions, expected outcomes, and dependency validation;
- a provider-independent Planner contract plus an explicit-rule deterministic
  implementation for side-effect-free, reproducible planning;
- immutable PlanRun revisions with explicit step progress, append-only
  observations, step-scoped blockers, optimistic revision checks, and derived
  availability/structural conditions;
- typed architectural contracts for future skills and actions;
- automated tests for the existing behavior and contracts.

These components have different entry points and evidence:

| Capability | Current access | Evidence and boundary |
| --- | --- | --- |
| System status | `estado` in the terminal, CPU/RAM consultation in Windows desktop and `chat`, comparison in `chat` | Desktop and conversational readings require consent. Sharing measurements with a model requires a separate decision. |
| Local conversation | Windows desktop, `chat --model` or `chat --select` | The interfaces share the conversation runtime. Physical inference requires a running Ollama service and a compatible installed model. |
| Conceptual Planning | `planificar` with an explicit objective or registered strategy | Production CLI and installed-entry tests; three built-in strategies produce proposed steps, not completed work. |
| PlanRun control and execution composition | Internal caller-driven Python interfaces | Source and controlled tests establish bounded decisions and single-step mechanisms; the conversational CLI does not create PlanRuns or execute plans. |
| Memory and Context | Internal services and explicit caller inputs | Source and controlled tests establish their contracts; chat history and submitted Planning context are not persistent Memory. |

IRIS does **not** bundle a model or connect one automatically. It also does not
include retry or fallback after execution failure, an iterative agent loop,
autonomous planning/execution, a general authorization system, semantic
retrieval, voice, vision, or unrestricted system actions. A deterministic
`PlanRunController` exists as an internal one-decision component; it does not
create plans, grant execution authority, or run an autonomous workflow. Ollama
is an optional, replaceable backend; it is not IRIS or IRIS's identity. The
intelligence router is deterministic and specialized; it is not an LLM-based
Brain Router.

## Platform and product direction

IRIS 0.1 is **Windows-first, core-portable**. Windows is the initial supported
product target, while core code avoids unnecessary Windows coupling and degrades
gracefully when an operating-system metric is unavailable. Full Linux and macOS
support is not claimed.

The long-term direction is **local-first, cloud-augmented**. Future local and
cloud models will be interchangeable resources used by IRIS; identity, context,
memory, routing, permissions, and state belong conceptually to IRIS itself.
IRIS is not a model. Models and their providers are resources behind an IRIS-
owned boundary. WP005 provides the first real adapter, for Ollama, while keeping
provider and model selection explicit.

## Requirements

- Python 3.11 or newer
- Windows for the officially targeted 0.1 experience
- Ollama only when running the optional physical local-inference path

## Installation

Create and activate a virtual environment, then install the project:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

For development and tests, install the `dev` extra:

```powershell
python -m pip install -e ".[dev]"
```

Dependencies are declared in `pyproject.toml`; no manual installation of
`psutil` is required.

## Run IRIS

### Windows desktop conversation

Double-click **IRIS.exe** in the Windows bundle, or **iris-desktop.exe**
in the installed environment's `Scripts` folder. The latter requires Python
with Tcl/Tk. Neither launcher requires a terminal. The window checks Ollama
at the existing local endpoint. If unavailable, start Ollama and choose
**Actualizar**. Choose a compatible installed model under **Modelo**. IRIS
does not install, benchmark, or switch models automatically. Compatibility
does not predict answer quality or speed. There is no required GPU or model family.

Press Enter to send, Shift+Enter for a new line, and Tab to navigate.
While waiting for the complete response, the pending message stays in the
editor. A failure leaves it there for manual correction or resubmission.
Only confirmed pairs appear in the transcript. Changing models starts a fresh
session. **Reiniciar sesión** clears the draft and conversation.

For ordinary chat, Ollama receives the message and bounded recent turns, even with continuity
off. **Continuidad** starts off and controls permission to retire older pairs
on a successful turn. Declining keeps them. IRIS reports how many pairs were
removed. Limits are 2,000 input characters, eight previous turns, 6,000
conversation characters and 256 requested output tokens. No streaming,
automatic retries or extra context. Closing discards this window's session
without waiting for the provider. A submitted request may still finish there.
IRIS does not save the chat to disk. Model text cannot trigger commands,
resource observations or tools in this interface.

#### Check CPU and RAM on Windows

Type **Revisa mi CPU y RAM** and press Enter. No model selection or
inference is required for this local check. IRIS recognizes a small set of
Spanish requests. A broad request such as **Revisa mi equipo** prompts for
clarification. Other messages follow ordinary chat when a model is selected.

The first dialog asks permission for one read-only `system.status` snapshot
of this computer. Declining or closing it ends the request. The existing tool
collects general system status locally. Its structured result shows CPU use,
used and total RAM in GiB and capture time in UTC in a separate panel.
Missing or invalid measurements are marked and stay local. A single reading
cannot establish a trend or diagnose a slowdown.

If you selected an available model before a complete reading, choose
**Pedir explicación…** to inspect the destination, full question, exact context
and included history. The preview includes a request to interpret only the
measurements in one sentence of up to 30 words. Only **Autorizar envío** allows
that one contextual turn. Declining leaves the reading local. An expired
proposal or failed response adds no turn. If Ollama reports truncation at
the 256-token limit, IRIS identifies the cutoff and keeps the reading visible.
A confirmed reply may quote measurements in the
temporary chat history. The raw context section is never saved as a turn.
Starting another request, refreshing models, changing model, resetting or
closing discards the offer. Closing detaches the window from pending work
without guaranteeing cancellation. There is no monitoring or automatic retry.

#### Bounded Windows actions

The desktop accepts **Abre calculadora** and **Abre bloc de notas** without
model selection. Canonical targets are `calculator` and `notepad`.
The launch uses fixed Windows paths and reports a dispatched request.
Windows may activate or restore an existing application session.

**Lista ventanas** asks permission for one local inventory of up to 20
verified Calculator/Notepad top-level windows. It examines at most 256 handles
and stops enumeration after a one-second budget checked between candidates.
Other applications and inaccessible, owned, disabled or IRIS windows are excluded.
Hosted windows whose owner is `ApplicationFrameHost.exe` are also excluded;
opening Calculator does not guarantee that its window can be listed or closed.
Titles remain local and are presentation data only.

**Cierra ventana** requires a selection from that inventory and a separate
confirmation. References and approvals expire after 120 seconds. The capability
validates a process-local opaque, single-use permit bound to operation, exact
reference and inventory generation. Trusted UI code issues the permit after
approval. This boundary does not protect against arbitrary malicious Python
code already executing inside IRIS.

Immediately before one WM_CLOSE request, IRIS checks HWND, PID, process creation
time, thread, class, verified executable path and application policy again.
These checks cannot eliminate concurrent Windows handle reuse between inspection
and dispatch. A matching tuple does not establish uninterrupted window lifetime.
IRIS reports dispatched, rejected, mismatched, no-longer-observed or indeterminate
effects. Disappearance does not prove that work was saved. Save dialogs remain
under application/user control. There is no forced termination or automatic retry.

Local action results are separate from confirmed conversation history. Reset,
model changes and window closure invalidate pending references and approvals.
Closing IRIS cannot guarantee cancellation of an operation already in flight.
No model output invokes these capabilities and no window inventory is persisted.

#### Build the Windows folder

From a clean checkout on Windows x64 with CPython 3.13 and Tcl/Tk, build
in a separate environment using the pinned packaging tools. Keep the whole
`dist\IRIS` folder together, including `_internal`. Only the build needs
PyInstaller. Ollama and models are installed separately.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r packaging/windows-requirements.txt
.venv\Scripts\python.exe -m pip install --no-build-isolation .
.venv\Scripts\python.exe -m PyInstaller --clean --onedir --windowed --name IRIS --specpath build --paths . iris/desktop.py
```

### Terminal

From the repository root:

```powershell
python -m iris
```

The installed console entry point is also available:

```powershell
iris
```

Current commands:

| Command | Behavior |
| --- | --- |
| `estado` | Shows a best-effort system snapshot. |
| `ayuda` | Lists available commands. |
| `salir` | Closes IRIS cleanly. |

For limited conceptual planning, run:

```powershell
python -m iris planificar --objetivo "Preparar una sesión de estudio"
# or: iris planificar --objetivo "Preparar una sesión de estudio"
python -m iris planificar --listar
python -m iris planificar --estrategia estudio
python -m iris planificar --estrategia revision_compatibilidad
python -m iris planificar --estrategia revision_seguridad
python -m iris planificar --requisitos estudio
python -m iris planificar --listar --formato json
python -m iris planificar --requisitos estudio --formato json
python -m iris planificar --estrategia estudio --formato json
python -m iris planificar --objetivo "Preparar una sesión de estudio" --formato json
```

The production catalog contains exactly three built-in conceptual strategies:
`estudio` prepares an individual study session; `revision_compatibilidad`
structures preparation for a manual IRIS compatibility review; and
`revision_seguridad` structures preparation for a manual IRIS security review.
Each has four dependent steps. The two review strategies identify review
surfaces, relevant invariants or authority restrictions, verification cases,
and the evidence a human reviewer would need. Their steps describe possible
future human work;
IRIS executes none of them. An unregistered objective receives a truthful
"no registered strategy" response, not a fabricated plan or a claim that the
task is impossible. Matching ignores case and normalizes whitespace but does
not infer synonyms. Ordinary conceptual Planning neither contacts Ollama nor
retrieves personal context, files, assignments, or calendar details. It is not personalized
academic planning, autonomous tutoring, scheduling, or general-purpose
planning. WP075 introduced the original study template; WP081 adds the two
bounded manual-review preparation templates.
`--listar` shows the registered strategy ID, description and canonical
objective. `--estrategia estudio` selects that exact ID and derives the Goal
objective from its registered rule; the originating Request records the literal
ID rather than pretending the user typed the objective. These modes remain
explicit and mutually exclusive with `--objetivo`. All results are conceptual;
selection by itself does not execute steps, use a model, or create a PlanRun.
`--requisitos` displays the selected registered rule's context requirements
without invoking Planning. All three production rules require no context. When a
Planning result lacks required context, IRIS lists the missing kind, key and
scope without showing context values. Presence of a required item does not
establish that its value is true. Requirement disclosure does not accept or
retrieve context values; plans remain conceptual and non-executable. A separate,
explicit stdin path is described below for rules that declare requirements.

`--formato json` is available with all four Planning modes. Without this
option, their human-readable output is unchanged. For `--listar`, it emits one
`strategy_catalog` document with exactly `format_version`, `document_type` and
`strategies`. Each strategy contains its exact registered `strategy_id`,
`description` and canonical `objective`, ordered by ascending strategy ID.
For `--requisitos`, it emits one `strategy_requirements` document with exactly
`format_version`, `document_type`, `strategy_id`, `objective` and
`required_context`. Each declared requirement contains `kind`, `key` and
`scope` (`kind`, `identifier`) in canonical order. All three production
strategies declare no requirements. A declared requirement is not missing
context from an evaluated request, verified information, or permission to
acquire context. The pair (`document_type`, `format_version`) identifies each
independent public metadata contract; both begin at `1.0`. Changes to their
fields or meanings require compatibility review. These metadata queries do
not evaluate Planning, acquire context or execute a plan. Unknown IDs and
invalid arguments exit 2 with empty stdout; invalid metadata or serialization
exits 1 with empty stdout. Successful queries exit 0 with one JSON document
on stdout and empty stderr. For example:

```python
import json
import subprocess

catalog = json.loads(
    subprocess.run(
        ["iris", "planificar", "--listar", "--formato", "json"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
)
strategy_id = catalog["strategies"][0]["strategy_id"]
requirements = json.loads(
    subprocess.run(
        ["iris", "planificar", "--requisitos", strategy_id, "--formato", "json"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
)["required_context"]
```

For result-producing modes, JSON format `1.0` contains exactly
`format_version`, `input`, `planning_request`, and `planning_result`. The
`input` object identifies a literal strategy-ID selection or a literal
objective; it never invents a selection. The other two objects use the
existing Planning serializers and preserve their documented nested fields.
Public field names, types and meanings require compatibility review before
change. A valid Planning result, including an abstention such as
`no_registered_strategy`, exits 0 and writes one complete JSON document to
stdout with empty stderr. Invalid CLI usage exits 2; an internal Planning or
serialization failure exits 1, writes no JSON to stdout and reports a bounded
error on stderr. A consumer can use `json.loads()` without parsing terminal
prose:

```python
import json
import subprocess

completed = subprocess.run(
    ["iris", "planificar", "--estrategia", "estudio", "--formato", "json"],
    capture_output=True,
    text=True,
    check=True,
)
document = json.loads(completed.stdout)
print(document["planning_result"]["status"])
```

The JSON plan remains conceptual: neither IRIS nor a downstream consumer
receives execution permission from this output.

To inspect the initial readiness of a conceptual Plan explicitly, add
`--inspeccionar-inicio` to `planificar --objetivo ...` or
`planificar --estrategia ID`. The text output shows the ephemeral PlanRun
identity and revision, each step's availability and pending dependencies, the
Run condition, and one Control decision. With `--formato json`, the new
`planning_initial_readiness` document version `1.0` contains exactly
`document_type`, `format_version`, `planning`, and `initial_readiness`.
`planning` is the existing Planning JSON document. `initial_readiness` contains
the canonical `plan_run`, `run_condition`, `step_availability`, and
`control_decision` representations when a Plan was created; it is `null` for
valid Planning abstentions. The flag is unavailable with `--listar` and
`--requisitos`. READY or STEP_SELECTED describes an initial decision only;
the inspection creates no active step, execution authorization, persistent Run,
or completed task.

To prepare the first conceptual study step with a person, run:

```powershell
python -m iris planificar --estrategia estudio --guiar-inicio
# or: iris planificar --estrategia estudio --guiar-inicio
```

After validating the canonical initial PlanRun and Control selection of READY
step `a`, IRIS asks for a study topic (up to 160 characters) and desired learning
outcome (up to 240 characters). For example, enter `Integrales por sustitución`
and `Reconocer cuándo sustituir y resolver un ejercicio básico`. IRIS then
shows the canonical step, both supplied fields and a concrete activity for
delimiting the topic and checking the desired result. This deterministic guide
works without Ollama. It neither records PlanRun progress nor completes the
step; steps `b`–`d` are not started.

Optional local model guidance requires an explicit model and a second approval:

```powershell
iris planificar --estrategia estudio --guiar-inicio --asistencia-ia --modelo qwen3:8b
```

IRIS first shows the complete deterministic preparation. It then displays the
configured Ollama provider, model and exact proposed message, including the two
supplied fields. Only an explicit `si` sends that message to the configured
Ollama service. No Memory, conversation history or unrelated context is
attached. Declining disclosure or an unavailable model leaves the deterministic
preparation available. Model text is labeled as unverified guidance; it cannot
change Control, authorize execution or mark a step complete. The guide is
ephemeral and creates no persistent study session. `--guiar-inicio` is limited
to `--estrategia estudio`, text output and the canonical selected step `a`; it
cannot be combined with the inspection, JSON or context-stdin modifiers.

For a **registered strategy that declares context requirements**, a caller may
submit one bounded JSON document through standard input with
`iris planificar --estrategia ID --contexto-stdin --formato json`. All three
current production strategies declare no requirements, so this command rejects
each of them before reading stdin. Its successful input path is demonstrated
with synthetic strategies in controlled tests; it is not a current production
personalization route. It does not add a production strategy or change
the existing commands. Inspect exact declared identities first with
`planificar --requisitos ID --formato json`.

The input contract is `planning_context_input` version `1.0`: the top-level
object contains exactly `format_version` and `items`. Each item contains
exactly `kind`, `key`, `scope` and `value`; scope contains exactly `kind` and
`identifier`. For example, this synthetic test-only rule requirement could be
supplied as:

```json
{"format_version":"1.0","items":[{"kind":"task","key":"topic","scope":{"kind":"global","identifier":null},"value":"Cinemática"}]}
```

Every item must match a declared requirement by kind, key and exact scope.
Partial submissions are allowed. Input is strict UTF-8, at most 32768 bytes
and 16 items. Values may be nonblank strings of at most 1024 Unicode code
points, bounded integers, finite floats or booleans. Duplicate JSON properties,
unknown requirements and other structures are rejected. The caller cannot
choose request identities, evidence status or eligibility. Supplied values are
marked as caller evidence with unknown epistemic status; presence does not
verify truth or personalize the rule. IRIS builds an ephemeral ContextSnapshot
through ContextEngine, evaluates Planning once and returns the existing WP078
JSON result. The public output includes the snapshot ID but no context values
or evidence contents. Caller errors exit 2; internal contract failures exit 1;
both leave stdout empty and use bounded diagnostics. This route does not invoke
Ollama, Memory, capabilities or execution.

To enter local text chat with an already installed Ollama model, run:

```powershell
python -m iris chat --model qwen3:8b
# or: iris chat --model qwen3:8b
python -m iris chat --select
# Optional, for a model that explicitly advertises boolean direct mode:
python -m iris chat --model qwen3:8b --direct
python -m iris chat --select --direct
```

Standard chat does not send Ollama's `think` field. `--direct` explicitly
requests `think: false` for the confirmed model only; IRIS checks the exact
installed model's `/api/show` thinking values before starting and again before
each turn. An absent, ambiguous, or incompatible advertisement rejects direct
mode without sending the message. This setting is local to the temporary CLI
provider/session; it does not change other chats or automatically choose another
model. Both modes keep the 256-token output request maximum, non-streaming chat,
and the existing context consent rules. There is no automatic retry or fallback.
On incomplete generation, IRIS may show provider-reported termination reason
and token counts when valid; these do not establish why the generation failed
and never include the model's hidden reasoning text.

`--select` discovers models from the explicitly configured loopback Ollama
provider, requires local conversational capability, and shows the deterministic
router's recommendation for confirmation. It rechecks the exact model before
creating a temporary session. Discovery failures are not treated as an empty
inventory; cancellation creates no chat session. Selection does not benchmark
models, start inference, authorize tools, or choose a fallback. `--model` and
`--select` are mutually exclusive.

The chat uses the loopback Ollama endpoint and sends no tool definitions.
Inside chat, `/diagnostico` displays a read-only, coherent snapshot of the
bound provider/model, retained turn and character counts, continuity policy,
revision, and reset generation. It does not contact the model, inspect device
resources, consume context approval, or display messages. The bound model's
current availability is **not checked**; character counts are not token counts
or guaranteed capacity for a contextual request. Known provider failures may
be explained by category, but the explanation does not establish their root
cause. Failed inference does not commit a conversational turn; it may still
have performed work inside Ollama. Diagnostics are neither logged nor saved.

Temporary conversation continuity is disabled by default. Within chat,
`/continuidad estado` shows the policy and active turn count;
`/continuidad activar` explicitly permits a rolling window for this session;
`/continuidad desactivar` prevents future rollovers. When a request reaches a
limit that a bounded rollover can resolve, IRIS may offer this choice once
before inference or a resource reading. A declined offer leaves confirmed
history unchanged. `/reiniciar` clears history and disables continuity again.
No policy or transcript is saved across sessions.

With continuity enabled, a session can complete more than eight exchanges over
its lifetime while retaining at most eight complete exchanges in active
history. IRIS first prepares an immutable candidate inference window, dropping
the fewest oldest complete pairs needed to fit the request; confirmed history
does not change before inference. After a valid response, it may drop further
old pairs to fit the complete answer and then atomically commits the final
window. It reports how many turns were retired only after that commit. Failed
inference or an answer that cannot fit even alone leaves confirmed history
unchanged. Removed exchanges are neither summarized nor recoverable from the
session; no hidden archive or persistent memory is introduced. Existing
2,000-character user, 6,000-character active/transmitted, eight-turn active,
256-output-token, and contextual limits remain unchanged. Continuity permission
never authorizes observation, context disclosure, model switching or tools.

Inside either chat mode, `/recursos <pregunta>` takes one fresh local
`system.status` reading for CPU utilization and used/total RAM in GiB. A bare
`/recursos` shows usage and takes no reading. IRIS displays the measurements,
their capture time, the exact informational JSON (including identifiers,
scope and provenance), and the selected provider/model before asking for an
explicit `si` or `sí`. Any other answer declines disclosure. Only approval
for that exact proposal permits one contextual model turn. Missing or invalid
measurements are shown locally when possible but are never sent as a complete
context. The textual `estado` command and ordinary chat are unchanged.
`/recursos` is not monitoring or a resource-pressure diagnosis; the model only
explains a point-in-time reading and cannot modify the system.

In chat mode, IRIS also recognizes a deliberately small set of direct Spanish
requests such as «¿Cuánta RAM estoy usando?», «Muéstrame el uso de CPU» and
«IRIS, revisa mis recursos». Before taking any local reading it asks separately
whether you authorize observing CPU/RAM. Only `si` or `sí` permits that one
observation. If a complete reading can become context, IRIS then shows the
existing exact disclosure preview and asks for a second, independent approval
before sending it to the selected model. Declining either step leaves the
conversation unchanged, and a new request needs new approvals. The explicit
`/recursos <pregunta>` command remains available and proceeds directly to its
existing reading and disclosure flow, without the new preliminary prompt.
Ambiguous wording may receive one clarification; unsupported, hypothetical,
quoted, educational, third-party or resource-modification requests continue as
ordinary chat rather than initiating a capability. This is conservative pattern
recognition, not general natural-language understanding, autonomous execution,
or permission to act on model output.

An incomplete request such as «Revisa mi computadora» or «¿Puedes revisar mi
equipo?» receives one prompt asking for a specific CPU/RAM question. Only a new,
independently complete request (for example, «Consulta cuánta RAM estoy usando»)
can proceed to the existing observation consent and separate disclosure consent.
«Sí» alone, another incomplete request, an unsupported action or a slash command
at this prompt cancels the clarification without reading resources or changing
the conversation. This does not diagnose the computer or authorize other tools.

For a local, two-reading comparison inside chat, use `/comparar base` to ask
permission for one CPU/RAM reading and temporary retention in process memory.
`/comparar estado` reports whether that single baseline remains valid;
`/comparar ahora` asks for separate permission for one new reading and displays
the CPU difference in percentage points and RAM-used difference in GiB.
`/comparar cancelar` discards the baseline. An approved new `/comparar base`
replaces it only after a complete reading. A baseline expires after less than
ten minutes, is consumed by one successful comparison, and is discarded on
reset or chat exit. These commands do not send readings to a model, create
conversation turns, monitor in the background, store a history, or explain why
the values changed. The two readings are point-in-time measurements, not a
trend or diagnosis. `/recursos` remains a separate, consent-gated model path.

In chat, a few direct Spanish requests can enter that same comparison path:
«¿Estoy usando más RAM que antes?», «¿Aumentó mi uso de CPU respecto a la
base?» and «Compara el uso actual de RAM con la base anterior». First create
the baseline with `/comparar base`. Without a valid baseline, the request takes
no new reading. With one, IRIS explains that it will take one fresh local
CPU/RAM reading, compare it against the retained baseline and consume the base
on success; it then asks for separate consent. The result remains local and
does not reach a model or become a conversation turn. «Antes» means only the
explicitly retained base, not historical telemetry. An ambiguous request such
as «¿Tengo más RAM que antes?» asks for a new, explicit use comparison; remote,
historical, unsupported-metric and compound action requests receive guidance
without a capture. Recognition is conservative and does not establish a base,
authorize observation, infer causes or provide general command understanding.

`/reiniciar` clears the temporary transcript; `/salir` returns to the legacy
`IRIS>` command prompt. Other input, including `estado` and unknown slash
commands, is conversation text and cannot dispatch capabilities. The session
retains at most eight completed turns, accepts at most 2,000 characters per user
message and 6,000 aggregate message characters, and requests at most 256 output
tokens. With continuity disabled, reaching a limit rejects the turn without
discarding history; reset is explicit. These are character/request limits, not
an exact tokenizer or model context-window guarantee. No transcript is
persisted, and chat responses do not authorize execution.

Programmatic contextual turns can use `ConversationContextBinder` with an
existing `ContextSnapshot`. A trusted caller first obtains an explicit human
decision about the proposal's exact item IDs and scopes, then calls
`approve(...)`; `ConversationSession.send(..., approval=...)` consumes that
process-local approval once. The `/recursos` command adds a CLI consent flow
for this specific system observation, not for arbitrary contextual evidence;
neither path is a general authentication system. Only nonempty, resolved
context with CURRENT/RECENT items and verifiable observation times is eligible.
The default maximum age is
10 minutes and approval expires after 2 minutes; both are configurable.
Context is capped at eight items, 1,500 transmitted characters, and the
existing 6,000-character combined request limit. Context is transmitted as
escaped informational JSON in the current user-role message, not stored in
session history or promoted to a system/tool role. Formatting alone cannot
guarantee prompt-injection resistance; execution authority remains outside
the model. A generated answer may repeat contextual facts, so callers must
also handle its disclosure appropriately.

Individual system metrics may display `No disponible` when the platform,
permissions, or runtime cannot provide them. This is an expected recoverable
condition and does not terminate the CLI.

## Local inference with Ollama

`OllamaProvider` uses Ollama's native local HTTP API with Python's standard
library. It discovers installed models through `/api/tags`, verifies their
declared `completion` capability through `/api/show`, and performs
non-streaming text inference through `/api/generate`. No Ollama SDK or new
runtime dependency is required.

Configuration is explicit per provider instance:

| Setting | Default | Purpose |
| --- | --- | --- |
| `provider_id` | `ollama-local` | Stable identity; independent of location. |
| `endpoint` | `http://127.0.0.1:11434` | Ollama server root URL. |
| `timeout` | `120` seconds | Finite discovery and inference timeout. |

Multiple Ollama instances can therefore be registered with different provider
IDs and endpoints. IRIS does not select between them automatically. Use only
trusted local or private endpoints; WP005 adds no public exposure, LAN discovery,
authentication, or Resource Mesh.

The shortest physical smoke test on the Windows development machine is:

```powershell
ollama pull qwen3:8b
python -m iris.intelligence.providers.ollama_smoke --model qwen3:8b
```

`qwen3:8b` is only the reference smoke model. It is not hardcoded into the
provider or treated as IRIS's model. Once Ollama and the selected model are
available locally, this inference path needs no cloud service or Internet
connection.

## Tests

```powershell
pytest
```

The [repository quality workflow](.github/workflows/ci.yml) checks pull requests
and pushes to `main` on Ubuntu 24.04 with Python 3.11. It runs the default
pytest suite, Ruff lint and formatting, strict mypy, and wheel/source builds.
Its read-only results support human review; they do not authorize a merge or
validate physical Windows or Ollama operation.

Normal tests mock HTTP and never require, start, or download Ollama models. A
real integration test is explicitly opt-in:

```powershell
$env:IRIS_RUN_OLLAMA_INTEGRATION="1"
pytest -m integration tests/integration/test_ollama_integration.py
```

The integration test defaults to `qwen3:8b`. `IRIS_OLLAMA_ENDPOINT`,
`IRIS_OLLAMA_PROVIDER_ID`, `IRIS_OLLAMA_MODEL`, and `IRIS_OLLAMA_TIMEOUT` can
override its physical test configuration without changing repository files.

## Module direction

The current request path for `estado` is:

```text
Raw terminal input → Request → DeterministicRouter → RouteDecision
                   → CommandDispatcher → CapabilityRuntime
                   → system.status tool → CapabilityResult → CLI output
```

The Router only decides a target and records a reason. It does not execute
system information, actions, skills, or other effects. `CommandDispatcher`
handles the interface-only `ayuda`, `salir`, and unknown-command responses;
for executable capabilities it delegates to `CapabilityRuntime`. It does not
implement `system.status` itself.

Capabilities are registered explicitly in process. There is no plugin loading,
filesystem discovery, or dynamic import mechanism. The registry rejects
duplicate identifiers and unknown lookups. The runtime accepts explicit input,
locates the selected capability, and returns a structured `CapabilityResult`.
Expected operational failures are represented by failed results; unexpected
programming exceptions remain visible.

The separate Intelligence path established in WP004 is:

```text
IntelligenceRequest → IntelligenceRuntime → ProviderRegistry
                    → IntelligenceProvider → IntelligenceResult
```

`IntelligenceRequest` carries text, an explicitly requested model identifier,
correlation identity, and extensible metadata. The runtime receives an explicit
provider identifier, verifies that provider/model pairing, performs inference
through a structural provider contract, and validates the returned identity.
It does not choose a provider or model, fall back automatically, or call tools.
The explicit `chat` CLI path uses this runtime through `ConversationSession`;
the legacy `estado` command uses its separate capability path. Providers are
registered explicitly per
registry instance; there is no global registry or discovery mechanism.
Intelligence providers are not Tools, and `IntelligenceRuntime` does not execute
capabilities; orchestration between those subsystems remains future work.

WP006 adds a selection layer above that runtime:

```text
IntelligenceNeed + IntelligenceResource values
    → CandidateResolver (hard requirements only)
    → RoutingPolicy (soft preferences only)
    → IntelligenceRoute
    → caller constructs IntelligenceRequest
    → IntelligenceRuntime
```

An `IntelligenceNeed` describes one cognitive need rather than an entire user
request. Its requirements contain demonstrable model capabilities and an
optional execution-location constraint. Its ordered preferences use separately
declared model affinities such as reasoning, code, fast response, or resource
efficiency. Affinities are routing evidence supplied by configuration; they are
not inferred from provider/model names and are not represented as technical
capabilities. The current capability vocabulary can describe text generation
and embedding, but no embedding provider or embedding runtime is implemented.

`CandidateResolver` removes unavailable resources and those that violate a
required capability or location. It never selects the preferred candidate.
`DeterministicRoutingPolicy` runs only over this valid candidate set, prioritizes
ordered affinity matches, and resolves ties by stable provider/model identity.
The same need, resources, and policy therefore produce the same route regardless
of input order.

An `EXACT` route satisfies every requirement and preference. `DEGRADED` still
satisfies every hard requirement but records unmet preferences. `UNSATISFIED`
selects no resource because no candidate satisfies all requirements. A
preference can never authorize a forbidden resource, and the router does not
silently fall back from local to cloud. Provider failure during inference is an
execution result, not a routing outcome; retry and fallback policy remain future
orchestration concerns.

Locality is represented only as execution location. It does not assert trust,
privacy, authorization, or data sensitivity. Those are future security and
resource-management boundaries. The router also does not decide between a
model, tool, action, or memory. The existing internal Orchestrator accepts an
explicit `IntelligenceNeed` in a `HandlingNeed`; it does not derive one from
ordinary chat or grant tool authority. Multi-resource
plans, adaptive/learned routing, benchmarks, and operational telemetry are not
implemented.

WP005 implements `OllamaProvider` behind this boundary. Ollama protocol details
remain inside the adapter; they do not become IRIS core types. Discovery
failures use specific operational exceptions because `list_models()` has no
result envelope. Inference failures use a structured failed
`IntelligenceResult`. Unexpected programming errors and contract violations
remain visible.

## Memory foundation

`MemoryCandidate` is explicit caller-supplied evidence. `MemoryService` assigns
a stable ID and UTC `recorded_at`, then persists a `MemoryRecord` through the
backend-independent `MemoryStore` contract. `SQLiteMemoryStore` uses a
caller-supplied local path and SQLite schema version 1 (`PRAGMA user_version`).
Existing databases reopen without resetting data; unsupported future versions
or unversioned nonempty databases fail without automatic modification. No
database path, capture source, or automatic persistence is wired into the CLI.

Each record retains its class (working/episodic/semantic), extensible kind,
subject, scope, retention, provenance, epistemic status, acquisition mode,
source/artifact references and distinct `observed_at`, `recorded_at`,
`valid_from`, `valid_until` timestamps. Times must be timezone aware and are
stored in UTC. Unknown times stay unknown. References are identifiers; the
memory backend does not access or copy artifacts.

`MemoryService.query(MemoryQuery(...))` defaults to `ACTIVE` records and orders
results by `recorded_at` then ID. A temporal query filters `observed_at` using
the half-open interval `[observed_from, observed_until)`; unknown observation
times do not match that range. Explicit `statuses=None` includes history.
`get(id, include_history=True)` can inspect a hidden record. Supersession
atomically stores a new record, marks the old one `SUPERSEDED`, and saves a
`SUPERSEDES` relation. `retract`, `forget` and explicit `expire` change lifecycle
without physically deleting evidence. Retention is metadata, with no daemon.

`current(subject, kind, scope, as_of)` considers only active, temporally valid
records for that exact scope. It compares effective validity/observation time,
never insertion time. Missing event time or tied latest observations produce
`AMBIGUOUS`; no matching active evidence produces `NONE`. Its `FOUND` result
identifies current **stored evidence**, not verified external truth. Historical
queries can inspect superseded or retracted records, but `current` is not a
historical state reconstruction API.

Memory does not convey authorization, instructions or automation. Acquisition
modes such as ambient can be represented without implementing perception or
permission to persist. There is no MemoryPolicy, automatic learning, vector
search, RAG, graph database, cloud sync or privacy erasure engine. Memory does
not automatically drive Context. Local databases contain readable plaintext;
the caller controls where they are stored and who can access them.

## Context foundation

`iris.context` constructs an ephemeral `ContextSnapshot` owned by an explicit
`WorkSubject` from caller-supplied `ContextCandidate` values. The canonical
snapshot stores the small immutable subject value and derives `subject_id` from
it; `request_id` remains a compatibility accessor only for `REQUEST` subjects.
The legacy `request_id` build input is adapted immediately into the same
subject-based pipeline, and cannot be supplied together with `subject`.

Each candidate has a
scoped kind/key, simple scalar value, traceable evidence reference and epistemic
status, plus independent relevance and freshness categories. Available evidence
must be explicitly eligible to be selected; Context never grants permission or
turns a claim into verified truth. Timestamps are timezone aware and normalized
to UTC, while unknown observation times stay unknown. Scope uses the same
explicit `MemoryScope` identifiers as Memory, without implicit inheritance.

The replaceable selection policy first excludes ineligible candidates, then
orders by relevance (`REQUIRED`, `HIGH`, `NORMAL`, `LOW`) and freshness
(`CURRENT`, `RECENT`, `STALE`, `UNKNOWN`). Scope, kind, key and candidate ID
break ties consistently regardless of input order. Identical candidate IDs
deduplicate; incompatible reuse of an ID fails explicitly. Equal-priority,
incompatible values for the same scoped key yield a conflict with evidence
references, not an arbitrary latest-value choice. Callers may declare other
uncertainties, including multiple plausible interpretations or missing evidence.
Snapshots report `RESOLVED`, `PARTIAL`, `AMBIGUOUS` or `CONFLICTED` accordingly.
An explicit item budget bounds every snapshot; excluding high or required
evidence due to budget reports a partial result.

`MemoryContextSource` offers an optional read-only bridge from an exact
`MemoryQuery` (subject, kind and scope) to candidates. Normal lookup includes
only active records and supplies a record ID instead of its content; content
expansion and historical lookup both require explicit caller opt-in. Multiple
matching records in reference-only mode require a narrower query or explicit
content expansion, so unrelated IDs cannot masquerade as conflicting facts.
The source does not select relevant memories or alter their lifecycle.

Context is selected evidence for the current work subject: it is separate from
persistent Memory, Session continuity and external State. Ownership does not
constrain general evidence provenance. `REQUEST` evidence must, however, match
the `REQUEST` subject or the Request root explicitly recorded in a `PLAN_STEP`
subject's `WorkOrigin`; this verifies causal compatibility, not truth or trust.
A derived subject never inherits its origin's Context—relevant evidence must be
supplied again explicitly.

Building a snapshot does not write Memory, mutate PlanRun, invoke providers or
tools, choose actions, plan, grant authorization or construct an LLM prompt. A
PLAN_STEP snapshot does not impersonate its Request origin; it can now enter
Orchestration as its own operational subject.

## Orchestrator foundation

`iris.orchestrator` implements one work-subject-scoped `observe → decide → stop`
step. An `OrchestrationInput` binds one `WorkSubject` to an exact
subject-owned `ContextSnapshot`, explicit `HandlingNeed` values and
caller-supplied `HandlerAvailability`. Ownership is checked through canonical
`subject_id`, so updated origin knowledge does not change identity and a root
Request cannot stand in for a derived PLAN_STEP. Availability is never
discovered through the network, filesystem, provider registries or device
state.

`DeterministicOrchestrationPolicy` produces exactly one immutable,
provider-neutral `OrchestrationDecision`. Targets are `SYSTEM`, `MEMORY`,
`CAPABILITY`, `INTELLIGENCE`, `CLARIFY` and `UNSATISFIED`. Structured reason
codes, need IDs, snapshot identity and context issue references provide
traceability without storing private model reasoning. Each decision records
canonical `subject_id` plus the exact `context_snapshot_id`; a pure validator
rejects decisions used with another subject or snapshot. The existing
deterministic Router can supply a recognized system route; Intelligence needs
are preserved for the separate Intelligence Router; capability IDs and Memory
operation descriptors remain inputs for their established subsystems.

Context ambiguity, conflict or missing information blocks a decision only when
the caller explicitly links that issue to the current need. Unrelated partial or
conflicted Context does not force clarification. An unavailable required handler
produces `UNSATISFIED`; several needs produce the explicit
`COMPOSITE_HANDLING_REQUIRED` result because this version performs one step.

The Orchestrator coordinates IRIS; it does not replace the systems it
coordinates. It does not execute capabilities, access Memory, invoke
Intelligence, choose providers/models, infer authorization, plan, retry or
construct prompts. Execution consumes its decisions through a separate
boundary. `request_id` is retained on REQUEST orchestration decisions solely as
a non-canonical compatibility value, is absent for PLAN_STEP decisions even
when their origin is a Request, and never appears in canonical orchestration or
execution lineage. WP018 Execution uses `subject_id` and the exact Context
snapshot instead. Iterative cognitive loops remain future work.

Memory tells IRIS what has been preserved. Context tells IRIS what is relevant
now. The Orchestrator decides which subsystem should handle the next step.
Execution performs that single step and records what happened.

## Goal and Planning foundation

`iris.planning` represents desired outcomes and possible strategies without
performing them. A `Goal` keeps its own identity, objective, scope, provenance,
constraints and success criteria. A `Plan` has a separate identity and contains
explicit assumptions plus immutable `PlanStep` values. Every step declares its
own objective, dependencies, optional high-level `HandlingKind`, constraints and
expected outcome. Expected outcomes are intentions, not observed results.

Dependencies are semantic edges rather than list ordering. Plan construction
rejects duplicate step IDs, unknown dependencies, self-dependencies, cycles and
zero-step plans. Multiple roots, multiple terminal steps and diamond-shaped DAGs
remain valid. Stable serialization orders steps and dependencies by identity;
this does not authorize concurrent execution.

The provider-independent `Planner` protocol returns one typed `PlanningResult`:
`PLAN_CREATED`, `NO_PLAN_REQUIRED`, `INSUFFICIENT_CONTEXT`, or
`UNSATISFIABLE`. `DeterministicPlanner` uses explicitly configured rules and
case-insensitive, whitespace-normalized objective matching. The production
CLI configures it from the three registered built-in strategies. It consumes
only its `PlanningRequest` and optional explicit `ContextSnapshot`; it performs
no Memory lookup, provider invocation, tool discovery, orchestration or
execution. Unknown objectives are unsatisfiable only
under that configured rule set, not claims of real-world impossibility.

Goal is not Plan. Plan is not PlanRun, authorization or execution. Planning
answers what would have to be done, validates the representation, and stops.
There is no automatic plan persistence, approval, step dispatch, progress
tracking, retry, replanning, concurrency or cognitive loop in WP011. WP008
Context remains immutable input, WP009 Orchestrator remains the handling
decision boundary, and WP010/WP018 Execution remains the single-step
side-effect boundary.

## PlanRun and progress-state foundation

`iris.plan_runs` represents one operational instance of an immutable WP011
`Plan`. A revision-zero Run contains exactly one `NOT_STARTED` `StepProgress`
for every PlanStep. Each explicit atomic `PlanRunUpdate` is checked against its
expected revision and, when valid, the deterministic `PlanRunReducer` produces
a new immutable revision. It never mutates the Plan or earlier Run snapshot.

Step progress is deliberately small: `NOT_STARTED`, `ACTIVE`, `SUCCEEDED`, and
`FAILED`. Only the documented forward transitions are legal, and terminal
transitions require references to observations already recorded in the same
Run with compatible scope. Recording an observation never changes progress.
An execution failure is therefore not automatically a failed step, and a
successful execution is not automatically a successful step.

Eligibility is derived from `Plan + PlanRun`, not persisted as progress.
`READY`, `WAITING_DEPENDENCIES`, `BLOCKED`, `ACTIVE`, and `TERMINAL` follow a
fixed precedence over progress, explicit active blockers, and dependency
states. Multiple READY steps remain unselected. Dependency failure blocks a
dependent step without manufacturing a redundant blocker.

The derived Run condition is `OPEN`, `STRUCTURALLY_COMPLETE`, or
`CANNOT_ADVANCE`. Structural completion means every step is `SUCCEEDED`; it is
not proof that the Goal is satisfied. Cannot-advance means no step is READY or
ACTIVE under the current snapshot; it is not Goal failure and does not trigger
retry, replanning, abandonment, or execution.

At the WP012 milestone, this module contained no Controller, next-step
selection, Execution bridge, outcome evaluator, attempts, retry, pause/resume,
checkpoint persistence, authorization, automatic Memory/Context mutation,
agent loop, or durable
workflow. Applying one update produces one new state snapshot and stops.

## PlanRun control-decision foundation

`iris.plan_control` observes one validated `Plan + PlanRun` revision, reuses
WP012's canonical availability and Run-condition projections, produces exactly
one immutable `ControlDecision`, and stops. Its outcomes are `STEP_SELECTED`,
`ACTIVE_WORK_PENDING`, `SELECTION_UNRESOLVED`, `RUN_CANNOT_ADVANCE`, and
`RUN_STRUCTURALLY_COMPLETE`.

Control is serial and conservative in WP013. Any `ACTIVE` step takes precedence
over selecting additional `READY` work, including when several steps are
already active. A sole `READY` step is selected directly. Multiple `READY`
steps require an explicit `StepSelectionPolicy`; absence or legitimate policy
abstention produces `SELECTION_UNRESOLVED`, never an ordering-based fallback.
Stable candidate serialization order is not operational priority.

The initial `ExplicitPriorityStepSelectionPolicy` consumes immutable,
caller-supplied integer priorities. It selects only a unique highest-priority
candidate; missing priorities and maximum-priority ties remain unresolved. A
policy result naming an unknown or non-candidate step is rejected rather than
silently repaired.

Every decision records Plan identity, Run identity, observed revision,
structured reason, candidate and active step identities, and controller/policy
provenance. `validate_control_decision_current` rejects decisions for another
Plan or Run and decisions made against an earlier revision. Validation does not
recalculate or update a stale decision.

Selection is not activation, authorization, execution, or step success.
`decide()` does not mutate Plan or PlanRun, increment the revision, create a
`PlanRunUpdate` or `HandlingNeed`, invoke Orchestration or Execution, consult
Intelligence or Memory, modify Context, retry, replan, checkpoint, schedule, or
enter a loop. `RUN_STRUCTURALLY_COMPLETE` is not Goal satisfaction, and
`RUN_CANNOT_ADVANCE` is not Goal failure.

This controller is available to explicit internal callers. The current
`planificar` and `chat` CLI paths do not construct a PlanRun or call `decide()`;
the controller cannot independently turn a conceptual Planning result into an
authorized execution request.

## PlanStep handling-preparation foundation

`iris.plan_handling` accepts one current `ControlDecision(STEP_SELECTED)`,
resolves the exact selected `PlanStep`, reuses WP012's canonical `READY`
projection, and produces one immutable `StepHandlingPreparationResult`. It
reuses the existing `iris.orchestrator.HandlingNeed` contract and stops before
orchestration, handler availability, authorization, activation, or execution.

Preparation is strictly declarative. A missing `required_handling` produces
`HANDLING_UNSPECIFIED`. Declared `SYSTEM`, `MEMORY`, or `INTELLIGENCE` handling
without a complete, compatible `StepHandlingSpecification` produces
`INSUFFICIENT_DETAIL`. `CAPABILITY` alone is sufficient for a generic
capability need whose `capability_id` remains `None`; an explicit compatible
specification may supply the identity. Missing detail is never inferred from
the step objective, expected outcome, constraints, Context, Memory, a model, or
a registry.
Supplying a specification for a step whose handling was not declared is a
contract contradiction and is rejected; a specification cannot silently
override the Plan.

Every prepared need has empty blockers and a deterministic identity derived
from Plan ID, Run ID, observed revision, and step ID. The preparation result
records those same causal identities plus a structured reason and preparer
provenance. `validate_step_handling_preparation_current` rejects another Plan,
another Run, a stale revision, a missing step, a non-`READY` prepared step, or
a noncanonical need identity; it does not refresh or repair the result.

Preparation does not create a synthetic `Request`, convert planning
constraints into authorization, convert expected outcomes into execution
input, call the Orchestrator or ExecutionCoordinator, mutate PlanRun, activate
the step, increment the revision, retry, replan, ask the user, persist state, or
enter a loop. `PREPARED` means only that a valid semantic need can be stated;
it does not mean safe, authorized, available, active, or executed.

## Work subject and origin foundation

`iris.work_identity` represents the current operational unit of work separately
from its known root cause. A `WorkSubject` is either a `REQUEST`, referenced by
`RequestWorkReference(request_id)`, or a `PLAN_STEP`, referenced by
`PlanStepWorkReference(plan_id, run_id, step_id)`. The typed reference must
match the subject kind.

`subject_id` is derived internally from a canonical structured encoding of the
kind and typed reference. It does not include origin, PlanRun revision, state,
Context, handling, time, authorization, or random data. Consequently, one step
in one PlanRun retains its identity across revisions, while another Plan, Run,
or step has a different identity.

An optional `WorkOrigin(source_type, source_id)` records only the known root
causal reference. The Request adapter records the Request itself as its root.
The PlanStep adapter preserves an origin explicitly supplied by the caller or
uses `None`; it never discovers or fabricates one. Origin is descriptive
provenance, not an authenticated principal, permission, trust decision,
authorization, inherited Context, payload, or lineage graph.

The PlanStep adapter reuses WP012 PlanRun validation and verifies that the step
exists, but does not inspect availability or require a ControlDecision. Work
identity creation does not mutate PlanRun, activate work, create a
HandlingNeed, orchestrate, execute, persist, schedule, or introduce lifecycle
state. The subsystem's model layer depends only on identity primitives; its
adapter layer knows the established Request and Plan/PlanRun contracts.

## Execution foundation

`iris.execution` implements `decide → execute once → observe result → stop` for
both REQUEST and PLAN_STEP work subjects. An immutable `ExecutionRequest` binds
an independent execution ID to the complete `WorkSubject`, exact
`ContextSnapshot`, current `OrchestrationDecision`, and explicit handler
operands. Construction reuses WP017 currentness validation: subject ownership
is checked by `subject_id`, while the exact Context snapshot ID must match the
decision. A changed origin description does not change ownership, and a root
Request cannot impersonate derived PLAN_STEP work.

The lightweight `ExecutionResult` records `subject_id`, decision and Context
snapshot IDs, target, handler reference, structured status/output/failure, and
UTC start/completion timestamps. It stores no canonical `request_id`; the four
subject, snapshot, decision, and execution identities remain distinct.

`ExecutionCoordinator` dispatches deterministically from the already-selected
target to one caller-registered handler. `SYSTEM`, `MEMORY`, `CAPABILITY`, and
`INTELLIGENCE` are executable. `CLARIFY` and `UNSATISFIED` are terminal and
produce `NOT_EXECUTED` with zero handler calls. A missing executable handler is
reported as `REJECTED`; it never selects another subsystem.

The handlers are deliberately small adapters. They reuse `CommandDispatcher`,
`MemoryService`, `CapabilityRuntime`, and the existing Intelligence Router plus
`IntelligenceRuntime`. Intelligence routing still selects provider/model;
degraded but admissible routes execute once, while an unsatisfied route never
reaches the runtime. Memory executes only the operation and operands explicitly
carried by the decision/request. SYSTEM execution consumes a neutral immutable
`CapabilityInput` rather than a Request. `CommandDispatcher.dispatch_route()`
is the single Request-neutral route implementation; the legacy
`dispatch(request, decision)` API only adapts Request data into neutral
operands, preserving existing CLI behavior without synthetic Requests. No
automatic memory write occurs.

Execution is the explicit side-effect boundary of IRIS. Within one coordinator
call the selected handler is invoked at most once. This is not a global
exactly-once guarantee: there is no durable execution ledger, deduplication, or
idempotency framework. A failed execution is an observation, not permission to
retry: WP018 performs no retry, fallback,
rerouting, second orchestration, response synthesis, Context mutation, planning,
workflow decomposition, rollback, or automatic persistence. This is
at-most-once invocation within one process call, not distributed exactly-once
semantics.

Expected domain/operational outcomes are represented as `FAILED` or `REJECTED`;
contract violations and unexpected programming defects propagate. Explicit
dependency wiring and immutable trace data leave room to insert authorization,
confirmation, audit, cancellation, or policy checks around this boundary later,
without claiming any of those systems exist today. The Cognitive Loop comes
later.

## Execution observation foundation

`iris.execution_observation` adapts one completed `ExecutionResult` belonging
to a `PLAN_STEP` WorkSubject into one generic `PlanObservation`, then stops. It
validates the Plan/PlanRun pair with WP012, reads Plan/Run/step ownership only
from the typed `PlanStepWorkReference`, and requires the result's `subject_id`
to match. `WorkOrigin` is never used to repair or infer ownership.

The observation records `source="execution"`, `kind="execution_result"`, and
the concrete `execution_id` as `source_reference`. Its independent
`observation_id` identifies the evidence record. The payload is an explicit,
stable serialization of decision/context lineage, target and reason, execution
status, handler reference, timing, output, failure, and metadata; it does not
copy the result trace wholesale or duplicate execution/subject identity.

All four execution statuses are observable facts. `SUCCEEDED`, `FAILED`,
`REJECTED`, and `NOT_EXECUTED` are recorded without assessing a PlanStep's
expected outcome. In particular, Execution success is not Step success, and
failed, rejected, or non-executed work is not automatically PlanStep failure.
`ExecutionResult` and `PlanObservation` remain distinct contracts;
`PlanObservation` is not an outcome assessment.

Duplicate execution evidence is rejected locally when the same PlanRun already
contains an observation whose source is `execution` and whose source reference
is the same execution ID. This is evidence deduplication, not execution
deduplication, durable replay protection, idempotency, or exactly-once delivery.
Different executions for the same subject or decision remain distinct facts.

The adapter neither builds nor applies a Run update. A caller may explicitly
wrap the returned observation in `RecordObservationUpdate` and pass it to the
generic `PlanRunReducer`; that operation appends evidence and advances the Run
revision while leaving StepProgress and blockers unchanged. Recording evidence
does not invoke execution, assess outcomes, mutate progress, retry, replan,
or enter a control loop.

## Step outcome assessment foundation

`iris.outcome_assessment` evaluates an explicit tuple of already-recorded
`PlanObservation` values against the canonical `PlanStep` definition and
returns one inert `StepOutcomeAssessment`, then stops:

```text
Plan + PlanRun + PlanStep + explicit PlanObservation values
    → StepOutcomeEvaluator
    → StepOutcomeAssessment
    → STOP
```

The assessment records independent assessment identity, Plan/Run/step lineage,
the observed Run revision, exact evidence IDs, evaluator provenance, UTC time,
an epistemic status, and immutable structured details. Evidence must belong to
the same Run and step, must already be present in the immutable PlanRun, and
must equal the canonical recorded observation rather than merely reusing its
ID. Evidence selection remains the caller's responsibility; the evaluator does
not scan the Run to choose evidence.

The initial `ConservativeStepOutcomeEvaluator` is deliberately abstaining. An
empty evidence tuple yields `INSUFFICIENT_EVIDENCE`; valid evidence for which no
explicit deterministic rule exists yields `INDETERMINATE`. It never treats an
execution's `SUCCEEDED` status as proof that the expected outcome was achieved,
and it never treats `FAILED`, `REJECTED`, or `NOT_EXECUTED` as proof that the
outcome was not achieved. `SATISFIED` and `NOT_SATISFIED` remain supported by
the model and replaceable evaluator contract for future explicit verifiers.

Assessment is epistemic, not operational policy. WP020 does not create a
`StepProgressUpdate`, mutate or persist PlanRun, invoke the reducer, derive
availability or Run condition, evaluate Goal success, call Intelligence, chain
evaluators, retry, replan, or select subsequent work. The stored Run revision
is audit lineage only; WP020 introduces no assessment-currentness rule.

## Step progress transition decision foundation

`iris.step_progress_transition` consumes one explicitly supplied
`StepOutcomeAssessment` with the canonical `Plan`, current immutable `PlanRun`,
and canonical `PlanStep`. It validates identity and evidence lineage, checks
whether the assessment can conservatively govern the current step state,
invokes a replaceable transition policy only when applicable, and returns one
inert `StepProgressTransitionDecision`:

```text
StepOutcomeAssessment
    → assessment applicability
    → StepProgressTransitionPolicy
    → StepProgressTransitionDecision
    → STOP
```

Assessment revision and decision revision have deliberately different
semantics. `StepOutcomeAssessment.run_revision` is historical audit lineage;
an older assessment may remain applicable after unrelated Run revisions.
`StepProgressTransitionDecision.observed_revision` is instead a strict
currentness anchor: a later consumer must reject the decision after any Run
revision change.

The conservative applicability rule requires the assessment evidence IDs to
equal the current step-scoped observation IDs. New evidence for the same step
therefore produces `NO_TRANSITION` with
`INCOMPLETE_CURRENT_EVIDENCE_BASIS`; it does not invalidate or overwrite the
historical assessment. Run-level and other-step observations are excluded. An
assessment predating the current `ACTIVE` state's `changed_at` likewise
produces an auditable `NO_TRANSITION` without invoking the policy.

The baseline policy permits exactly one positive result: an applicable
`ACTIVE` + `SATISFIED` assessment requests `SUCCEEDED`. `NOT_SATISFIED` never
means `FAILED`, `NOT_STARTED` never jumps directly to `SUCCEEDED`, and terminal
steps are not reopened or resurrected by later assessments. WP021 creates no
`StepProgressUpdate`, invokes no reducer, mutates no PlanRun state, and performs
no retry, waiting, recovery, replanning, authorization, or external I/O.

## Step progress update synthesis foundation

`iris.step_progress_update_synthesis` binds one current actionable
`StepProgressTransitionDecision` to its explicitly supplied matching
`StepOutcomeAssessment` and returns the existing WP012 `StepProgressUpdate`:

```text
StepOutcomeAssessment + StepProgressTransitionDecision
    → StepProgressUpdateSynthesizer
    → StepProgressUpdate
    → STOP
```

The WP021 currentness validator first anchors synthesis to the exact current
PlanRun revision and observed source state. A `NO_TRANSITION` decision is valid
but non-materializable. For a positive decision, the assessment must match the
decision's Plan/Run/step/assessment identities, be `SATISFIED`, predate the
decision, cover the exact current step-scoped evidence basis, and be no older
than the current `ACTIVE` state.

The decision supplies what changes: step, target state, and observed revision.
The assessment supplies the terminal evidence IDs. The resulting update uses
`expected_revision = decision.observed_revision` and immediate provenance
`source_type="step_progress_transition"` with the decision ID. Decision
currentness protects decision-to-update synthesis; the update's expected
revision separately protects later update-to-Run mutation.

WP022 does not invoke `PlanRunReducer`, mutate PlanRun, rediscover or reevaluate
the assessment, rerun transition policy, deduplicate repeated synthesis, or
continue the plan. A caller may later apply the update explicitly through the
existing reducer; until then the Run remains unchanged.

## PlanRun progress advancement foundation

`iris.plan_run_advancement` composes exactly one existing progress update with
exactly one post-mutation control pass:

```text
StepProgressUpdate
    → PlanRunProgressAdvancer
    → PlanRunReducer
    → PlanRun(N+1)
    → PlanRunController
    → ControlDecision(N+1)
    → STOP
```

The reducer remains the authority for update identity, expected revision,
evidence, legal transitions, and immutable Run derivation. The controller then
observes only the derived `N+1` Run, and its decision is validated current for
that revision. `PlanRunProgressAdvanceResult` preserves the source update ID and
revision together with the new Run and the one resulting control decision.

This is bounded progress advancement, not a transaction or workflow loop. A
selected step remains `NOT_STARTED`: selection does not activate, prepare,
or execute it. The subsystem performs no persistence, retry, recovery,
replanning, Goal evaluation, second update, or automatic continuation.

## PlanStep execution binding foundation

`iris.plan_step_execution_binding` proves that one current selection, one
current prepared handling need, and one existing execution request all describe
the same exact pre-activation PlanStep on the same PlanRun revision:

```text
STEP_SELECTED + PREPARED handling + ExecutionRequest + PlanRun revision N
    → PlanStepExecutionBinder
    → PlanStepExecutionBinding(revision N)
    → STOP
```

The compact immutable binding preserves Plan/Run/step identity together with
the execution attempt, WorkSubject, ContextSnapshot, orchestration decision,
and HandlingNeed identities. Its currentness validator requires the exact Run
revision and confirms that the step remains `NOT_STARTED` and canonically
`READY`; any Run revision change requires a new binding even when the apparent
work identity is otherwise unchanged.

Binding is only a lineage witness. It does not activate the step, create a
`StepProgressUpdate`, invoke the reducer, admit or schedule execution, reserve
a handler, prove current handler availability, call `ExecutionCoordinator`, or
invoke a handler. Selection, preparation, request construction, binding,
runtime admission, and actual execution remain distinct boundaries.

## PlanStep execution start foundation

`iris.plan_step_execution_start` composes a still-current WP024 binding with
the exact bound `ExecutionRequest` at the real in-process handler boundary:

```text
current PlanStepExecutionBinding + exact ExecutionRequest
    → ExecutionCoordinator resolves the concrete handler
    → no handler: REJECTED, no activation, STOP
    → handler exists: revalidate currentness
    → StepProgressUpdate(NOT_STARTED → ACTIVE)
    → PlanRunReducer derives Run(N+1)
    → invoke that exact handler once
    → ExecutionResult
    → STOP
```

The generic `ExecutionStartGate` knows nothing about plans or `ACTIVE`; it only
lets a higher composition commit required start state after concrete handler
resolution and immediately before invocation. Existing execution callers that
omit the gate retain WP018 behavior.

`ACTIVE` means that a concrete handler was resolved and the local start
transition succeeded while execution was crossing toward invocation. It does
not mean that handler code completed, produced side effects, or achieved the
PlanStep outcome. Handler `SUCCEEDED`, `FAILED`, and invoked-handler `REJECTED`
results all leave the step `ACTIVE`; WP019-WP023 remain responsible for later
evidence interpretation and progress advancement.

This boundary guarantees only that handler invocation implies prior successful
activation. The reverse is intentionally false: a process failure can occur
after Run(N+1) is derived and before or during handler user code. WP025 has no
durable transaction, rollback, retry, reservation, queue, checkpoint, recovery,
or exactly-once guarantee. Escaping post-activation exceptions preserve the
derived ACTIVE Run and activation update identity for the caller.

## PlanStep execution-result recording foundation

`iris.plan_step_execution_result_recording` records one already-produced WP025
execution result into the exact immutable Run revision that result is authorized
to extend:

```text
PlanStepExecutionStartResult + exact recording-base PlanRun
    → reconstruct canonical PLAN_STEP WorkSubject
    → ExecutionObservationAdapter creates one PlanObservation
    → one RecordObservationUpdate
    → PlanRunReducer derives Run(N+1)
    → unchanged StepProgress
    → STOP
```

For a started attempt, the exact base is WP025's returned `ACTIVE` Run. For
handler unavailability, it is the original `NOT_STARTED` Run at the WP025 source
revision. Reusing the same start result against WP026's descendant Run is a
lineage error before observation adaptation.

Recording preserves the execution fact; it does not assess the expected
outcome, synthesize a progress transition, invoke a handler, retry execution,
select subsequent work, or continue the Plan. Execution `SUCCEEDED`, `FAILED`,
and `REJECTED` therefore leave the recording-base StepProgress state unchanged.

## PlanStep complete evidence assessment foundation

`iris.plan_step_evidence_assessment` evaluates the complete canonical evidence
basis of one PlanStep in one explicitly supplied immutable PlanRun revision:

```text
Plan + explicit PlanRun revision + step_id
    → validate PlanRun lineage
    → resolve the canonical PlanStep
    → collect every observation scoped exactly to that step
    → invoke one StepOutcomeEvaluator
    → validate assessment identity, evidence basis, and time
    → StepOutcomeAssessment
    → STOP
```

Evidence collection is structural: it preserves canonical Run ordering and
does not rank, filter semantically, or privilege execution observations. Run-
level observations, other-step observations, blockers, dependencies, and
StepProgress state do not enter the Step evidence basis.

The assessor establishes no global latest-Run authority. An assessment remains
an epistemic artifact of its recorded Run revision; WP021 separately determines
later operational applicability. WP027 performs no observation creation,
PlanRun mutation, progress transition, update synthesis, retry, execution, or
automatic continuation.

## PlanStep evidence-assessment transition composition

`iris.plan_step_evidence_transition` composes the existing WP027 and WP021
boundaries over one explicitly supplied immutable PlanRun revision:

```text
Plan + explicit PlanRun revision + step_id
    → PlanStepEvidenceAssessor produces one complete-basis assessment
    → resolve the canonical PlanStep
    → StepProgressTransitionDecider produces one operational decision
    → validate decision currentness against that same Run revision
    → assessment + transition decision
    → STOP
```

The assessment and decision remain distinct artifacts and observe the same Run
revision. A valid `NO_TRANSITION` is returned normally. WP028 creates no
`StepProgressUpdate`, invokes no reducer or controller, mutates no Run, and does
not continue execution; WP022 and WP023 retain those later responsibilities.

## PlanStep progress-update preparation

`iris.plan_step_progress_update_preparation` composes WP028 with WP022 over one
explicit immutable PlanRun revision. It preserves WP028's exact assessment and
transition decision, branches only on the decision action, and invokes WP022
exactly once only for `TRANSITION`. A `NO_TRANSITION` result carries no update.

The optional `StepProgressUpdate` is inert and revision-bound. WP029 does not
apply it, invoke a reducer or WP023, mutate the Run, retry, or continue the Plan.

## PlanStep progress advancement composition

`iris.plan_step_progress_advancement` composes WP029 with WP023 over one
explicit immutable PlanRun revision. It runs WP029 exactly once and, only when
an update exists, passes that exact update through WP023 exactly once to obtain
one successor Run and one fresh ControlDecision.

The returned ControlDecision is inert. WP030 does not activate selected work,
execute a step, retry, persist state, recompute control, or continue the Plan.

## Post-advancement PlanStep handling preparation

`iris.plan_step_handling_preparation` composes WP030 with WP014. It invokes
WP030 exactly once and stops without handling preparation when no advancement
exists or when the exact fresh post-advancement `ControlDecision` is not
`STEP_SELECTED`. Only `STEP_SELECTED` authorizes exactly one WP014 preparation
against the exact successor Run and exact fresh decision, without accepting or
resolving a `StepHandlingSpecification`.

The exact WP014 result is returned whether its status is `PREPARED`,
`HANDLING_UNSPECIFIED`, or `INSUFFICIENT_DETAIL`. WP031 performs no additional
control, specification lookup, orchestration, activation, execution, mutation,
retry, or continuation. Fresh control and prepared handling remain inert
artifacts at this boundary.

## Post-advancement selected-Step WorkSubject materialization

`iris.plan_step_work_subject_materialization` composes WP031 with the existing
WP015 PlanStep identity adapter. It invokes WP031 exactly once and produces no
subject when there is no advancement or when fresh post-advancement control is
not `STEP_SELECTED`. Only `STEP_SELECTED` authorizes exactly one WP015 call,
using the exact successor Run and the freshly selected Step identity. The
processed Step and newly selected Step may differ.

`PREPARED`, `HANDLING_UNSPECIFIED`, and `INSUFFICIENT_DETAIL` handling outcomes
all remain compatible with stable work identity. The resulting canonical
`PLAN_STEP` `WorkSubject` has no synthesized `WorkOrigin`, and its identity does
not encode PlanRun revision; successor revision currentness remains represented
by the advancement and fresh control artifacts. WP032 creates no Context,
orchestration, execution request, binding, activation, execution, second
control pass, or continuation.

## Post-selection WorkSubject Context materialization

`iris.plan_step_context_materialization` composes WP032 with the existing WP016
`ContextEngine`. It invokes WP032 exactly once and builds no snapshot when no
selected `WorkSubject` exists. When a subject exists, WP033 invokes WP016
exactly once with that exact subject and the caller's explicit candidates,
uncertainties, budget, and creation time, then stops.

Snapshot absence means only that no WorkSubject existed. An empty snapshot is
still a real `ContextSnapshot`, and `RESOLVED`, `PARTIAL`, `AMBIGUOUS`, and
`CONFLICTED` remain legitimate terminal results. WP033 performs no candidate
discovery, Memory retrieval, WorkOrigin synthesis, orchestration, execution,
retry, persistence, or continuation. Context ownership remains stable
WorkSubject ownership and does not prove a PlanRun revision.

## Post-Context selected-Step orchestration

`iris.plan_step_orchestration` composes WP033 with the existing WP017
`Orchestrator`. It invokes WP033 exactly once. No selected WorkSubject/Context,
`HANDLING_UNSPECIFIED`, and `INSUFFICIENT_DETAIL` all stop without
orchestration. `PREPARED` handling invokes WP017 exactly once using the exact
upstream WorkSubject, ContextSnapshot, revision-sensitive HandlingNeed, and
caller-supplied HandlerAvailability, then preserves the resulting decision and
stops. An unavailable prepared handler therefore produces a real canonical
`UNSATISFIED` decision rather than decision absence.

WP034 performs no handler discovery, handling enrichment, ContextBlocker
synthesis, execution request construction, binding, activation, execution,
mutation, retry, or continuation. Context status alone does not authorize
clarification; availability is neither authorization nor a durable freshness
proof; and an `OrchestrationDecision` remains an inert decision bound to the
exact WorkSubject and ContextSnapshot, not permission to execute.

## Post-orchestration ExecutionRequest materialization

`iris.plan_step_execution_request_materialization` composes WP034 with the
existing WP018 `ExecutionRequest` model. It invokes WP034 exactly once. When no
`OrchestrationDecision` exists, no request identity or request timestamp is
generated and the boundary returns `execution_request=None`. When a decision
exists, WP035 creates exactly one request from the exact upstream WorkSubject,
ContextSnapshot, and decision, plus the caller's explicit execution input, and
then stops.

Terminal `UNSATISFIED` (and globally valid `CLARIFY`) decisions still support
real requests with no execution input; request existence is not filtered by
WP024 PlanStep bindability. Executable targets retain WP018's target-specific
input validation. WP035 does not infer operands, enrich generic capability
identity, bind or activate a PlanStep, invoke an `ExecutionCoordinator`, run a
handler, mutate a PlanRun, retry, persist, or continue. An `ExecutionRequest`
is an inert request artifact, not execution authorization or execution itself.

## Post-request PlanStep execution binding composition

`iris.plan_step_execution_binding_composition` composes WP035 with the existing
WP024 `PlanStepExecutionBinder`. It invokes WP035 exactly once. Request absence
stops successfully with no binder call and `execution_binding=None`. Request
presence invokes WP024 exactly once using the exact successor pre-activation
PlanRun, fresh ControlDecision, current handling preparation, and canonical
ExecutionRequest preserved by WP035.

WP024 remains the sole bindability authority. Terminal `CLARIFY` and
`UNSATISFIED` requests therefore reach WP024 and retain its canonical rejection
rather than becoming successful no-binding outcomes. A successful binding is
only a current-revision lineage witness: WP036 performs no admission,
activation, handler resolution, execution, result recording, retry,
persistence, or continuation, and it stops at the exact WP024 binding.

## Post-binding PlanStep execution-start composition

`iris.plan_step_execution_start_composition` composes WP036 with an explicitly
configured WP025 `PlanStepExecutionStartCoordinator`. WP036 is invoked exactly
once. Binding absence stops successfully without calling WP025. Binding
presence passes the exact successor pre-activation Run, binding, and
ExecutionRequest to WP025 exactly once and preserves its exact start result.

WP037 adds no runtime configuration or handler policy. WP025 remains the owner
of revalidation, handler resolution, activation, invocation, and the canonical
handler-unavailable result. A source Run at revision N may yield a bound
pre-activation Run at N+1 and, only after successful activation, an ACTIVE Run
at N+2. Handler `SUCCEEDED`, `FAILED`, and invoked `REJECTED` outcomes all leave
the selected step ACTIVE; WP037 neither records nor assesses the ExecutionResult
and never continues the Plan.

## Post-start PlanStep execution-result recording composition

`iris.plan_step_execution_result_recording_composition` composes WP037 with the
existing WP026 `PlanStepExecutionResultRecorder`. WP037 is invoked exactly once.
Start-result absence stops successfully without calling WP026. A normal start
result invokes WP026 exactly once using the exact `ACTIVE` Run when activation
occurred, or the exact pre-activation successor Run when handler unavailability
left the selected step `NOT_STARTED`, then preserves the exact recording result
and stops.

Handler unavailability is therefore recordable execution evidence rather than
result absence. Invoked `SUCCEEDED`, `FAILED`, and `REJECTED` outcomes are also
recorded as uninterpreted facts against their exact `ACTIVE` Run. Recording
advances the chosen Run by one evidence revision while preserving StepProgress;
it does not assess the expected outcome or map `ExecutionStatus` to a progress
state. A post-ACTIVE `PlanStepExecutionInvocationError` remains exceptional and
is propagated without synthetic result or observation construction. WP038 does
not invoke WP027, retry execution, roll back activation, or continue the Plan.

## Post-recording PlanStep complete-evidence assessment composition

`iris.plan_step_execution_evidence_assessment_composition` composes WP038 with
the existing WP027 `PlanStepEvidenceAssessor`. WP038 is invoked exactly once.
Recording absence stops successfully without calling WP027 and preserves the
earlier cumulative `assessment`. Recording presence invokes WP027 exactly once
with the exact recorded Run and the exact recorded step, preserves its complete
Step-scoped evidence assessment separately as `post_recording_assessment`, and
stops.

The newly recorded execution observation must belong to that complete evidence
basis, but WP039 does not assess only the new observation. Handler-unavailable
evidence and invoked `SUCCEEDED`, `FAILED`, or `REJECTED` results all take the
same assessment path. WP039 does not map `ExecutionStatus` or StepProgress to an
outcome, invoke transition policy, mutate a Run, retry, recover, or continue the
Plan. Post-ACTIVE invocation exceptions remain exceptional and unrecorded.

## Post-assessment PlanStep transition-decision composition

`iris.plan_step_execution_transition_decision_composition` composes WP039 with
the existing WP021 `StepProgressTransitionDecider`. WP039 is invoked exactly
once. Post-recording assessment absence stops successfully without calling the
decider. Assessment presence supplies WP021 with the exact recorded Run, its
exact canonical selected step, and the exact WP039 assessment, then preserves
the current transition decision separately as
`post_recording_transition_decision` and stops.

The earlier cumulative `assessment` and `transition_decision` remain distinct
from the post-recording pair. A valid `NO_TRANSITION` is a real decision rather
than absence, including handler-unavailable evidence over a `NOT_STARTED` step.
WP040 does not reinterpret execution status, reassess evidence, synthesize a
progress update, mutate or advance a Run, re-control, retry, recover, or
continue the Plan.

## Post-decision PlanStep progress-update composition

`iris.plan_step_execution_progress_update_composition` composes WP040 with the
existing WP022 `StepProgressUpdateSynthesizer`. WP040 is invoked exactly once.
Decision absence and an explicit `NO_TRANSITION` remain distinct successful
outcomes, but both stop without calling WP022 and return
`post_recording_progress_update=None`. A `TRANSITION` decision invokes WP022
exactly once with the supplied Plan and the exact recorded Run, post-recording
assessment, and post-recording decision preserved by WP040.

The exact inert `StepProgressUpdate` returned by WP022 is preserved separately
as `post_recording_progress_update`. The earlier cumulative assessment,
decision, and progress update may describe processed Step A while the new
post-recording artifacts describe selected and executed Step B; WP041 keeps
those lineages distinct. It does not reassess evidence, recompute transition
policy, apply the update, invoke a reducer, mutate or advance a Run, re-control,
retry, recover, persist, or continue the Plan.

## Post-recording PlanStep progress-advancement composition

`iris.plan_step_execution_progress_advancement_composition` composes WP041
with the existing WP023 `PlanRunProgressAdvancer`. WP041 is invoked exactly
once. When no post-recording progress update exists, WP023 is not called and
`post_recording_advancement_result` is `None`. When the exact inert update
exists, WP042 invokes WP023 exactly once against the exact
`execution_recording_result.recorded_run`, never the original source Run of the
larger operation.

The exact successor Run and fresh `ControlDecision` returned by WP023 are
preserved inside `post_recording_advancement_result`. Earlier artifacts may
describe Step A, post-recording artifacts and advancement may describe Step B,
and fresh control may select Step C. WP042 preserves those distinct lineages
and stops at the inert fresh decision. It performs no second control pass,
handling preparation, identity or Context materialization, orchestration,
request construction, binding, activation, execution, retry, persistence, or
automatic continuation.

## Post-recording PlanStep handling-preparation composition

`iris.plan_step_execution_handling_preparation_composition` invokes WP042
exactly once and conditionally composes its exact post-recording successor Run
and fresh `ControlDecision` with the existing WP014
`PlanStepHandlingPreparer`. No post-recording advancement, or any fresh control
kind other than `STEP_SELECTED`, stops without invoking WP014 and preserves
`post_recording_handling_preparation=None`. A fresh `STEP_SELECTED` decision
invokes WP014 exactly once with the exact Plan, exact successor Run, and exact
fresh control. No `StepHandlingSpecification` is resolved or supplied.

The exact WP014 result is preserved for all canonical statuses, including
`PREPARED`, `HANDLING_UNSPECIFIED`, and `INSUFFICIENT_DETAIL`. The inherited
`handling_preparation` for the previously selected and executed Step B remains
distinct from `post_recording_handling_preparation` for a newly selected Step
C. WP043 stops at that inert preparation result. It performs no WorkSubject or
Context materialization, orchestration, request construction, binding,
activation, execution, retry, recovery, persistence, re-control, or automatic
continuation.

## Post-recording selected-PlanStep WorkSubject materialization

`iris.plan_step_execution_work_subject_materialization_composition` invokes
WP043 exactly once and, only for its exact fresh post-recording
`STEP_SELECTED`, invokes the canonical WP015 `work_subject_from_plan_step`
adapter exactly once with the exact Plan, successor Run, and freshly selected
Step identifier. The result preserves the earlier `work_subject` for executed
Step B and separately appends `post_recording_work_subject` for selected Step
C. No `WorkOrigin`, subject ID, revision, or identity hint is supplied by
WP044.

This materializes identity only. `PREPARED`, `HANDLING_UNSPECIFIED`, and
`INSUFFICIENT_DETAIL` handling outcomes are all compatible with the same stable
selected-work identity: a WorkSubject neither proves handling readiness nor
authorizes execution. PlanRun revision remains currentness evidence outside
the WorkSubject identity. WP044 stops before Context construction,
orchestration, request construction, binding, activation, execution, mutation,
or automatic continuation.

## Post-recording selected-PlanStep Context materialization

`iris.plan_step_execution_context_materialization_composition` invokes WP044
exactly once and contextualizes only its exact optional
`post_recording_work_subject`. Step B's inherited `candidates`, `budget`,
`uncertainties`, and `created_at` remain separate from the explicitly supplied
post-recording Context inputs for Step C; Context is never inherited implicitly
between WorkSubjects. The inherited `context_snapshot` and the new
`post_recording_context_snapshot` remain distinct causal artifacts.

WP045 invokes the canonical WP016 `ContextEngine` once when Step C identity
exists, regardless of whether handling is `PREPARED`, `HANDLING_UNSPECIFIED`,
or `INSUFFICIENT_DETAIL`. An empty selection is still a real ContextSnapshot,
and `RESOLVED`, `PARTIAL`, `AMBIGUOUS`, or `CONFLICTED` status triggers no
downstream action. ContextSnapshot is not Memory and does not authorize
execution. Repeated materialization may create distinct snapshot identities.
WP045 stops before orchestration, request construction, binding, activation,
execution, mutation, persistence, or automatic continuation.

## Post-recording selected-PlanStep orchestration composition

`iris.plan_step_execution_orchestration_composition` invokes WP045 exactly
once and preserves its exact Step C handling preparation, WorkSubject, and
ContextSnapshot. Step B's inherited `availability` remains separate from the
explicitly supplied `post_recording_availability` used for Step C. The two
Context input sets established by WP045 likewise remain causally distinct.

Context existence alone does not authorize orchestration. Only an exact
`PREPARED` Step C handling result reaches the canonical WP017 `Orchestrator`;
`HANDLING_UNSPECIFIED` and `INSUFFICIENT_DETAIL` preserve their real Step C
WorkSubject and ContextSnapshot while stopping with no post-recording
orchestration decision. On the prepared branch WP046 supplies the exact Step C
WorkSubject, exact ContextSnapshot, exact unmodified `HandlingNeed`, and exact
post-recording availability. Context status does not become new policy, and a
real WP017 `UNSATISFIED` result remains a real decision rather than absence.

The inherited `orchestration_decision` and the new
`post_recording_orchestration_decision` occupy distinct causal positions.
WP046 stops at the inert Step C `OrchestrationDecision`; it constructs no
ExecutionRequest and performs no binding, activation, execution, retry,
persistence, recursive continuation, or autonomous loop. Step C remains
`NOT_STARTED`.

## Post-recording ExecutionRequest materialization composition

`iris.plan_step_execution_request_materialization_composition` invokes WP046
exactly once and preserves its complete bounded result. When no exact Step C
`post_recording_orchestration_decision` exists, WP047 consumes neither an
execution identity nor a request timestamp and stops with no post-recording
request. Every real Step C decision instead materializes one canonical WP018
`ExecutionRequest` from the exact Step C WorkSubject, ContextSnapshot, and
OrchestrationDecision plus the separately supplied
`post_recording_execution_input`.

The inherited Step B `execution_input` and Step C post-recording input occupy
different causal positions and are never substituted for one another. A real
terminal decision such as `UNSATISFIED` still produces a real terminal request
with the canonical `None` input; request existence does not mean the request is
executable or bindable. The inherited `execution_request` remains distinct
from `post_recording_execution_request`, including a distinct execution
identity.

WP047 stops at the inert Step C `ExecutionRequest`. It performs no binding,
approval, admission, activation, execution, availability discovery, retry,
scheduling, persistence, recursive continuation, or autonomous loop. An
ExecutionRequest is an explicit handoff artifact, not execution authority, and
Step C remains `NOT_STARTED`.

## Post-recording PlanStep execution binding composition

`iris.plan_step_execution_binding_post_recording_composition` invokes WP047
once with the complete, separate Step B and Step C operands. It validates the
delegated lineage before invoking the canonical WP024 `PlanStepExecutionBinder`.
No Step C request means no binder call and no post-recording binding. Every
canonical, validated Step C request reaches WP024 exactly once, using the exact
Plan, post-recording successor Run, fresh ControlDecision, handling preparation,
and ExecutionRequest. WP024 owns bindability; WP048 adds no target policy,
binding identifier, or binding timestamp.

A reachable `UNSATISFIED` Step C request reaches WP024 and its canonical
`NonExecutableExecutionRequestError` propagates unchanged. It is never
converted into successful absence. WP018 can represent `CLARIFY` and WP024
rejects such requests in its own domain, but the current blocker-free prepared
Step C path through WP046/WP047 cannot produce canonical `CLARIFY` lineage.
An adversarial delegated result claiming that lineage is rejected before the
binder. Domain-valid artifacts are not necessarily reachable through every
composition path (WP048-C1).

Successful results preserve every WP047 artifact and append the exact compact
`post_recording_execution_binding` witness. The inherited Step B
`execution_binding` remains distinct. Within a successful result, the Step C
request and binding either both exist or are both absent; a non-bindable request
exits through a canonical error. WP048 stops at pre-activation binding, with
Step C still `NOT_STARTED`. Binding provides no execution authorization,
admission, activation, dispatch, execution, or continuation. No Run mutation,
retry, scheduling, or external I/O is added. Delegation counts are local to one
invocation; repeated WP047 calls may create fresh request identities, so WP048
claims no global idempotency, deduplication, or exactly-once processing.

## Post-recording PlanStep execution-start composition

`iris.plan_step_execution_start_post_recording_composition` delegates once to
WP048 and validates its complete cumulative Step C lineage before invoking
WP025. No Step C binding means no start call and no post-recording start result.
A validated binding reaches the explicitly injected
`PlanStepExecutionStartCoordinator` exactly once with the exact Plan,
`post_recording_advancement_result.updated_run`, Step C binding, and Step C
request. Step B and Step C Context, availability, execution inputs, and artifacts
remain separate. WP049 adds no clock, identity factory, registry, admission
policy, or activation authority.

WP025 may cross a real handler side-effect boundary. Orchestration-time
availability does not guarantee execution-time handler presence. An unavailable
handler produces a real start result containing `REJECTED` / `handler_unavailable`,
with no active Run or activation update; Step C remains `NOT_STARTED`. If
activation succeeds, the exact returned Run is one revision beyond the Step C
pre-activation Run and Step C is `ACTIVE`, even when the handler outcome is
`SUCCEEDED`, `FAILED`, or `REJECTED`. `ExecutionResult.started_at` is not the
activation timestamp.

The exact `post_recording_execution_start_result` is preserved separately from
the inherited Step B `execution_start_result`. For successful composition,
request, binding, and start-result presence agree; start-result presence does
not imply activation. Canonical pre-activation failures propagate unchanged.
After activation, `PlanStepExecutionInvocationError` propagates unchanged with
its committed local ACTIVE Run, activation update ID, and execution ID. WP049
does not roll back, compensate, retry, or hide that lineage. This is not a claim
of durable persistence, transactionality, or globally exactly-once side effects.

The frontier ends at `PlanStepExecutionStartResult C -> STOP`. Its embedded
ExecutionResult is not recorded, assessed, or used to select further work.
WP049 adds no recording, terminal progress mutation, scheduling, recursive
orchestration, or automatic continuation.

## Post-recording PlanStep execution-result recording composition

`iris.plan_step_execution_result_recording_post_recording_composition` invokes
WP049 exactly once and records its optional Step C start result through WP026.
No start result means no recording call and no new recording artifact. A real
start result reaches `PlanStepExecutionResultRecorder.record` exactly once,
using the exact ACTIVE Run when activation occurred, or the exact post-recording
advancement successor Run for canonical handler unavailability.

The result preserves all inherited artifacts and adds only
`post_recording_execution_recording_result`, separately from the earlier Step B
`execution_recording_result`. WP026 records a canonical execution PlanObservation,
not a raw ExecutionResult stored directly in PlanRun. It derives one successor
Run revision and preserves StepProgress and blockers. Handler unavailability is
still a recordable execution fact: Step C remains `NOT_STARTED`. Activated
SUCCEEDED, FAILED, and REJECTED outcomes are evidence only; Step C remains `ACTIVE`.

Under WP050-C1, observations retain canonical `observation_id` ordering. Every
exact prior observation and the exact new WP026 observation must be present,
with unique identities and cardinality increased by one. The new observation
may sort before, between, or after existing observations. WP050 does not adopt
WP038's known positional append defect; WP038 remains unchanged.

WP050 validates returned WP049 lineage before recording, not before execution:
handler effects may already have occurred. Upstream invocation failures preserve
committed ACTIVE lineage and do not cause recording of fabricated facts. WP026
errors propagate without rerunning WP049, retrying handlers, rollback, or
compensation. Counts are invocation-local, not global exactly-once, durable
deduplication, transactionality, or crash recovery.

The boundary is `PlanStepExecutionResultRecordingResult C -> STOP`.
Execution result recorded does not mean execution result assessed. No assessment,
transition policy, terminal progress mutation, fresh control, or successor-work
continuation is introduced.

## Post-recording Step C complete-evidence assessment composition

`iris.plan_step_execution_evidence_assessment_post_recording_composition`
invokes WP050 exactly once and, only when its exact Step C recording exists,
invokes WP027 exactly once with the exact recorded Run and recorded Step ID. No
Step C recording means no assessment call and an absent
`post_recording_execution_assessment`.

The assessment covers every canonical observation scoped to Step C in the exact
recorded Run revision. It is not derived directly from the raw ExecutionResult
or only from the newly recorded execution observation. Evidence IDs preserve
canonical PlanRun `observation_id` ordering, so the new execution observation may
appear before, between, or after prior Step C evidence. Other-Step and Run-level
observations are excluded.

Handler-unavailable evidence is still assessed even though Step C remains
`NOT_STARTED`; activated SUCCEEDED, FAILED, and REJECTED execution facts are
assessed while Step C remains `ACTIVE`. Execution status is not mapped to an
outcome status, and outcome status is not mapped to StepProgress. The canonical
WP027 evaluator owns interpretation of the complete evidence basis.

The boundary is `StepOutcomeAssessment C -> STOP`. WP051 creates no Run
revision and introduces no transition decision, progress mutation, fresh
control, Step D, retry, recovery, recursion, or automatic continuation.

## Post-recording Step C transition-decision composition

`iris.plan_step_execution_transition_decision_post_recording_composition`
invokes WP051 exactly once and, only when its exact Step C assessment exists,
invokes WP021 exactly once with the supplied Plan, the exact Step C recorded
Run, its canonical PlanStep, and that exact complete-evidence assessment. An
absent assessment produces no decision; a valid `NO_TRANSITION` remains a real
present decision.

The composition preserves WP051's complete Step-scoped evidence basis,
canonical observation ordering, lazy input semantics, and exact artifact
lineage. WP021 remains the sole transition-policy authority, including
currentness, conservative abstentions, and temporal applicability. Execution
status is not interpreted as StepProgress, and the decision is not applied.

The boundary is `StepProgressTransitionDecision C -> STOP`. WP052 creates no
progress update or Run revision and introduces no mutation, advancement, fresh
control, Step D, retry, recovery, recursion, or automatic continuation.

## Post-recording Step C progress-update composition

`iris.plan_step_execution_progress_update_post_recording_composition` invokes
WP052 exactly once. If its exact Step C transition decision is absent or says
`NO_TRANSITION`, the Step C update is absent. Only `TRANSITION` delegates once
to canonical WP022 with the exact recorded Run, assessment, and decision.

The resulting `post_recording_execution_progress_update` preserves the full
Step C evidence basis, decision provenance, revision, and timestamp contract.
It is an inert update request. WP053 does not apply it, create another Run
revision, select another step, or continue execution. Its boundary is
`StepProgressUpdate C -> STOP`.

## Post-recording Step C progress advancement composition

`iris.plan_step_execution_progress_advancement_post_recording_composition`
invokes WP053 once. An absent Step C update produces no advancement. A present
update delegates once to canonical WP023 using the exact Step C recorded Run
and update, preserving its successor Run and current control decision as
`post_recording_execution_advancement_result`. WP054 does not act on a selected
step, persist the successor, or continue execution. Its boundary is
`PlanRunProgressAdvanceResult C -> STOP`.

## Post-Step-C handling-preparation composition

`iris.plan_step_execution_handling_preparation_post_recording_composition`
invokes WP054 once. It calls canonical WP014 only when the exact fresh control
decision selects a successor Step, passing the exact successor Run and decision.
The optional `post_recording_execution_handling_preparation` preserves every
valid WP014 status. WP055 does not materialize a WorkSubject, construct context,
bind or execute work, persist a Run, or continue the workflow. Its boundary is
`StepHandlingPreparationResult D -> STOP`.

## Post-Step-C successor WorkSubject materialization

`iris.plan_step_execution_work_subject_materialization_post_recording_composition`
invokes WP055 once. A missing advancement or a fresh control decision other
than `STEP_SELECTED` produces no new WorkSubject. A selected successor delegates
once to canonical WP015 with the exact Plan, successor Run and selected Step ID.
The optional `post_recording_execution_work_subject` identifies that Step
regardless of handling-preparation status. WP056 stops before Context,
orchestration, binding or execution; identity alone does not establish Run
currentness or execution permission.

## Post-Step-C successor Context materialization

`iris.plan_step_execution_context_materialization_post_recording_composition`
invokes WP056 once and builds Context through canonical WP016 only when WP056
identifies a selected successor WorkSubject. It uses explicit successor-specific
Context inputs and requires snapshot time not to precede either Step C execution
completion or the successor Run update. The optional
`post_recording_execution_context_snapshot` preserves the exact WorkSubject
owner and all inherited artifacts. WP057 stops before orchestration, execution,
persistence, or automatic continuation; Context status is not permission to act.

## Post-Step-C successor orchestration decision

`iris.plan_step_execution_orchestration_post_recording_composition` invokes
WP057 once. An absent successor or non-`PREPARED` handling produces no new
decision. For an exact `PREPARED` successor it passes the inherited WorkSubject,
ContextSnapshot and HandlingNeed with caller-declared availability to canonical
WP017 exactly once. The optional `post_recording_execution_orchestration_decision`
preserves WP017's result, including a real `UNSATISFIED` decision when the
handler is unavailable. WP058 stops before execution requests, binding,
activation, Run mutation, persistence or automatic continuation.

## Post-Step-C successor execution request materialization

`iris.plan_step_execution_request_materialization_post_recording_composition`
invokes WP058 once and preserves its exact cumulative artifacts. WP059 creates
one canonical WP018 `ExecutionRequest` only for an operational successor
orchestration target, using the inherited WorkSubject, ContextSnapshot and
decision with explicit successor execution input. Absent, non-prepared and
terminal (`CLARIFY` or `UNSATISFIED`) branches produce no request. WP059 stops
before binding, handler execution, PlanRun mutation, persistence or automatic
continuation; request materialization is not execution authorization.

## Post-Step-C successor execution binding

`iris.plan_step_execution_successor_binding_post_recording_composition`
invokes WP059 once. An absent successor request produces no binding; a present
request delegates exactly once to canonical WP024 using the exact selected
successor Run, control decision and handling preparation. The optional
`post_recording_execution_successor_binding` witnesses the request's complete
nine-field lineage at the current Run revision. WP060 stops before activation,
handler execution, PlanRun mutation, persistence or automatic continuation. A
binding is not execution authorization.

In the current vocabulary, a **Tool** is a directly invocable technical
capability. A **Skill** is a higher-level procedure that may compose tools in a
future subsystem. An **Action** is a concrete operation against the environment
that a tool may use. WP003 implements only the capability/tool runtime; it does
not add skill orchestration, an Action Runtime, permissions, or plugins.

The modules below define the current foundation and future boundaries:

- `iris.core`: portable core behavior, `Request`, and system information;
- `iris.router`: routing contracts, decision models, and deterministic rules;
- `iris.dispatch`: coordination boundary between routes, CLI behavior, and the
  capability runtime;
- `iris.capabilities`: executable capability identity, contracts, registry,
  runtime, structured results, and built-in tool composition;
- `iris.intelligence`: provider-independent inference requests, model identity,
  provider contracts, explicit registry, runtime, structured results, and
  deterministic intelligence-routing boundary;
- `iris.intelligence.routing`: immutable need/resource/route models, candidate
  resolution, routing-policy contract, and initial deterministic policy;
- `iris.intelligence.providers`: optional concrete adapters, currently Ollama;
- `iris.skills`: `Skill` contract for named capabilities or procedures;
- `iris.actions`: `Action` contract for concrete environment operations;
- `iris.memory`: IRIS-owned evidence models, `MemoryService`, backend-independent
  `MemoryStore`, SQLite persistence and the legacy WP001 `Memory` protocol;
- `iris.context`: ephemeral candidates and evidence, deterministic bounded
  selection, WorkSubject-scoped snapshots and an explicit read-only Memory
  source;
- `iris.orchestrator`: immutable subject/context binding, handling needs,
  explicit availability, deterministic single-step policy, currentness
  validation, and traceable coordination decisions;
- `iris.planning`: immutable goals and plans, provider-independent Planner
  contract, deterministic rule templates, typed outcomes and DAG validation;
- `iris.plan_runs`: immutable runtime-state revisions, explicit atomic updates,
  deterministic reduction, evidence/blocker validation, derived availability
  and structural Run conditions;
- `iris.plan_control`: immutable one-shot control decisions, explicit READY-step
  selection policy, revision-current validation, and no execution or mutation;
- `iris.plan_handling`: immutable one-shot preparation from a current selected
  PlanStep to an existing HandlingNeed, with explicit abstention and no
  orchestration, activation, or execution;
- `iris.work_identity`: immutable typed Request and PlanStep operational
  identities, canonical subject IDs, optional root-cause references, and pure
  adapters without runtime or state semantics;
- `iris.execution`: WorkSubject-scoped immutable execution models, deterministic
  coordinator, and adapters to the established system, Memory, Capability, and
  Intelligence boundaries.
- `iris.execution_observation`: side-effect-free PLAN_STEP ExecutionResult
  adaptation into raw PlanObservation evidence, with local duplicate-evidence
  rejection and no outcome assessment or PlanRun mutation.
- `iris.outcome_assessment`: replaceable PlanStep evidence evaluators and
  immutable epistemic assessments, with no progress policy or state mutation.
- `iris.step_progress_transition`: assessment-applicability validation,
  replaceable transition policy, immutable operational decisions, and strict
  decision-currentness validation without progress mutation.
- `iris.step_progress_update_synthesis`: one-shot binding of a current
  actionable transition decision and its matching assessment into the existing
  `StepProgressUpdate`, without reducer invocation or Run mutation.
- `iris.plan_run_advancement`: bounded composition of one StepProgressUpdate,
  one new immutable PlanRun revision, and one current post-mutation
  ControlDecision, without persistence or continuation.
- `iris.plan_step_execution_binding`: exact-current-revision binding of a
  selected and prepared PlanStep to an existing PLAN_STEP ExecutionRequest,
  without activation, handler admission, or execution.
- `iris.plan_step_execution_result_recording`: exact-base composition of one
  WP025 execution result, one canonical execution observation, one
  `RecordObservationUpdate`, and one immutable next Run revision, without
  outcome assessment, StepProgress mutation, or continuation.
- `iris.plan_step_evidence_assessment`: read-only composition of one explicit
  Run revision's complete Step-scoped observation basis with one existing
  `StepOutcomeEvaluator`, returning one validated `StepOutcomeAssessment` and
  stopping before transition policy or mutation.
- `iris.plan_step_evidence_transition`: read-only composition of WP027 complete
  evidence assessment with one WP021 transition decision and canonical decision
  currentness validation, preserving both artifacts without update synthesis,
  Run mutation, or continuation.
- `iris.plan_step_progress_update_preparation`: bounded WP028-to-WP022
  composition that preserves the assessment and transition decision and
  optionally prepares one inert `StepProgressUpdate`, without Run mutation or
  advancement.
- `iris.plan_step_progress_advancement`: bounded WP029-to-WP023 composition
  that conditionally derives one immutable successor Run and preserves its one
  fresh inert ControlDecision, without execution or continuation.
- `iris.plan_step_handling_preparation`: bounded WP030-to-WP014 composition
  that optionally prepares the exact fresh selected PlanStep's declared
  handling without specification resolution, orchestration, execution, or
  continuation.
- `iris.plan_step_work_subject_materialization`: bounded WP031-to-WP015
  composition that optionally materializes the exact fresh selected PlanStep's
  stable work identity against the successor Run, without origin synthesis,
  Context, orchestration, execution, or continuation.
- `iris.plan_step_context_materialization`: bounded WP032-to-WP016 composition
  that optionally builds one exact WorkSubject-owned ContextSnapshot from
  explicit caller inputs, without discovery, retrieval, orchestration,
  execution, persistence, or continuation.
- `iris.plan_step_orchestration`: bounded WP033-to-WP017 composition that
  optionally produces one exact Context-bound OrchestrationDecision for
  canonically prepared selected-step handling, without need enrichment,
  handler discovery, execution, mutation, retry, or continuation.
- `iris.plan_step_execution_request_materialization`: bounded WP034-to-WP018
  composition that optionally materializes one exact ExecutionRequest from
  explicit execution operands, including terminal requests, without binding,
  activation, execution, mutation, retry, persistence, or continuation.
- `iris.plan_step_execution_binding_composition`: bounded WP035-to-WP024
  composition that optionally binds the exact canonical request to the fresh
  selected PlanStep at the successor pre-activation revision, without
  admission, activation, handler resolution, execution, retry, persistence, or
  continuation.
- `iris.plan_step_execution_start_composition`: bounded WP036-to-WP025
  composition that optionally starts the exact bound selected PlanStep through
  an explicitly configured runtime, without result recording, assessment,
  retry, recovery, persistence, or continuation.
- `iris.plan_step_execution_result_recording_composition`: bounded
  WP037-to-WP026 composition that optionally records one normal start result
  against its exact canonical Run, without interpreting execution status,
  changing StepProgress, assessing evidence, retrying, or continuing.
- `iris.plan_step_execution_evidence_assessment_composition`: bounded
  WP038-to-WP027 composition that optionally assesses the exact recorded step's
  complete evidence basis on the exact recorded Run while preserving the prior
  assessment separately, without transition policy, mutation, retry, recovery,
  or continuation.
- `iris.plan_step_execution_transition_decision_composition`: bounded
  WP039-to-WP021 composition that optionally decides against the exact
  post-recording assessment and recorded Run while preserving the earlier
  assessment/decision pair, without reassessment, update synthesis, mutation,
  re-control, retry, recovery, or continuation.

The contracts use Python protocols so later implementations can remain modular
without requiring inheritance from framework-specific base classes.

## Architecture continuity

The [latest Architecture Continuity Checkpoint](docs/architecture/continuity/LATEST.md)
records the system's architectural state, authority boundaries, and forward
hypotheses at a specific canonical commit.

## Configuration and secrets

Local Ollama requires no secret. Its endpoint, provider identity, and timeout
are constructor arguments rather than machine-specific committed configuration.
Future provider credentials must remain outside version control, supplied
through the environment or ignored local files. Common `.env`, credential,
certificate, and key files are excluded by `.gitignore`; a sanitized
`.env.example` may be committed when configuration is introduced.
