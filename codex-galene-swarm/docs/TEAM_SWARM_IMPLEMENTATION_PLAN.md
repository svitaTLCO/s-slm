# Twenty-four-agent team workflow

**Decision:** Codex owns the goal, todo graph, dispatch, integration, executable
tests, and final acceptance. Galene agents author every product-code candidate,
including repairs. Codex may apply an exact Galene-authored artifact, but does
not hand-edit product code to rescue a failed task.

## Acceptance target

1. Expose 24 stable, independently addressable agent identities in six teams of
   four. Each identity has a bounded expertise brief and its own persisted
   conversation history. The role is an agent property, not a free-form `role`
   label copied into a task prompt.
2. Codex creates a durable todo graph: task ID, assigned agent, objective,
   output kind, allowed files, acceptance checks, and predecessor task IDs.
   Reject unknown agents, duplicate IDs, missing predecessors, and cycles before
   any Galene request. Dispatch only dependency-ready work, under a separately
   configured concurrency cap. Twenty-four identities do not imply 24 concurrent
   billable calls.
3. A task result is a single complete candidate. Jev evaluates each candidate
   under the existing four-score policy when required. A failed or rejected
   predecessor cannot unlock a dependent task. No response is automatically
   applied to the caller's worktree.
   Each agent may request a Jev review of its own draft through the coordinator,
   receive the scores and check diagnostics, and revise before submission.
   The coordinator owns the Jev credential; agents see only bounded feedback.
   A separate final Jev gate evaluates the submitted candidate. Review rounds
   are bounded by a board setting and every draft review is recorded.
4. A later specialist can receive the bounded, explicitly selected output of
   predecessor tasks as a handoff. Shared work is mediated by the durable board;
   workers never get shell, filesystem, credentials, arbitrary network access,
   or the ability to spawn workers.
5. Codex can record an integration/test verdict and a repair todo linked to the
   original candidate. The repair is assigned to a Galene agent. Candidate
   hashes, provider metadata, gate evidence, and review decisions remain
   inspectable. Codex's mechanical application is distinguishable from code
   authorship.
6. Existing `swarm_*` MCP behavior remains compatible. New `team_*` tools expose
   roster, board start/status/result, dispatch/advance, feedback, and cancel.

## Team roster

| Team | Four specialist identities |
|---|---|
| Product and architecture | requirements analyst, systems architect, interface architect, dependency planner |
| Core engineering | backend engineer, data engineer, algorithms engineer, gameplay engineer |
| Client engineering | frontend engineer, browser platform engineer, accessibility engineer, interaction engineer |
| 3D and media | 3D rendering engineer, procedural geometry engineer, visual systems engineer, audio engineer |
| Quality and review | unit test engineer, integration test engineer, code reviewer, security reviewer |
| Delivery and reliability | build engineer, performance engineer, reliability engineer, documentation engineer |

These are distinct logical agent sessions on the configured Galene endpoint,
not a claim of 24 different underlying models or operating-system processes.
Each agent owns a separate history and task queue. A team exchange is an
explicit, recorded handoff between tasks.

## Implementation sequence

1. Add immutable roster definitions and strict board-contract validation.
2. Add SQLite board, agent histories, task attempts, and handoff/provenance
   records. Preserve the existing run ledger and restart semantics.
3. Add the team coordinator: dependency-aware dispatch, distinct agent chat
   histories, per-agent Jev review/revision, final Jev evaluation, bounded
   handoffs, cancellation, and feedback/repair.
4. Expose the workflow through additive MCP tools. Keep repository writes out of
   the service; Codex applies only exact Galene-authored candidates after review.
5. Test the 24 identities, isolation, graph validation, handoffs, gate failure,
   restart/cancel behavior, and authorship evidence with Dockerized fake-provider
   tests; run the full Docker suite.
6. Run a small live Galene/Jev team task, then a frozen browser-game benchmark.
   Report code authored by Galene, Codex integration time, gate outcomes, test
   outcomes, and incomplete tasks separately. Do not call a mixed-authorship
   game swarm-developed.

## Runtime and security limits

- Team sessions are durable state, but in-flight provider calls are process
  local. A restart marks active attempts interrupted; Codex must explicitly
  dispatch them again.
- Context and handoffs are bounded and filtered by declared dependencies.
  Provider credentials are never stored in board records or returned by MCP.
- `team_start` is a board operation, not an automatic 24-call fan-out. Codex
  advances ready work deliberately and can inspect every task before integration.
- The Docker-socket verifier remains opt-in and is not enabled by this work.
- The actual backend model behind `Galene/LLM` still needs operator confirmation.

## Implementation outcome (updated 2026-09-29)

The board, roster, agent-specific Galene provider, Jev draft review and final
gate, bounded dependency handoffs, feedback/retry/addition, cancellation, and
nine MCP tools are implemented. The installed Docker image completed a live
one-agent MCP task with a rejected first Jev review and a passed final Jev gate
after Galene revision. The task remained `candidate_ready` until Codex feedback.
The Docker suite and temporary workflow probes cover the core transitions.

Permanent Docker regression tests now cover exact-hash dependency unlock,
rejection and retry, dynamic task addition, cancellation races, overlapping
claims, restart reconciliation, and Jev rejection. The coordinator now fails
closed on empty or malformed custom-provider output before Jev, including
revised output and empty whole-response code fences. The suite passes 67 tests.
This work does not establish that a 24-agent project is faster or better than
direct Codex development. The game benchmark in step 6 remains a separate,
unrun acceptance experiment. See `IMPLEMENTATION_STATUS.md` for current
evidence and gaps.
