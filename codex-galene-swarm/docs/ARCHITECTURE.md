# Architecture

**Last reviewed:** 2026-09-29
**Implementation source:** `src/codex_galene_swarm/`

## System context

```mermaid
flowchart LR
    C[Codex MCP client] -->|bounded contracts| S[MCP stdio server]
    S --> O[Swarm orchestrator]
    O --> DB[(SQLite ledger)]
    O -->|prompt only| G[Galene / Qwen]
    O -->|contract + candidate| J[Jev, optional]
    O -->|bounded diff + command| V[Docker verifier, opt-in]
    V -->|read-only source mount| R[Caller repository]
    O -->|candidate + evidence| C
    C -->|review, apply, validate| R
```

The service is one Python process. MCP calls and background worker threads share
a SQLite ledger. There is no worker-side tool loop and no control channel from a
Qwen worker back into Codex.

## Components

| Component | File | Responsibility |
|---|---|---|
| MCP adapter | `server.py`, `team_api.py` | Exposes four legacy and nine team stdio tools |
| Contract/evidence models | `models.py` | Validates task fields and serializes provider/gate/verifier results |
| Orchestrator | `orchestrator.py` | Starts bounded thread-pool work, sequences gates, maps failures, handles cancellation |
| Galene provider | `providers.py` | Builds the bounded prompt and calls OpenAI-compatible `/chat/completions` |
| Pinned skill catalog | `skills.py`, `skill_catalog/` | Validates an explicit leaf item, verifies its hash, and supplies a bounded excerpt |
| Jev evaluator | `jev.py` | Applies policy v1 thresholds to the trusted contract and untrusted candidate |
| Run store | `store.py` | Persists runs, tasks, contracts, evidence, errors, and cancellation in SQLite/WAL |
| Docker verifier | `verifier.py` | Copies repository inputs, checks/applies a diff, and runs a command in an isolated container |
| Team coordinator | `team_coordinator.py`, `team_dispatch.py`, `team_feedback.py` | Manages board waves, dependency claims, review decisions, and retries |
| Team identities and contracts | `team_roster.py`, `team_task.py`, `team_graph.py` | Defines 24 specialists and validates a dependency DAG |
| Team storage and provider | `team_store.py`, `team_provider.py`, `team_execution.py` | Persists boards and separate agent histories, calls Galene, and mediates Jev reviews |

## Team workflow

The additive `team_*` path is a board coordinated by Codex. `team_start`
validates assigned specialist IDs, task contracts, and the whole dependency
graph before storing a board. `team_advance` claims a wave of ready tasks, with
at most one task per specialist in that wave and at most the configured number
of parallel Galene calls. A successor is ready only after Codex accepts all of
its predecessors. `team_add_tasks` extends an existing board after validating
the combined graph. The service never edits the caller's repository.

Each of the 24 specialists has a stable system identity and its own board
history. A specialist receives only its task, its own recent history, and
bounded candidates from declared accepted predecessors. The coordinator sends
drafts to Jev for zero to three review rounds, returns Jev scores to the same
specialist for a complete revision, then performs a separate final Jev gate
when required. A passing result is `candidate_ready`, not accepted. Codex
reviews and applies the exact candidate, runs repository checks, and records
`team_feedback` with its SHA-256 hash. Rejection or a failed gate requires an
explicit `team_retry`; Codex can assign that retry to another specialist.

Team board state, attempts, gate evidence, feedback, and separate histories are
stored in the same SQLite database under a separate `team_boards` table.
In-flight provider calls are process-local. After a restart, a task left
`running` is marked failed and requires an explicit retry. `team_advance` is
synchronous, which also works when an MCP client creates a new stdio process for
each call. The 24 identities share the configured Galene model endpoint; they
are separate logical agents, not independent model deployments.

The team path does not use the Docker-socket verifier. Codex performs real
worktree integration and executable testing outside the service. The legacy
`swarm_*` path remains available with its original behavior.

The specialist prompt supplies the complete bounded task context and states
that the worker has no repository, shell, browser, or other tools. It asks for
the requested candidate in the current response. Task context and dependency
handoffs are labeled untrusted. Before either draft or final Jev review, the
coordinator requires a string with nonblank content, rejects an empty
whole-response code fence, and checks the normalized candidate again. A custom
provider with missing or malformed content fails the task before Jev; the
coordinator does not stringify the provider result as a candidate.

## Request flow

