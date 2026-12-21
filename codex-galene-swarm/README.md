# Codex Galene Swarm

An isolated proof of the architecture in which Codex remains the orchestrator
and delegates bounded, read-only contracts to Qwen 3.8 through Galene. The
service exposes the original four MCP tools over stdio:

- `swarm_start`: persist and asynchronously dispatch a batch of contracts.
- `swarm_status`: inspect run and task state.
- `swarm_result`: retrieve completed candidates and gate evidence.
- `swarm_cancel`: prevent queued work from being promoted.

The service also exposes a 24-specialist team workflow through `team_roster`,
`team_start`, `team_advance`, `team_status`, `team_result`, `team_feedback`,
`team_retry`, `team_add_tasks`, and `team_cancel`. The specialists form six
teams of four, with stable identities and separate persisted histories. Codex
owns the task board, dispatch, integration, and tests; Galene authors all
product-code candidates and repairs in the team workflow. The service cannot
edit the caller's worktree.

## Documentation map

- [`docs/SCOPE.md`](docs/SCOPE.md) is the canonical product boundary: purpose,
  actors, supported use cases, invariants, and explicit non-goals.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) describes components, data flow,
  state semantics, trust boundaries, and known architectural limitations.
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) is the contributor and operator
  workflow, including Docker-only validation and live-smoke guidance.
- [`docs/IMPLEMENTATION_STATUS.md`](docs/IMPLEMENTATION_STATUS.md) is the living
  handoff record: implemented capabilities, test health, gaps, and session log.
- [`docs/TEAM_PILOT_PLAN.md`](docs/TEAM_PILOT_PLAN.md) proposes the gates for a
  first internal distribution and real-work pilot.
- [`docs/SWARM_ITERATION_LOOP.md`](docs/SWARM_ITERATION_LOOP.md) defines the
  bounded task, Jev diagnostic, repair, and integration loop for the next
  paired benchmark.
- [`docs/TEAM_SWARM_IMPLEMENTATION_PLAN.md`](docs/TEAM_SWARM_IMPLEMENTATION_PLAN.md)
  records the 24-agent design, ownership rule, and acceptance target.
- [`docs/SKILLS_AND_VOXEL_WORLD_BENCHMARK_PLAN.md`](docs/SKILLS_AND_VOXEL_WORLD_BENCHMARK_PLAN.md)
  drafts the pinned Codecraft skill path and the proposed San Andreas map,
  character, and gameplay benchmark; its inventories and rubric remain to be
  frozen.
- [`release/README.md`](release/README.md) describes the image-only Linux/WSL
  team bundle and Codex MCP connection.
- [`pilot/circuit-sprint-3d/README.md`](pilot/circuit-sprint-3d/README.md) is
  the playable 3D racing pilot; its evidence file records the Jev rejections
  and executable checks.
- [`pilot/moto-maniacs-3d/probe/REVIEWER_TEAM_RESULTS.md`](pilot/moto-maniacs-3d/probe/REVIEWER_TEAM_RESULTS.md)
  compares three Galene specialist reviewers with Jev on the same frozen game
  candidate set; the source-only and executable-observation lanes are reported
  separately.
- [`pilot/moto-maniacs-3d/probe/SHARED_BOARD_RESULTS.md`](pilot/moto-maniacs-3d/probe/SHARED_BOARD_RESULTS.md)
  tests a coordinator-mediated Markdown board for specialist questions and
  replies on the same frozen cases.
- [`pilot/swarm-deep-comparison/v1/REPORT.md`](pilot/swarm-deep-comparison/v1/REPORT.md)
  records the frozen, repeated prompt/granularity/Codecraft comparison and
  its executable results.
- [`pilot/voxel-open-world/README.md`](pilot/voxel-open-world/README.md) links
  the shared prompt, direct and swarm builds, local side-by-side viewer, and
  exploratory evidence. Its full map inventory and final scored run are open.

Read `docs/SCOPE.md` before changing behavior and update
`docs/IMPLEMENTATION_STATUS.md` in the same change when capability or validation
state changes. Items described as possible future work are not an approved
roadmap.

## Legacy vertical slice

The first slice intentionally includes only:

- an OpenAI-compatible Galene provider;
- a durable SQLite run ledger;
- bounded background concurrency;
- optional TypeSafe Jev semantic gates;
- explicit, pinned Codecraft skill-item guidance for selected tasks;
- opt-in executable verification in an ephemeral, network-disabled Docker container;
- a stdio MCP server;
- fake-provider tests that require no external credentials.

It does not yet include a dashboard, recursive agents, or a Responses API proxy.
Generated code is executed only when a task supplies a
structured `verification_command` and the operator starts the explicit
`verified` profile. A model score never substitutes for that executable check.

## Team board workflow

Call `team_roster` to select one of the 24 fixed `agent_id` values. Start a
board with a goal and task list. A task has `task_id`, `agent_id`, `objective`,
and optional `context`, `allowed_files`, `acceptance_checks`, `depends_on`,
`output_kind`, and `max_tokens`. `code` and `unified_diff` tasks require
`allowed_files`. The whole dependency graph is validated before dispatch.

```json
{
  "goal": "Implement and test a bounded feature",
  "tasks": [
    {
      "task_id": "implementation",
      "agent_id": "backend_engineer",
      "objective": "Return complete code for the declared module",
      "allowed_files": ["src/feature.py"],
      "acceptance_checks": ["The public function handles empty input"],
      "output_kind": "code"
    },
    {
      "task_id": "tests",
      "agent_id": "unit_test_engineer",
      "objective": "Return tests for the implementation handoff",
      "allowed_files": ["tests/test_feature.py"],
      "depends_on": ["implementation"],
      "output_kind": "code"
    }
  ],
  "require_jev": true,
  "jev_reviews": 1
}
```

`team_start` stores the board. Call `team_advance` to run one ready wave, then
`team_result` to inspect the complete candidate, its SHA-256 hash, provider
metadata, draft Jev reviews, and final Jev evidence. After applying and
testing the exact candidate, call `team_feedback` with `board_id`, `task_id`,
`accepted`, `candidate_sha256`, and `notes`. A successor unlocks only after
accepted feedback. Use `team_retry` after rejection or failure and
`team_add_tasks` to extend the todo graph. `team_status` omits candidate bodies.

Each agent can receive Jev draft feedback and revise its own complete
candidate for zero to three review rounds. The final Jev gate is separate.
The default is one draft review and a required final gate; a configured
`SWARM_REQUIRE_JEV=1` forces the final gate. Jev is model feedback, so Codex
must still run executable checks. A live Jev outage fails closed when Jev is
required. `team_advance` is synchronous and does not need a persistent MCP
connection between calls.

The coordinator rejects missing, non-string, blank, or empty-fence provider
content before asking Jev to review it. This applies to initial and revised
responses from custom providers as well as the live Galene adapter.

### Live smoke evidence (2026-09-22)

The MCP boundary was exercised with one real Galene task and mandatory Jev
gating after the Docker volume fix. Run `d4b1fbfe1f8b475c958f784ab29da502`
completed and the task passed. Galene returned a provider request ID,
`finish_reason=stop`, 321 completion tokens, 292 reasoning tokens, and 8.12
seconds latency. Jev accepted the candidate in 0.82 seconds with reference
integrity 0.86, specification compliance 0.78, scope control 0.89, and quality
2.73/3. Candidate text and credentials were not printed.

A preceding 120-token attempt failed with `finish_reason=length` after all 120
tokens were reported as reasoning. This is why the smoke contract uses the
established 1,200-token ceiling and why no-content metadata is persisted.

On 2026-09-23 the `0.2.0rc1` image completed a second live Galene + mandatory
Jev smoke through the MCP boundary using a temporary in-memory ledger. Run
`f57316afdabb402faa554721ee2f3eb8` completed with one passed task. Galene
returned a request ID, `finish_reason=stop`, 278 completion tokens, 249
reasoning tokens, and 4.49 seconds latency. Jev passed policy v1 in 0.53
seconds. The temporary ledger was removed with the container, so this run ID is
a point-in-time report identifier rather than a retrievable persistent record.
The smoke did not verify the backend model behind the `Galene/LLM` alias or
candidate quality on a real repository task.

## Run tests

All project execution happens in Docker:

```bash
docker compose run --rm test
```

The candidate team build is version `0.2.0rc1`. Its Dockerfile pins the base
image digest and uses `requirements.lock` for Python runtime dependencies.
The team bundle forces Jev gating with `SWARM_REQUIRE_JEV=1`. The default Jev
endpoint is the local open-source gate classifier (key-free, reached via
`host.docker.internal:8000`); a `TYPESAFE_API_KEY` is only required when the
configured judge is remote (TypeSafe), in which case a missing key fails at
startup. The `Galene/LLM` alias appears as `Qwen3.8-27B-NVFP4` in the
local OpenCode configuration, but the GaleneAI endpoint owner still needs to
confirm the live deployment behind that alias.

## Run the MCP server

Create a local `.env` (it is ignored) with:

```dotenv
GALENE_API_KEY=...
GALENE_BASE_URL=https://galene.example.com/v1
GALENE_MODEL=Galene/LLM
# Jev: the local key-free judge is the default; the key is only needed for a
# remote TypeSafe judge, then point JEV_TYPESAFE_URL/TYPESAFE_URL at it.
# TYPESAFE_API_KEY=...
# JEV_TYPESAFE_URL=https://api.typesafe.ai/v1/systemone
```

Then build the image:

```bash
docker compose build server
```

Run a credentialed end-to-end smoke test through the MCP tool boundary without
printing the generated candidate:

```bash
docker compose run --rm --entrypoint python server scripts/live_smoke.py
```