1. `swarm_start` validates the overall goal, task count, every strict task
   contract, unique task IDs, selected skill items, and availability of requested gates.
2. It creates the run and queued tasks transactionally in SQLite, marks the run
   `running`, and submits each task to a bounded `ThreadPoolExecutor`.
3. A task checks cancellation, changes to `running`, and sends its prompt to
   Galene.
4. After generation it checks cancellation again. It then records the candidate
   and provider metadata in memory for the next gates.
5. Jev evaluates the result if required; otherwise an explicit `ungated` result
   is recorded.
6. A passing unified diff is verified when the contract supplies a command.
7. The final task state and available evidence are stored. When all tasks are
   terminal, the run becomes `completed` or `failed` according to the semantics
   documented in `SCOPE.md`.

## State model

Task states:

```text
queued -> running -> passed
                  -> rejected
                  -> failed
queued/running -> cancelled (cooperative)
```

Run states:

```text
queued -> running -> completed
                  -> failed
queued/running -> cancelled
```

Cancellation immediately marks the run and all still-active tasks cancelled and
attempts to cancel futures that have not started. An in-flight external request
is not interrupted. Checks after provider generation and Jev evaluation avoid
starting further gates after cancellation; a ledger guard prevents a late
provider, Jev, or verifier result from replacing a cancelled task.

## Persistence and restart behavior

SQLite is the durable evidence ledger, not a durable job queue. It stores the
contract before dispatch and uses WAL mode with database files restricted to
mode `0600`. Candidate text and verifier output are stored; provider secrets are
not.

Background work lives only in the server process. After an unexpected restart,
previously `queued` or `running` tasks in active runs are marked failed with an
interruption error, and their runs become failed. Work is not resumed. Operating
more than one server process against the same database is outside the current
design.

Some MCP clients close a stdio server after each tool call. In that deployment,
asynchronous `swarm_start` cannot outlive the process. Set
`SWARM_START_WAIT_SECONDS` on that client connection to keep the server process
alive until its run reaches a terminal state; `swarm_start` then returns the
final run status and a later `swarm_result` reads the ledger. The setting is
opt-in and bounded. Its client tool timeout must exceed the wait. If the wait
expires, the run is cancelled rather than leaving an orphaned active task.

The in-memory future registry is process-local and completed futures are pruned.

## Provider boundary

The Galene adapter sends a system message plus one generated user prompt. It
uses low temperature, requests Qwen's supported `low` reasoning effort, sends
both top-level and chat-template `enable_thinking=false`, does not stream, and
supplies the per-contract token ceiling. A live 2026-09-23 Galene probe showed
zero reasoning tokens only after the top-level setting was added; the actual
response metadata remains the evidence for each request.

Repository content reaches a worker only through fields Codex places in the
contract. The prompt labels `context` as untrusted data, but prompt wording is a
defense-in-depth control, not a data-loss-prevention boundary. Codex must avoid
including secrets or unrelated source.

When Codex supplies `skill_id` and `catalog_item`, contract validation resolves
one exact `###` section from the pinned Codecraft snapshot before run creation.
The service checks the file and license hashes, refuses router skills and unknown
items, caps the excerpt at 4,000 characters, and labels it advisory reference
data in the Galene prompt. The image contains all eleven source files plus the
MIT notice; no runtime download or worker-side skill loader exists. The
selected ID, item, source commit, file/excerpt digests, and size are stored with
task evidence. Omitting the fields preserves the previous prompt and contract
serialization. Jev still scores the task contract and candidate under policy v1;
the skill text does not alter thresholds.

An empty completion is a provider failure. Safe metadata such as request ID,
finish reason, and token counts is retained when available so token exhaustion
can be distinguished from a generic failure.

When `normalize_code_fences=true` on an `output_kind="code"` task, a whole-response Markdown code fence is removed
deterministically before Jev evaluation. The canonical candidate is returned
for integration and the untouched provider response is also persisted as
`raw_candidate`, with a normalization marker. Internal fences, prose outside
the fence, diffs, and analysis output are not rewritten. If Jev infrastructure
fails, the generated candidate and provider metadata remain in task evidence.
This option is experimental; it is off by default because one saved candidate
passed Jev with the fence and rejected on a later evaluation without it.