For a local Codex stdio connection, invoke the container without allocating a
TTY. Compose attaches the Docker-managed ledger volume declared above:

```toml
[mcp_servers.galene_swarm]
command = "docker"
args = [
  "compose", "-f", "/absolute/path/to/codex-galene-swarm/docker-compose.yml",
  "run", "--rm", "-T", "server"
]
```

If Codex tears down the stdio process between calls, a background run will be
marked interrupted at the next connection. For that client, add
`"-e", "SWARM_START_WAIT_SECONDS=300"` immediately before `"server"` in the
`args` list and set `tool_timeout_sec = 360` in the same MCP table. This keeps
one `swarm_start` call alive through worker and Jev completion; the later
`swarm_result` call reads its persisted evidence. The default remains
asynchronous for persistent MCP processes.

Provider credentials remain environment variables inside the server container.
They are never included in tool results or persisted in the ledger.
The SQLite ledger is stored in the Docker-managed `swarm-data` volume, whose
mount point is owned by the image's non-root `swarm` user.

## Opt-in executable verification

The default `server` has no access to Docker or the caller's repository. To
enable executable checks, start `server-verified`. This profile mounts the
repository read-only at `/workspace` and mounts the Docker socket, which is
equivalent to granting the service control of the local Docker daemon. Determine
the socket group ID on the host and pass it explicitly:

```bash
DOCKER_GID=$(stat -c %g /var/run/docker.sock) docker compose --profile verified run --rm -T server-verified
```

`SWARM_VERIFIER_IMAGE` selects an operator-controlled, pre-existing test image;
it defaults to the profile's own `codex-galene-swarm:local` image. The worker
cannot choose or pull it. The verifier copies the repository, checks
that the candidate unified diff touches only `allowed_files`, applies it without
executing repository code, and uploads the result to an ephemeral container.
The verification command runs as UID 65534 with no network, no Linux
capabilities, `no-new-privileges`, a read-only root filesystem, bounded CPU,
memory and PIDs, and writable in-memory `/workspace` and `/tmp` mounts. The
container is removed after the result is captured. A non-executing staging
container and ephemeral snapshot image are used to populate the read-only
runtime and are also removed. The configured image must provide POSIX `sh`,
`cp`, `test`, `sleep`, plus the runtime required by the verification command.

## Contract example

```json
{
  "goal": "Add rate limiting",
  "tasks": [
    {
      "task_id": "rate-limit-core",
      "role": "implementer",
      "objective": "Return a unified diff implementing the limiter.",
      "interfaces": ["RateLimiter.allow(key: str) -> bool"],
      "allowed_files": ["src/rate_limit.py"],
      "acceptance_checks": ["does not modify unrelated files"],
      "output_kind": "unified_diff",
      "verification_command": ["python", "-m", "unittest", "tests.test_rate_limit"]
    }
  ],
  "require_jev": true
}
```

Jev receives the trusted contract and the candidate clearly delimited as
untrusted data. It returns reference-integrity, specification-compliance, and
scope-control probabilities plus a quality score. The policy is auditable and
versioned; it does not replace executable tests.

### Optional Codecraft guidance

Codex may add `"skill_id": "refactor-methods"` and
`"catalog_item": "Extract Method"` to one task contract. Both fields are
required together. The image contains a pinned snapshot of the
[Codecraft Skills collection](https://github.com/svitaTLCO/codecraft-skills)
under its MIT license; see `src/codex_galene_swarm/skill_catalog/manifest.json`
for the source commit and hashes. The service sends only the selected item's
bounded guidance to Galene. Codex chooses the item after inspecting the actual
code; the worker receives no skill loader, repository, or test tools. Leave
both fields out for tasks where no refactoring or design pattern fits.

### Experimental focused worker prompt

Set `"prompt_profile": "focused_v1"` on an individual task to ask Galene for
one complete, raw-format candidate that explicitly checks the listed
interfaces, allowed files, and acceptance checks. The default `legacy` profile
retains the previous prompt bytes. Both profiles use the same Jev gate and
worker isolation; this switch is for paired measurements, not a claim that
the focused prompt produces better code. The exploratory
`scripts/compare_prompt_profiles.py` probe compares both profiles on the same
small contract and prints hashes, provider timing/tokens, and Jev scores
without printing candidate source. Candidate source is kept only in the
container's temporary directory for that invocation.

Set `"jev_check_diagnostics": true` on a task with up to eight acceptance
checks to receive numbered per-check Jev scores in the same evaluation request.
These scores help Codex identify a narrow repair contract after a rejection;
they do not change the pass threshold or automatically retry a worker. Missing
diagnostic answers fail closed. The task should still have executable checks
outside Jev before integration.

With `"normalize_code_fences": true` on a code task, the service strips one Markdown fence when it encloses
the entire response. It stores both the canonical `candidate` and original
`raw_candidate`, plus a `normalization` marker, so formatting repair is visible.
The option is off by default until paired executable outcomes support it.