The optional `focused_v1` prompt profile keeps the same contract and provider
settings but asks for one complete task candidate, names the allowed files and
checks as authoritative, and specifies raw output formatting for each output
kind. `legacy` remains the default and serializes without the new field, so
paired probes can isolate prompt wording. Neither profile gives workers a
tool loop or revises a rejected result; Codex still owns decomposition and
integration. Jev evaluates the complete candidate once per task under the
same policy.

## Jev gate

Policy version 1 passes only when all of these conditions hold:

| Signal | Threshold |
|---|---:|
| Reference integrity | >= 0.70 |
| Specification compliance | >= 0.70 |
| No scope creep | >= 0.70 |
| Code quality | >= 1.0 / 3.0 |

The full trusted contract and candidate are evaluated. The candidate is clearly
delimited as untrusted. A malformed response or network error fails the task;
there is no permissive fallback when Jev was required.

When `jev_check_diagnostics=true`, the same Jev request also asks one Noul
question per acceptance check (maximum eight). The returned numbered scores
are persisted as advisory failure localization. A missing requested diagnostic
fails the evaluation. The four policy scores and thresholds above remain the
only semantic pass gate; diagnostics do not substitute for executable checks.
On rejection, the orchestrator records an advisory `repair_hint` naming the
lowest scored acceptance check. It never resubmits or applies a candidate;
Codex decides whether to issue a narrower follow-up contract.

## Executable verifier boundary

The verified profile is intentionally separate because mounting the Docker
socket grants control of the host Docker daemon. Once explicitly enabled:

1. The service inventories tracked and unignored untracked repository files.
2. It copies them to a temporary directory; ignored files such as `.env` are
   excluded by Git inventory rules.
3. It asks `git apply --numstat` which paths the diff changes, validates safe
   relative paths, and rejects anything outside `allowed_files`.
4. It checks and applies the patch to the copy, never the source mount.
5. It stages that copy into an ephemeral snapshot and runs the supplied argument
   vector in a second container as UID/GID 65534 with no network, no Linux
   capabilities, `no-new-privileges`, bounded CPU/memory/PIDs, a read-only root,
   and writable in-memory `/workspace` and `/tmp`.
6. It retains at most the final 32,000 output characters and removes containers
   and the temporary snapshot image.

The verifier image is selected by the operator, not the worker. It must already
exist and contain the requested test runtime. The configured timeout currently
bounds verifier setup/container lifetime configuration but does not enforce a
hard deadline on Docker SDK `exec_run`; hard timeout enforcement is an open
engineering gap.

## Configuration

| Variable | Required | Default | Used by |
|---|---:|---|---|
| `GALENE_API_KEY` | yes | none | Provider |
| `GALENE_BASE_URL` | yes | empty | Provider |
| `GALENE_MODEL` | no | `Galene/LLM` | Provider |
| `GALENE_TIMEOUT_SECONDS` | no | `180` | Local request timeout; `0` disables it for a research run |
| `TYPESAFE_API_KEY` | only for a remote Jev judge | none | Jev |
| `JEV_TYPESAFE_URL` | no | `http://host.docker.internal:8000/v1/systemone` (local key-free judge) | Jev |
| `TYPESAFE_URL` | no | TypeSafe System One endpoint (legacy override, below `JEV_TYPESAFE_URL`) | Jev |
| `JEV_JUDGE_TIMEOUT` | no | `90` seconds | Jev |
| `SWARM_DB_PATH` | no | `/data/swarm.sqlite3` | Store |
| `SWARM_MAX_CONCURRENCY` | no | `4` | Operator-selected positive worker count; no fixed product maximum |
| `SWARM_REQUIRE_JEV` | no | `0` | MCP adapter; `1` requires Jev for every run |
| `SWARM_START_WAIT_SECONDS` | no | `0` | Opt-in synchronous start for short-lived stdio clients; valid 0-600 seconds |
| `SWARM_REPOSITORY_PATH` | only for verification | none | Verifier |
| `SWARM_VERIFIER_IMAGE` | only for verification | profile image | Verifier |
| `SWARM_VERIFIER_TIMEOUT` | no | `300` seconds | Verifier; valid 1-1800 |

## Architectural constraints for future work

- Preserve a provider interface so deterministic fakes remain sufficient for
  most orchestration tests.
- Keep gate evidence structured and policy versions explicit.
- Do not let transport concerns bypass contract validation or orchestration.
- Do not give workers repository or tool access to make a feature easier.
- Treat durable recovery, multi-process coordination, remote transports, and
  automatic application as separate design changes requiring explicit scope and
  security decisions.
